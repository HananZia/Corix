
from pathlib import Path
import pandas as pd

# ============================================================
# Corix — COMTRADE AGGREGATION AUDIT
# Purpose:
# Test candidate filters for world-total trade records.
# Original data is read-only; no source data is modified.
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "trade"
    / "comtrade_world_totals_2010_2025.csv"
)

REPORT_DIR = (
    PROJECT_ROOT
    / "reports"
    / "comtrade_aggregation_audit"
)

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
    """Normalize codes without changing their meaning."""
    result = series.astype("string").str.strip()
    result = result.str.replace(r"\.0$", "", regex=True)
    result = result.replace(
        {"<NA>": pd.NA, "nan": pd.NA, "None": pd.NA}
    )
    return result


def print_section(title):
    print("\n" + "=" * 75)
    print(title)
    print("=" * 75)


def evaluate_candidate(name, mask, df):
    """Calculate coverage and grain metrics for a candidate filter."""

    subset = df.loc[mask].copy()

    if subset.empty:
        return {
            "Candidate": name,
            "Records": 0,
            "Countries": 0,
            "Years": 0,
            "Commodities": 0,
            "Flows": 0,
            "Unique_Grain_Keys": 0,
            "Duplicate_Grain_Groups": 0,
            "Rows_In_Duplicate_Groups": 0,
            "PrimaryValue_Sum": 0,
            "Missing_Expected_Combinations": 6720,
        }

    duplicate_mask = subset.duplicated(
        subset=GRAIN,
        keep=False
    )

    unique_keys = subset[GRAIN].drop_duplicates().shape[0]

    expected = pd.MultiIndex.from_product(
        [COUNTRIES, [str(y) for y in YEARS], COMMODITIES, FLOWS],
        names=GRAIN
    )

    actual = pd.MultiIndex.from_frame(
        subset[GRAIN].drop_duplicates()
    )

    missing_count = len(expected.difference(actual))

    return {
        "Candidate": name,
        "Records": len(subset),
        "Countries": subset["Corix_reporter"].nunique(),
        "Years": subset["refYear"].nunique(),
        "Commodities": subset["cmdCode"].nunique(),
        "Flows": subset["flowCode"].nunique(),
        "Unique_Grain_Keys": unique_keys,
        "Duplicate_Grain_Groups": (
            subset.loc[duplicate_mask, GRAIN]
            .drop_duplicates()
            .shape[0]
        ),
        "Rows_In_Duplicate_Groups": int(duplicate_mask.sum()),
        "PrimaryValue_Sum": subset["primaryValue"].sum(),
        "Missing_Expected_Combinations": missing_count,
    }


def main():

    print_section("Corix — COMTRADE AGGREGATION AUDIT")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input dataset not found: {INPUT_FILE}"
        )

    print(f"Input: {INPUT_FILE}")
    print(f"Reports: {REPORT_DIR}")

    df = pd.read_csv(
        INPUT_FILE,
        low_memory=False
    )

    print(f"\nOriginal records: {len(df):,}")
    print(f"Original columns: {len(df.columns)}")

    required_columns = [
        "Corix_reporter",
        "refYear",
        "cmdCode",
        "flowCode",
        "partnerCode",
        "partner2Code",
        "customsCode",
        "motCode",
        "qtyUnitCode",
        "classificationCode",
        "primaryValue",
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required columns are missing: {missing_columns}"
        )

    # Normalize the fields used for filtering and grouping.
    code_columns = [
        "Corix_reporter",
        "refYear",
        "cmdCode",
        "flowCode",
        "partnerCode",
        "partner2Code",
        "customsCode",
        "motCode",
        "qtyUnitCode",
        "classificationCode",
    ]

    for col in code_columns:
        df[col] = normalize_code(df[col])

    df["primaryValue"] = pd.to_numeric(
        df["primaryValue"],
        errors="coerce"
    )

    # Restrict the audit to the project's intended scope.
    scope_mask = (
        df["Corix_reporter"].isin(COUNTRIES)
        & df["refYear"].isin([str(y) for y in YEARS])
        & df["cmdCode"].isin(COMMODITIES)
        & df["flowCode"].isin(FLOWS)
    )

    scoped = df.loc[scope_mask].copy()

    print(f"Records within project scope: {len(scoped):,}")
    print(
        f"Records outside project scope: "
        f"{len(df) - len(scoped):,}"
    )

    # --------------------------------------------------------
    # 1. Candidate filter definitions
    # --------------------------------------------------------

    partner_world = scoped["partnerCode"].eq("0")
    partner2_world = scoped["partner2Code"].eq("0")
    customs_total = scoped["customsCode"].eq("C00")
    transport_total = scoped["motCode"].eq("0")

    candidates = {
        "01_partnerCode_0": partner_world,

        "02_partner2Code_0": partner2_world,

        "03_customsCode_C00": customs_total,

        "04_motCode_0": transport_total,

        "05_partner0_partner2_0": (
            partner_world & partner2_world
        ),

        "06_partner0_customs_C00": (
            partner_world & customs_total
        ),

        "07_partner0_mot_0": (
            partner_world & transport_total
        ),

        "08_partner0_partner2_0_customs_C00": (
            partner_world
            & partner2_world
            & customs_total
        ),

        "09_all_four_conditions": (
            partner_world
            & partner2_world
            & customs_total
            & transport_total
        ),
    }

    # --------------------------------------------------------
    # 2. Evaluate each candidate
    # --------------------------------------------------------

    print_section("1. CANDIDATE FILTER COMPARISON")

    results = []

    for name, mask in candidates.items():
        result = evaluate_candidate(name, mask, scoped)
        results.append(result)

        print(f"\n{name}")
        print(f"  Records: {result['Records']:,}")
        print(f"  Countries: {result['Countries']}")
        print(f"  Unique grain keys: {result['Unique_Grain_Keys']:,}")
        print(
            f"  Duplicate grain groups: "
            f"{result['Duplicate_Grain_Groups']:,}"
        )
        print(
            f"  Missing expected combinations: "
            f"{result['Missing_Expected_Combinations']:,}"
        )

    comparison = pd.DataFrame(results)

    comparison.to_csv(
        REPORT_DIR / "candidate_filter_comparison.csv",
        index=False
    )

    # --------------------------------------------------------
    # 3. Dimension distributions
    # --------------------------------------------------------

    print_section("2. DIMENSION VALUE DISTRIBUTIONS")

    dimensions = [
        "partnerCode",
        "partner2Code",
        "customsCode",
        "motCode",
        "qtyUnitCode",
        "classificationCode",
    ]

    distribution_frames = []

    for col in dimensions:

        counts = (
            scoped[col]
            .value_counts(dropna=False)
            .rename_axis("Dimension_Value")
            .reset_index(name="Record_Count")
        )

        counts.insert(0, "Dimension", col)
        distribution_frames.append(counts)

        print(f"\n{col}:")
        print(counts.head(15).to_string(index=False))

    distributions = pd.concat(
        distribution_frames,
        ignore_index=True
    )

    distributions.to_csv(
        REPORT_DIR / "dimension_distributions.csv",
        index=False
    )

    # --------------------------------------------------------
    # 4. Detailed grain and duplicate investigation
    # --------------------------------------------------------

    print_section("3. DETAILED DUPLICATE INVESTIGATION")

    final_mask = candidates["09_all_four_conditions"]
    candidate = scoped.loc[final_mask].copy()

    if not candidate.empty:

        duplicate_rows = candidate.loc[
            candidate.duplicated(subset=GRAIN, keep=False)
        ].sort_values(GRAIN)

        duplicate_rows.to_csv(
            REPORT_DIR / "candidate_duplicate_records.csv",
            index=False
        )

        duplicate_groups = (
            duplicate_rows
            .groupby(GRAIN, dropna=False)
            .agg(
                Record_Count=("primaryValue", "size"),
                PrimaryValue_Sum=("primaryValue", "sum"),
                Classification_Count=(
                    "classificationCode", "nunique"
                ),
                Customs_Count=("customsCode", "nunique"),
                Transport_Count=("motCode", "nunique"),
                Partner2_Count=("partner2Code", "nunique"),
                Quantity_Unit_Count=("qtyUnitCode", "nunique"),
            )
            .reset_index()
        )

        duplicate_groups.to_csv(
            REPORT_DIR / "candidate_duplicate_groups.csv",
            index=False
        )

        print(f"Candidate records: {len(candidate):,}")
        print(f"Duplicate rows: {len(duplicate_rows):,}")
        print(f"Duplicate groups: {len(duplicate_groups):,}")

    else:
        print("The all-four-conditions candidate returned zero records.")

    # --------------------------------------------------------
    # 5. Country-year coverage for each candidate
    # --------------------------------------------------------

    print_section("4. COUNTRY-YEAR COVERAGE")

    coverage_frames = []

    for name, mask in candidates.items():

        subset = scoped.loc[mask]

        coverage = (
            subset.groupby("Corix_reporter")["refYear"]
            .nunique()
            .reindex(COUNTRIES, fill_value=0)
            .rename("Available_Years")
            .reset_index()
        )

        coverage["Candidate"] = name
        coverage["Missing_Year_Count"] = (
            len(YEARS) - coverage["Available_Years"]
        )

        coverage_frames.append(coverage)

    coverage_report = pd.concat(
        coverage_frames,
        ignore_index=True
    )

    coverage_report.to_csv(
        REPORT_DIR / "candidate_country_year_coverage.csv",
        index=False
    )

    # --------------------------------------------------------
    # 6. Missing expected combinations for all-four candidate
    # --------------------------------------------------------

    print_section("5. MISSING EXPECTED COMBINATIONS")

    expected = pd.MultiIndex.from_product(
        [COUNTRIES, [str(y) for y in YEARS], COMMODITIES, FLOWS],
        names=GRAIN
    )

    if not candidate.empty:
        actual = pd.MultiIndex.from_frame(
            candidate[GRAIN].drop_duplicates()
        )
    else:
        actual = pd.MultiIndex.from_tuples(
            [],
            names=GRAIN
        )

    missing_combinations = expected.difference(actual)

    missing_report = missing_combinations.to_frame(
        index=False
    )

    missing_report.to_csv(
        REPORT_DIR / "candidate_missing_combinations.csv",
        index=False
    )

    print(
        f"Expected combinations: {len(expected):,}"
    )
    print(
        f"Available combinations: "
        f"{len(actual.intersection(expected)):,}"
    )
    print(
        f"Missing combinations: {len(missing_combinations):,}"
    )

    # --------------------------------------------------------
    # 7. Commodity and flow coverage
    # --------------------------------------------------------

    print_section("6. COMMODITY AND FLOW COVERAGE")

    if not candidate.empty:

        commodity_flow = (
            candidate.groupby(
                ["cmdCode", "flowCode"],
                dropna=False
            )
            .agg(
                Record_Count=("primaryValue", "size"),
                Country_Count=("Corix_reporter", "nunique"),
                Year_Count=("refYear", "nunique"),
                PrimaryValue_Sum=("primaryValue", "sum"),
            )
            .reset_index()
        )

    else:
        commodity_flow = pd.DataFrame(
            columns=[
                "cmdCode",
                "flowCode",
                "Record_Count",
                "Country_Count",
                "Year_Count",
                "PrimaryValue_Sum",
            ]
        )

    commodity_flow.to_csv(
        REPORT_DIR / "candidate_commodity_flow_coverage.csv",
        index=False
    )

    print(commodity_flow.to_string(index=False))

    # --------------------------------------------------------
    # 8. Final summary
    # --------------------------------------------------------

    print_section("7. AUDIT SUMMARY")

    print("Candidate comparison:")
    print(
        comparison[
            [
                "Candidate",
                "Records",
                "Unique_Grain_Keys",
                "Duplicate_Grain_Groups",
                "Missing_Expected_Combinations",
            ]
        ].to_string(index=False)
    )

    print("\nReports saved to:")
    print(REPORT_DIR)

    print("\nOriginal dataset was not modified.")
    print("No aggregation filter has been approved automatically.")

    print_section("AUDIT COMPLETE")


if __name__ == "__main__":
    main()
