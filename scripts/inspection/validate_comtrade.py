
# Validate combined UN Comtrade world-total dataset coverage, flags, and duplicate keys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = (
    ROOT / "data" / "processed" / "trade"
    / "comtrade_world_totals_2010_2025.csv"
)

REPORT_DIR = ROOT / "reports" / "comtrade_validation"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_COUNTRIES = [
    "PAK", "IND", "BGD", "NPL", "CHN", "JPN", "IDN", "VNM",
    "THA", "PHL", "SAU", "ARE", "TUR", "IRN", "EGY", "NGA",
    "ZAF", "KEN", "ETH", "DEU", "FRA", "GBR", "ITA", "ESP",
    "USA", "CAN", "BRA", "ARG", "AUS", "MEX"
]

EXPECTED_YEARS = list(range(2010, 2026))

EXPECTED_COMMODITIES = [
    "1001", "1005", "1006", "1201",
    "2709", "2710", "2711"
]

EXPECTED_FLOWS = ["M", "X"]


def main():
    # Load combined Comtrade dataset and run diagnostic coverage checks

    print("=" * 65)
    print("Corix - COMTRADE DATA VALIDATION")
    print("=" * 65)

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Combined dataset not found: {DATA_FILE}"
        )

    df = pd.read_csv(DATA_FILE, low_memory=False)

    print("\n1. BASIC INFORMATION")
    print("-" * 45)
    print("File:", DATA_FILE.name)
    print("Rows:", len(df))
    print("Columns:", len(df.columns))
    print("Memory (MB):", round(df.memory_usage(deep=True).sum() / 1e6, 2))

    print("\n2. COLUMN INFORMATION")
    print("-" * 45)
    print(df.dtypes.to_string())

    # Country coverage
    country_col = (
        "Corix_reporter"
        if "Corix_reporter" in df.columns
        else "reporterISO"
    )

    if country_col not in df.columns:
        raise ValueError("No usable reporter country column found.")

    countries = sorted(
        df[country_col].dropna().astype(str).unique().tolist()
    )

    print("\n3. COUNTRY COVERAGE")
    print("-" * 45)
    print("Countries found:", len(countries))
    print("Countries:", countries)

    missing_countries = sorted(set(EXPECTED_COUNTRIES) - set(countries))
    print("Countries not found:", missing_countries)

    # Year coverage
    if "refYear" in df.columns:
        df["refYear"] = pd.to_numeric(df["refYear"], errors="coerce")
        years = sorted(df["refYear"].dropna().astype(int).unique().tolist())

        print("\n4. YEAR COVERAGE")
        print("-" * 45)
        print("Years found:", years)
        print("Missing years:", sorted(set(EXPECTED_YEARS) - set(years)))

    # Commodity coverage
    if "cmdCode" in df.columns:
        df["cmdCode"] = df["cmdCode"].astype(str).str.replace(
            r"\.0$", "", regex=True
        )

        commodities = sorted(df["cmdCode"].dropna().unique().tolist())

        print("\n5. COMMODITY COVERAGE")
        print("-" * 45)
        print("Commodity codes:", commodities)
        print(
            "Missing commodities:",
            sorted(set(EXPECTED_COMMODITIES) - set(commodities))
        )

    # Trade flows
    if "flowCode" in df.columns:
        flows = sorted(df["flowCode"].dropna().unique().tolist())

        print("\n6. TRADE FLOWS")
        print("-" * 45)
        print("Flows found:", flows)
        print("Missing flows:", sorted(set(EXPECTED_FLOWS) - set(flows)))

    # Record flags
    print("\n7. DATA QUALITY FLAGS")
    print("-" * 45)

    for column in [
        "isReported",
        "isAggregate",
        "isQtyEstimated",
        "isNetWgtEstimated"
    ]:
        if column in df.columns:
            print(f"\n{column}:")
            print(df[column].value_counts(dropna=False).to_string())

    # Missing values
    print("\n8. MISSING VALUE ANALYSIS")
    print("-" * 45)

    missing = pd.DataFrame({
        "missing_count": df.isna().sum(),
        "missing_percent": (
            df.isna().mean() * 100
        ).round(2)
    }).sort_values("missing_percent", ascending=False)

    print(missing.to_string())

    missing.to_csv(REPORT_DIR / "missing_values.csv")

    # Trade values
    print("\n9. TRADE VALUE ANALYSIS")
    print("-" * 45)

    for column in ["primaryValue", "netWgt", "qty"]:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
            print(f"\n{column}:")
            print(df[column].describe().to_string())

    # Potential duplicate check
    print("\n10. DUPLICATE CHECK")
    print("-" * 45)

    key_candidates = [
        "reporterCode",
        "refYear",
        "partnerCode",
        "cmdCode",
        "flowCode",
        "classificationCode",
        "customsCode",
        "motCode"
    ]

    key_columns = [
        column for column in key_candidates
        if column in df.columns
    ]

    if key_columns:
        duplicate_count = df.duplicated(
            subset=key_columns,
            keep=False
        ).sum()

        print("Candidate key:", key_columns)
        print("Rows involved in possible duplicates:", duplicate_count)
    else:
        duplicate_count = 0
        print("No candidate key available.")

    # Country-year coverage matrix
    if "refYear" in df.columns:
        coverage = pd.crosstab(
            df[country_col],
            df["refYear"]
        )

        coverage.to_csv(
            REPORT_DIR / "country_year_coverage.csv"
        )

    # Country, year, commodity, flow coverage
    coverage_columns = [
        country_col, "refYear", "cmdCode", "flowCode"
    ]

    if all(column in df.columns for column in coverage_columns):
        detailed_coverage = (
            df.groupby(coverage_columns, dropna=False)
            .size()
            .reset_index(name="record_count")
        )

        detailed_coverage.to_csv(
            REPORT_DIR / "commodity_flow_coverage.csv",
            index=False
        )

    # Save audit summary
    summary = {
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "countries_found": len(countries),
        "missing_countries": ", ".join(missing_countries),
        "years_found": ", ".join(map(str, years))
        if "refYear" in df.columns else "",
        "candidate_duplicate_rows": int(duplicate_count),
        "missing_cells": int(df.isna().sum().sum())
    }

    pd.DataFrame([summary]).to_csv(
        REPORT_DIR / "validation_summary.csv",
        index=False
    )

    print("\n" + "=" * 65)
    print("VALIDATION COMPLETED")
    print("=" * 65)
    print("Reports saved to:")
    print(REPORT_DIR)


if __name__ == "__main__":
    main()
