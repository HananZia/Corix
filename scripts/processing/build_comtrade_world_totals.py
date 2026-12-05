
from pathlib import Path
import pandas as pd

# ============================================================
# Corix — BUILD CLEAN COMTRADE WORLD-TOTAL DATASET
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INPUT = (
    ROOT / "data" / "processed" / "trade"
    / "comtrade_world_totals_2010_2025.csv"
)

OUTPUT = (
    ROOT / "data" / "processed" / "trade"
    / "comtrade_world_totals_clean_2010_2025.csv"
)

REPORT_DIR = ROOT / "reports" / "comtrade_final_validation"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

COUNTRIES = [
    "PAK", "IND", "BGD", "NPL", "CHN", "JPN", "IDN", "VNM",
    "THA", "PHL", "SAU", "ARE", "TUR", "IRN", "EGY", "NGA",
    "ZAF", "KEN", "ETH", "DEU", "FRA", "GBR", "ITA", "ESP",
    "USA", "CAN", "BRA", "ARG", "AUS", "MEX"
]

YEARS = list(range(2010, 2026))

COMMODITIES = [
    "1001", "1005", "1006", "1201",
    "2709", "2710", "2711"
]

FLOWS = ["M", "X"]

GRAIN = [
    "Corix_reporter",
    "refYear",
    "cmdCode",
    "flowCode"
]


def normalize_code(series):
    result = series.astype("string").str.strip()
    result = result.str.replace(r"\.0$", "", regex=True)
    return result


def main():

    print("=" * 75)
    print("Corix — BUILD CLEAN COMTRADE WORLD TOTALS")
    print("=" * 75)

    if not INPUT.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT}")

    df = pd.read_csv(INPUT, low_memory=False)

    print(f"\nOriginal records: {len(df):,}")

    required = [
        "Corix_reporter", "refYear", "cmdCode", "flowCode",
        "partnerCode", "partner2Code", "customsCode",
        "motCode", "primaryValue", "classificationCode"
    ]

    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # Normalize filtering and grain columns.
    code_columns = [
        "Corix_reporter", "cmdCode", "flowCode",
        "partnerCode", "partner2Code",
        "customsCode", "motCode"
    ]

    for col in code_columns:
        df[col] = normalize_code(df[col])

    df["refYear"] = pd.to_numeric(
        df["refYear"], errors="coerce"
    )

    df["primaryValue"] = pd.to_numeric(
        df["primaryValue"], errors="coerce"
    )

    # Apply the validated candidate world-total filter.
    mask = (
        df["Corix_reporter"].isin(COUNTRIES)
        & df["refYear"].isin(YEARS)
        & df["cmdCode"].isin(COMMODITIES)
        & df["flowCode"].isin(FLOWS)
        & df["partnerCode"].eq("0")
        & df["partner2Code"].eq("0")
        & df["customsCode"].eq("C00")
        & df["motCode"].eq("0")
    )

    clean = df.loc[mask].copy()

    clean["refYear"] = clean["refYear"].astype(int)

    clean = clean.sort_values(GRAIN).reset_index(drop=True)

    print(f"Filtered records: {len(clean):,}")

    # --------------------------------------------------------
    # 1. Validate intended grain
    # --------------------------------------------------------

    duplicate_mask = clean.duplicated(GRAIN, keep=False)

    duplicate_rows = clean.loc[duplicate_mask].copy()

    duplicate_rows.to_csv(
        REPORT_DIR / "duplicate_records.csv",
        index=False
    )

    print(f"Duplicate rows at intended grain: {len(duplicate_rows):,}")

    if len(duplicate_rows) > 0:
        raise ValueError(
            "Duplicate grain keys found. Clean dataset not approved."
        )

    # --------------------------------------------------------
    # 2. Check expected combinations
    # --------------------------------------------------------

    expected = pd.MultiIndex.from_product(
        [COUNTRIES, YEARS, COMMODITIES, FLOWS],
        names=GRAIN
    )

    actual = pd.MultiIndex.from_frame(
        clean[GRAIN].drop_duplicates()
    )

    missing_combinations = expected.difference(actual)

    missing_df = missing_combinations.to_frame(index=False)

    missing_df.to_csv(
        REPORT_DIR / "missing_expected_combinations.csv",
        index=False
    )

    print(f"Expected combinations: {len(expected):,}")
    print(f"Available combinations: {len(actual):,}")
    print(f"Missing combinations: {len(missing_combinations):,}")

    # --------------------------------------------------------
    # 3. Country coverage and exact missing years
    # --------------------------------------------------------

    country_rows = []

    for country in COUNTRIES:

        available = sorted(
            clean.loc[
                clean["Corix_reporter"] == country,
                "refYear"
            ].unique().tolist()
        )

        missing_years = sorted(set(YEARS) - set(available))

        country_rows.append({
            "Country_ISO3": country,
            "Available_Years": len(available),
            "Missing_Years": ", ".join(map(str, missing_years))
                if missing_years else "None",
            "Missing_Year_Count": len(missing_years)
        })

    pd.DataFrame(country_rows).to_csv(
        REPORT_DIR / "country_year_coverage.csv",
        index=False
    )

    # --------------------------------------------------------
    # 4. Commodity and flow coverage
    # --------------------------------------------------------

    commodity_flow = (
        clean.groupby(["cmdCode", "flowCode"])
        .agg(
            Record_Count=("primaryValue", "size"),
            Country_Count=("Corix_reporter", "nunique"),
            Year_Count=("refYear", "nunique"),
            PrimaryValue_Sum=("primaryValue", "sum"),
            Missing_PrimaryValue=("primaryValue", lambda x: x.isna().sum())
        )
        .reset_index()
    )

    commodity_flow.to_csv(
        REPORT_DIR / "commodity_flow_coverage.csv",
        index=False
    )

    # --------------------------------------------------------
    # 5. Classification version distribution
    # --------------------------------------------------------

    classification = (
        clean.groupby("classificationCode")
        .agg(
            Record_Count=("primaryValue", "size"),
            Country_Count=("Corix_reporter", "nunique"),
            Year_Count=("refYear", "nunique")
        )
        .reset_index()
    )

    classification.to_csv(
        REPORT_DIR / "classification_coverage.csv",
        index=False
    )

    # --------------------------------------------------------
    # 6. Missingness in important analytical fields
    # --------------------------------------------------------

    important_fields = [
        "primaryValue",
        "fobvalue",
        "cifvalue",
        "qty",
        "netWgt",
        "grossWgt"
    ]

    missingness = []

    for col in important_fields:

        if col in clean.columns:
            missing_count = int(clean[col].isna().sum())

            missingness.append({
                "Column": col,
                "Missing_Count": missing_count,
                "Missing_Percent": round(
                    missing_count / len(clean) * 100, 2
                ) if len(clean) else 0
            })

    pd.DataFrame(missingness).to_csv(
        REPORT_DIR / "field_missingness.csv",
        index=False
    )

    # --------------------------------------------------------
    # 7. Save clean dataset
    # --------------------------------------------------------

    clean.to_csv(OUTPUT, index=False)

    summary = pd.DataFrame([{
        "Original_Records": len(df),
        "Clean_Records": len(clean),
        "Countries": clean["Corix_reporter"].nunique(),
        "First_Year": clean["refYear"].min(),
        "Last_Year": clean["refYear"].max(),
        "Commodity_Count": clean["cmdCode"].nunique(),
        "Flow_Count": clean["flowCode"].nunique(),
        "Unique_Grain_Keys": clean[GRAIN].drop_duplicates().shape[0],
        "Duplicate_Rows": len(duplicate_rows),
        "Expected_Combinations": len(expected),
        "Available_Combinations": len(actual),
        "Missing_Combinations": len(missing_combinations),
        "PrimaryValue_Missing": int(clean["primaryValue"].isna().sum())
    }])

    summary.to_csv(
        REPORT_DIR / "final_validation_summary.csv",
        index=False
    )

    print("\n" + "=" * 75)
    print("FINAL VALIDATION")
    print("=" * 75)

    print(summary.to_string(index=False))

    print("\nClean dataset saved:")
    print(OUTPUT)

    print("\nValidation reports saved:")
    print(REPORT_DIR)

    print("\nOriginal dataset was not modified.")
    print("=" * 75)


if __name__ == "__main__":
    main()
