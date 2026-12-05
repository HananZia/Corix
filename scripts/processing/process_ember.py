
from pathlib import Path
import pandas as pd

# ============================================================
# CORIX — EMBER ELECTRICITY DATA PROCESSING
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

RAW_FILE = ROOT / "data" / "raw" / "ember" / "ember_yearly_global.csv"

OUTPUT_DIR = ROOT / "data" / "processed" / "energy"
REPORT_DIR = ROOT / "reports" / "ember_validation"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "ember_electricity_2010_2025.csv"

START_YEAR = 2010
END_YEAR = 2025

TARGET_COUNTRIES = [
    "Pakistan", "India", "Bangladesh", "Nepal", "China",
    "Japan", "Indonesia", "Viet Nam", "Thailand", "Philippines",
    "Saudi Arabia", "United Arab Emirates", "Türkiye",
    "Iran", "Egypt", "Nigeria", "South Africa", "Kenya",
    "Ethiopia", "Germany", "France", "United Kingdom",
    "Italy", "Spain", "United States", "Canada",
    "Brazil", "Argentina", "Australia", "Mexico"
]

# ============================================================
# 1. LOAD RAW DATA
# ============================================================

print("=" * 70)
print("CORIX — EMBER ELECTRICITY PROCESSING")
print("=" * 70)

if not RAW_FILE.exists():
    raise FileNotFoundError(f"Raw Ember file not found: {RAW_FILE}")

df = pd.read_csv(RAW_FILE, low_memory=False)

print(f"\nRaw records loaded: {len(df):,}")

required_columns = [
    "Area", "ISO 3 code", "Year", "Area type",
    "Electricity source", "Is aggregated source",
    "Generation (TWh)", "Share of generation (%)",
    "Capacity (GW)", "Emissions (MtCO2e)",
    "Emissions intensity (gCO2e/kWh)"
]

missing_columns = [c for c in required_columns if c not in df.columns]

if missing_columns:
    raise ValueError(f"Required columns missing: {missing_columns}")

# ============================================================
# 2. FILTER TARGET COUNTRIES AND YEARS
# ============================================================

df["Year"] = pd.to_numeric(df["Year"], errors="coerce")

df = df[
    (df["Area type"] == "Country or economy")
    & (df["Area"].isin(TARGET_COUNTRIES))
    & (df["Year"].between(START_YEAR, END_YEAR))
].copy()

df["Year"] = df["Year"].astype("int64")

print(f"Target-country records: {len(df):,}")

# ============================================================
# 3. STANDARDIZE COLUMN NAMES
# ============================================================

df = df.rename(columns={
    "Area": "Country",
    "ISO 3 code": "Country_ISO3",
    "Area type": "Area_Type",
    "Electricity source": "Electricity_Source",
    "Is aggregated source": "Is_Aggregated_Source",
    "Generation (TWh)": "Generation_TWh",
    "Generation YoY change (TWh)": "Generation_YoY_TWh",
    "Generation YoY change (%)": "Generation_YoY_Percent",
    "Share of generation (%)": "Generation_Share_Percent",
    "Share of generation YoY change (% points)": "Generation_Share_YoY_Points",
    "Capacity (GW)": "Capacity_GW",
    "Emissions (MtCO2e)": "Emissions_MtCO2e",
    "Emissions YoY change (MtCO2e)": "Emissions_YoY_MtCO2e",
    "Emissions YoY change (%)": "Emissions_YoY_Percent",
    "Share of emissions (%)": "Emissions_Share_Percent",
    "Emissions intensity (gCO2e/kWh)": "Emissions_Intensity_gCO2e_kWh"
})

# ============================================================
# 4. VALIDATE DUPLICATES
# ============================================================

key_columns = [
    "Country", "Year", "Electricity_Source"
]

duplicate_rows = df[
    df.duplicated(subset=key_columns, keep=False)
].copy()

duplicate_rows.to_csv(
    REPORT_DIR / "duplicate_records.csv",
    index=False
)

print(f"Duplicate country-year-source records: {len(duplicate_rows):,}")

# Do not automatically delete records.

# ============================================================
# 5. COUNTRY COVERAGE REPORT
# ============================================================

country_coverage = (
    df.groupby("Country")
    .agg(
        Total_Records=("Year", "size"),
        First_Year=("Year", "min"),
        Last_Year=("Year", "max"),
        Unique_Years=("Year", "nunique"),
        Unique_Sources=("Electricity_Source", "nunique"),
        Available_Generation=("Generation_TWh", "count"),
        Available_Emissions=("Emissions_MtCO2e", "count")
    )
    .reset_index()
)

country_coverage.to_csv(
    REPORT_DIR / "country_coverage.csv",
    index=False
)

# ============================================================
# 6. COUNTRY-YEAR COVERAGE
# ============================================================

country_year_coverage = (
    df.groupby(["Country", "Year"])
    .agg(
        Total_Source_Records=("Electricity_Source", "size"),
        Unique_Sources=("Electricity_Source", "nunique"),
        Available_Generation=("Generation_TWh", "count"),
        Available_Emissions=("Emissions_MtCO2e", "count")
    )
    .reset_index()
)

country_year_coverage.to_csv(
    REPORT_DIR / "country_year_coverage.csv",
    index=False
)

# ============================================================
# 7. ELECTRICITY SOURCE COVERAGE
# ============================================================

source_coverage = (
    df.groupby(["Electricity_Source", "Is_Aggregated_Source"])
    .agg(
        Total_Records=("Year", "size"),
        Countries=("Country", "nunique"),
        First_Year=("Year", "min"),
        Last_Year=("Year", "max"),
        Available_Generation=("Generation_TWh", "count"),
        Available_Capacity=("Capacity_GW", "count"),
        Available_Emissions=("Emissions_MtCO2e", "count")
    )
    .reset_index()
)

source_coverage.to_csv(
    REPORT_DIR / "electricity_source_coverage.csv",
    index=False
)

# ============================================================
# 8. MISSING COUNTRY REPORT
# ============================================================

available_countries = set(df["Country"].dropna().unique())

missing_countries = sorted(
    set(TARGET_COUNTRIES) - available_countries
)

pd.DataFrame({
    "Missing_Country": missing_countries
}).to_csv(
    REPORT_DIR / "missing_countries.csv",
    index=False
)

# ============================================================
# 9. MISSING VALUE ANALYSIS
# ============================================================

numeric_columns = [
    "Generation_TWh",
    "Generation_YoY_TWh",
    "Generation_YoY_Percent",
    "Generation_Share_Percent",
    "Generation_Share_YoY_Points",
    "Capacity_GW",
    "Emissions_MtCO2e",
    "Emissions_YoY_MtCO2e",
    "Emissions_YoY_Percent",
    "Emissions_Share_Percent",
    "Emissions_Intensity_gCO2e_kWh"
]

missing_summary = []

for column in numeric_columns:
    if column not in df.columns:
        continue

    missing_count = int(df[column].isna().sum())
    total_count = len(df)

    missing_summary.append({
        "Column": column,
        "Total_Records": total_count,
        "Missing_Values": missing_count,
        "Available_Values": total_count - missing_count,
        "Missing_Percent": (
            missing_count / total_count * 100
            if total_count else 0
        )
    })

pd.DataFrame(missing_summary).to_csv(
    REPORT_DIR / "missing_values_summary.csv",
    index=False
)

# Missingness by country for key measures.
missing_by_country = (
    df.groupby("Country")
    .agg(
        Total_Records=("Year", "size"),
        Missing_Generation=("Generation_TWh", lambda x: x.isna().sum()),
        Missing_Capacity=("Capacity_GW", lambda x: x.isna().sum()),
        Missing_Emissions=("Emissions_MtCO2e", lambda x: x.isna().sum()),
        Missing_Intensity=("Emissions_Intensity_gCO2e_kWh",
                           lambda x: x.isna().sum())
    )
    .reset_index()
)

missing_by_country.to_csv(
    REPORT_DIR / "missing_values_by_country.csv",
    index=False
)

# ============================================================
# 10. 2025 COUNTRY COVERAGE
# ============================================================

coverage_2025 = (
    df[df["Year"] == 2025]
    .groupby("Country")
    .agg(
        Source_Records_2025=("Electricity_Source", "size"),
        Unique_Sources_2025=("Electricity_Source", "nunique"),
        Generation_Values_2025=("Generation_TWh", "count"),
        Emissions_Values_2025=("Emissions_MtCO2e", "count")
    )
    .reset_index()
)

coverage_2025.to_csv(
    REPORT_DIR / "country_coverage_2025.csv",
    index=False
)

# ============================================================
# 11. SAVE PROCESSED SOURCE-LEVEL DATA
# ============================================================

# All aggregate and individual source categories are preserved.
# Do not sum aggregate categories with their component sources.

df.to_csv(OUTPUT_FILE, index=False)

# ============================================================
# 12. FINAL SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("EMBER PROCESSING COMPLETED")
print("=" * 70)

print(f"Processed records: {len(df):,}")
print(f"Countries: {df['Country'].nunique()}")
print(f"Electricity sources: {df['Electricity_Source'].nunique()}")
print(f"Year range: {df['Year'].min()}–{df['Year'].max()}")

print(
    f"Aggregated-source records: "
    f"{df['Is_Aggregated_Source'].sum():,}"
)

print(
    f"Individual-source records: "
    f"{(~df['Is_Aggregated_Source']).sum():,}"
)

print("\nCountries absent from the target list:")
for country in missing_countries:
    print(f"  - {country}")

print(f"\nProcessed dataset:\n{OUTPUT_FILE}")
print(f"\nValidation reports:\n{REPORT_DIR}")

print("\nGenerated reports:")
for file in sorted(REPORT_DIR.glob("*.csv")):
    print(f"  - {file.name}")

print("\nRaw Ember file was not modified.")
print("=" * 70)
