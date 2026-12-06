"""The model's LCOE for plants built in 2026 next to IRENA's 2025 country LCOEs.

    python 2_Model/compare_with_irena.py                       # finds the IRENA data file (see IRENA_LOCATIONS)
    python 2_Model/compare_with_irena.py path/to/irena.xlsx

Reads our results from 3_Data_Outputs/lcoe_results.csv (CENTRAL, written by run.py from LCOE_Input_Data.xlsx; run it
first) and the US GDP deflator from LCOE_Input_Data.xlsx through the model's own loader. Reads IRENA,
Renewable Power Generation Costs in 2025 (2026), data file, country-level weighted-average LCOEs for 2025
(2025 USD/MWh):

  Solar PV       Fig. 3.7  (top 15 markets, 2025 column); 5th-95th percentiles from Table 3.2 where given
  Onshore wind   Fig. 2.11 (selected markets, 2025 column); 5th-95th percentiles from Table 2.3 where given
  Offshore wind  Fig. 4.10 (2025 column, country rows only)
  Hydropower     Fig. 6.11 (large hydropower, projects 2018-2025, country rows only, with percentiles)
  IRENA WACC     Table A2  (real after-tax, 2025)

Regional rows (Europe, Other Asia, ...) are left out: only single countries are compared. Ours is SSP2,
Strong policy, CENTRAL interest rates, plant built in 2026, converted from 2026 to 2025 USD with the
deflator. Writes to 3_Data_Outputs/:

  irena_check.csv          one row per country and technology
  irena_check_summary.csv  per technology: countries, median and range of ours / IRENA
  irena_check_table.tex    the SI table
"""
import sys
from pathlib import Path

import pandas as pd

from config import CENTRAL, DATA_BOOK, OUTPUT_DIR, PROJECT_DIR
from load_inputs import load
from settings import load_constants

IRENA_NAME = "IRENA_TEC_RPGC_in_2025_data_file_2026.xlsx"
IRENA_LOCATIONS = (  # not shipped with the repository: download it from IRENA and put it in 1_Data_Inputs/
    PROJECT_DIR / "1_Data_Inputs" / IRENA_NAME,
    PROJECT_DIR / "1_Data_Inputs" / "IRENA_2026_Renewable_Costs_2025_Data.xlsx",
)
SCENARIO = {"SSP": "SSP2", "Policy": "Strong", "Year": 2026}
IRENA_YEAR = 2025

# IRENA country names that differ from the names in LCOE_Input_Data (COUNTRY_MAP)
ALIASES = {"Republic of Korea": "Korea", "Russian Federation": "Russia", "Türkiye": "Turkey", "Lao PDR": "Laos",
           "United States of America": "United States", "Lao People's Democratic Republic": "Laos"}
TECH_A2 = {"Solar PV": "Solar PV", "Onshore wind": "Onshore Wind", "Offshore wind": "Offshore Wind",
           "Hydropower": "Hydropower"}


def sheet(path, name):
    return pd.read_excel(path, sheet_name=name, header=None)


def year_columns(d, name_col, header_row):
    """A figure sheet with countries down one column and years across a header row: country -> 2025 value."""
    header = d.iloc[header_row]
    col = next(c for c in d.columns if header[c] == IRENA_YEAR or str(header[c]).startswith(str(IRENA_YEAR)))
    rows = d.iloc[header_row + 1:]
    return pd.Series(pd.to_numeric(rows[col], errors="coerce").values, index=rows[name_col].astype(str).str.strip())


def find_row(d, text):
    return next(i for i in d.index if (d.loc[i].astype(str).str.strip() == text).any())


def percentile_table(d):
    """Table 3.2 / 2.3: name -> 2025 (5th, weighted average, 95th); 2025 block is the last three columns."""
    out = {}
    for _, r in d.iterrows():
        name, vals = r.iloc[1], pd.to_numeric(r.iloc[5:8], errors="coerce")
        if isinstance(name, str) and vals.notna().all():
            out[name.strip()] = tuple(vals)
    return out


def irena(path, countries):
    rows = []

    def add(tech, values, pct=None, source=""):
        for name, v in values.items():
            ours = ALIASES.get(name, name)
            if ours in countries and pd.notna(v):
                p5, _, p95 = (pct or {}).get(name, (None, None, None))
                rows.append({"Technology": tech, "IRENA name": name, "Country": ours, "irena_lcoe": v,
                             "irena_p5": p5, "irena_p95": p95, "IRENA source": source})

    pv = sheet(path, "Fig. 3.7")
    add("Solar PV", year_columns(pv, 2, 2),  # Fig. 3.7: years on row 3 of the sheet, names in column C
        percentile_table(sheet(path, "Table 3.2")), "Fig. 3.7; percentiles Table 3.2")
    on = sheet(path, "Fig 2.11")
    add("Onshore wind", year_columns(on, 1, find_row(on, "Country")),
        percentile_table(sheet(path, "Table 2.3")), "Fig. 2.11; percentiles Table 2.3")
    off = sheet(path, "Fig 4.10")
    add("Offshore wind", year_columns(off, 1, find_row(off, "Region")), source="Fig. 4.10")
    hy = sheet(path, "Fig 6.11")
    start, stop = find_row(hy, "Large Hydropower"), find_row(hy, "Small Hydropower")
    large = hy.loc[start + 2:stop - 1]
    pct = {str(r[1]).strip(): (r[2], r[3], r[4]) for _, r in large.iterrows() if isinstance(r[1], str)}
    add("Hydropower", {k: v[1] for k, v in pct.items()}, pct, "Fig. 6.11 (large hydropower, 2018-2025)")

    a2 = sheet(path, "Table A2")
    hdr = find_row(a2, "Country")
    a2 = a2.loc[hdr + 1:].set_axis(a2.loc[hdr].astype(str).str.strip(), axis=1).dropna(subset=["Country"])
    a2["Country"] = a2["Country"].astype(str).str.strip().replace(ALIASES)
    a2 = a2.set_index("Country")
    out = pd.DataFrame(rows)
    out["irena_wacc_real_pct"] = [pd.to_numeric(a2[TECH_A2[t]], errors="coerce").get(c) * 100
                                  if c in a2.index else None for t, c in zip(out.Technology, out.Country)]
    return out


def main(irena_path=None):
    irena_path = Path(irena_path) if irena_path else next((p for p in IRENA_LOCATIONS if p.exists()), None)
    if irena_path is None or not irena_path.exists():
        raise SystemExit(f"IRENA data file not found; looked in: {', '.join(map(str, IRENA_LOCATIONS))}")
    results = OUTPUT_DIR / "lcoe_results.csv"
    if not results.exists():
        raise SystemExit(f"{results} not found: run python 2_Model/run.py first")

    book, _, _ = load(Path(DATA_BOOK).resolve(), CENTRAL)
    const = load_constants(book)
    book.close()
    to_2025 = const.deflator[IRENA_YEAR] / const.deflator[const.base_year]  # our results are in base-year USD

    ours = pd.read_csv(results, usecols=["Country", "Code", "Technology", "SSP", "Policy", "Year", "r", "lcoe_total"])
    ours = ours[(ours.SSP == SCENARIO["SSP"]) & (ours.Policy == SCENARIO["Policy"]) & (ours.Year == SCENARIO["Year"])]
    ours = ours.assign(ours_lcoe=ours.lcoe_total * to_2025, our_wacc_real_pct=ours.r * 100)

    m = irena(irena_path, set(ours.Country)).merge(
        ours[["Country", "Code", "Technology", "ours_lcoe", "our_wacc_real_pct"]],
        on=["Country", "Technology"], how="inner", validate="one_to_one")
    m["ratio"] = m.ours_lcoe / m.irena_lcoe
    m["diff_pct"] = (m.ratio - 1) * 100
    m["inside_irena_range"] = [None if pd.isna(a) else a <= o <= b
                               for a, o, b in zip(m.irena_p5, m.ours_lcoe, m.irena_p95)]
    order = ["Solar PV", "Onshore wind", "Offshore wind", "Hydropower"]
    m = m.sort_values(["Technology", "Country"], key=lambda s: s.map(order.index) if s.name == "Technology" else s)

    groups = [(t, g) for t, g in m.groupby("Technology", sort=False)] + [("All", m)]
    summary = pd.DataFrame([{
        "Technology": t, "countries": len(g), "median_ratio": g.ratio.median(), "min_ratio": g.ratio.min(),
        "max_ratio": g.ratio.max(), "median_diff_pct": g.diff_pct.median(),
        "within_25pct": int((g.diff_pct.abs() <= 25).sum()),
        "median_our_wacc_real_pct": g.our_wacc_real_pct.median(),
        "median_irena_wacc_real_pct": g.irena_wacc_real_pct.median(),
    } for t, g in groups])

    OUTPUT_DIR.mkdir(exist_ok=True)
    cols = ["Technology", "Country", "Code", "IRENA name", "IRENA source", "irena_lcoe", "irena_p5", "irena_p95",
            "ours_lcoe", "ratio", "diff_pct", "inside_irena_range", "our_wacc_real_pct", "irena_wacc_real_pct"]
    m[cols].to_csv(OUTPUT_DIR / "irena_check.csv", index=False)
    summary.to_csv(OUTPUT_DIR / "irena_check_summary.csv", index=False)
    (OUTPUT_DIR / "irena_check_table.tex").write_text(latex_table(m), encoding="utf-8")

    pd.set_option("display.width", 200)
    print(f"IRENA file: {irena_path}\nOurs: {SCENARIO}, CENTRAL, x {to_2025:.4f} to {IRENA_YEAR} USD\n")
    print(m[cols[:3] + ["irena_lcoe", "ours_lcoe", "diff_pct", "our_wacc_real_pct", "irena_wacc_real_pct"]]
          .round(1).to_string(index=False))
    print("\n" + summary.round(2).to_string(index=False))
    print(f"\nWrote irena_check.csv, irena_check_summary.csv, irena_check_table.tex to {OUTPUT_DIR}")


def latex_table(m):
    lines = [r"\begin{table}[!htb]\centering\footnotesize\setlength{\tabcolsep}{3pt}",
             r"\caption{\textbf{Our LCOE compared with IRENA.} Plants built in 2026 (SSP2, Strong policy, "
             r"CENTRAL rates) against IRENA's 2025 weighted-average LCOE, both in 2025 USD/MWh; "
             r"real WACC in \%. Source: IRENA (2026).}",
             r"\label{tab:irena_check}",
             r"\begin{tabular}{llrrrrr}", r"\toprule",
             r"Technology & Country & IRENA & Ours & Diff.\ (\%) & \shortstack{IRENA\\WACC} & "
             r"\shortstack{Our\\WACC} \\", r"\midrule"]
    last = None
    for _, r in m.iterrows():
        tech = r.Technology if r.Technology != last else ""
        if last is not None and r.Technology != last:
            lines.append(r"\midrule")
        last = r.Technology
        iw = "--" if pd.isna(r.irena_wacc_real_pct) else f"{r.irena_wacc_real_pct:.1f}"
        lines.append(f"{tech} & {r.Country} & {r.irena_lcoe:.0f} & {r.ours_lcoe:.0f} & ${r.diff_pct:+.0f}$ & "
                     f"{iw} & {r.our_wacc_real_pct:.1f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main(*sys.argv[1:2])
