
from pathlib import Path
import ast
import pandas as pd

# Process raw World Bank indicator CSVs into country-year datasets and validation reports
ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "world_bank"

OUTPUT_DIRS = {
    "water_stress": ROOT / "data" / "processed" / "water",
    "average_precipitation": ROOT / "data" / "processed" / "climate",
    "economy": ROOT / "data" / "processed" / "economy",
}

REPORT_DIR = ROOT / "reports" / "world_bank_validation"

START_YEAR = 2010
END_YEAR = 2025

COUNTRIES = {
    "PAK", "IND", "BGD", "NPL", "CHN", "JPN", "IDN",
    "VNM", "THA", "PHL", "SAU", "ARE", "TUR", "IRN",
    "EGY", "NGA", "ZAF", "KEN", "ETH", "DEU", "FRA",
    "GBR", "ITA", "ESP", "USA", "CAN", "BRA", "ARG",
    "AUS", "MEX"
}

FILES = {
    "water_stress": "water_stress.csv",
    "average_precipitation": "average_precipitation.csv",
    "gdp_current_usd": "gdp_current_usd.csv",
    "inflation": "inflation.csv",
    "population": "population.csv",
}

# Parse serialized country dict strings into plain country names
def clean_country_name(value):
    if pd.isna(value):
        return None

    if isinstance(value, str):
        try:
            parsed = ast.literal_eval(value)
            if isinstance(parsed, dict):
                return parsed.get("value", value)
        except (ValueError, SyntaxError):
            pass

    return str(value)


def load_indicator(indicator, filename):
    # Read one raw indicator CSV and validate required columns and uniqueness
    path = RAW_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"Missing raw file: {path}")

    df = pd.read_csv(path, low_memory=False)

    required = {"country_name", "iso3", "year", indicator}
    missing_columns = required - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"{filename} is missing columns: {missing_columns}"
        )

    df["country_name"] = df["country_name"].apply(clean_country_name)
    df["iso3"] = df["iso3"].astype(str).str.strip().str.upper()
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df[indicator] = pd.to_numeric(df[indicator], errors="coerce")

    df = df[
        df["iso3"].isin(COUNTRIES)
        & df["year"].between(START_YEAR, END_YEAR)
    ].copy()

    df["year"] = df["year"].astype(int)

    duplicate_count = df.duplicated(
        subset=["iso3", "year"]
    ).sum()

    if duplicate_count:
        raise ValueError(
            f"{filename}: {duplicate_count} duplicate country-year keys"
        )

    return df[["country_name", "iso3", "year", indicator]]


def main():
    # Process each World Bank indicator and build wide and long country-year outputs
    print("=" * 75)
    print("NEXUS360 — WORLD BANK PROCESSING")
    print("=" * 75)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    for folder in OUTPUT_DIRS.values():
        folder.mkdir(parents=True, exist_ok=True)

    datasets = {}

    # Load and save individual processed datasets
    for indicator, filename in FILES.items():
        df = load_indicator(indicator, filename)
        datasets[indicator] = df

        if indicator == "water_stress":
            output_dir = OUTPUT_DIRS["water_stress"]
        elif indicator == "average_precipitation":
            output_dir = OUTPUT_DIRS["average_precipitation"]
        else:
            output_dir = OUTPUT_DIRS["economy"]

        output_path = output_dir / f"{indicator}_2010_2025.csv"
        df.to_csv(output_path, index=False)

        print(f"\n{indicator}")
        print(f"Records: {len(df):,}")
        print(f"Countries: {df['iso3'].nunique()}")
        print(f"Years: {df['year'].min()}–{df['year'].max()}")
        print(f"Missing values: {df[indicator].isna().sum():,}")
        print(f"Saved: {output_path}")

    # Country coverage report
    coverage_rows = []

    for indicator, df in datasets.items():
        present = set(df["iso3"].unique())

        for country in sorted(COUNTRIES):
            subset = df[df["iso3"] == country]

            coverage_rows.append({
                "Indicator": indicator,
                "ISO3": country,
                "Records": len(subset),
                "Available_Years": subset["year"].nunique(),
                "First_Year": (
                    subset["year"].min() if len(subset) else None
                ),
                "Last_Year": (
                    subset["year"].max() if len(subset) else None
                ),
                "Missing_Values": subset[indicator].isna().sum(),
                "Country_Absent": country not in present,
            })

    coverage = pd.DataFrame(coverage_rows)
    coverage.to_csv(
        REPORT_DIR / "country_coverage.csv",
        index=False
    )

    # Missing-value summary
    missing_rows = []

    for indicator, df in datasets.items():
        missing = df[indicator].isna().sum()
        total = len(df)

        missing_rows.append({
            "Indicator": indicator,
            "Total_Records": total,
            "Available_Values": total - missing,
            "Missing_Values": missing,
            "Missing_Percent": (
                round(missing / total * 100, 2) if total else 0
            ),
        })

    missing_summary = pd.DataFrame(missing_rows)
    missing_summary.to_csv(
        REPORT_DIR / "missing_values_summary.csv",
        index=False
    )

    # Merge all indicators at country-year grain
    merged = None

    for indicator, df in datasets.items():
        if merged is None:
            merged = df.copy()
        else:
            merged = merged.merge(
                df[["iso3", "year", indicator]],
                on=["iso3", "year"],
                how="outer",
                validate="one_to_one"
            )

    # Consolidate country names after merging
    name_columns = [
        col for col in merged.columns if col == "country_name"
    ]

    merged = merged.sort_values(
        ["iso3", "year"]
    ).reset_index(drop=True)

    merged = merged.rename(columns={
        "iso3": "ISO3",
        "year": "Year",
        "country_name": "Country"
    })

    merged_path = (
        ROOT / "data" / "processed"
        / "world_bank_country_year_2010_2025.csv"
    )

    merged_path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(merged_path, index=False)

    # Long-format dataset for flexible analysis
    value_columns = list(FILES.keys())

    long_df = merged.melt(
        id_vars=["Country", "ISO3", "Year"],
        value_vars=value_columns,
        var_name="Indicator",
        value_name="Value"
    )

    long_df.to_csv(
        ROOT / "data" / "processed"
        / "world_bank_long_2010_2025.csv",
        index=False
    )

    # Duplicate audit
    duplicate_report = merged[
        merged.duplicated(["ISO3", "Year"], keep=False)
    ]

    duplicate_report.to_csv(
        REPORT_DIR / "duplicate_records.csv",
        index=False
    )

    print("\n" + "=" * 75)
    print("WORLD BANK PROCESSING SUMMARY")
    print("=" * 75)
    print(f"Integrated records: {len(merged):,}")
    print(f"Countries represented: {merged['ISO3'].nunique()}")
    print(f"Year range: {merged['Year'].min()}–{merged['Year'].max()}")
    print(f"Duplicate country-year keys: {len(duplicate_report)}")

    print("\nMissing countries by indicator:")
    for indicator, df in datasets.items():
        missing = sorted(COUNTRIES - set(df["iso3"].unique()))
        print(f"{indicator}: {missing if missing else 'None'}")

    print("\nMissing-value summary:")
    print(missing_summary.to_string(index=False))

    print("\nIntegrated dataset:")
    print(merged_path)

    print("\nAll processing reports saved.")
    print("=" * 75)


if __name__ == "__main__":
    main()
