
# Profile missingness in processed Ember data by electricity source and 2025 country coverage
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "processed" / "energy"
    / "ember_electricity_2010_2025.csv"
)

REPORT_DIR = ROOT / "reports" / "ember_validation"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(FILE, low_memory=False)

columns = [
    "Generation_TWh",
    "Capacity_GW",
    "Emissions_MtCO2e",
    "Emissions_Intensity_gCO2e_kWh"
]

print("=" * 70)
print("EMBER — MISSINGNESS BY ELECTRICITY SOURCE")
print("=" * 70)

# Missingness by electricity source
source_report = (
    df.groupby(["Electricity_Source", "Is_Aggregated_Source"])
    .agg(
        Records=("Country", "size"),
        Missing_Generation=("Generation_TWh", lambda x: x.isna().sum()),
        Missing_Capacity=("Capacity_GW", lambda x: x.isna().sum()),
        Missing_Emissions=("Emissions_MtCO2e", lambda x: x.isna().sum()),
        Missing_Intensity=(
            "Emissions_Intensity_gCO2e_kWh",
            lambda x: x.isna().sum()
        )
    )
    .reset_index()
)

source_report.to_csv(
    REPORT_DIR / "missing_values_by_source.csv",
    index=False
)

print("\n--- MISSING VALUES BY SOURCE ---")
print(source_report.to_string(index=False))

# Check 2025 coverage by country
print("\n--- 2025 COUNTRY COVERAGE ---")

latest = df[df["Year"] == 2025]

latest_report = (
    latest.groupby("Country")
    .agg(
        Source_Records=("Electricity_Source", "size"),
        Missing_Capacity=("Capacity_GW", lambda x: x.isna().sum()),
        Missing_Emissions=("Emissions_MtCO2e", lambda x: x.isna().sum()),
        Missing_Intensity=(
            "Emissions_Intensity_gCO2e_kWh",
            lambda x: x.isna().sum()
        )
    )
    .reset_index()
)

print(latest_report.to_string(index=False))

latest_report.to_csv(
    REPORT_DIR / "missing_values_2025_by_country.csv",
    index=False
)

print("\nReports saved successfully.")
print("=" * 70)
