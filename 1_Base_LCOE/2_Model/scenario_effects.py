"""How much the future (SSP, policy, WACC case) moves the LCOE, compared with the country.

    python 2_Model/scenario_effects.py                    # uses LCOE_Input_Data.xlsx (in 1_Data_Inputs/)
    python 2_Model/scenario_effects.py path/to/book.xlsx

Reads the book through the model's own loader and LCOE formula for all three Hatton WACC cases
(CENTRAL, LOW, HIGH), so every number comes from LCOE_Input_Data.xlsx. Writes three files to 3_Data_Outputs/:

  scenario_medians.csv   median LCOE across countries for every WACC case, technology, SSP, policy and year
  scenario_effects.csv   how much Weak policy, LOW WACC and HIGH WACC change each country's LCOE (median %,
                         by region and for all countries)
  variance_split.csv     share of the spread in ln(LCOE) explained by country, SSP, policy, WACC case and year
                         built, per technology (main effects; the rest is their interactions)
  variance_split_table.tex  the same split as a LaTeX table for the paper
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from assemble import assemble
from config import CENTRAL, DATA_BOOK, OUTPUT_DIR, WACC_CASES
from lcoe import lcoe
from load_inputs import load
from settings import load_constants

ID = ["Country", "Code", "Region", "Technology", "SSP", "Policy", "Year"]
FACTORS = {"Country": "Code", "SSP": "SSP", "Policy": "Policy", "WACC case": "WACC case", "Year built": "Year"}


def all_cases(book_path):
    """Every case under every WACC case: ID columns, WACC case, real r and LCOE."""
    frames = []
    for wacc_case in WACC_CASES:
        book, tables, _ = load(book_path, wacc_case)
        const = load_constants(book)
        book.close()
        cases, _ = assemble(tables, const)
        frames.append(cases[ID + ["r"]].assign(**{"WACC case": wacc_case},
                                               lcoe_total=lcoe(cases, const)["lcoe_total"]))
    out = pd.concat(frames, ignore_index=True)
    out["Region"] = out["Region"].replace({"Latin America and the Caribbea": "Latin America and the Caribbean"})
    return out


def medians(d):
    keys = ["WACC case", "Technology", "SSP", "Policy", "Year"]
    return (d.groupby(keys).lcoe_total.agg(countries="size", median_lcoe="median")
            .reset_index().rename(columns={"median_lcoe": "median_lcoe_usd_per_mwh"}))


def effects(d):
    """% change in each country's LCOE from one switch, then the median by region and for all countries."""
    wide = d.pivot_table(index=["Code", "Region", "Technology", "SSP", "Year"],
                         columns=["WACC case", "Policy"], values="lcoe_total")
    switches = {
        "Weak vs Strong policy (CENTRAL WACC)": (wide[(CENTRAL, "Weak")], wide[(CENTRAL, "Strong")]),
        "LOW vs CENTRAL WACC (Strong policy)": (wide[("LOW", "Strong")], wide[(CENTRAL, "Strong")]),
        "HIGH vs CENTRAL WACC (Strong policy)": (wide[("HIGH", "Strong")], wide[(CENTRAL, "Strong")]),
    }
    rows = []
    for name, (new, base) in switches.items():
        change = ((new / base - 1) * 100).rename("change_pct").reset_index()
        keys = ["Technology", "SSP", "Year"]
        by_region = change.groupby(["Region"] + keys).change_pct.agg(["size", "median"]).reset_index()
        world = change.groupby(keys).change_pct.agg(["size", "median"]).reset_index().assign(Region="All countries")
        rows.append(pd.concat([by_region, world]).assign(Effect=name))
    out = pd.concat(rows).rename(columns={"size": "countries", "median": "median_change_pct"})
    return out[["Effect", "Technology", "Region", "SSP", "Year", "countries", "median_change_pct"]]


def variance_split(d):
    """Per technology: Var(mean of ln LCOE within each level of a factor) / Var(ln LCOE)."""
    rows = []
    for tech, x in d.groupby("Technology"):
        x = x.assign(ln=np.log(x.lcoe_total))
        sizes = {f: x.groupby(col).size() for f, col in FACTORS.items()}
        if any(s.nunique() != 1 for s in sizes.values()):  # shares only add up cleanly in a full grid
            sys.exit(f"{tech}: cases are not a full grid of the factors, so the split is not valid")
        total = x.ln.var(ddof=0)
        shares = {f: x.groupby(col).ln.transform("mean").var(ddof=0) / total for f, col in FACTORS.items()}
        shares["Interactions (rest)"] = 1 - sum(shares.values())
        rows += [{"Technology": tech, "Factor": f, "share_pct": s * 100, "cases": len(x)} for f, s in shares.items()]
    return pd.DataFrame(rows)


def latex_table(var):
    """variance_split as a booktabs table for the paper (one decimal, rows add up to 100)."""
    techs = ["Solar PV", "Onshore wind", "Offshore wind", "Hydropower", "Gas CCGT"]
    cols = ["Country", "Year built", "WACC case", "SSP", "Policy", "Interactions (rest)"]
    heads = [r"Country", r"\shortstack{Year\\built}", r"\shortstack{Low/high\\WACC}", r"SSP", r"Policy",
             r"\shortstack{Inter-\\actions}"]
    names = {"Solar PV": "Solar PV", "Onshore wind": "Onshore wind", "Offshore wind": "Offshore wind",
             "Hydropower": "Hydropower", "Gas CCGT": "Gas (CCGT)"}
    w = var.pivot(index="Technology", columns="Factor", values="share_pct").loc[techs, cols]
    lines = [r"\begin{table}[!htb]\centering\footnotesize\setlength{\tabcolsep}{3.5pt}",
             r"\caption{\textbf{Where you build matters more than which future you get.} Share (\%) of the spread "
             r"in ln(LCOE) across all cases explained by each factor: 186 countries (151 for offshore wind), "
             r"SSP1--5, Strong and Weak policy, LOW, CENTRAL and HIGH cost of capital, and eight build years "
             r"(2026--2100). Each share is the variance of the factor's group means divided by the total variance; "
             r"interactions are the remainder.}",
             r"\label{tab:variance}",
             r"\begin{tabular}{l" + "r" * len(cols) + "}", r"\toprule",
             "Technology & " + " & ".join(heads) + r" \\", r"\midrule"]
    lines += [f"{names[t]} & " + " & ".join(f"{v:.1f}" for v in w.loc[t]) + r" \\"
              for t in techs]
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines) + "\n"


def main(book_path=DATA_BOOK):
    d = all_cases(Path(book_path).resolve())
    OUTPUT_DIR.mkdir(exist_ok=True)
    med, eff, var = medians(d), effects(d), variance_split(d)
    med.to_csv(OUTPUT_DIR / "scenario_medians.csv", index=False)
    eff.to_csv(OUTPUT_DIR / "scenario_effects.csv", index=False)
    var.to_csv(OUTPUT_DIR / "variance_split.csv", index=False)
    (OUTPUT_DIR / "variance_split_table.tex").write_text(latex_table(var), encoding="utf-8")

    pd.set_option("display.width", 200)
    print("Share of the spread in ln(LCOE) explained (%)")
    print(var.pivot(index="Factor", columns="Technology", values="share_pct").round(1).to_string())
    print("\nMedian change across all countries (%), SSP2, built 2030")
    sel = (eff.Region == "All countries") & (eff.SSP == "SSP2") & (eff.Year == 2030)
    print(eff[sel].pivot(index="Effect", columns="Technology", values="median_change_pct").round(1).to_string())
    print(f"\nWrote scenario_medians.csv, scenario_effects.csv, variance_split.csv, variance_split_table.tex to {OUTPUT_DIR}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
