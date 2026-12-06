# Data sources and licences

The two Excel books read by the models, `1_Base_LCOE/1_Data_Inputs/LCOE_Input_Data.xlsx` and
`2_UK_Model/2_Data_Modification/UK_Model_Inputs.xlsx`, contain values taken from the published sources below. Each `SRC_` tab
states on row 3 where its numbers come from. These values remain subject to their owners' terms of use, and the original sources
should be cited when they are reused. The raw source files are not included in this repository.

| Source | Used for | Location in the repository | Terms |
|---|---|---|---|
| Hatton et al. (2026), SSP-linked cost-of-capital scenarios, Zenodo, doi 10.5281/zenodo.22796912 | WACC by country, SSP, policy and case | `WACC_CENTRAL`, `WACC_LOW`, `WACC_HIGH` tabs | Creative Commons Attribution |
| IRENA (2026), *Renewable Power Generation Costs in 2025*, data file | Country build cost and fixed O&M; LCOE comparison | `SRC_IRENA` tab; `irena_check*.csv` | IRENA terms of use: non-commercial use with attribution |
| IEA (2025), *World Energy Outlook 2025*, power generation technology costs | Regional build cost, O&M, capacity factor, efficiency | `SRC_WEO` tab | IEA terms of use; cited with attribution |
| IPCC AR6 Scenarios Database v1.1 (IIASA), IMAGE 3.2 SSP baselines | Cost and gas price trends by SSP and region | `SRC_IMAGE` tab | AR6 Scenarios Database terms of use; cited with attribution |
| NREL (2025), *Annual Technology Baseline 2025* | Gas CCGT cost trend | `SRC_ATB_GAS` tab | NREL terms of use; cited with attribution |
| IGU (2026), *Wholesale Gas Price Survey 2026* | 2025 gas price by country | `SRC_IGU` tab | Cited with attribution |
| US BEA via FRED (GDPDEF, A191RD3A086NBEA) | US GDP deflator | `SRC_GDPDEF` tab | US government data |
| MESSAGEix (IIASA), GCAM v8 (PNNL) | Gas cost case per SSP; post-2060 cost rates | `SRC_RULES` tab | Open-source model inputs; cited with attribution |
| NESO (2025), *Future Energy Scenarios 2025*, data workbook (ES1, ED1) | GB generation, curtailment and demand | `UK_Model_Inputs.xlsx`; FES extract workbook | NESO Open Licence |
| Octopus Renewables Infrastructure Trust (2026), *Interim Report, half-year to 30 June 2026*, Fig. 11 | GB baseload and capture prices | `ORIT_Prices` sheet; ORIT workbook | Cited with attribution |
| Ueckerdt et al. (2017), *Energy Economics* 64, 665–684, Table 5 | Curtailment curve coefficients | `Ueckerdt_Gamma_EU` sheet | Cited with attribution |
