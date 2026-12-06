"""Split the LCOE gap between two countries into borrowing, sunshine, building cost and running cost.

    python 2_Model/lcoe_gap_breakdown.py                    # uses LCOE_Input_Data.xlsx (in 1_Data_Inputs/)
    python 2_Model/lcoe_gap_breakdown.py path/to/book.xlsx

Reads the book through the model's own loader and LCOE formula (load_inputs, assemble, lcoe), so every
number comes from LCOE_Input_Data.xlsx. For each pair (country vs reference) it swaps the reference country's
inputs into the country's case and recomputes the LCOE:

  borrowing      r    (real WACC, from WACC_CENTRAL + INFLATION)
  sunshine       CF   (CAPACITY_FACTOR)
  building cost  OC   (OVERNIGHT_COST; decommissioning is a share of OC, so it moves with OC)
  running cost   FOM  (FIXED_OM)

Two answers are written:
  * step by step, in the order above (each step keeps the swaps before it);
  * the order-free average over all 24 orders (Shapley value), so the answer does not depend on which
    input is swapped first.
Both add up exactly to the full gap; the script stops if any other input differs between the two countries.
Output: 3_Data_Outputs/price_breakdown.csv

It also writes the financing share of every case, as Egli, Steffen & Schmidt (2018, Nature Energy 3, 1084,
eqs. 12-13) define financing costs: the LCOE at the real cost of capital minus the LCOE at a 0% cost of
capital, here divided by the LCOE so it reads as a share of the price.
Outputs: 3_Data_Outputs/financing_share.csv (every case) and 3_Data_Outputs/financing_share_summary.csv
(median of the countries in each region, and of all countries, by technology, SSP, policy and year).
"""
import itertools
import math
import sys
from pathlib import Path

import pandas as pd

from assemble import assemble
from config import DATA_BOOK, OUTPUT_DIR
from lcoe import lcoe
from load_inputs import load
from settings import load_constants

# What to break down. Countries by ISO code: (country, reference)
TECHNOLOGY, SSP, POLICY, YEAR = "Solar PV", "SSP2", "Strong", 2030
PAIRS = [("NGA", "DEU"), ("IND", "DEU"), ("NGA", "IND")]

FACTORS = {"borrowing": ["r"], "sunshine": ["CF"], "building cost": ["OC"], "running cost": ["FOM"]}
SAME_INPUTS = ["T", "n", "d", "decom_share", "D", "VOM"]  # must be equal for the split to be complete


def _case(cases, code):
    row = cases[(cases.Code == code) & (cases.Technology == TECHNOLOGY) & (cases.SSP == SSP)
                & (cases.Policy == POLICY) & (cases.Year == YEAR)]
    if len(row) != 1:
        raise ValueError(f"{code}: expected one case, found {len(row)}")
    return row.iloc[0]


def breakdown(cases, const, code, ref):
    a, b = _case(cases, code), _case(cases, ref)
    differ = [c for c in SAME_INPUTS if a[c] != b[c]]
    if differ:
        raise ValueError(f"{code} vs {ref}: inputs outside the four factors differ: {differ}")

    # LCOE for every subset of factors taken from the reference (16 hybrid cases)
    names = list(FACTORS)
    subsets = [frozenset(s) for k in range(len(names) + 1) for s in itertools.combinations(names, k)]
    rows = []
    for s in subsets:
        row = a.copy()
        for f in s:
            row[FACTORS[f]] = b[FACTORS[f]]
        rows.append(row)
    value = dict(zip(subsets, lcoe(pd.DataFrame(rows).reset_index(drop=True), const)["lcoe_total"]))

    n, full = len(names), frozenset(names)
    out = {"Country": a["Country"], "Reference": b["Country"],
           "LCOE country": value[frozenset()], "LCOE reference": value[full]}
    out["Gap (country - reference)"] = value[frozenset()] - value[full]
    for f in names:  # order-free average (Shapley value); positive = makes the country dearer
        others = [x for x in names if x != f]
        out[f"{f} (average of all orders)"] = sum(
            math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
            * (value[frozenset(s)] - value[frozenset(s) | {f}])
            for k in range(n) for s in itertools.combinations(others, k))
    done = frozenset()
    for f in names:  # step by step in the order of FACTORS
        out[f"{f} (step by step)"] = value[done] - value[done | {f}]
        done = done | {f}
    for f in names:
        out[f"{f} input: country"] = a[FACTORS[f][0]]
        out[f"{f} input: reference"] = b[FACTORS[f][0]]
    return out


def financing_share(cases, const):
    """LCOE at the real cost of capital (A) and at 0% (B) for every case; share = (A - B) / A."""
    at_r = lcoe(cases, const)["lcoe_total"]
    at_zero = lcoe(cases.assign(r=0.0), const)["lcoe_total"]
    out = cases[["Country", "Code", "Region", "Technology", "SSP", "Policy", "Year", "r"]].copy()
    out["Region"] = out["Region"].replace({"Latin America and the Caribbea": "Latin America and the Caribbean"})
    out["lcoe_total"], out["lcoe_at_zero_coc"] = at_r, at_zero
    out["financing_share"] = (at_r - at_zero) / at_r
    if (out["financing_share"] < 0).any() or (out["financing_share"] >= 1).any():
        sys.exit("A financing share is outside 0-1: check the inputs")
    return out


def summary(share):
    keys = ["Technology", "SSP", "Policy", "Year"]
    by_region = share.groupby(["Region"] + keys).financing_share.median().reset_index()
    world = share.groupby(keys).financing_share.median().reset_index().assign(Region="All countries")
    out = pd.concat([by_region, world])
    out["countries"] = pd.concat([share.groupby(["Region"] + keys).size().reset_index(drop=True),
                                  share.groupby(keys).size().reset_index(drop=True)]).to_numpy()
    out["financing_share_pct"] = out.pop("financing_share") * 100
    return out[["Region"] + keys + ["countries", "financing_share_pct"]]


def main(book_path=DATA_BOOK):
    book, tables, _ = load(Path(book_path).resolve())
    const = load_constants(book)
    book.close()
    cases, _ = assemble(tables, const)
    table = pd.DataFrame([breakdown(cases, const, c, r) for c, r in PAIRS])
    table.insert(0, "Case", f"{TECHNOLOGY}, {SSP}, {POLICY} policy, built {YEAR}; USD/MWh ({const.base_year} USD)")

    for _, t in table.iterrows():  # both splits must add up to the gap
        for kind in ("average of all orders", "step by step"):
            total = sum(t[f"{f} ({kind})"] for f in FACTORS)
            if abs(total - t["Gap (country - reference)"]) > 1e-9:
                sys.exit(f"{t['Country']} vs {t['Reference']}: {kind} parts do not add up to the gap")

    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / "price_breakdown.csv"
    table.to_csv(path, index=False)
    print(table.T.to_string())
    print(f"PASS  parts add up to the gap for every pair. Wrote {path}")

    share = financing_share(cases, const)
    share.to_csv(OUTPUT_DIR / "financing_share.csv", index=False)
    summ = summary(share)
    summ.to_csv(OUTPUT_DIR / "financing_share_summary.csv", index=False)
    print(summ[(summ.SSP == SSP) & (summ.Policy == POLICY) & (summ.Year == YEAR)]
          .pivot_table(index="Region", columns="Technology", values="financing_share_pct").round(1).to_string())
    print(f"Wrote {OUTPUT_DIR / 'financing_share.csv'} and {OUTPUT_DIR / 'financing_share_summary.csv'}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
