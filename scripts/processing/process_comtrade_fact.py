
from pathlib import Path
import pandas as pd

# ============================================================
# CORIX — PROCESS COMTRADE FACT TABLE
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "data" / "processed" / "trade"
    / "comtrade_world_totals_clean_2010_2025.csv"
)

OUTPUT_DIR = ROOT / "data" / "processed" / "trade"
REPORT_DIR = ROOT / "reports" / "comtrade_fact_validation"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

YEARS = list(range(2010, 2026))

COUNTRIES = [
    "PAK", "IND", "BGD", "NPL", "CHN", "JPN", "IDN", "VNM",
    "THA", "PHL", "SAU", "ARE", "TUR", "IRN", "EGY", "NGA",
    "ZAF", "KEN", "ETH", "DEU", "FRA", "GBR", "ITA", "ESP",
    "USA", "CAN", "BRA", "ARG", "AUS", "MEX"
]

COMMODITIES = {
    "1001": "Wheat and meslin",
    "1005": "Maize",
    "1006": "Rice",
    "1201": "Soybeans",
    "2709": "Crude petroleum oils",
    "2710": "Refined petroleum products",
    "2711": "Petroleum gases"
}

FLOW_NAMES = {
    "M": "Imports",
    "X": "Exports"
}

# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 75)
    print("CORIX — BUILD FACT_TRADE")
    print("=" * 75)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    df = pd.read_csv(
        INPUT_FILE,
        dtype={
            "classificationCode": str,
            "Corix_reporter": str,
            "flowCode": str
        }
    )

    original_count = len(df)

    print(f"\nInput records: {original_count:,}")

    # --------------------------------------------------------
    # 1. Standardize key fields
    # --------------------------------------------------------

    df["Country_ISO3"] = (
        df["Corix_reporter"].astype(str).str.strip().str.upper()
    )

    df["Year"] = pd.to_numeric(
        df["refYear"], errors="coerce"
    ).astype("Int64")

    df["Commodity_Code"] = (
        df["cmdCode"]
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.zfill(4)
    )

    df["Flow_Code"] = (
        df["flowCode"].astype(str).str.strip().str.upper()
    )

    df["Classification_Code"] = (
        df["classificationCode"].astype(str).str.strip()
    )

    df["Commodity"] = df["Commodity_Code"].map(COMMODITIES)

    df["Flow"] = df["Flow_Code"].map(FLOW_NAMES)

    # --------------------------------------------------------
    # 2. Validate required fields
    # --------------------------------------------------------

    required_columns = [
        "Country_ISO3",
        "Year",
        "Commodity_Code",
        "Flow_Code",
        "Classification_Code",
        "Commodity",
        "Flow",
        "primaryValue"
    ]

    invalid_rows = df[
        df[required_columns].isna().any(axis=1)
    ].copy()

    invalid_rows.to_csv(
        REPORT_DIR / "invalid_required_records.csv",
        index=False
    )

    if len(invalid_rows) > 0:
        raise ValueError(
            f"{len(invalid_rows)} records have missing required fields. "
            "Review invalid_required_records.csv."
        )

    # --------------------------------------------------------
    # 3. Validate allowed project dimensions
    # --------------------------------------------------------

    unexpected_countries = sorted(
        set(df["Country_ISO3"]) - set(COUNTRIES)
    )

    unexpected_commodities = sorted(
        set(df["Commodity_Code"]) - set(COMMODITIES)
    )

    unexpected_flows = sorted(
        set(df["Flow_Code"]) - set(FLOW_NAMES)
    )

    if unexpected_countries:
        raise ValueError(
            f"Unexpected countries: {unexpected_countries}"
        )

    if unexpected_commodities:
        raise ValueError(
            f"Unexpected commodities: {unexpected_commodities}"
        )

    if unexpected_flows:
        raise ValueError(
            f"Unexpected flows: {unexpected_flows}"
        )

    # --------------------------------------------------------
    # 4. Define Fact_Trade columns
    # --------------------------------------------------------

    fact = pd.DataFrame({

        "Country_ISO3": df["Country_ISO3"],

        "Year": df["Year"].astype(int),

        "Commodity_Code": df["Commodity_Code"],

        "Commodity": df["Commodity"],

        "Flow_Code": df["Flow_Code"],

        "Flow": df["Flow"],

        # Preserve original HS revision
        "Classification_Code": df["Classification_Code"],

        # Main trade value
        "Trade_Value_USD": pd.to_numeric(
            df["primaryValue"], errors="coerce"
        ),

        # Additional source measures
        "FOB_Value_USD": pd.to_numeric(
            df["fobvalue"], errors="coerce"
        ),

        "CIF_Value_USD": pd.to_numeric(
            df["cifvalue"], errors="coerce"
        ),

        "Quantity": pd.to_numeric(
            df["qty"], errors="coerce"
        ),

        "Quantity_Unit_Code": df["qtyUnitCode"],

        "Quantity_Unit": df["qtyUnitAbbr"],

        "Net_Weight_KG": pd.to_numeric(
            df["netWgt"], errors="coerce"
        ),

        "Gross_Weight_KG": pd.to_numeric(
            df["grossWgt"], errors="coerce"
        ),

        "Is_Original_Classification": df[
            "isOriginalClassification"
        ],

        "Is_Reported": df["isReported"],

        "Is_Aggregate": df["isAggregate"],

        "Is_Quantity_Estimated": df["isQtyEstimated"],

        "Is_Net_Weight_Estimated": df["isNetWgtEstimated"],

        "Is_Gross_Weight_Estimated": df["isGrossWgtEstimated"],

    })

    # --------------------------------------------------------
    # 5. Validate intended grain
    # --------------------------------------------------------

    grain = [
        "Country_ISO3",
        "Year",
        "Commodity_Code",
        "Flow_Code"
    ]

    duplicate_mask = fact.duplicated(
        subset=grain,
        keep=False
    )

    duplicates = fact[duplicate_mask].copy()

    duplicates.to_csv(
        REPORT_DIR / "duplicate_fact_trade_records.csv",
        index=False
    )

    if len(duplicates) > 0:
        raise ValueError(
            f"Duplicate grain records found: {len(duplicates)}. "
            "Fact_Trade was not saved."
        )

    # --------------------------------------------------------
    # 6. Build commodity dimension
    # --------------------------------------------------------

    dim_commodity = pd.DataFrame([
        {
            "Commodity_Code": code,
            "Commodity": name
        }
        for code, name in COMMODITIES.items()
    ])

    dim_commodity.to_csv(
        OUTPUT_DIR / "Dim_Commodity.csv",
        index=False
    )

    # --------------------------------------------------------
    # 7. Build trade flow dimension
    # --------------------------------------------------------

    dim_flow = pd.DataFrame([
        {
            "Flow_Code": code,
            "Flow": name
        }
        for code, name in FLOW_NAMES.items()
    ])

    dim_flow.to_csv(
        OUTPUT_DIR / "Dim_Trade_Flow.csv",
        index=False
    )

    # --------------------------------------------------------
    # 8. Country-year coverage
    # --------------------------------------------------------

    country_year = (
        fact.groupby(["Country_ISO3", "Year"])
        .size()
        .reset_index(name="Trade_Record_Count")
    )

    expected_country_year = pd.MultiIndex.from_product(
        [COUNTRIES, YEARS],
        names=["Country_ISO3", "Year"]
    ).to_frame(index=False)

    country_year = expected_country_year.merge(
        country_year,
        on=["Country_ISO3", "Year"],
        how="left"
    )

    country_year["Trade_Record_Count"] = (
        country_year["Trade_Record_Count"].astype("Int64")
    )

    country_year["Has_Trade_Records"] = (
        country_year["Trade_Record_Count"].notna()
    )

    country_year.to_csv(
        REPORT_DIR / "country_year_coverage.csv",
        index=False
    )

    # --------------------------------------------------------
    # 9. Commodity-flow coverage
    # --------------------------------------------------------

    commodity_flow = (
        fact.groupby(["Commodity_Code", "Flow_Code"])
        .agg(
            Record_Count=("Trade_Value_USD", "size"),
            Countries=("Country_ISO3", "nunique"),
            First_Year=("Year", "min"),
            Last_Year=("Year", "max"),
            Total_Trade_Value_USD=("Trade_Value_USD", "sum")
        )
        .reset_index()
    )

    commodity_flow.to_csv(
        REPORT_DIR / "commodity_flow_coverage.csv",
        index=False
    )

    # --------------------------------------------------------
    # 10. Generate missing expected combinations
    # --------------------------------------------------------

    expected = pd.MultiIndex.from_product(
        [
            COUNTRIES,
            YEARS,
            list(COMMODITIES.keys()),
            list(FLOW_NAMES.keys())
        ],
        names=grain
    ).to_frame(index=False)

    available = fact[grain].drop_duplicates()

    missing = expected.merge(
        available,
        on=grain,
        how="left",
        indicator=True
    )

    missing = missing[
        missing["_merge"] == "left_only"
    ].drop(columns=["_merge"])

    missing.to_csv(
        REPORT_DIR / "missing_expected_combinations.csv",
        index=False
    )

    # --------------------------------------------------------
    # 11. Classification coverage
    # --------------------------------------------------------

    classification_coverage = (
        fact.groupby(
            ["Classification_Code", "Commodity_Code"]
        )
        .agg(
            Records=("Trade_Value_USD", "size"),
            Countries=("Country_ISO3", "nunique"),
            First_Year=("Year", "min"),
            Last_Year=("Year", "max")
        )
        .reset_index()
    )

    classification_coverage.to_csv(
        REPORT_DIR / "classification_coverage.csv",
        index=False
    )

    # --------------------------------------------------------
    # 12. Missing value audit
    # --------------------------------------------------------

    value_columns = [
        "Trade_Value_USD",
        "FOB_Value_USD",
        "CIF_Value_USD",
        "Quantity",
        "Net_Weight_KG",
        "Gross_Weight_KG"
    ]

    missingness = pd.DataFrame([
        {
            "Column": column,
            "Missing_Records": int(fact[column].isna().sum()),
            "Missing_Percent": round(
                fact[column].isna().mean() * 100, 2
            )
        }
        for column in value_columns
    ])

    missingness.to_csv(
        REPORT_DIR / "measure_missingness.csv",
        index=False
    )

    # --------------------------------------------------------
    # 13. Save Fact_Trade
    # --------------------------------------------------------

    output_file = OUTPUT_DIR / "Fact_Trade.csv"

    fact.to_csv(output_file, index=False)

    # --------------------------------------------------------
    # 14. Final validation summary
    # --------------------------------------------------------

    summary = pd.DataFrame([{
        "Input_Records": original_count,
        "Fact_Trade_Records": len(fact),
        "Countries": fact["Country_ISO3"].nunique(),
        "First_Year": fact["Year"].min(),
        "Last_Year": fact["Year"].max(),
        "Commodities": fact["Commodity_Code"].nunique(),
        "Trade_Flows": fact["Flow_Code"].nunique(),
        "HS_Classifications": fact["Classification_Code"].nunique(),
        "Unique_Grain_Keys": fact[grain].drop_duplicates().shape[0],
        "Duplicate_Records": len(duplicates),
        "Expected_Combinations": len(expected),
        "Available_Combinations": len(available),
        "Missing_Combinations": len(missing),
        "Missing_Primary_Values": int(
            fact["Trade_Value_USD"].isna().sum()
        ),
        "Fact_Table_Saved": True
    }])

    summary.to_csv(
        REPORT_DIR / "fact_trade_validation_summary.csv",
        index=False
    )

    # --------------------------------------------------------
    # 15. Console report
    # --------------------------------------------------------

    print("\n" + "=" * 75)
    print("FACT_TRADE VALIDATION")
    print("=" * 75)

    print(summary.to_string(index=False))

    print("\nCommodity dimension:")
    print(dim_commodity.to_string(index=False))

    print("\nTrade flow dimension:")
    print(dim_flow.to_string(index=False))

    print("\nMissing measure values:")
    print(missingness.to_string(index=False))

    print("\nFact table saved:")
    print(output_file)

    print("\nValidation reports saved:")
    print(REPORT_DIR)

    print("\nOriginal clean Comtrade dataset was NOT modified.")

    print("=" * 75)
    print("FACT_TRADE PROCESSING COMPLETED")
    print("=" * 75)


if __name__ == "__main__":
    main()
