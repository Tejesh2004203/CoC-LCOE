# 1_Base_LCOE: the global LCOE model

Reads every number from `1_Data_Inputs/LCOE_Input_Data.xlsx` and computes the LCOE (IEA/NEA 2020 method, Hatton et al. cost of capital)
for 186 countries x 5 technologies x 5 SSPs x 2 policy cases x 8 build years x 3 WACC cases. Results go to `3_Data_Outputs/`.

```
1_Data_Inputs/    LCOE_Input_Data.xlsx (the only file the model reads) + README on every tab and its source
2_Model/          the Python code
3_Data_Outputs/   the results + README on every output file
```

## Run it

From this folder (`1_Base_LCOE`), after `pip install -r ../requirements.txt`:

```
python 2_Model/run.py                  # LCOE for every case: CENTRAL to 3_Data_Outputs/, LOW and HIGH to wacc_low/, wacc_high/
python 2_Model/lcoe_gap_breakdown.py   # why solar costs differ between countries; financing share of the LCOE
python 2_Model/scenario_effects.py     # how much SSP, policy and WACC case move the LCOE
python 2_Model/competitiveness.py      # cheapest technology, where renewables beat gas, crossover years
python 2_Model/wacc_effects.py         # how much policy and LOW/HIGH change the WACC itself
python 2_Model/compare_with_irena.py   # our 2026 LCOE next to IRENA's 2025 country LCOEs (needs the IRENA file, see below)
python 2_Model/make_figures.py         # optional: redraws the paper figures into 3_Data_Outputs/figures/
```

`run.py` takes about 20 seconds. Run it first: the other scripts read its results. If you edit the Excel book, save it after it has
calculated: Python reads stored values, not formulas.

`compare_with_irena.py` needs IRENA's *Renewable Power Generation Costs in 2025* data file, which is not included here
(IRENA's terms). Download it from irena.org and save it in `1_Data_Inputs/` as `IRENA_TEC_RPGC_in_2025_data_file_2026.xlsx`.
Its saved results are already in `3_Data_Outputs/irena_check*.csv`.

`make_figures.py` needs extra packages: `pip install matplotlib "geopandas==0.14.4" pyogrio plotly`
(geopandas 0.14 still bundles the Natural Earth outlines the maps use).

## Files, one job each

| File | Job |
|---|---|
| `config.py` | What to run (years, technologies, SSPs, policies, the three WACC cases), paths, and which tab feeds which input |
| `load_inputs.py` | Read the book's tabs into tidy tables (key columns + year + value) |
| `settings.py` | Read single constants (hours, MBtu/MWh, LHV/HHV, emission factor, deflator, inflation) with their sources |
| `assemble.py` | Line up every input for every case; real discount rate; carbon price to base-year USD |
| `lcoe.py` | The LCOE formula, summed year by year |
| `checks.py` | Five checks; if one fails, no results are written |
| `write_outputs.py` | Results CSV, Excel, worked-example comparison, run log |
| `run.py` | Runs the steps in order, once for each WACC case |
| `lcoe_gap_breakdown.py` | Splits the solar LCOE gap between two countries into borrowing, sunshine, building and running costs (`price_breakdown.csv`); financing share of every case, Egli et al. 2018 definition (`financing_share.csv`, `financing_share_summary.csv`) |
| `scenario_effects.py` | Medians, the effect of each switch (Weak policy, LOW, HIGH) and the split of the spread between country, SSP, policy, WACC case and year built (`scenario_medians.csv`, `scenario_effects.csv`, `variance_split.csv`) |
| `competitiveness.py` | Which technology is cheapest, where renewables beat gas and from which year (`cheapest_by_country.csv`, `cheapest_share.csv`, `beats_gas_share.csv`, `crossover_year.csv`, `crossover_summary.csv`) |
| `wacc_effects.py` | Change in WACC from Weak policy and the LOW/HIGH cases, in percentage points (`wacc_scenario_effects.csv`) |
| `compare_with_irena.py` | 54 country-technology pairs against IRENA 2025, in 2025 USD (`irena_check.csv`, `irena_check_summary.csv`) |
| `make_figures.py` | Paper figures from the files in `3_Data_Outputs/` (never runs the model) |

The UK model in `../2_UK_Model/` imports `load_inputs.py`, `lcoe.py` and `settings.py` from here, and checks its LCOE against
`3_Data_Outputs/lcoe_results.csv`, so keep those names.
