# 1_Data_Inputs: the input data book

`LCOE_Input_Data.xlsx` holds every input the LCOE model reads. `build_input_data.py` is the script that built it (see section 7).

## 1. Structure

- **Raw numbers** are copied unchanged into tabs whose names start with `SRC_`. Row 3 of each tab states its source.
- **Every calculated cell is an Excel formula** that points to those tabs, so each value can be traced back to its source.
- **Helper columns** to the right of the 2100 column show each part of the calculation: base, base year, dollar year, deflator, factor row and factor base value.
- The Python model reads the stored (calculated) values. After editing the book in Excel, save it once it has recalculated.

| Source tab | Contents | Source |
|---|---|---|
| SRC_IRENA | Country values: solar, onshore, offshore and hydro build cost; onshore and offshore fixed O&M (79 values, country rows only) | IRENA, Renewable Power Generation Costs in 2025, data file |
| SRC_WEO | 9 regions × 5 technologies: capital cost, O&M, capacity factor and efficiency for 2024, 2035 and 2050 | IEA, World Energy Outlook 2025, power generation technology costs |
| SRC_IMAGE | IMAGE 3.2 SSP1–5 baselines, 5 regions: capital cost, fixed O&M and gas price, 2005–2100 | IPCC AR6 Scenarios Database v1.1 |
| SRC_ATB_GAS | Gas CCGT overnight cost, Advanced / Moderate / Conservative, 2024–2060 | NREL ATB 2025 (default H-frame row) |
| SRC_IGU | 2025 wholesale gas price per country (own price or IGU regional average) | IGU, Wholesale Gas Price Survey 2026 |
| SRC_GDPDEF | 2026 quarterly US GDP deflator | US BEA via FRED (GDPDEF) |
| SRC_RULES | Cited constants: gas cost case per SSP, post-2060 rates, CCGT capacity factor 0.85, LHV/HHV 0.9 | MESSAGEix, GCAM, IEA/NEA 2020, IEA WEO notes |

The `WACC_CENTRAL`, `WACC_LOW` and `WACC_HIGH` tabs are the Hatton et al. (2026) cost-of-capital scenarios, copied unchanged.

## 2. Formulas

**Build cost and fixed O&M**

```
Value(country, tech, SSP, year) = Base × IMAGE(SSP, region, year) ÷ IMAGE(SSP, region, base year) × deflator
```

- **Base:** the country's own IRENA value where IRENA reports one, otherwise the WEO value for its region. The base is the same in every SSP.
- **IMAGE:** IMAGE 3.2's run for that SSP, for the country's world region. Values between IMAGE's 5-year points are linearly interpolated. Only the ratio is used, so IMAGE's 2010 dollars cancel out.
- **Deflator:** USD_DEFLATOR 2026 ÷ USD_DEFLATOR in the base's dollar year (WEO 2024, IRENA 2025; see SETTINGS).
- **Gas build cost:** IMAGE has no gas plant cost, so the NREL ATB ratio value(year) ÷ value(2024) is used, with the case per SSP from MESSAGEix: SSP1 and SSP5 Advanced, SSP2 and SSP4 Moderate, SSP3 Conservative. After 2060 it follows the GCAM rate for that case.

**Capacity factor:** WEO's 2024, 2035 and 2050 values for the country's WEO region, linearly interpolated and held flat after 2050, for every country and technology. It is the same in every SSP (as in GCAM). Gas plants use 0.85 (IEA/NEA 2020). IRENA values are used for build cost and fixed O&M only.

**Interpolation:** linear between data points (IMAGE's 5-year steps; WEO's 2024, 2035 and 2050), as in Hatton et al.'s code for SSP GDP (`wacc_calculator.py`, `calculate_country_risk`).

**Gas plant efficiency:** WEO values (gross, LHV), interpolated as above.

**Gas price:** IGU 2025 × deflator × IMAGE gas price(year) ÷ IMAGE gas price(2026).

**Emission factor:** 56,100 kg/TJ ÷ 1000 × 0.0036. **USD_DEFLATOR 2026:** the average of the 2026 quarters.

**EXAMPLE_LCOE tab:** a worked LCOE for one country (default India), one year (default 2050) and one policy case (default Strong), for solar PV and gas in all five SSPs. `2_Model/checks.py` compares the model's results with this tab on every CENTRAL run.

## 3. SETTINGS tab

| Setting | Value | Meaning |
|---|---|---|
| WEO cost dollar year | 2024 | The WEO Notes sheet uses 2024 annual-average exchange rates. Used to deflate every WEO-based cost |
| IRENA cost dollar year | 2025 | IRENA tables are in 2025 USD |
| IGU gas price dollar year | 2025 | |
| Build cost base | IRENA where available | `WEO for all` uses the WEO regional value in every country |

## 4. Checks

1. Every formula was recalculated in LibreOffice, and a separate script rebuilt every number directly from the raw source files: 88,618 cells, 0 differences (largest 5 × 10⁻¹⁵), 0 error cells.
2. No blank cells except offshore wind in landlocked countries; no duplicate rows; all values within physical ranges.
3. EXAMPLE_LCOE equals a year-by-year LCOE sum for 2026 and 2050.

## 5. Data notes

- WEO costs are in 2024 USD (WEO Notes sheet: 2024 annual-average exchange rates; years refer to the time of plant order).
- IRENA country build costs are used as published. They include financing costs during construction and grid connection (IRENA Fig. 3.3); the IEA/NEA 2020 overnight cost and the WEO cost exclude interest during construction.
- The basis of the solar capacity factor (AC or DC) is not stated in the WEO file.
- WEO efficiencies are gross values and are used as given.
- Some IGU prices are read from charts; the `How` column in SRC_IGU marks them.
- Inflation is 2.0 % (the US Federal Reserve target; the CBO 2026–2056 average is 2.011 %).

## 6. Assumptions without a direct citation

1. Where IMAGE has no 2020 value, the factor base is its 2025 value (offshore wind, Latin America only).
2. MESSAGEix's "high / medium / low" gas cost reduction is read as NREL ATB Advanced / Moderate / Conservative.
3. The list of landlocked countries, the IGU region used for countries without their own gas price, and offshore wind at Commercial maturity.

## 7. How the book was built

`build_input_data.py` is the record of how the book was made. It reads the raw source files (IRENA, IEA WEO 2025, IPCC AR6 / IMAGE 3.2,
NREL ATB 2025, MESSAGEix, GCAM, IGU, FRED), which are not included in this repository, so it cannot be re-run from here. The steps were:

1. `python build_input_data.py` writes the formulas.
2. LibreOffice (`soffice --headless --calc --convert-to xlsx`) calculates and stores every value so that Python can read them.
3. The checks in section 4.
