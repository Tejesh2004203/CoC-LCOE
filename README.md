# Cost of capital scenarios and the competitiveness of energy technologies

How does the cost of capital change the levelised cost of electricity (LCOE) of solar PV, onshore wind, offshore wind,
hydropower and gas (CCGT) across 186 countries, five Shared Socioeconomic Pathways (SSPs) and build years 2026 to 2100?
This repository holds the models, the input data books and the results.

It builds on the SSP-linked cost-of-capital scenarios of Hatton et al. (2026)
(Zenodo record 22796912) and was carried out at Imperial College London (project brief No. 55, supervisors Adam Hawkes and Luke Hatton).

Authors: Tejesh Vir S. Sandhu and Karthik Venkatesh.

## What is in it

```
1_Base_LCOE/                  global LCOE model
  1_Data_Inputs/              LCOE_Input_Data.xlsx: every input, with its source, in one Excel book
  2_Model/                    Python code (run.py first)
  3_Data_Outputs/             results: LCOE for every case, scenario effects, competitiveness, checks
2_UK_Model/                   Great Britain: curtailment-adjusted LCOE and merchant margins
  1_Data_Inputs/              FES curtailment extract and ORIT prices workbooks
  2_Data_Modification/        UK_Model_Inputs.xlsx: the one data file the UK scripts read
  3_M1/  4_M2/                the two curtailment methods, with results
  5_Sensitivity_Post2050/     post-2050 curtailment sensitivity
  6_ ... 9_                   scripts that draw the UK figures
requirements.txt
DATA_LICENCES.md              where the numbers in the Excel books come from, and on what terms
```

Each folder has its own README that explains every file.

## Quick start

```
pip install -r requirements.txt

cd 1_Base_LCOE
python 2_Model/run.py                   # 71,600 LCOEs per WACC case (CENTRAL, LOW, HIGH), about 20 s
python 2_Model/lcoe_gap_breakdown.py
python 2_Model/scenario_effects.py
python 2_Model/competitiveness.py
python 2_Model/wacc_effects.py
cd ..

python 2_UK_Model/3_M1/M1_adj_lcoe_margin.py
python 2_UK_Model/4_M2/M2_adj_lcoe_margin.py
python 2_UK_Model/5_Sensitivity_Post2050/post2050_all_scenarios.py
```

Every script checks its own results and stops if a check fails. Re-running the scripts reproduces the files in
`3_Data_Outputs/` and the UK results files.

## Where to start reading

- **Results:** `1_Base_LCOE/3_Data_Outputs/lcoe_results.xlsx` (one sheet per technology) and `3_Data_Outputs/README.md`.
- **Inputs and sources:** `1_Base_LCOE/1_Data_Inputs/LCOE_Input_Data.xlsx` and its README.
- **Method:** `1_Base_LCOE/README.md` and `2_UK_Model/README.md`.

## Data and licences

The Python code is the authors' own. The Excel books contain values taken from published sources (Hatton et al., IRENA,
IEA, IPCC AR6 / IMAGE, NREL ATB, IGU, FRED, NESO, ORIT). Those values remain under their owners' terms; see
`DATA_LICENCES.md`. Raw source files are not included.

## Use of generative AI

Code written with the help of Claude (Anthropic). Methodological decisions, data choices, interpretation and conclusions are the authors'.
