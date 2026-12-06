"""How much Weak policy and the LOW/HIGH cases move the WACC itself (before any LCOE).

    python 2_Model/wacc_effects.py                    # uses LCOE_Input_Data.xlsx (in 1_Data_Inputs/)
    python 2_Model/wacc_effects.py path/to/book.xlsx

Reads the WACC_CENTRAL, WACC_LOW and WACC_HIGH tabs through the model's own loader and assembly, so it
uses exactly the WACC each LCOE uses: the maturity level from TECH_MATURITY (Mature, or Commercial for
offshore wind), the 186 countries, five SSPs, two policies and eight build years. Writes to 3_Data_Outputs/:

  wacc_scenario_table.tex    the settings of each case and the change in real WACC, as a LaTeX table
  wacc_scenario_effects.csv  change in WACC from one switch, in percentage points, nominal (Hatton's
                             values) and real (after removing inflation): Weak vs Strong, LOW vs CENTRAL,
                             HIGH vs CENTRAL; min, median and max across countries, SSPs and build years,
                             per maturity level and for both together

The WACC depends on country and maturity level, not on the technology itself, so each country, maturity,
SSP, policy and year is counted once.
"""
import sys
from pathlib import Path

import pandas as pd

from assemble import assemble
from config import CENTRAL, DATA_BOOK, OUTPUT_DIR, WACC_CASES
from load_inputs import load
from settings import load_constants

KEYS = ["Code", "Maturity level", "SSP", "Policy", "Year"]


def wacc_table(book_path):
    """One row per country, maturity, SSP, policy and year; nominal and real WACC (%) for each WACC case."""
    frames = []
    for wacc_case in WACC_CASES:
        book, tables, _ = load(book_path, wacc_case)
        const = load_constants(book)
        book.close()
        cases, _ = assemble(tables, const)
        w = cases[KEYS + ["wacc_nominal_pct", "r"]].drop_duplicates(KEYS)
        frames.append(w.assign(real_pct=w["r"] * 100, **{"WACC case": wacc_case}).drop(columns="r"))
    return pd.concat(frames, ignore_index=True).rename(columns={"wacc_nominal_pct": "nominal_pct"})


def effects(w):
    wide = w.pivot_table(index=["Code", "Maturity level", "SSP", "Year"], columns=["WACC case", "Policy"],
                         values=["nominal_pct", "real_pct"])
    switches = {
        "Weak vs Strong policy (CENTRAL)": ((CENTRAL, "Weak"), (CENTRAL, "Strong")),
        "Weak vs Strong policy (LOW)": (("LOW", "Weak"), ("LOW", "Strong")),
        "Weak vs Strong policy (HIGH)": (("HIGH", "Weak"), ("HIGH", "Strong")),
        "LOW vs CENTRAL (Strong policy)": (("LOW", "Strong"), (CENTRAL, "Strong")),
        "HIGH vs CENTRAL (Strong policy)": (("HIGH", "Strong"), (CENTRAL, "Strong")),
        "LOW vs CENTRAL (Weak policy)": (("LOW", "Weak"), (CENTRAL, "Weak")),
        "HIGH vs CENTRAL (Weak policy)": (("HIGH", "Weak"), (CENTRAL, "Weak")),
    }
    rows = []
    for name, (new, base) in switches.items():
        for basis in ["nominal_pct", "real_pct"]:
            change = (wide[(basis, *new)] - wide[(basis, *base)]).rename("pp").reset_index()
            groups = [(m, g) for m, g in change.groupby("Maturity level")] + [("Mature and Commercial", change)]
            for maturity, g in groups:
                rows.append({"Effect": name, "WACC basis": basis.split("_")[0], "Maturity level": maturity,
                             "countries": g.Code.nunique(), "values": len(g), "min_pp": g.pp.min(),
                             "median_pp": g.pp.median(), "max_pp": g.pp.max()})
    return pd.DataFrame(rows)


# What each switch sets, as stated by Hatton et al. 2026 (preprint Methods p. 7) and their code
# wacc_calculator.py (commit dbb16b8: evaluate_risk_free, evaluate_instrument_parameters,
# evaluate_policy_coherence). These are text labels for the table only; the WACC values come from the book.
POLICY_ROWS = [  # (row, risk-free rate, equity risk premium, policy premium, effect name or None = reference)
    ("Strong", "2.5", "5.11", "0", None),
    ("Weak", "2.5", "5.11", "2", "Weak vs Strong policy (CENTRAL)"),
]
RATE_ROWS = [
    ("LOW", "0.6", "4.21", "0", "LOW vs CENTRAL (Strong policy)"),
    ("CENTRAL", "2.5", "5.11", "0", None),
    ("HIGH", "4.8", "6.25", "0", "HIGH vs CENTRAL (Strong policy)"),
]


def latex_table(out):
    """Policy block and interest-rate block: the three settings Hatton varies and the change in real WACC."""
    sel = out[(out["WACC basis"] == "real") & (out["Maturity level"] == "Mature and Commercial")].set_index("Effect")

    def row(name, rf, erp, pol, effect):
        if effect is None:
            change = "reference"
        else:
            e = sel.loc[effect]
            change = f"${e.median_pp:+.1f}$ (${e.min_pp:+.1f}$ to ${e.max_pp:+.1f}$)"
        return f"{name} & {rf} & {erp} & {pol} & {change} \\\\"

    lines = [r"\begin{table}[!htb]\centering\footnotesize\setlength{\tabcolsep}{3pt}",
             r"\caption{\textbf{Policy and interest-rate scenarios.} Change in real WACC relative to the "
             r"reference row of each panel: median (range) across 186 countries, five SSPs and eight build years. "
             r"Settings from Hatton et al.\ (2026).}",
             r"\label{tab:wacc_cases}",
             r"\begin{tabular}{lrrrr}", r"\toprule",
             r"Setting & \shortstack{Risk-free\\rate (\%)} & \shortstack{Equity risk\\premium (\%)} & "
             r"\shortstack{Policy\\premium (pp)} & \shortstack{Change in real\\WACC (pp)} \\", r"\midrule",
             r"\multicolumn{5}{@{}l}{\textit{(a) Policy, at CENTRAL interest rates}} \\"]
    lines += [row(*r) for r in POLICY_ROWS]
    lines += [r"\midrule", r"\multicolumn{5}{@{}l}{\textit{(b) Interest rates, with Strong policy}} \\"]
    lines += [row(*r) for r in RATE_ROWS]
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines) + "\n"


def main(book_path=DATA_BOOK):
    w = wacc_table(Path(book_path).resolve())
    out = effects(w)
    OUTPUT_DIR.mkdir(exist_ok=True)
    out.to_csv(OUTPUT_DIR / "wacc_scenario_effects.csv", index=False)
    (OUTPUT_DIR / "wacc_scenario_table.tex").write_text(latex_table(out), encoding="utf-8")

    pd.set_option("display.width", 200)
    sel = out[out["Maturity level"] == "Mature and Commercial"]
    print("Change in WACC (percentage points), min / median / max across 186 countries, 5 SSPs, 8 build years")
    print(sel.round(2).to_string(index=False))
    print(f"\nWrote wacc_scenario_effects.csv, wacc_scenario_table.tex to {OUTPUT_DIR}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
