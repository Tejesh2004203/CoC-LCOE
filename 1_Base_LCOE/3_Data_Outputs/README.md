# 3_Data_Outputs: what each file is

Every file here is written by a script in `2_Model/` that reads `LCOE_Input_Data.xlsx`. Nothing is typed in by hand.
All costs are in 2026 USD per MWh. Re-run in this order: `run.py`, `lcoe_gap_breakdown.py`, `scenario_effects.py`, `competitiveness.py`, `wacc_effects.py`, `compare_with_irena.py`, `make_figures.py`.

## LCOE for every case (`2_Model/run.py`)

One run per Hatton cost-of-capital case. The three runs are identical except for the WACC tab they read.

| Folder | WACC tab | Use |
|---|---|---|
| `3_Data_Outputs/` (top level) | `WACC_CENTRAL` | Headline results |
| `3_Data_Outputs/wacc_low/` | `WACC_LOW` | Low interest-rate case |
| `3_Data_Outputs/wacc_high/` | `WACC_HIGH` | High interest-rate case |

Each folder holds:

| File | What it is |
|---|---|
| `lcoe_results.csv` | One row per country x technology x SSP x policy x year built (71,600 rows): every input and the six LCOE parts |
| `lcoe_results.xlsx` | Same results, one tab per technology, easy to read |
| `run_log.md` | When it ran, which book (with its checksum), the five checks and the constants used |
| `example_check.csv` | Top level only: Python vs the book's `EXAMPLE_LCOE` tab, value by value (that tab is worked for CENTRAL) |

## Why LCOE differs between countries (`2_Model/lcoe_gap_breakdown.py`, CENTRAL)

| File | What it is |
|---|---|
| `price_breakdown.csv` | Nigeria vs Germany (and India pairs), solar PV, SSP2, Strong, built 2030: the gap split into cost of capital, sunshine, building cost and running cost |
| `financing_share.csv` | Every case: LCOE, LCOE at 0% cost of capital, and the financing share (Egli et al. 2018) |
| `financing_share_summary.csv` | Median financing share by region and for all countries |

## Effect of SSP, policy and WACC case (`2_Model/scenario_effects.py`, all three WACC cases)

| File | What it is |
|---|---|
| `scenario_medians.csv` | Median LCOE across countries for every WACC case, technology, SSP, policy and year built |
| `scenario_effects.csv` | How much one switch changes each country's LCOE, as the median % by region and for all countries: Weak vs Strong policy, LOW vs CENTRAL WACC, HIGH vs CENTRAL WACC |
| `variance_split.csv` | Per technology: share of the spread in ln(LCOE) across all cases that is explained by country, SSP, policy, WACC case and year built. Each share is the variance of the factor's group means over the total variance; the rest is interactions |

## Competitiveness (`2_Model/competitiveness.py`, all three WACC cases)

Reads the `lcoe_results.csv` files above. Every comparison is within one country, SSP, policy, WACC case and year built.

| File | What it is |
|---|---|
| `cheapest_by_country.csv` | The technology with the lowest LCOE in each country, for every scenario and year built |
| `cheapest_share.csv` | Share of countries where each technology has the lowest LCOE |
| `beats_gas_share.csv` | Share of countries where each renewable is cheaper than gas (CCGT) in the same country |
| `crossover_year.csv` | Per country: first year built from which the renewable stays cheaper than gas up to 2100, one column per SSP (blank = still dearer in 2100), and the delay SSP3 vs SSP1 in years |
| `crossover_summary.csv` | Per technology and SSP: countries cheaper than gas from 2026, median crossover year of the rest, countries never cheaper by 2100 |

## Change in the WACC itself (`2_Model/wacc_effects.py`, all three WACC cases)

| File | What it is |
|---|---|
| `wacc_scenario_effects.csv` | Change in the WACC (percentage points) from Weak vs Strong policy, LOW vs CENTRAL and HIGH vs CENTRAL, nominal (Hatton's values) and real; min, median and max across 186 countries, 5 SSPs and 8 build years, per maturity level (Mature, Commercial) and both together |

Where the switches come from (Hatton et al. 2026 preprint, doi 10.21203/rs.3.rs-9348818/v1, Methods p. 7; code `wacc_calculator.py`, commit dbb16b8, https://github.com/LukeHatton21/wacc-ssp-scenarios):

| Setting | Paper | Code (used to make the dataset) |
|---|---|---|
| Risk-free rate CENTRAL / LOW / HIGH | 2.5% (10-yr US Treasury average 2015-2025); bounds 0.6% (Jul 2020) and 4.8% (Oct 2023) | 2.5 / 0.6 / 4.8 (`evaluate_risk_free`) |
| Equity risk premium CENTRAL / LOW / HIGH | 5.11% (Damodaran 10-yr average); bounds "historical minimum and maximum", no numbers | mean / min / max of Damodaran 2015-2025 in `DATA/Collated_CRP_CDS.xlsx`: 5.11 / 4.21 (2025) / 6.25 (2015) |
| Weak policy premium | +2% on cost of debt, +3% on cost of equity | +2 on both (`evaluate_policy_coherence`: one premium of 2 added to debt and equity) |

The dataset matches the code: Weak raises the WACC by at most 2.00 points (see the csv), which is only possible if both premiums are 2.

## Figures (`2_Model/make_figures.py`)

Figures are not included. `make_figures.py` draws them into `figures/`. Some scripts also write LaTeX versions of their tables (`.tex`) here; these hold the same numbers as the CSV files.

## Comparison with IRENA (`2_Model/compare_with_irena.py`, CENTRAL)

The model's LCOE for plants built in 2026 (SSP2, Strong, CENTRAL), converted to 2025 USD with the deflator in LCOE_Input_Data, next to IRENA's 2025 country weighted-average LCOE (IRENA, Renewable Power Generation Costs in 2025, 2026, data file: Fig. 3.7 PV, Fig. 2.11 onshore, Fig. 4.10 offshore, Fig. 6.11 large hydro; real WACC from Table A2). Single countries only, no regional rows.

| File | What it is |
|---|---|
| `irena_check.csv` | One row per country and technology (54): IRENA LCOE (and 5th-95th percentile where IRENA gives it), model LCOE, ratio, % difference, both real WACCs |
| `irena_check_summary.csv` | Per technology and all together: countries, median/min/max of model / IRENA, count within ±25%, median WACCs |
