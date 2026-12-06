"""Which technology is cheapest in each country, where renewables beat gas, and from when.

    python 2_Model/competitiveness.py

Reads the LCOE results that run.py wrote from LCOE_Input_Data.xlsx, for all three Hatton WACC cases
(3_Data_Outputs/, 3_Data_Outputs/wacc_low/, 3_Data_Outputs/wacc_high/). Run run.py first. Writes five files to 3_Data_Outputs/:

  cheapest_by_country.csv the technology with the lowest LCOE in each country, for every scenario and year
  cheapest_share.csv      share of countries where each technology has the lowest LCOE
  beats_gas_share.csv     share of countries where each renewable's LCOE is below gas (CCGT) in the same country
  crossover_year.csv      per country: first year built from which the renewable stays cheaper than gas up to
                          2100, for each SSP (blank = still dearer in 2100), and the delay SSP3 vs SSP1
  crossover_summary.csv   per technology and SSP: countries already cheaper in 2026, median crossover year of
                          the others, and countries never cheaper by 2100

Every comparison is within one country, SSP, policy, WACC case and year built. A country counts for a
technology only where the book has that technology (offshore wind: 151 countries).
"""
import pandas as pd

from config import FUEL_TECHNOLOGY, OUTPUT_DIR, TECHNOLOGIES, WACC_CASES, YEARS
from run import case_dir

ID = ["Country", "Code", "Region", "Technology", "SSP", "Policy", "Year"]
SCENARIO = ["WACC case", "Policy", "SSP", "Year"]


def results():
    frames = []
    for wacc_case in WACC_CASES:
        path = case_dir(wacc_case) / "lcoe_results.csv"
        if not path.exists():
            raise SystemExit(f"{path} not found: run python 2_Model/run.py first")
        frames.append(pd.read_csv(path, usecols=ID + ["lcoe_total"]).assign(**{"WACC case": wacc_case}))
    d = pd.concat(frames, ignore_index=True)
    d["Region"] = d["Region"].replace({"Latin America and the Caribbea": "Latin America and the Caribbean"})
    return d


def cheapest_by_country(d):
    """The technology with the lowest LCOE in each country and scenario."""
    keys = SCENARIO + ["Code"]
    return d.loc[d.groupby(keys).lcoe_total.idxmin(), keys + ["Country", "Region", "Technology", "lcoe_total"]]


def cheapest_share(winner):
    n = winner.groupby(SCENARIO).size().rename("countries")
    techs = sorted(TECHNOLOGIES)  # every technology, so one that never wins shows 0
    full = pd.MultiIndex.from_tuples([(*k, t) for k in n.index for t in techs], names=SCENARIO + ["Technology"])
    out = (winner.groupby(SCENARIO + ["Technology"]).size().reindex(full, fill_value=0)  # 0 where it never wins
           .rename("countries_cheapest").reset_index())
    out = out.merge(n.reset_index(), on=SCENARIO)
    out["share_pct"] = out.countries_cheapest / out.countries * 100
    return out


def versus_gas(d):
    """Each renewable case next to gas in the same country and scenario; cheaper = LCOE below gas."""
    gas = d[d.Technology == FUEL_TECHNOLOGY][SCENARIO + ["Code", "lcoe_total"]].rename(columns={"lcoe_total": "gas"})
    m = d[d.Technology != FUEL_TECHNOLOGY].merge(gas, on=SCENARIO + ["Code"], validate="many_to_one")
    m["cheaper"] = m.lcoe_total < m.gas
    return m


def beats_gas_share(m):
    out = m.groupby(SCENARIO + ["Technology"]).cheaper.agg(countries="size", countries_cheaper="sum").reset_index()
    out["share_pct"] = out.countries_cheaper / out.countries * 100
    return out


def crossover(m):
    """First year built from which the renewable stays cheaper than gas in every later study year."""
    wide = m.pivot_table(index=["WACC case", "Policy", "Technology", "SSP", "Country", "Code", "Region"],
                         columns="Year", values="cheaper").reindex(columns=list(YEARS)).astype(bool)
    year = pd.Series(pd.NA, index=wide.index, dtype="Int64")
    for y in reversed(YEARS):  # walk back from 2100 while the renewable stays cheaper
        still = wide.loc[:, y:].all(axis=1)
        year = year.mask(still, y)
    out = year.rename("crossover_year").reset_index()
    by_ssp = out.pivot_table(index=["WACC case", "Policy", "Technology", "Country", "Code", "Region"],
                             columns="SSP", values="crossover_year", aggfunc="first", dropna=False)
    by_ssp = by_ssp.reindex(out[["WACC case", "Policy", "Technology", "Country", "Code", "Region"]]
                            .drop_duplicates().set_index(["WACC case", "Policy", "Technology", "Country", "Code",
                                                          "Region"]).index)
    by_ssp.columns = [f"crossover_{s}" for s in by_ssp.columns]
    by_ssp["delay_SSP3_vs_SSP1_years"] = by_ssp["crossover_SSP3"] - by_ssp["crossover_SSP1"]
    return out, by_ssp.reset_index()


def crossover_summary(long):
    first = min(YEARS)
    g = long.groupby(["WACC case", "Policy", "Technology", "SSP"]).crossover_year
    out = pd.DataFrame({
        "countries": g.size(),
        f"cheaper_from_{first}": g.apply(lambda s: int((s == first).sum())),
        "median_crossover_of_the_rest": g.apply(lambda s: s[s > first].median()),
        "never_by_2100": g.apply(lambda s: int(s.isna().sum())),
    })
    return out.reset_index()


def main():
    d = results()
    m = versus_gas(d)
    long, wide = crossover(m)
    winner = cheapest_by_country(d)
    files = {"cheapest_by_country.csv": winner, "cheapest_share.csv": cheapest_share(winner), "beats_gas_share.csv": beats_gas_share(m),
             "crossover_year.csv": wide, "crossover_summary.csv": crossover_summary(long)}
    for name, table in files.items():
        table.to_csv(OUTPUT_DIR / name, index=False)

    pd.set_option("display.width", 200)
    sel = lambda t: t[(t["WACC case"] == "CENTRAL") & (t.Policy == "Strong") & (t.SSP == "SSP2")]
    print("Cheapest technology, share of countries (%), CENTRAL, Strong, SSP2")
    print(sel(files["cheapest_share.csv"]).pivot(index="Technology", columns="Year", values="share_pct")
          .round(0).to_string())
    print("\nCheaper than gas, share of countries (%), CENTRAL, Strong, SSP2")
    print(sel(files["beats_gas_share.csv"]).pivot(index="Technology", columns="Year", values="share_pct")
          .round(0).to_string())
    print("\nCrossover, CENTRAL, Strong")
    s = files["crossover_summary.csv"]
    print(s[(s["WACC case"] == "CENTRAL") & (s.Policy == "Strong")].to_string(index=False))
    print(f"\nWrote {', '.join(files)} to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
