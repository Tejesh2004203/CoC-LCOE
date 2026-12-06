# Record of how LCOE_Input_Data.xlsx was built. Not runnable from the repository: it needs the raw source files (not included) and its paths point to the original working folder.
"""Build LCOE_Input_Data.xlsx (2 Nov 2026), formula version.

Rule: no calculated number is typed into Excel. Raw numbers are copied, unchanged, into SRC_* tabs;
every calculated cell is a live Excel formula that points at those tabs.

  Value(country, tech, SSP, y) = Base(country, tech) x Factor(SSP, R5, tech, y) x deflator(2025 -> 2026)

Base (one per country, the same in every SSP): IRENA RPGC 2025 data file where IRENA gives that country (country rows
  only), else IEA WEO 2025 cost table, 2024, the country's WEO region.
Factor: IMAGE 3.2 SSPx-baseline (IPCC AR6 v1.1, R5): value(y) / value(base year); straight line between IMAGE's
  5-year points. Gas CCGT build cost: IMAGE has none, so ATB 2025 (default H-frame row, R&D, 30 yr) value(y)/value(2024),
  case per SSP from MESSAGEix scenarios_reduction.csv (gas_cc: SSP1 high, SSP2 medium, SSP3 low, SSP4 medium, SSP5 high
  -> ATB Advanced / Moderate / Conservative); after 2060 GCAM's rate for that case (A23.globaltech_cost_tc).
CF: IEA WEO 2025 region for every country and technology (IRENA used only for build cost and
  fixed O&M); WEO 2024/2035/2050 line, flat after 2050; same in every SSP (GCAM). Gas CCGT 0.85 (IEA/NEA 2020).
Efficiency: WEO line. Gas price: IGU 2025 x deflator x IMAGE gas price value(y)/value(2026).
Run: python3 -I data/build_input_data.py   (then data/recalc_check_image.py fills cached values and checks them)
"""
import copy, re
from pathlib import Path
import numpy as np, pandas as pd, openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter as L

ROOT = Path("/mnt/project-files/data"); UP = ROOT / "raw/datasets_uploaded_2026-10-28"
SRC_X, DST_X = ROOT / "Data_1_simple.xlsx", ROOT / "LCOE_Input_Data.xlsx"
YEARS = [2026, 2030, 2035, 2040, 2050, 2060, 2075, 2100]; SSPS = ["SSP1", "SSP2", "SSP3", "SSP4", "SSP5"]
TECHS = ["Solar PV", "Onshore wind", "Offshore wind", "Hydropower", "Gas CCGT"]
WT = {"Solar PV": "Solar photovoltaics - Large scale unit", "Onshore wind": "Wind onshore",
      "Offshore wind": "Wind offshore", "Hydropower": "Hydropower - large-scale unit", "Gas CCGT": "CCGT"}
IMG = {"Solar PV": "Solar|PV", "Onshore wind": "Wind|Onshore", "Offshore wind": "Wind|Offshore",
       "Hydropower": "Hydro", "Gas CCGT": "Gas|w/o CCS"}
GAS_CASE = {"SSP1": ("Advanced", "high"), "SSP2": ("Moderate", "medium"), "SSP3": ("Conservative", "low"),
            "SSP4": ("Moderate", "medium"), "SSP5": ("Advanced", "high")}
GCAM_RATE = {"Advanced": 0.002, "Moderate": 0.001, "Conservative": 0.0005}
LANDLOCKED = set("AFG AND ARM AUT BLR BTN BOL BWA BFA BDI CAF TCD CZE SWZ ETH HUN KGZ LAO LSO LIE LUX MWI MLI "
                 "MDA MNG NPL NER MKD PRY RWA SMR SRB SVK SSD CHE TJK UGA UZB VAT ZMB ZWE XKX KOS".split())
HDR, D0 = 6, 7
BOLD = Font(bold=True); NOFILL = PatternFill(fill_type=None)

wb = openpyxl.load_workbook(SRC_X)

def new_src(name, title, source, header, rows, widths=None):
    if name in wb.sheetnames: del wb[name]
    ws = wb.create_sheet(name)
    ws["A1"] = title; ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = "Raw numbers copied unchanged from the source. No calculation on this tab."
    ws["A3"] = "Source"; ws["B3"] = source
    for j, h in enumerate(header, 1):
        c = ws.cell(HDR, j, h); c.font = BOLD
    for i, r in enumerate(rows):
        for j, v in enumerate(r, 1):
            ws.cell(D0 + i, j, v)
    for j, wdt in enumerate(widths or [], 1): ws.column_dimensions[L(j)].width = wdt
    return ws, {h: L(j) for j, h in enumerate(header, 1)}, D0 + len(rows) - 1

# ---------------- SRC_WEO (raw WEO 2025 cost table values)
w = pd.read_csv(ROOT / "sourcing/extracted/weo2025_power_tech_costs_tidy.csv")
def weo(tech, reg, metric, year):
    x = w[(w.technology == WT[tech]) & (w.region == reg) & (w.metric.str.startswith(metric)) & (w.year == year)
          & (w.scenario == ("Current Policies" if year == 2024 else "Stated Policies"))]
    assert len(x), (tech, reg, metric, year); return float(x.value.iloc[0])
WEO_REGS = ["European Union", "United States", "Japan", "Russia", "China", "India", "Middle East", "Africa", "Brazil"]
weo_rows = []
for reg in WEO_REGS:
    for t in TECHS:
        for m, wm in (("Capital", "Capital"), ("FOM", "Annual O&M"), ("CF", "Capacity"), ("Efficiency", "Efficiency")):
            if m == "Efficiency" and t != "Gas CCGT": continue
            if m == "CF" and t == "Gas CCGT": continue  # WEO gives no CCGT CF; IEA/NEA 0.85 in SRC_RULES
            weo_rows.append([f"{reg}|{t}|{m}", reg, t, WT[t], m] + [weo(t, reg, wm, y) for y in (2024, 2035, 2050)])
s_weo, c_weo, e_weo = new_src("SRC_WEO", "IEA WEO 2025 power generation technology costs",
    "IEA (2025) World Energy Outlook 2025, power generation technology costs (GEC Model dataset), CC BY-NC-SA 4.0. 2024 from the first (Current Policies) block, where it is printed once; 2035 and 2050 Stated Policies. Capital and FOM: dollar year in SETTINGS (2024, from the Notes sheet). Notes sheet: costs include owner's costs but exclude interest during construction.",
    ["Key", "WEO region", "Technology", "WEO technology", "Metric", 2024, 2035, 2050], weo_rows, [42, 16, 14, 34, 10, 10, 10, 10])

# ---------------- SRC_IRENA (country rows only)
NAME2ISO = {"Australia": "AUS", "Austria": "AUT", "Belgium": "BEL", "Brazil": "BRA", "Canada": "CAN", "Chile": "CHL",
            "China": "CHN", "Egypt": "EGY", "Finland": "FIN", "France": "FRA", "Germany": "DEU", "Greece": "GRC",
            "India": "IND", "Italy": "ITA", "Japan": "JPN", "Kazakhstan": "KAZ", "Lao PDR": "LAO", "Lithuania": "LTU",
            "Peru": "PER", "Poland": "POL", "Republic of Korea": "KOR", "Russian Federation": "RUS", "Serbia": "SRB",
            "South Africa": "ZAF", "Spain": "ESP", "Sweden": "SWE", "Türkiye": "TUR", "United Kingdom": "GBR",
            "United States": "USA", "Uzbekistan": "UZB", "Saudi Arabia": "SAU", "Thailand": "THA", "Denmark": "DNK",
            "Netherlands": "NLD", "Ireland": "IRL", "Norway": "NOR", "Mexico": "MEX"}
NOT_COUNTRY = {"Asia", "Europe", "North America", "Other OECD", "Other non-OECD", "Africa", "Eurasia", "Middle East",
               "Other Asia", "Other South America", "Central America and the Caribbean", "Oceania", "Other North America"}
iwb = openpyxl.load_workbook(UP / "IRENA_TEC_RPGC_in_2025_data_file_2026.xlsx", read_only=True, data_only=True)
def rows_of(sheet): return list(iwb[sheet].iter_rows(values_only=True))
def by_year_col(sheet, hdr_row):
    rows = rows_of(sheet); hdr = rows[hdr_row]; c = [i for i, h in enumerate(hdr) if str(h) == "2025"][0]; out = {}
    for r in rows[hdr_row + 1:]:
        if isinstance(r[1], str) and isinstance(r[c], (int, float)) and r[1].strip() not in NOT_COUNTRY:
            out[r[1].strip()] = float(r[c])
    return out
def two_col(sheet):
    return {r[1].strip(): float(r[2]) for r in rows_of(sheet)
            if isinstance(r[1], str) and isinstance(r[2], (int, float)) and r[1].strip() not in NOT_COUNTRY}
def hydro_period(sheet, block=None):
    out, on = {}, block is None
    for r in rows_of(sheet):
        v = [x for x in r if x is not None]
        if not v: continue
        if block and v[0] == block: on = True; continue
        if block and on and isinstance(v[0], str) and v[0].endswith("Hydropower"): break
        if on and v[0] == "Region" and len(v) > 4: break
        if on and len(v) == 4 and isinstance(v[2], (int, float)) and v[0] in NAME2ISO: out[v[0]] = float(v[2])
    return out
IRENA_TABS = [("Solar PV", "Capital", "Figure 3.2", by_year_col("Figure 3.2", 3), "2025", "2025 USD/kW, weighted-average total installed cost"),
              ("Onshore wind", "Capital", "Fig 2.4", by_year_col("Fig 2.4", 6), "2025", "2025 USD/kW, weighted-average total installed cost"),
              ("Offshore wind", "Capital", "Fig 4.4", by_year_col("Fig 4.4", 4), "2025", "2025 USD/kW, weighted-average total installed cost"),
              ("Hydropower", "Capital", "Fig 6.5", hydro_period("Fig 6.5"), "2018-2025", "2025 USD/kW, large hydro weighted average"),
              ("Onshore wind", "FOM", "Table A3", two_col("Table A3"), "2025", "2025 USD/kW/yr, LCOE O&M assumption"),
              ("Offshore wind", "FOM", "Table A5", two_col("Table A5"), "2025", "2025 USD/kW/yr, LCOE O&M assumption")]
# CF: no IRENA rows: capacity factor is WEO regional for every country
ir_rows = []
for t, m, tab, d, period, unit in IRENA_TABS:
    for name, v in d.items():
        assert name in NAME2ISO, name; c = NAME2ISO[name]
        if t == "Offshore wind" and c in LANDLOCKED: continue
        ir_rows.append([f"{c}|{t}|{m}", name, c, t, m, v, period, tab, unit])
s_ir, c_ir, e_ir = new_src("SRC_IRENA", "IRENA Renewable Power Generation Costs in 2025: country values",
    "IRENA (2026) Renewable Power Generation Costs in 2025, data file (IRENA_TEC_RPGC_in_2025_data_file_2026.xlsx). Country rows only; IRENA's regional rows are not used.",
    ["Key", "IRENA name", "Code", "Technology", "Metric", "Value", "Period", "IRENA table", "Unit"], ir_rows, [30, 20, 7, 14, 9, 12, 11, 11, 44])

# ---------------- SRC_IMAGE (raw AR6 rows)
im = pd.read_csv(ROOT / "sourcing/extracted/ar6_image32_costs_gdp_ssp_baselines.csv")
IY = [y for y in range(2005, 2101, 5)]
keep = [f"Capital Cost|Electricity|{IMG[t]}" for t in TECHS if t != "Gas CCGT"] + \
       [f"OM Cost|Fixed|Electricity|{IMG[t]}" for t in TECHS] + ["Price|Primary Energy|Gas"]
imr = im[im.Variable.isin(keep)].copy()
im_rows = []
for _, r in imr.sort_values(["Variable", "Scenario", "Region"]).iterrows():
    ssp = r.Scenario.split("-")[0]
    im_rows.append([f"{r.Variable}|{ssp}|{r.Region}", r.Model, r.Scenario, r.Region, r.Variable, r.Unit] +
                   [None if pd.isna(r[str(y)]) else float(r[str(y)]) for y in IY])
s_im, c_im, e_im = new_src("SRC_IMAGE", "IMAGE 3.2 SSP1-5 baselines: plant costs and gas price by R5 region",
    "IPCC AR6 Scenarios Database v1.1, R5 regions (Byers et al. 2022), model IMAGE 3.2, scenarios SSP1-baseline ... SSP5-baseline. Only ratios are used, so the 2010 dollar year cancels.",
    ["Key", "Model", "Scenario", "Region", "Variable", "Unit"] + IY, im_rows, [58, 10, 14, 13, 42, 16])
for y in (2025, 2030): assert all(r[6 + IY.index(y)] is not None for r in im_rows), y

# ---------------- SRC_ATB_GAS
atb = pd.read_csv(ROOT / "raw/tech/projections/nrel_atb_2025/ATBe_2025_v1_5tech.csv", low_memory=False)
atb = atb[(atb.core_metric_case == "R&D") & (atb.crpyears == 30) & (atb.technology == "NaturalGas_FE")
          & (atb.techdetail == "NG 2-on-1 Combined Cycle (H-Frame)") & (atb.core_metric_parameter == "OCC")]
assert atb["default"].max() == 1
AY = list(range(2024, 2061))
atb_rows = []
for case in ("Advanced", "Moderate", "Conservative"):
    s = atb[atb.scenario == case].groupby("core_metric_variable").value.first()
    atb_rows.append([case, "NaturalGas_FE", "NG 2-on-1 Combined Cycle (H-Frame)", "OCC", "2023 USD/kW"] + [float(s[y]) for y in AY])
s_atb, c_atb, e_atb = new_src("SRC_ATB_GAS", "NREL ATB 2025: gas CCGT overnight capital cost, three cases",
    "NREL (2025) Annual Technology Baseline 2025 v1, ATBe.csv: NaturalGas_FE, NG 2-on-1 Combined Cycle (H-Frame) (ATB default row), OCC, R&D case, 30-yr. Only ratios are used.",
    ["Case", "Technology", "Detail", "Parameter", "Unit"] + AY, atb_rows, [13, 15, 34, 9, 12])

# ---------------- SRC_RULES (cited constants)
rules = [["Gas build cost case, " + s, GAS_CASE[s][0],
          f"MESSAGEix-models tools/costs scenarios_reduction.csv, gas_cc, {s} = '{GAS_CASE[s][1]}' cost reduction (high/medium/low read as ATB Advanced/Moderate/Conservative)"] for s in SSPS] + \
        [["Post-2060 cost fall, " + c, GCAM_RATE[c], "GCAM v8.2 A23.globaltech_cost_tc.csv, rate per year after the ATB projection ends"] for c in GCAM_RATE] + \
        [["CCGT capacity factor", 0.85, "IEA/NEA (2020) Projected Costs of Generating Electricity, ch. 2: standard capacity factor of 85% for CCGT"],
         ["Gas LHV / HHV ratio", 0.9, "IEA WEO 2025 cost dataset, Notes sheet: 'The difference between lower and higher heating value, based on IEA conventions, is 5% for coal and 10% for gas' (LHV = 0.9 x HHV)"]]
s_ru, c_ru, e_ru = new_src("SRC_RULES", "Cited constants and method choices",
    "Each row names its source", ["Item", "Value", "Source"], rules, [34, 14, 110])
RULE_ROW = {r[0]: D0 + i for i, r in enumerate(rules)}

# ---------------- SRC_IGU (from Data_1_simple FUEL_PRICE notes, which record the IGU number and how it was read)
fp = wb["FUEL_PRICE"]; fh = {c.value: c.column for c in fp[HDR] if c.value is not None}
igu_rows, seen = [], set()
for r in range(D0, fp.max_row + 1):
    code = fp.cell(r, fh["Code"]).value
    if not code or code in seen: continue
    seen.add(code); note = fp.cell(r, fh["Notes"]).value; src0 = fp.cell(r, fh["Source"]).value.split(";")[0]
    m = re.search(r"MMBtu ([0-9.]+) \(([^)]+)\)", note)
    igu_rows.append([code, fp.cell(r, fh["Country"]).value, src0, "Regional" if "regional average" in src0 else "Country-specific",
                     float(m.group(1)), m.group(2)])
s_igu, c_igu, e_igu = new_src("SRC_IGU", "IGU Wholesale Gas Price Survey 2026: 2025 wholesale gas prices",
    "International Gas Union (2026) Wholesale Gas Price Survey. 2025 USD/MMBtu, HHV. Country's own price where IGU reports it, otherwise its IGU region's average. 'How' says whether the number is printed in the text or read off Fig. 27/28.",
    ["Code", "Country", "IGU entry used", "Data level", "2025 USD/MMBtu", "How"], igu_rows, [7, 28, 52, 16, 15, 26])

# ---------------- SRC_GDPDEF (quarterly, for the 2026 annual value)
q = pd.read_excel(UP / "GDPDEF.xlsx", sheet_name=1); q.columns = ["d", "v"]; q["d"] = pd.to_datetime(q.d)
q26 = q[q.d.dt.year == 2026]
s_q, c_q, e_q = new_src("SRC_GDPDEF", "US GDP deflator, quarterly (GDPDEF)", "BEA via FRED, series GDPDEF (2017=100), quarterly, seasonally adjusted",
    ["Quarter start", "Index"], [[d.strftime("%Y-%m-%d"), float(v)] for d, v in zip(q26.d, q26.v)], [14, 10])

ud = wb["USD_DEFLATOR"]; uh = {c.value: c.column for c in ud[HDR] if c.value is not None}
ud.cell(D0, uh[2026]).value = f"=AVERAGE(SRC_GDPDEF!B{D0}:B{e_q})"
ud.cell(D0, uh["Notes"]).value = "2017=100. 2010-2025 annual series copied from BEA; 2026 = formula, average of the 2026 quarters in SRC_GDPDEF"

# ---------------- SETTINGS: deflator cell
st = wb["SETTINGS"]; DEFL = None
for r in range(1, st.max_row + 1):
    if st.cell(r, 1).value == "SSP cost method":
        st.cell(r, 2).value = "Country base x IMAGE 3.2 SSP factor"
        st.cell(r, 4).value = "IRENA RPGC 2025; IEA WEO 2025; IMAGE 3.2 (IPCC AR6 v1.1); NREL ATB 2025 + MESSAGEix (gas build cost)"
        st.cell(r, 5).value = "Value = Base(country) x IMAGE(SSP, R5, y) / IMAGE(SSP, R5, base year) x deflator; formulas in each tab"
    if st.cell(r, 1).value and str(st.cell(r, 1).value).startswith("Post-2050 cost rule"):
        st.cell(r, 2).value = "IMAGE 3.2 to 2100 (no extra rule); gas build cost: ATB case to 2060, then GCAM rate (SRC_RULES)"
        st.cell(r, 4).value = "IPCC AR6 v1.1; GCAM A23.globaltech_cost_tc"; st.cell(r, 5).value = None
new_set = [
    ("WEO cost dollar year", 2024, "year", "IEA WEO 2025 cost dataset, Notes sheet",
     "Notes: 'Years refer to time of plant order'; currencies converted at '2024 annual average' exchange rates, so costs are read as 2024 USD"),
    ("IRENA cost dollar year", 2025, "year", "IRENA RPGC 2025 data file", "Every IRENA table used is labelled '2025 USD'"),
    ("IGU gas price dollar year", 2025, "year", "IGU WGPS 2026", "2025 wholesale prices in 2025 USD"),
    ("Build cost base", "IRENA where available", "switch", "Tejesh, 2 Nov 2026",
     "'IRENA where available' = IRENA country value if in SRC_IRENA, else WEO region; 'WEO for all' = WEO region everywhere (check run). Applies to OVERNIGHT_COST only"),
]
SET = {}
for k, v, u, src, note in new_set:
    rr = st.max_row + 1
    for j, x in enumerate((k, v, u, src, note), 1):
        st.cell(rr, j, x)._style = copy.copy(st.cell(rr - 1, j)._style)
    SET[k] = f"SETTINGS!$B${rr}"
UD_Y = f"USD_DEFLATOR!${L(uh[2010])}${HDR}:${L(uh[2026])}${HDR}"; UD_V = f"USD_DEFLATOR!${L(uh[2010])}${D0}:${L(uh[2026])}${D0}"
U26 = f"USD_DEFLATOR!${L(uh[2026])}${D0}"
def defl_from(year_ref): return f"{U26}/INDEX({UD_V},MATCH({year_ref},{UD_Y},0))"

# ---------------- EMISSION_FACTOR as formula
ef = wb["EMISSION_FACTOR"]; eh = {c.value: c.column for c in ef[HDR] if c.value is not None}
ce = max(eh.values()) + 1; ef.cell(HDR, ce, "IPCC default, kg CO2/TJ (NCV)").font = BOLD; ef.cell(D0, ce, 56100)
ef.cell(D0, eh["Value"]).value = f"={L(ce)}{D0}/1000*0.0036"
ef.cell(D0, eh["Notes"]).value = "Value = kg/TJ / 1000 (t/TJ) x 0.0036 TJ per MWh"

# ---------------- COUNTRY_MAP: WEO region (col E, kept), add IMAGE R5 region
cm = pd.read_csv(ROOT / "sourcing/country_region_map_proposed.csv"); cm.columns = ["Country", "Code", "HR", "R12", "WEO", "R5"]
WEO_OF = dict(zip(cm.Code, cm.WEO)); R5 = {k: ("R5OECD90+EU" if v == "R5OECD" else v) for k, v in zip(cm.Code, cm.R5)}
cmw = wb["COUNTRY_MAP"]; ch = {c.value: c.column for c in cmw[HDR] if c.value is not None}
CR5 = max(ch.values()) + 1; cmw.cell(HDR, CR5, "IMAGE R5 region").font = BOLD
CM_LAST = cmw.max_row
ir_codes = {}
for r in ir_rows: ir_codes.setdefault(r[2], []).append(f"{r[3]} {r[4]}")
for r in range(D0, CM_LAST + 1):
    code = cmw.cell(r, ch["Code"]).value
    if not code: continue
    cmw.cell(r, ch["Cost region used"]).value = WEO_OF[code]; cmw.cell(r, CR5).value = R5[code]
    cmw.cell(r, ch["Tier"]).value = "IRENA country + WEO region" if code in ir_codes else "Regional (WEO)"
    cmw.cell(r, ch["Notes"]).value = ((f"IRENA 2025 country values: {', '.join(ir_codes[code])}. " if code in ir_codes else "")
        + "Everything else: IEA WEO 2025 region in 'Cost region used' (MESSAGEix R12 iea-weo-region map). SSP factor: IMAGE 3.2 region in 'IMAGE R5 region' (IAMC R5 list)")
CMR = lambda col: f"COUNTRY_MAP!${col}${D0}:${col}${CM_LAST}"
CM_CODE, CM_WEO, CM_R5 = CMR(L(ch["Code"])), CMR(L(ch["Cost region used"])), CMR(L(CR5))

def rng(sheet, col, last): return f"{sheet}!${col}${D0}:${col}${last}"
IR_KEY, IR_VAL, IR_TAB = rng("SRC_IRENA", "A", e_ir), rng("SRC_IRENA", c_ir["Value"], e_ir), rng("SRC_IRENA", c_ir["IRENA table"], e_ir)
WEO_KEY = rng("SRC_WEO", "A", e_weo); WEO_C = {y: rng("SRC_WEO", c_weo[y], e_weo) for y in (2024, 2035, 2050)}
IM_KEY = rng("SRC_IMAGE", "A", e_im); IM_C = {y: rng("SRC_IMAGE", c_im[y], e_im) for y in IY}
ATB_KEY = rng("SRC_ATB_GAS", "A", e_atb); ATB_C = {y: rng("SRC_ATB_GAS", c_atb[y], e_atb) for y in AY}
IGU_KEY, IGU_VAL, IGU_LVL, IGU_ENT = (rng("SRC_IGU", c_igu[k], e_igu) for k in ("Code", "2025 USD/MMBtu", "Data level", "IGU entry used"))

def img_at(y, fr):
    """IMAGE value in year y for row index cell fr (straight line between 5-year points)."""
    if y in IY: return f"INDEX({IM_C[y]},{fr})"
    lo = y - y % 5; hi = lo + 5
    return f"(INDEX({IM_C[lo]},{fr})+(INDEX({IM_C[hi]},{fr})-INDEX({IM_C[lo]},{fr}))*{y - lo}/5)"

def headers(ws, names):
    hdr = {c.value: c.column for c in ws[HDR] if c.value is not None}
    start = max(c for k, c in hdr.items() if isinstance(k, int)) + 1
    cols = {}
    for i, n in enumerate(names):
        c = ws.cell(HDR, start + i, n); c.font = BOLD; c._style = copy.copy(ws.cell(HDR, hdr[2100])._style); cols[n] = L(start + i)
        ws.column_dimensions[L(start + i)].width = 16
    return hdr, cols

def cost_tab(name, metric, kind, unit):
    ws = wb[name]
    hdr, h = headers(ws, ["IRENA key", "WEO region", "R5 region", "IRENA has it", "Base", "Base year", "Dollar year", "Deflator to 2026", "Factor row", "Factor base value"])
    for r in range(D0, ws.max_row + 1):
        t, code, ssp = ws.cell(r, hdr["Technology"]).value, ws.cell(r, hdr["Code"]).value, ws.cell(r, hdr["SSP"]).value
        if not code: continue
        if t == "Offshore wind" and code in LANDLOCKED:
            for k in ("Data level", "Source", "Price year"): ws.cell(r, hdr[k]).value = None
            ws.cell(r, hdr["Notes"]).value = "Not applicable: landlocked, no offshore resource"
            for y in YEARS: ws.cell(r, hdr[y]).value = None
            continue
        H = {k: f"${v}{r}" for k, v in h.items()}
        ws[f"{h['IRENA key']}{r}"] = f'=$B{r}&"|"&$D{r}&"|{metric}"'
        ws[f"{h['WEO region']}{r}"] = f"=INDEX({CM_WEO},MATCH($B{r},{CM_CODE},0))"
        ws[f"{h['R5 region']}{r}"] = f"=INDEX({CM_R5},MATCH($B{r},{CM_CODE},0))"
        found = f"ISNUMBER(MATCH({H['IRENA key']},{IR_KEY},0))"
        ws[f"{h['IRENA has it']}{r}"] = (f'=AND({SET["Build cost base"]}="IRENA where available",{found})' if metric == "Capital" else f"={found}")
        ws[f"{h['Dollar year']}{r}"] = f'=IF({H["IRENA has it"]},{SET["IRENA cost dollar year"]},{SET["WEO cost dollar year"]})'
        ws[f"{h['Deflator to 2026']}{r}"] = "=" + defl_from(H["Dollar year"])
        ws[f"{h['Base']}{r}"] = (f"=IF({H['IRENA has it']},INDEX({IR_VAL},MATCH({H['IRENA key']},{IR_KEY},0)),"
                                 f'INDEX({WEO_C[2024]},MATCH({H["WEO region"]}&"|"&$D{r}&"|{metric}",{WEO_KEY},0)))')
        ws[f"{h['Base year']}{r}"] = f"=IF({H['IRENA has it']},2025,2024)"
        gas_atb = (t == "Gas CCGT" and metric == "Capital")
        if gas_atb:
            ws[f"{h['Factor row']}{r}"] = f"=MATCH(INDEX(SRC_RULES!$B${D0}:$B${e_ru},MATCH(\"Gas build cost case, \"&$E{r},SRC_RULES!$A${D0}:$A${e_ru},0)),{ATB_KEY},0)"
            ws[f"{h['Factor base value']}{r}"] = f"=INDEX({ATB_C[2024]},{H['Factor row']})"
            for y in YEARS:
                if y <= 2060: num = f"INDEX({ATB_C[y]},{H['Factor row']})"
                else:
                    rate = f"INDEX(SRC_RULES!$B${D0}:$B${e_ru},MATCH(\"Post-2060 cost fall, \"&INDEX({ATB_KEY},{H['Factor row']}),SRC_RULES!$A${D0}:$A${e_ru},0))"
                    num = f"INDEX({ATB_C[2060]},{H['Factor row']})*(1-{rate})^{y - 2060}"
                ws.cell(r, hdr[y]).value = f"={H['Base']}*{num}/{H['Factor base value']}*{H['Deflator to 2026']}"
            src = f'=IF({H["IRENA has it"]},"IRENA","IEA WEO 2025, "&{H["WEO region"]})&"; factor NREL ATB 2025 "&INDEX({ATB_KEY},{H["Factor row"]})&" (case from MESSAGEix)"'
            note = "Gas: IMAGE has no gas capital cost. Formula: Base x ATB(case, y)/ATB(case, 2024) x deflator; case per SSP and post-2060 rate in SRC_RULES"
        else:
            ws[f"{h['Factor row']}{r}"] = f'=MATCH("{kind}{IMG[t]}|"&$E{r}&"|"&{H["R5 region"]},{IM_KEY},0)'
            fr = H["Factor row"]
            # IMAGE reports no 2020 value for offshore wind in Latin America: then its first year, 2025, is the base
            ws[f"{h['Factor base value']}{r}"] = f"=IF(OR({H['Base year']}=2025,INDEX({IM_C[2020]},{fr})=0),{img_at(2025, fr)},{img_at(2024, fr)})"
            for y in YEARS:
                ws.cell(r, hdr[y]).value = f"={H['Base']}*{img_at(y, fr)}/{H['Factor base value']}*{H['Deflator to 2026']}"
            src = (f'=IF({H["IRENA has it"]},"IRENA RPGC 2025, "&INDEX({IR_TAB},MATCH({H["IRENA key"]},{IR_KEY},0)),"IEA WEO 2025, "&{H["WEO region"]})'
                   f'&"; factor IMAGE 3.2 "&$E{r}&"-baseline "&{H["R5 region"]}')
            note = f"Formula: Base x IMAGE(SSP, R5, y)/IMAGE(SSP, R5, base year) x deflator (from the base's dollar year in SETTINGS). Base = IRENA country value if in SRC_IRENA, else WEO 2024 region (SRC_WEO). IMAGE: SRC_IMAGE '{kind}{IMG[t]}'"
        ws.cell(r, hdr["Data level"]).value = f'=IF({H["IRENA has it"]},"Country-specific","Regional")'
        ws.cell(r, hdr["Source"]).value = src; ws.cell(r, hdr["Price year"]).value = 2026; ws.cell(r, hdr["Notes"]).value = note
        for y in YEARS: ws.cell(r, hdr[y]).fill = NOFILL

cost_tab("OVERNIGHT_COST", "Capital", "Capital Cost|Electricity|", "USD/kW")
cost_tab("FIXED_OM", "FOM", "OM Cost|Fixed|Electricity|", "USD/kW/yr")

def weo_line(y, v24, v35, v50):
    if y <= 2035: return f"({v24}+({v35}-{v24})*{y - 2024}/11)"
    if y <= 2050: return f"({v35}+({v50}-{v35})*{y - 2035}/15)"
    return v50

# ---------------- CAPACITY_FACTOR
ws = wb["CAPACITY_FACTOR"]
hdr, h = headers(ws, ["WEO region", "WEO row", "WEO 2024", "WEO 2035", "WEO 2050"])
for r in range(D0, ws.max_row + 1):
    t, code = ws.cell(r, hdr["Technology"]).value, ws.cell(r, hdr["Code"]).value
    if not code: continue
    if t == "Offshore wind" and code in LANDLOCKED: continue
    if t == "Gas CCGT":
        for y in YEARS: ws.cell(r, hdr[y]).value = f"=SRC_RULES!$B${RULE_ROW['CCGT capacity factor']}"
        ws.cell(r, hdr["Source"]).value = "IEA/NEA (2020) Projected Costs of Generating Electricity"; ws.cell(r, hdr["Notes"]).value = "Formula: SRC_RULES CCGT capacity factor"
        continue
    H = {k: f"${v}{r}" for k, v in h.items()}
    ws[f"{h['WEO region']}{r}"] = f"=INDEX({CM_WEO},MATCH($B{r},{CM_CODE},0))"
    ws[f"{h['WEO row']}{r}"] = f'=MATCH({H["WEO region"]}&"|"&$D{r}&"|CF",{WEO_KEY},0)'
    for y in (2024, 2035, 2050): ws[f"{h[f'WEO {y}']}{r}"] = f"=INDEX({WEO_C[y]},{H['WEO row']})"
    for y in YEARS:
        ws.cell(r, hdr[y]).value = "=" + weo_line(y, H['WEO 2024'], H['WEO 2035'], H['WEO 2050'])
        ws.cell(r, hdr[y]).fill = NOFILL
    ws.cell(r, hdr["Data level"]).value = "Regional"
    ws.cell(r, hdr["Source"]).value = f'="IEA WEO 2025, "&{H["WEO region"]}'
    ws.cell(r, hdr["Notes"]).value = "Formula: WEO line (2024, 2035, 2050, straight between, flat after 2050). WEO region for every country (IRENA is used only for build cost and fixed O&M). Same in every SSP (GCAM)"

# ---------------- EFFICIENCY
ws = wb["EFFICIENCY"]
hdr, h = headers(ws, ["WEO region", "WEO row", "WEO 2024", "WEO 2035", "WEO 2050"])
for r in range(D0, ws.max_row + 1):
    if not ws.cell(r, hdr["Code"]).value: continue
    H = {k: f"${v}{r}" for k, v in h.items()}
    ws[f"{h['WEO region']}{r}"] = f"=INDEX({CM_WEO},MATCH($B{r},{CM_CODE},0))"
    ws[f"{h['WEO row']}{r}"] = f'=MATCH({H["WEO region"]}&"|Gas CCGT|Efficiency",{WEO_KEY},0)'
    for y in (2024, 2035, 2050): ws[f"{h[f'WEO {y}']}{r}"] = f"=INDEX({WEO_C[y]},{H['WEO row']})"
    for y in YEARS:
        ws.cell(r, hdr[y]).value = "=" + weo_line(y, H["WEO 2024"], H["WEO 2035"], H["WEO 2050"]); ws.cell(r, hdr[y]).fill = NOFILL
    ws.cell(r, hdr["Source"]).value = f'="IEA WEO 2025, "&{H["WEO region"]}&", CCGT"'
    ws.cell(r, hdr["Notes"]).value = "Gross, LHV. Formula: WEO line (2024, 2035, 2050, straight between, flat after 2050)"

# ---------------- FUEL_PRICE
ws = wb["FUEL_PRICE"]
hdr, h = headers(ws, ["IGU price (2025 USD)", "Deflator to 2026", "R5 region", "IMAGE row", "IMAGE 2026"])
for r in range(D0, ws.max_row + 1):
    if not ws.cell(r, hdr["Code"]).value: continue
    H = {k: f"${v}{r}" for k, v in h.items()}
    ws[f"{h['IGU price (2025 USD)']}{r}"] = f"=INDEX({IGU_VAL},MATCH($B{r},{IGU_KEY},0))"
    ws[f"{h['Deflator to 2026']}{r}"] = "=" + defl_from(SET["IGU gas price dollar year"])
    ws[f"{h['R5 region']}{r}"] = f"=INDEX({CM_R5},MATCH($B{r},{CM_CODE},0))"
    ws[f"{h['IMAGE row']}{r}"] = f'=MATCH("Price|Primary Energy|Gas|"&$E{r}&"|"&{H["R5 region"]},{IM_KEY},0)'
    ws[f"{h['IMAGE 2026']}{r}"] = "=" + img_at(2026, H["IMAGE row"])
    for y in YEARS:
        ws.cell(r, hdr[y]).value = f"={H['IGU price (2025 USD)']}*{H['Deflator to 2026']}*{img_at(y, H['IMAGE row'])}/{H['IMAGE 2026']}"; ws.cell(r, hdr[y]).fill = NOFILL
    ws.cell(r, hdr["Data level"]).value = f"=INDEX({IGU_LVL},MATCH($B{r},{IGU_KEY},0))"
    ws.cell(r, hdr["Source"]).value = f'="IGU WGPS 2026: "&INDEX({IGU_ENT},MATCH($B{r},{IGU_KEY},0))&"; path IMAGE 3.2 "&$E{r}&"-baseline "&{H["R5 region"]}'
    ws.cell(r, hdr["Notes"]).value = "Formula: IGU 2025 price (SRC_IGU) x deflator (IGU dollar year in SETTINGS) x IMAGE gas price(y)/IMAGE gas price(2026). HHV basis"

# ---------------- SSP_COST_MAP, COVER, LOG
for ws_, hh, r, s in [(wb["SSP_COST_MAP"], None, r, wb["SSP_COST_MAP"].cell(r, 1).value) for r in range(D0, D0 + 5)]:
    hh = {c.value: c.column for c in ws_[HDR] if c.value is not None}
    vals = {"Overnight cost pathway": f"Base (IRENA country, else WEO region) x IMAGE 3.2 {s}-baseline factor; gas: ATB {GAS_CASE[s][0]} trend (MESSAGEix '{GAS_CASE[s][1]}')",
            "Fixed O&M pathway": f"Base x IMAGE 3.2 {s}-baseline fixed O&M factor",
            "Gas price pathway": f"IGU 2025 x IMAGE 3.2 {s}-baseline R5 gas price factor",
            "Source": "IRENA RPGC 2025; IEA WEO 2025; IMAGE 3.2 (IPCC AR6 v1.1); NREL ATB 2025; MESSAGEix scenarios_reduction.csv; GCAM A23; IGU WGPS 2026",
            "Notes": "LCOE_Input_Data: all cost cells are formulas over the SRC_ tabs"}
    for k, v in vals.items():
        if k in hh: ws_.cell(r, hh[k]).value = v
cv = wb["COVER"]
for r in range(1, cv.max_row + 1):
    if cv.cell(r, 1).value == "Calculation":
        cv.cell(r, 2).value = "Costs, CF, efficiency, gas price and deflator are Excel formulas over the SRC_ tabs (raw source copies). The LCOE itself is computed in Python."
    if cv.cell(r, 1).value == "Last updated": cv.cell(r, 2).value = "2026-11-02"
lg = wb["LOG"]; rr = lg.max_row + 1
for j, v in enumerate(["Change 2026-11-02", "LCOE_Input_Data: formula version. Raw source numbers in SRC_WEO, SRC_IRENA, SRC_IMAGE, SRC_ATB_GAS, SRC_IGU, SRC_GDPDEF, SRC_RULES; "
                       "OVERNIGHT_COST, FIXED_OM, CAPACITY_FACTOR, EFFICIENCY, FUEL_PRICE, EMISSION_FACTOR, USD_DEFLATOR 2026 and the deflator are formulas. "
                       "Base = IRENA 2025 country else WEO 2025 region; SSP factor = IMAGE 3.2; gas build cost ATB case per SSP from MESSAGEix. Built by build_input_data.py."]):
    cell = lg.cell(rr, j + 1, v); cell._style = copy.copy(lg.cell(rr - 1, j + 1)._style)

# ---------------- EXAMPLE_LCOE: live LCOE for one country, two technologies, five SSPs
if "EXAMPLE_LCOE" in wb.sheetnames: del wb["EXAMPLE_LCOE"]
ex = wb.create_sheet("EXAMPLE_LCOE")
ex["A1"] = "Worked LCOE example: one country, solar PV and gas CCGT, all five SSPs"; ex["A1"].font = Font(bold=True, size=13)
ex["A2"] = "Every number is a formula over the data tabs. Change the yellow cells to see another country, year or policy. Method: LCOE_METHOD (IEA/NEA 2020 with the Hatton WACC)."
YEL = PatternFill("solid", fgColor="FFF2CC")
for rr, (lab, val, note) in enumerate([("Country code", "IND", "ISO3 code as in COUNTRY_MAP"), ("Year built", 2050, "One of 2026, 2030, 2035, 2040, 2050, 2060, 2075, 2100"),
                                       ("Policy", "Strong", "Hatton policy case: Strong or Weak"), ("WACC case", "CENTRAL", "This tab reads WACC_CENTRAL")], start=3):
    ex.cell(rr, 1, lab).font = BOLD; c = ex.cell(rr, 2, val); c.fill = YEL; ex.cell(rr, 3, note)
CODE, YR, POL = "$B$3", "$B$4", "$B$5"
CASES = [("Solar PV", s_) for s_ in SSPS] + [("Gas CCGT", s_) for s_ in SSPS]
R0 = 8
ex.cell(R0, 1, "Item").font = BOLD; ex.cell(R0, 2, "Unit").font = BOLD; ex.cell(R0, 3, "Where it comes from").font = BOLD
for j, (t, s_) in enumerate(CASES):
    ex.cell(R0, 4 + j, f"{t} {s_}").font = BOLD
ex.column_dimensions["A"].width = 34; ex.column_dimensions["B"].width = 12; ex.column_dimensions["C"].width = 70
for j in range(len(CASES)): ex.column_dimensions[L(4 + j)].width = 14
def tabinfo(name):
    w_ = wb[name]; hh = {c.value: c.column for c in w_[HDR] if c.value is not None}
    yrs = [k for k in hh if isinstance(k, int)]; last = w_.max_row
    return hh, L(hh[min(yrs)]), L(hh[max(yrs)]), last
def val(name, keys):
    """SUMIFS over the year column chosen by YR; keys = list of (header, value-expression)."""
    hh, c1, c2, last = tabinfo(name)
    col = f"INDEX({name}!${c1}${D0}:${c2}${last},0,MATCH({YR},{name}!${c1}${HDR}:${c2}${HDR},0))"
    crit = ",".join(f"{name}!${L(hh[k])}${D0}:${L(hh[k])}${last},{v}" for k, v in keys)
    return f"SUMIFS({col},{crit})"
rows = []
def add(label, unit, where, fn):
    rows.append((label, unit, where, fn))
T_ = lambda j: f"{L(4 + j)}${R0 + 1}"
add("Technology", "", "Column heading", lambda j, t, s_: f'"{t}"')
add("SSP", "", "Column heading", lambda j, t, s_: f'"{s_}"')
add("Maturity level", "", "TECH_MATURITY (country, technology, year)", None)
add("WACC (nominal, after tax)", "%", "WACC_CENTRAL (country, SSP, maturity, policy, year): Hatton et al. 2026", None)
add("Inflation", "%", "INFLATION, Main case (CBO 2026)", None)
add("Real discount rate r", "fraction", "r = (1 + WACC) / (1 + inflation) - 1", None)
add("Overnight cost OC", "USD/kW", "OVERNIGHT_COST (country, technology, SSP, year)", None)
add("Fixed O&M", "USD/kW/yr", "FIXED_OM (country, technology, SSP, year)", None)
add("Variable O&M", "USD/MWh", "VARIABLE_OM (country, technology, SSP, year)", None)
add("Capacity factor CF", "fraction", "CAPACITY_FACTOR (country, technology, year)", None)
add("Build time T", "years", "BUILD_TIME (IEA/NEA 2020)", None)
add("Lifetime n", "years", "LIFETIME (IEA/NEA 2020)", None)
add("Yearly output loss d", "fraction", "DEGRADATION (IEA/NEA 2020)", None)
add("Decommissioning share", "fraction of OC", "DECOM_SHARE (IEA/NEA 2020)", None)
add("Decommissioning period D", "years", "DECOM_PERIOD (IEA/NEA 2020)", None)
add("Efficiency (gas only)", "fraction, LHV", "EFFICIENCY (WEO, gross LHV)", None)
add("Gas price (gas only)", "USD/MMBtu, HHV", "FUEL_PRICE (country, SSP, year)", None)
add("Emission factor (gas only)", "tCO2/MWh fuel", "EMISSION_FACTOR (IPCC 2006)", None)
add("Carbon price, 2018 USD (gas only)", "USD/tCO2", "CARBON_PRICE (IEA/NEA 2020)", None)
add("Carbon price, 2026 USD (gas only)", "USD/tCO2", "x USD_DEFLATOR 2026 / 2018", None)
add("Output in year 1, E1", "MWh per kW", "CF x hours per year (SETTINGS) / 1000", None)
add("Discounted output over life", "MWh per kW", "E1 / (1+r) x (1 - q^n) / (1 - q), q = (1-d)/(1+r): the sum of E1 (1-d)^(t-1) (1+r)^-t for t = 1..n", None)
add("Discounted build spend", "USD per kW", "OC / T x ((1+r)^T - 1) / r: spend spread evenly over the T years before switch-on", None)
add("Discounted fixed O&M", "USD per kW", "Fixed O&M x (1 - (1+r)^-n) / r", None)
add("Discounted decommissioning", "USD per kW", "share x OC / D x (1+r)^-n x (1 - (1+r)^-D) / r", None)
add("Fuel cost per MWh", "USD/MWh", "gas price x MBtu per MWh (SETTINGS) / (LHV/HHV ratio (SRC_RULES) x efficiency)", None)
add("Carbon cost per MWh", "USD/MWh", "carbon price (2026 USD) x emission factor / efficiency", None)
add("LCOE: capital", "USD/MWh", "discounted build spend / discounted output", None)
add("LCOE: fixed O&M", "USD/MWh", "discounted fixed O&M / discounted output", None)
add("LCOE: variable O&M", "USD/MWh", "variable O&M", None)
add("LCOE: fuel", "USD/MWh", "fuel cost per MWh", None)
add("LCOE: carbon", "USD/MWh", "carbon cost per MWh", None)
add("LCOE: decommissioning", "USD/MWh", "discounted decommissioning / discounted output", None)
add("LCOE total", "USD/MWh", "sum of the six parts", None)
RIX = {lab: R0 + 1 + i for i, (lab, *_r) in enumerate(rows)}
def ref(lab, j): return f"{L(4 + j)}{RIX[lab]}"
hh_m, m1, m2, mlast = tabinfo("TECH_MATURITY")
hh_w, w1, w2, wlast = tabinfo("WACC_CENTRAL")
hh_i, i1, i2, ilast = tabinfo("INFLATION")
setrow = {st.cell(r, 1).value: r for r in range(1, st.max_row + 1)}
HRS, MBTU = f"SETTINGS!$B${setrow['Hours per year']}", f"SETTINGS!$B${setrow['MBtu per MWh']}"
LHV = f"SRC_RULES!$B${RULE_ROW['Gas LHV / HHV ratio']}"
ud_h = {c.value: c.column for c in ud[HDR] if c.value is not None}
for j, (t, s_) in enumerate(CASES):
    tech, ssp = ref("Technology", j), ref("SSP", j); gas = f'{tech}="Gas CCGT"'
    f = {}
    f["Technology"] = f'="{t}"'; f["SSP"] = f'="{s_}"'
    f["Maturity level"] = (f"=INDEX(TECH_MATURITY!${m1}${D0}:${m2}${mlast},MATCH(1,INDEX((TECH_MATURITY!$B${D0}:$B${mlast}={CODE})*(TECH_MATURITY!$D${D0}:$D${mlast}={tech}),0),0),"
                           f"MATCH({YR},TECH_MATURITY!${m1}${HDR}:${m2}${HDR},0))")
    f["WACC (nominal, after tax)"] = "=" + val("WACC_CENTRAL", [("Code", CODE), ("SSP", ssp), ("Maturity level", ref("Maturity level", j)), ("Policy", POL)])
    f["Inflation"] = f"=INDEX(INFLATION!${i1}${D0}:${i2}${D0},MATCH({YR},INFLATION!${i1}${HDR}:${i2}${HDR},0))"
    f["Real discount rate r"] = f"=(1+{ref('WACC (nominal, after tax)', j)}/100)/(1+{ref('Inflation', j)}/100)-1"
    f["Overnight cost OC"] = "=" + val("OVERNIGHT_COST", [("Code", CODE), ("Technology", tech), ("SSP", ssp)])
    f["Fixed O&M"] = "=" + val("FIXED_OM", [("Code", CODE), ("Technology", tech), ("SSP", ssp)])
    f["Variable O&M"] = "=" + val("VARIABLE_OM", [("Code", CODE), ("Technology", tech), ("SSP", ssp)])
    f["Capacity factor CF"] = "=" + val("CAPACITY_FACTOR", [("Code", CODE), ("Technology", tech)])
    for lab, tab in (("Build time T", "BUILD_TIME"), ("Lifetime n", "LIFETIME"), ("Yearly output loss d", "DEGRADATION"),
                     ("Decommissioning share", "DECOM_SHARE"), ("Decommissioning period D", "DECOM_PERIOD")):
        f[lab] = "=" + val(tab, [("Code", CODE), ("Technology", tech)])
    f["Efficiency (gas only)"] = f"=IF({gas}," + val("EFFICIENCY", [("Code", CODE), ("Technology", tech)]) + ",0)"
    f["Gas price (gas only)"] = f"=IF({gas}," + val("FUEL_PRICE", [("Code", CODE), ("Technology", tech), ("SSP", ssp)]) + ",0)"
    f["Emission factor (gas only)"] = f"=IF({gas},EMISSION_FACTOR!$D${D0},0)"
    f["Carbon price, 2018 USD (gas only)"] = f"=IF({gas}," + val("CARBON_PRICE", [("Code", CODE), ("Technology", tech)]) + ",0)"
    f["Carbon price, 2026 USD (gas only)"] = f"={ref('Carbon price, 2018 USD (gas only)', j)}*USD_DEFLATOR!${L(ud_h[2026])}${D0}/USD_DEFLATOR!${L(ud_h[2018])}${D0}"
    r_, n_, d_, T__ = ref("Real discount rate r", j), ref("Lifetime n", j), ref("Yearly output loss d", j), ref("Build time T", j)
    f["Output in year 1, E1"] = f"={ref('Capacity factor CF', j)}*{HRS}/1000"
    f["Discounted output over life"] = f"={ref('Output in year 1, E1', j)}/(1+{r_})*(1-((1-{d_})/(1+{r_}))^{n_})/(1-(1-{d_})/(1+{r_}))"
    f["Discounted build spend"] = f"={ref('Overnight cost OC', j)}/{T__}*((1+{r_})^{T__}-1)/{r_}"
    f["Discounted fixed O&M"] = f"={ref('Fixed O&M', j)}*(1-(1+{r_})^(-{n_}))/{r_}"
    Dp = ref("Decommissioning period D", j)
    f["Discounted decommissioning"] = f"={ref('Decommissioning share', j)}*{ref('Overnight cost OC', j)}/{Dp}*(1+{r_})^(-{n_})*(1-(1+{r_})^(-{Dp}))/{r_}"
    f["Fuel cost per MWh"] = f"=IF({gas},{ref('Gas price (gas only)', j)}*{MBTU}/({LHV}*{ref('Efficiency (gas only)', j)}),0)"
    f["Carbon cost per MWh"] = f"=IF({gas},{ref('Carbon price, 2026 USD (gas only)', j)}*{ref('Emission factor (gas only)', j)}/{ref('Efficiency (gas only)', j)},0)"
    den = ref("Discounted output over life", j)
    f["LCOE: capital"] = f"={ref('Discounted build spend', j)}/{den}"
    f["LCOE: fixed O&M"] = f"={ref('Discounted fixed O&M', j)}/{den}"
    f["LCOE: variable O&M"] = f"={ref('Variable O&M', j)}"
    f["LCOE: fuel"] = f"={ref('Fuel cost per MWh', j)}"
    f["LCOE: carbon"] = f"={ref('Carbon cost per MWh', j)}"
    f["LCOE: decommissioning"] = f"={ref('Discounted decommissioning', j)}/{den}"
    f["LCOE total"] = "=" + "+".join(ref(k, j) for k in ("LCOE: capital", "LCOE: fixed O&M", "LCOE: variable O&M", "LCOE: fuel", "LCOE: carbon", "LCOE: decommissioning"))
    for lab, rr in RIX.items():
        ex.cell(rr, 4 + j, f[lab])
for lab, rr in RIX.items():
    unit, where = [(u, w_) for (l_, u, w_, _f) in rows if l_ == lab][0]
    ex.cell(rr, 1, lab).font = BOLD if lab == "LCOE total" else Font(); ex.cell(rr, 2, unit); ex.cell(rr, 3, where)
    if lab == "LCOE total":
        for j in range(len(CASES)): ex.cell(rr, 4 + j).font = BOLD

wb.calculation.fullCalcOnLoad = True
wb.save(DST_X); print("saved", DST_X, "IRENA rows", len(ir_rows), "IMAGE rows", len(im_rows), "IGU rows", len(igu_rows))
