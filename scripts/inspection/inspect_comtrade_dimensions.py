
from pathlib import Path
import pandas as pd

# ============================================================
# Corix — COMTRADE DIMENSIONAL INVESTIGATION
# Diagnostic only: does not modify source data.
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "data" / "processed" / "trade"
    / "comtrade_world_totals_2010_2025.csv"
)

REPORT_DIR = ROOT / "reports" / "comtrade_dimension_inspection"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_COUNTRIES = [
    "PAK", "IND", "BGD", "NPL", "CHN", "JPN", "IDN", "VNM",
    "THA", "PHL", "SAU", "ARE", "TUR", "IRN", "EGY", "NGA",
    "ZAF", "KEN", "ETH", "DEU", "FRA", "GBR", "ITA", "ESP",
    "USA", "CAN", "BRA", "ARG", "AUS", "MEX"
]

EXPECTED_YEARS = list(range(2010, 2026))


def section(title):
    print("\n" + "=" * 90)
    print(title)
    print("=" * 90)


def distribution(df, column):
    print(f"\n{column} DISTRIBUTION:")

    if column not in df.columns:
        print("Column not found.")
        return

    result = (
        df[column]
        .value_counts(dropna=False)
        .rename_axis(column)
        .reset_index(name="Records")
    )

    print(result.head(40).to_string(index=False))

    return result


# ============================================================
# LOAD DATA
# ============================================================

section("Corix — COMTRADE DIMENSIONAL INVESTIGATION")

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

df = pd.read_csv(INPUT_FILE, low_memory=False)

print(f"Project root: {ROOT}")
print(f"Input file: {INPUT_FILE}")
print(f"Total records: {len(df):,}")
print(f"Total columns: {len(df.columns)}")


# ============================================================
# 1. REPORTER AND YEAR COVERAGE
# ============================================================

section("1. REPORTER AND YEAR COVERAGE")

df["refYear"] = pd.to_numeric(df["refYear"], errors="coerce")

coverage = (
    df.groupby("Corix_reporter")["refYear"]
    .agg(
        Record_Count="size",
        Unique_Years="nunique",
        First_Year="min",
        Last_Year="max"
    )
    .reset_index()
)

actual_reporters = set(df["Corix_reporter"].dropna().unique())
missing_reporters = set(EXPECTED_COUNTRIES) - actual_reporters
unexpected_reporters = actual_reporters - set(EXPECTED_COUNTRIES)

print(f"Reporting countries: {len(actual_reporters)}")
print(f"Missing reporters: {sorted(missing_reporters)}")
print(f"Unexpected reporters: {sorted(unexpected_reporters)}")

missing_years = []

for reporter in EXPECTED_COUNTRIES:

    reporter_years = set(
        df.loc[
            df["Corix_reporter"] == reporter,
            "refYear"
        ].dropna().astype(int)
    )

    absent = sorted(set(EXPECTED_YEARS) - reporter_years)

    missing_years.append({
        "Reporter": reporter,
        "Available_Years": len(reporter_years),
        "Missing_Years": ", ".join(map(str, absent)) if absent else "None",
        "Missing_Year_Count": len(absent)
    })

missing_years_df = pd.DataFrame(missing_years)

print("\nREPORTER COVERAGE:")
print(
    coverage.sort_values("Corix_reporter").to_string(index=False)
)

print("\nMISSING YEARS BY REPORTER:")
print(missing_years_df.to_string(index=False))

coverage.to_csv(
    REPORT_DIR / "reporter_coverage.csv",
    index=False
)

missing_years_df.to_csv(
    REPORT_DIR / "missing_years_by_reporter.csv",
    index=False
)


# ============================================================
# 2. PARTNER DIMENSIONS
# ============================================================

section("2. PARTNER DIMENSION INVESTIGATION")

distribution(df, "partnerCode")
distribution(df, "partner2Code")

partner_summary = (
    df.groupby(["partnerCode", "partner2Code"], dropna=False)
    .size()
    .reset_index(name="Records")
    .sort_values("Records", ascending=False)
)

print("\nTOP PARTNER COMBINATIONS:")
print(partner_summary.head(30).to_string(index=False))

partner_summary.to_csv(
    REPORT_DIR / "partner_combinations.csv",
    index=False
)


# ============================================================
# 3. CLASSIFICATION DIMENSION
# ============================================================

section("3. CLASSIFICATION INVESTIGATION")

distribution(df, "classificationCode")

classification_summary = (
    df.groupby(
        ["cmdCode", "classificationCode"],
        dropna=False
    )
    .size()
    .reset_index(name="Records")
    .sort_values(["cmdCode", "classificationCode"])
)

print("\nCOMMODITY BY CLASSIFICATION:")
print(classification_summary.to_string(index=False))

classification_summary.to_csv(
    REPORT_DIR / "commodity_classification.csv",
    index=False
)

classification_overlap = (
    df.groupby(
        ["Corix_reporter", "refYear", "flowCode", "cmdCode"]
    )["classificationCode"]
    .nunique()
    .reset_index(name="Classification_Count")
)

print("\nGROUPS WITH MULTIPLE CLASSIFICATION VERSIONS:")
print(
    classification_overlap[
        classification_overlap["Classification_Count"] > 1
    ].head(30).to_string(index=False)
)

print(
    "Total groups with multiple classifications:",
    int((classification_overlap["Classification_Count"] > 1).sum())
)


# ============================================================
# 4. CUSTOMS AND TRANSPORT DIMENSIONS
# ============================================================

section("4. CUSTOMS AND TRANSPORT INVESTIGATION")

distribution(df, "customsCode")
distribution(df, "motCode")
distribution(df, "qtyUnitCode")

for dimension in ["customsCode", "motCode", "qtyUnitCode"]:

    result = (
        df.groupby(
            ["Corix_reporter", "refYear", "flowCode", "cmdCode"],
            dropna=False
        )[dimension]
        .nunique()
        .reset_index(name=f"{dimension}_Count")
    )

    print(f"\nGROUPS WITH MULTIPLE {dimension} VALUES:")

    multiple = result[result[f"{dimension}_Count"] > 1]

    print(f"Number of groups: {len(multiple):,}")
    print(multiple.head(20).to_string(index=False))

    multiple.to_csv(
        REPORT_DIR / f"multiple_{dimension}_groups.csv",
        index=False
    )


# ============================================================
# 5. REFERENCE PERIOD AND FREQUENCY
# ============================================================

section("5. REFERENCE PERIOD INVESTIGATION")

for column in [
    "freqCode",
    "refPeriodId",
    "refMonth",
    "period",
    "Corix_batch"
]:
    distribution(df, column)


# ============================================================
# 6. AGGREGATION DIMENSION COUNTS
# ============================================================

section("6. DIMENSIONAL UNIQUENESS ANALYSIS")

base_keys = [
    "Corix_reporter",
    "refYear",
    "flowCode",
    "cmdCode",
    "partnerCode"
]

extra_dimensions = [
    "partner2Code",
    "classificationCode",
    "customsCode",
    "motCode",
    "qtyUnitCode"
]

grouped = df.groupby(base_keys, dropna=False)

dimension_counts = grouped.size().reset_index(name="Record_Count")

for column in extra_dimensions:
    counts = grouped[column].nunique().reset_index(
        name=f"Unique_{column}_Count"
    )
    dimension_counts = dimension_counts.merge(
        counts,
        on=base_keys,
        how="left"
    )

dimension_counts = dimension_counts.sort_values(
    "Record_Count",
    ascending=False
)

print("\nTOP 30 BASE GROUPS WITH THE MOST RECORDS:")
print(dimension_counts.head(30).to_string(index=False))

dimension_counts.to_csv(
    REPORT_DIR / "base_group_dimension_counts.csv",
    index=False
)


# ============================================================
# 7. CHECK IDENTICAL FULL ROWS
# ============================================================

section("7. EXACT DUPLICATE ROW CHECK")

exact_duplicates = int(df.duplicated(keep=False).sum())

print(f"Rows involved in exact duplicate records: {exact_duplicates:,}")

if exact_duplicates:
    print("\nSample exact duplicates:")
    print(
        df[df.duplicated(keep=False)]
        .head(20)
        .to_string(index=False)
    )


# ============================================================
# 8. VALUE SUMMARIES BY CLASSIFICATION
# ============================================================

section("8. PRIMARY VALUE BY CLASSIFICATION")

classification_values = (
    df.groupby("classificationCode", dropna=False)
    .agg(
        Record_Count=("primaryValue", "size"),
        PrimaryValue_Sum=("primaryValue", "sum"),
        PrimaryValue_Median=("primaryValue", "median")
    )
    .reset_index()
)

print(classification_values.to_string(index=False))

classification_values.to_csv(
    REPORT_DIR / "primary_value_by_classification.csv",
    index=False
)


# ============================================================
# FINAL SUMMARY
# ============================================================

section("INVESTIGATION COMPLETE")

print(f"Records inspected: {len(df):,}")
print(f"Reporting countries: {df['Corix_reporter'].nunique()}")
print(f"Commodity codes: {df['cmdCode'].nunique()}")
print(f"Exact duplicate rows: {exact_duplicates:,}")

print(f"\nReports saved to:")
print(REPORT_DIR)

print("\nNo original data was modified.")
print("=" * 90)
