"""What to run, where things are, and which tab feeds which input. No number used in the LCOE formula lives here."""
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent  # the 1_Base_LCOE folder
DATA_BOOK = PROJECT_DIR / "1_Data_Inputs" / "LCOE_Input_Data.xlsx"
OUTPUT_DIR = PROJECT_DIR / "3_Data_Outputs"

YEARS = (2026, 2030, 2035, 2040, 2050, 2060, 2075, 2100)
TECHNOLOGIES = ("Solar PV", "Onshore wind", "Offshore wind", "Hydropower", "Gas CCGT")
FUEL_TECHNOLOGY = "Gas CCGT"
SSPS = ("SSP1", "SSP2", "SSP3", "SSP4", "SSP5")
POLICIES = ("Strong", "Weak")
WACC_CASES = ("CENTRAL", "LOW", "HIGH")  # Hatton interest-rate cases, one tab each (WACC_CENTRAL, ...)
CENTRAL = "CENTRAL"  # headline case; its results go straight into 3_Data_Outputs/, LOW and HIGH into 3_Data_Outputs/wacc_low/, wacc_high/

HEADER_ROW = 6  # every data tab: header on row 6, data from row 7

# Input registry: column name -> (tab in the book, unit, needed for the fuel technology only)
INPUTS = {
    "OC": ("OVERNIGHT_COST", "USD/kW", False),
    "FOM": ("FIXED_OM", "USD/kW/yr", False),
    "VOM": ("VARIABLE_OM", "USD/MWh", False),
    "CF": ("CAPACITY_FACTOR", "fraction", False),
    "T": ("BUILD_TIME", "years", False),
    "n": ("LIFETIME", "years", False),
    "d": ("DEGRADATION", "fraction per year", False),
    "decom_share": ("DECOM_SHARE", "fraction of OC", False),
    "D": ("DECOM_PERIOD", "years", False),
    "eta": ("EFFICIENCY", "fraction, LHV", True),
    "gas_price_hhv": ("FUEL_PRICE", "USD/MBtu, HHV", True),
    "carbon_price": ("CARBON_PRICE", "USD/tCO2, base-year USD (book value x deflator)", True),
}
MATURITY_TAB = "TECH_MATURITY"
