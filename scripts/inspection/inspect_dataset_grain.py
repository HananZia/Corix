
from pathlib import Path
import pandas as pd

# ============================================================
# Corix — DATASET GRAIN AND KEY INTEGRITY INSPECTION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"

# Intended Corix country coverage
COUNTRIES = {
    "PAK": 586, "IND": 699, "BGD": 50, "NPL": 524,
    "CHN": 156, "JPN": 392, "IDN": 360, "VNM": 704,
    "THA": 764, "PHL": 608, "SAU": 682, "ARE": 784,
    "TUR": 792, "IRN": 364, "EGY": 818, "NGA": 566,
    "ZAF": 710, "KEN": 404, "ETH": 231, "DEU": 276,
    "FRA": 251, "GBR": 826, "ITA": 380, "ESP": 724,
    "USA": 842, "CAN": 124, "BRA": 76, "ARG": 32,
    "AUS": 36, "MEX": 484,
}

EXPECTED_ISO3 = set(COUNTRIES.keys())
EXPECTED_M49 = set(COUNTRIES.values())


# ============================================================
# GENERAL HELPER FUNCTIONS
# ============================================================

def print_section(title):
    print("\n" + "=" * 90)
    print(title)
    print("=" * 90)


def inspect_country_coverage(df, dataset_name, country_column):
    print("\nCOUNTRY COVERAGE:")

    if country_column not in df.columns:
        print(f"  Column not found: {country_column}")
        return

    actual = set(df[country_column].dropna().unique())

    if country_column == "Country_M49":
        expected = EXPECTED_M49
        actual_iso = {
            iso for iso, code in COUNTRIES.items()
            if code in actual
        }
        missing = EXPECTED_ISO3 - actual_iso
        unexpected = actual - expected

    else:
        actual = {str(x).strip() for x in actual}
        expected = EXPECTED_ISO3
        missing = expected - actual
        unexpected = actual - expected

    print(f"  Unique countries: {len(actual)}")
    print(f"  Expected countries: {len(EXPECTED_ISO3)}")
    print(f"  Missing countries: {sorted(missing) if missing else 'None'}")
    print(f"  Unexpected identifiers: {sorted(unexpected) if unexpected else 'None'}")


def inspect_year_coverage(df, year_column):
    print("\nYEAR COVERAGE:")

    if year_column not in df.columns:
        print(f"  Column not found: {year_column}")
        return

    years = pd.to_numeric(df[year_column], errors="coerce").dropna()
    actual_years = sorted(years.astype(int).unique())
    expected_years = set(range(2010, 2026))
    actual_set = set(actual_years)

    print(f"  Minimum year: {min(actual_years) if actual_years else 'N/A'}")
    print(f"  Maximum year: {max(actual_years) if actual_years else 'N/A'}")
    print(f"  Available years: {actual_years}")
    print(f"  Missing years from 2010–2025: {sorted(expected_years - actual_set)}")

    print("\n  RECORDS PER YEAR:")
    print(years.astype(int).value_counts().sort_index().to_string())


def inspect_duplicate_key(df, keys, description):
    print(f"\nDUPLICATE KEY CHECK — {description}")

    missing_columns = [key for key in keys if key not in df.columns]

    if missing_columns:
        print(f"  Cannot check. Missing columns: {missing_columns}")
        return

    duplicate_mask = df.duplicated(subset=keys, keep=False)
    duplicate_rows = int(duplicate_mask.sum())

    key_counts = df.groupby(keys, dropna=False).size()
    duplicate_groups = key_counts[key_counts > 1]

    print(f"  Key columns: {keys}")
    print(f"  Unique key combinations: {len(key_counts):,}")
    print(f"  Duplicate key groups: {len(duplicate_groups):,}")
    print(f"  Rows involved in duplicates: {duplicate_rows:,}")

    if not duplicate_groups.empty:
        print("\n  TOP DUPLICATE KEY COMBINATIONS:")
        print(duplicate_groups.sort_values(ascending=False).head(10).to_string())


def inspect_distribution(df, column, title, limit=30):
    print(f"\n{title}:")

    if column not in df.columns:
        print(f"  Column not found: {column}")
        return

    counts = df[column].value_counts(dropna=False)

    print(counts.head(limit).to_string())

    if len(counts) > limit:
        print(f"  ... and {len(counts) - limit} additional values")


def inspect_country_year_counts(df, country_column, year_column):
    print("\nRECORDS PER COUNTRY:")

    if country_column not in df.columns or year_column not in df.columns:
        print("  Required columns not found.")
        return

    counts = (
        df.groupby(country_column)[year_column]
        .nunique()
        .sort_values()
    )

    print(counts.to_string())


# ============================================================
# LOAD DATASETS
# ============================================================

files = {
    "FAOSTAT": DATA_DIR / "food" / "faostat_crop_production_2010_2024.csv",
    "EMBER": DATA_DIR / "energy" / "ember_electricity_2010_2025.csv",
    "WORLD BANK": DATA_DIR / "world_bank_country_year_2010_2025.csv",
    "COMTRADE": DATA_DIR / "trade" / "comtrade_world_totals_2010_2025.csv",
}

print_section("Corix — DATASET GRAIN AND KEY INTEGRITY INSPECTION")

print(f"PROJECT ROOT: {ROOT}")
print(f"EXPECTED COUNTRIES: {len(EXPECTED_ISO3)}")
print("EXPECTED YEARS: 2010–2025")

datasets = {}

for name, file in files.items():
    print(f"\nLoading {name}...")

    if not file.exists():
        print(f"FILE NOT FOUND: {file}")
        continue

    datasets[name] = pd.read_csv(file, low_memory=False)
    print(f"Loaded {len(datasets[name]):,} records.")


# ============================================================
# 1. FAOSTAT — FOOD
# ============================================================

if "FAOSTAT" in datasets:

    df = datasets["FAOSTAT"]

    print_section("1. FAOSTAT — FOOD DATA")

    print(f"Total records: {len(df):,}")

    inspect_country_coverage(df, "FAOSTAT", "Country_M49")
    inspect_year_coverage(df, "Year")

    inspect_country_year_counts(df, "Country", "Year")

    inspect_duplicate_key(
        df,
        ["Country_M49", "Year", "Crop_Code", "Indicator_Code"],
        "Country + Year + Crop + Indicator"
    )

    inspect_distribution(df, "Crop", "CROP DISTRIBUTION")
    inspect_distribution(df, "Indicator", "INDICATOR DISTRIBUTION")
    inspect_distribution(df, "Unit", "UNIT DISTRIBUTION")

    print("\nMISSING VALUE COUNTS:")
    print(df.isna().sum()[df.isna().sum() > 0].to_string())


# ============================================================
# 2. EMBER — ENERGY
# ============================================================

if "EMBER" in datasets:

    df = datasets["EMBER"]

    print_section("2. EMBER — ENERGY DATA")

    print(f"Total records: {len(df):,}")

    inspect_country_coverage(df, "EMBER", "Country_ISO3")
    inspect_year_coverage(df, "Year")

    inspect_country_year_counts(df, "Country_ISO3", "Year")

    inspect_duplicate_key(
        df,
        ["Country_ISO3", "Year", "Electricity_Source"],
        "Country + Year + Electricity Source"
    )

    inspect_distribution(
        df, "Electricity_Source", "ELECTRICITY SOURCE DISTRIBUTION"
    )

    inspect_distribution(
        df, "Is_Aggregated_Source", "AGGREGATED SOURCE DISTRIBUTION"
    )

    print("\nCOUNTRY-YEAR-SOURCE RECORD STRUCTURE:")
    print(
        df.groupby(["Country_ISO3", "Year"])
        .size()
        .describe()
        .to_string()
    )

    print("\nMISSING VALUE COUNTS:")
    print(df.isna().sum()[df.isna().sum() > 0].to_string())


# ============================================================
# 3. WORLD BANK — WATER, CLIMATE AND ECONOMY
# ============================================================

if "WORLD BANK" in datasets:

    df = datasets["WORLD BANK"]

    print_section("3. WORLD BANK — COUNTRY-YEAR DATA")

    print(f"Total records: {len(df):,}")

    inspect_country_coverage(df, "WORLD BANK", "ISO3")
    inspect_year_coverage(df, "Year")

    inspect_duplicate_key(
        df,
        ["ISO3", "Year"],
        "Country + Year"
    )

    inspect_country_year_counts(df, "ISO3", "Year")

    print("\nMISSING VALUE COUNTS:")
    print(df.isna().sum()[df.isna().sum() > 0].to_string())


# ============================================================
# 4. UN COMTRADE — INTERNATIONAL TRADE
# ============================================================

if "COMTRADE" in datasets:

    df = datasets["COMTRADE"]

    print_section("4. UN COMTRADE — TRADE DATA")

    print(f"Total records: {len(df):,}")

    inspect_country_coverage(df, "COMTRADE", "Corix_reporter")
    inspect_year_coverage(df, "refYear")

    inspect_country_year_counts(df, "Corix_reporter", "refYear")

    inspect_distribution(df, "flowCode", "TRADE FLOW DISTRIBUTION")
    inspect_distribution(df, "cmdCode", "COMMODITY CODE DISTRIBUTION", 50)
    inspect_distribution(df, "partnerCode", "PARTNER CODE DISTRIBUTION")
    inspect_distribution(df, "partner2Code", "SECOND PARTNER CODE DISTRIBUTION")
    inspect_distribution(df, "classificationCode", "CLASSIFICATION DISTRIBUTION")
    inspect_distribution(df, "customsCode", "CUSTOMS CODE DISTRIBUTION")
    inspect_distribution(df, "motCode", "MODE OF TRANSPORT DISTRIBUTION")
    inspect_distribution(df, "qtyUnitCode", "QUANTITY UNIT CODE DISTRIBUTION")
    inspect_distribution(df, "Corix_batch", "DOWNLOAD BATCH DISTRIBUTION")

    # Basic analytical key
    inspect_duplicate_key(
        df,
        [
            "Corix_reporter",
            "refYear",
            "flowCode",
            "cmdCode",
            "partnerCode",
        ],
        "Reporter + Year + Flow + Commodity + Partner"
    )

    # More detailed candidate key
    inspect_duplicate_key(
        df,
        [
            "Corix_reporter",
            "refYear",
            "flowCode",
            "cmdCode",
            "partnerCode",
            "partner2Code",
            "classificationCode",
            "customsCode",
            "motCode",
            "qtyUnitCode",
        ],
        "Detailed Trade Candidate Key"
    )

    # Diagnostic including reference-period fields
    inspect_duplicate_key(
        df,
        [
            "Corix_reporter",
            "refPeriodId",
            "refMonth",
            "flowCode",
            "cmdCode",
            "partnerCode",
            "partner2Code",
            "classificationCode",
            "customsCode",
            "motCode",
            "qtyUnitCode",
        ],
        "Detailed Candidate Key + Reference Period"
    )

    print("\nTRADE VALUE SUMMARY:")

    for column in ["primaryValue", "fobvalue", "cifvalue", "netWgt", "qty"]:
        if column in df.columns:
            print(f"\n{column}:")
            print(df[column].describe().to_string())

    print("\nMISSING VALUE COUNTS:")
    print(df.isna().sum()[df.isna().sum() > 0].to_string())


# ============================================================
# FINAL SUMMARY
# ============================================================

print_section("INSPECTION SUMMARY")

print(f"Datasets successfully loaded: {len(datasets)} / 4")

for name, df in datasets.items():
    print(f"{name}: {len(df):,} rows, {len(df.columns)} columns")

print("\nIMPORTANT:")
print("This script is diagnostic only.")
print("No records were deleted, modified, or aggregated.")
print("Duplicate-key findings must be reviewed before any correction.")

print("\n" + "=" * 90)
print("Corix DATASET GRAIN INSPECTION COMPLETE")
print("=" * 90)
