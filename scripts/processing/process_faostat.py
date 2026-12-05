from pathlib import Path
import pandas as pd

# ============================================================
# CORIX — FAOSTAT DATA PROCESSING & VALIDATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

RAW_FILE = ROOT / "data" / "raw" / "faostat" / "faostat_crops.csv"
OUTPUT_DIR = ROOT / "data" / "processed" / "food"
REPORT_DIR = ROOT / "reports" / "faostat_validation"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "faostat_crop_production_2010_2025.csv"

EXPECTED_COUNTRIES = [
    "Pakistan", "India", "Bangladesh", "Nepal", "China",
    "Japan", "Indonesia", "Viet Nam", "Thailand", "Philippines",
    "Saudi Arabia", "United Arab Emirates",
    "Türkiye", "Iran (Islamic Republic of)", "Egypt",
    "Nigeria", "South Africa", "Kenya", "Ethiopia",
    "Germany", "France", "United Kingdom of Great Britain and Northern Ireland",
    "Italy", "Spain", "United States of America",
    "Canada", "Brazil", "Argentina", "Australia", "Mexico"
]

CROP_MAPPING = {
    "Maize (corn)": "Maize",
    "Rice": "Rice",
    "Soya beans": "Soybeans",
    "Sugar cane": "Sugar cane",
    "Wheat": "Wheat"
}

# ============================================================
# 1. LOAD RAW DATA
# ============================================================

print("=" * 65)
print("CORIX — FAOSTAT PROCESSING")
print("=" * 65)

if not RAW_FILE.exists():
    raise FileNotFoundError(f"FAOSTAT file not found: {RAW_FILE}")

df = pd.read_csv(RAW_FILE, low_memory=False)

print(f"\nRaw records loaded: {len(df):,}")

required_columns = [
    "Area Code (M49)", "Area", "Element Code", "Element",
    "Item Code (CPC)", "Item", "Year", "Unit", "Value",
    "Flag", "Flag Description"
]

missing_columns = [c for c in required_columns if c not in df.columns]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

# ============================================================
# 2. STANDARDIZE DATA
# ============================================================

df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
df["Value"] = pd.to_numeric(df["Value"], errors="coerce")
df["Area Code (M49)"] = pd.to_numeric(
    df["Area Code (M49)"], errors="coerce"
)

df["Crop"] = df["Item"].map(CROP_MAPPING)

# Keep only the five intended crops and target period.
df = df[
    df["Crop"].notna()
    & df["Year"].between(2010, 2025)
].copy()

# Consistent column names for downstream analysis.
df = df.rename(columns={
    "Area": "Country",
    "Area Code (M49)": "Country_M49",
    "Element": "Indicator",
    "Element Code": "Indicator_Code",
    "Item": "Original_Crop_Name",
    "Item Code (CPC)": "Crop_Code",
    "Year": "Year",
    "Unit": "Unit",
    "Value": "Value",
    "Flag": "Flag",
    "Flag Description": "Flag_Description"
})

# Retain the source metadata and add a clear standardized crop name.
df["Crop"] = df["Crop"].astype("string")
df["Country"] = df["Country"].astype("string")
df["Indicator"] = df["Indicator"].astype("string")

# Put useful columns first while retaining all original metadata.
preferred_columns = [
    "Country", "Country_M49", "Year",
    "Crop", "Original_Crop_Name", "Crop_Code",
    "Indicator", "Indicator_Code",
    "Value", "Unit", "Flag", "Flag_Description",
    "Domain Code", "Domain", "Year Code", "Note"
]

final_columns = [c for c in preferred_columns if c in df.columns]
remaining_columns = [c for c in df.columns if c not in final_columns]
df = df[final_columns + remaining_columns]

# ============================================================
# 3. DUPLICATE VALIDATION
# ============================================================

key_columns = [
    "Country", "Year", "Crop", "Indicator"
]

duplicate_rows = df[df.duplicated(
    subset=key_columns, keep=False
)].copy()

duplicate_rows.to_csv(
    REPORT_DIR / "duplicate_records.csv",
    index=False
)

# Do not automatically delete duplicates.
print(f"Duplicate key records: {len(duplicate_rows):,}")

# ============================================================
# 4. COUNTRY COVERAGE
# ============================================================

country_coverage = (
    df.groupby("Country")
    .agg(
        Total_Records=("Value", "size"),
        Available_Values=("Value", "count"),
        Missing_Values=("Value", lambda x: x.isna().sum()),
        First_Year=("Year", "min"),
        Last_Year=("Year", "max"),
        Unique_Years=("Year", "nunique")
    )
    .reset_index()
)

country_coverage.to_csv(
    REPORT_DIR / "country_coverage.csv",
    index=False
)

# ============================================================
# 5. COUNTRY-YEAR COVERAGE
# ============================================================

country_year_coverage = (
    df.groupby(["Country", "Year"])
    .agg(
        Total_Records=("Value", "size"),
        Available_Values=("Value", "count"),
        Missing_Values=("Value", lambda x: x.isna().sum())
    )
    .reset_index()
)

country_year_coverage.to_csv(
    REPORT_DIR / "country_year_coverage.csv",
    index=False
)

# ============================================================
# 6. CROP-INDICATOR COVERAGE
# ============================================================

crop_element_coverage = (
    df.groupby(["Crop", "Indicator"])
    .agg(
        Total_Records=("Value", "size"),
        Available_Values=("Value", "count"),
        Missing_Values=("Value", lambda x: x.isna().sum()),
        Countries=("Country", "nunique"),
        First_Year=("Year", "min"),
        Last_Year=("Year", "max")
    )
    .reset_index()
)

crop_element_coverage.to_csv(
    REPORT_DIR / "crop_element_coverage.csv",
    index=False
)

# ============================================================
# 7. MISSING COUNTRY REPORT
# ============================================================

available_countries = set(df["Country"].dropna().unique())

missing_countries = sorted(
    set(EXPECTED_COUNTRIES) - available_countries
)

pd.DataFrame({
    "Missing_Country": missing_countries
}).to_csv(
    REPORT_DIR / "missing_countries.csv",
    index=False
)

# ============================================================
# 8. MISSING VALUE ANALYSIS
# ============================================================

missing_value_rows = df[df["Value"].isna()].copy()

missing_value_rows.to_csv(
    REPORT_DIR / "missing_value_records.csv",
    index=False
)

missing_by_country = (
    df.groupby("Country")
    .agg(
        Total_Records=("Value", "size"),
        Missing_Values=("Value", lambda x: x.isna().sum())
    )
    .reset_index()
)

missing_by_country["Missing_Percent"] = (
    missing_by_country["Missing_Values"]
    / missing_by_country["Total_Records"] * 100
)

missing_by_country.to_csv(
    REPORT_DIR / "missing_values_by_country.csv",
    index=False
)

missing_by_crop_indicator = (
    df.groupby(["Crop", "Indicator"])
    .agg(
        Total_Records=("Value", "size"),
        Missing_Values=("Value", lambda x: x.isna().sum())
    )
    .reset_index()
)

missing_by_crop_indicator["Missing_Percent"] = (
    missing_by_crop_indicator["Missing_Values"]
    / missing_by_crop_indicator["Total_Records"] * 100
)

missing_by_crop_indicator.to_csv(
    REPORT_DIR / "missing_values_by_crop_indicator.csv",
    index=False
)

# ============================================================
# 9. SAVE PROCESSED DATA
# ============================================================

df.to_csv(OUTPUT_FILE, index=False)

# ============================================================
# 10. FINAL SUMMARY
# ============================================================

print("\n" + "=" * 65)
print("FAOSTAT PROCESSING COMPLETED")
print("=" * 65)

print(f"Processed records: {len(df):,}")
print(f"Countries: {df['Country'].nunique()}")
print(f"Crops: {df['Crop'].nunique()}")
print(f"Indicators: {df['Indicator'].nunique()}")
print(f"Year range: {int(df['Year'].min())}–{int(df['Year'].max())}")

print(f"\nAvailable values: {df['Value'].count():,}")
print(f"Missing values: {df['Value'].isna().sum():,}")

print("\nCountries missing from the expected list:")
for country in missing_countries:
    print(f"  - {country}")

print(f"\nProcessed file:\n{OUTPUT_FILE}")
print(f"\nValidation reports:\n{REPORT_DIR}")

print("\nGenerated reports:")
for file in sorted(REPORT_DIR.glob("*.csv")):
    print(f"  - {file.name}")

print("\nRaw FAOSTAT file was not modified.")
print("=" * 65)