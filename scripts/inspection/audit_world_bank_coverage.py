
# Audit World Bank country-year coverage and export missingness tables
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "processed"
    / "world_bank_country_year_2010_2025.csv"
)

REPORT_DIR = ROOT / "reports" / "world_bank_validation"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(FILE)

indicators = [
    "water_stress",
    "average_precipitation",
    "gdp_current_usd",
    "inflation",
    "population"
]

print("=" * 75)
print("WORLD BANK — COUNTRY-YEAR COVERAGE AUDIT")
print("=" * 75)

# Country-level year coverage
country_report = (
    df.groupby(["ISO3", "Country"])
    .agg(
        Record_Count=("Year", "count"),
        First_Year=("Year", "min"),
        Last_Year=("Year", "max"),
        Unique_Years=("Year", "nunique")
    )
    .reset_index()
)

country_report["Missing_Years"] = (
    16 - country_report["Unique_Years"]
)

country_report.to_csv(
    REPORT_DIR / "country_year_coverage_audit.csv",
    index=False
)

print("\n--- COUNTRY COVERAGE ---")
print(country_report.to_string(index=False))

# Missing values by indicator and country
rows = []

for (iso3, country), group in df.groupby(["ISO3", "Country"]):
    for indicator in indicators:
        rows.append({
            "ISO3": iso3,
            "Country": country,
            "Indicator": indicator,
            "Total_Years": len(group),
            "Available_Values": group[indicator].notna().sum(),
            "Missing_Values": group[indicator].isna().sum()
        })

indicator_report = pd.DataFrame(rows)

indicator_report.to_csv(
    REPORT_DIR / "missing_by_country_indicator.csv",
    index=False
)

print("\n--- MISSING VALUES BY COUNTRY AND INDICATOR ---")
print(indicator_report.to_string(index=False))

# Check missing individual years
expected_years = set(range(2010, 2026))
missing_year_rows = []

for (iso3, country), group in df.groupby(["ISO3", "Country"]):
    available_years = set(group["Year"].dropna().astype(int))
    missing_years = sorted(expected_years - available_years)

    if missing_years:
        missing_year_rows.append({
            "ISO3": iso3,
            "Country": country,
            "Missing_Years": ", ".join(map(str, missing_years))
        })

missing_years_df = pd.DataFrame(missing_year_rows)

missing_years_df.to_csv(
    REPORT_DIR / "missing_country_years.csv",
    index=False
)

print("\n--- COUNTRIES WITH MISSING YEARS ---")

if len(missing_years_df):
    print(missing_years_df.to_string(index=False))
else:
    print("None")

print("\nReports saved successfully.")
print("=" * 75)
