
from pathlib import Path
import re
import pandas as pd

# ============================================================
# Corix — BUILD INTEGRATED DATA MODEL
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data" / "processed"
MODEL_DIR = DATA / "model"
REPORT_DIR = ROOT / "reports" / "integrated_model_validation"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

YEARS = list(range(2010, 2026))

# FAOSTAT uses UN M49 country identifiers.
M49_TO_ISO3 = {
    586: "PAK",
    356: "IND",
    50: "BGD",
    524: "NPL",
    156: "CHN",  # Standard M49 code; FAOSTAT 159 aggregate is excluded from CHN join
    392: "JPN",
    360: "IDN",
    704: "VNM",
    764: "THA",
    608: "PHL",
    682: "SAU",
    784: "ARE",
    792: "TUR",
    364: "IRN",
    818: "EGY",
    566: "NGA",
    710: "ZAF",
    404: "KEN",
    231: "ETH",
    276: "DEU",
    250: "FRA",
    826: "GBR",
    380: "ITA",
    724: "ESP",
    840: "USA",
    124: "CAN",
    76: "BRA",
    32: "ARG",
    36: "AUS",
    484: "MEX",
}

COMMODITIES = {
    "1001": "Wheat",
    "1005": "Maize",
    "1006": "Rice",
    "1201": "Soybeans",
    "2709": "Crude_Petroleum",
    "2710": "Refined_Petroleum",
    "2711": "Petroleum_Gases"
}


def read_csv(path):
    if not path.exists():
        raise FileNotFoundError(f"Required file missing: {path}")
    return pd.read_csv(path)


def slug(value):
    value = str(value).strip()
    value = re.sub(r"[^A-Za-z0-9]+", "_", value)
    return value.strip("_")


def validate_unique(df, columns, name):
    duplicates = df[df.duplicated(columns, keep=False)]

    if not duplicates.empty:
        duplicates.to_csv(
            REPORT_DIR / f"{name}_duplicates.csv",
            index=False
        )
        raise ValueError(
            f"{name}: {len(duplicates)} duplicate rows "
            f"at grain {columns}"
        )


def main():

    print("=" * 78)
    print("Corix — BUILD INTEGRATED DATA MODEL")
    print("=" * 78)

    # --------------------------------------------------------
    # 1. Load validated processed datasets
    # --------------------------------------------------------

    print("\n1. Loading processed datasets...")

    food = read_csv(
        DATA / "food" / "faostat_crop_production_2010_2024.csv"
    )

    energy = read_csv(
        DATA / "energy" / "ember_electricity_2010_2025.csv"
    )

    wb = read_csv(
        DATA / "world_bank_country_year_2010_2025.csv"
    )

    trade = read_csv(
        DATA / "trade" / "Fact_Trade.csv"
    )

    print(f"Food records: {len(food):,}")
    print(f"Energy records: {len(energy):,}")
    print(f"World Bank records: {len(wb):,}")
    print(f"Trade records: {len(trade):,}")

    # --------------------------------------------------------
    # 2. Validate source grains
    # --------------------------------------------------------

    print("\n2. Validating source grains...")

    validate_unique(
        food,
        ["Country_M49", "Year", "Crop_Code", "Indicator_Code"],
        "food_source"
    )

    validate_unique(
        energy,
        ["Country_ISO3", "Year", "Electricity_Source"],
        "energy_source"
    )

    validate_unique(
        wb,
        ["ISO3", "Year"],
        "world_bank_source"
    )

    validate_unique(
        trade,
        ["Country_ISO3", "Year", "Commodity_Code", "Flow_Code"],
        "trade_source"
    )

    # --------------------------------------------------------
    # 3. Build country-year base from World Bank
    # --------------------------------------------------------

    print("\n3. Building country-year base...")

    wb["ISO3"] = wb["ISO3"].astype(str).str.upper().str.strip()
    wb["Year"] = pd.to_numeric(wb["Year"]).astype(int)

    base = wb.rename(columns={
        "ISO3": "Country_ISO3",
        "Country": "Country_Name"
    }).copy()

    expected_countries = set(M49_TO_ISO3.values())

    actual_countries = set(base["Country_ISO3"])

    if actual_countries != expected_countries:
        raise ValueError(
            "World Bank country coverage does not match "
            "the expected 30-country project scope.\n"
            f"Missing: {sorted(expected_countries - actual_countries)}\n"
            f"Unexpected: {sorted(actual_countries - expected_countries)}"
        )

    if set(base["Year"]) != set(YEARS):
        raise ValueError("World Bank year coverage is not 2010–2025.")

    if len(base) != 480:
        raise ValueError(
            f"Expected 480 country-year rows, found {len(base)}."
        )

    # --------------------------------------------------------
    # 4. Build Dim_Country
    # --------------------------------------------------------

    print("\n4. Building Dim_Country...")

    country_dim = (
        base[["Country_ISO3", "Country_Name"]]
        .drop_duplicates()
        .sort_values("Country_ISO3")
        .reset_index(drop=True)
    )

    country_dim["Country_M49"] = (
        country_dim["Country_ISO3"]
        .map({v: k for k, v in M49_TO_ISO3.items()})
    )

    if country_dim["Country_ISO3"].duplicated().any():
        raise ValueError("Dim_Country contains duplicate ISO3 keys.")

    country_dim.to_csv(
        MODEL_DIR / "Dim_Country.csv",
        index=False
    )

    # --------------------------------------------------------
    # 5. Build Dim_Year
    # --------------------------------------------------------

    print("\n5. Building Dim_Year...")

    year_dim = pd.DataFrame({
        "Year": YEARS,
        "Decade": [(year // 10) * 10 for year in YEARS],
        "Year_Label": [str(year) for year in YEARS]
    })

    year_dim.to_csv(
        MODEL_DIR / "Dim_Year.csv",
        index=False
    )

    # --------------------------------------------------------
    # 6. Standardize Fact_Food
    # --------------------------------------------------------

    print("\n6. Preparing Fact_Food...")

    food["Country_M49"] = pd.to_numeric(
        food["Country_M49"], errors="coerce"
    ).astype("Int64")
    food["Country_ISO3"] = food["Country_M49"].map(M49_TO_ISO3)
    food["Geography_Status"] = (
        food["Country_M49"]
        .map({159: "China aggregate (FAOSTAT code 159); not mapped to mainland China"})
        .fillna("Standard country mapping")
    )

    known_unmapped_m49 = {159}
    unmapped_food = food[food["Country_ISO3"].isna()].copy()
    unexpected_unmapped = unmapped_food[
        ~unmapped_food["Country_M49"].isin(known_unmapped_m49)
    ]

    if not unexpected_unmapped.empty:
        unexpected_codes = sorted(
            unexpected_unmapped["Country_M49"].dropna().unique().tolist()
        )
        raise ValueError(
            f"Unexpected unmapped FAOSTAT M49 codes found: {unexpected_codes}"
        )

    if not unmapped_food.empty:
        unmapped_report = (
            unmapped_food.groupby(
                ["Country", "Country_M49", "Geography_Status"], dropna=False
            )
            .agg(
                Records=("Year", "size"),
                First_Year=("Year", "min"),
                Last_Year=("Year", "max"),
            )
            .reset_index()
        )
        unmapped_report.insert(0, "Source", "FAOSTAT")
        unmapped_report["Included_In_Fact_Food"] = True
        unmapped_report["Included_In_Country_Year_Join"] = False
    else:
        unmapped_report = pd.DataFrame(
            columns=[
                "Source",
                "Country",
                "Country_M49",
                "Geography_Status",
                "Records",
                "First_Year",
                "Last_Year",
                "Included_In_Fact_Food",
                "Included_In_Country_Year_Join",
            ]
        )

    unmapped_report.to_csv(
        REPORT_DIR / "unmapped_source_geographies.csv",
        index=False
    )

    if not unmapped_food.empty:
        print(
            f"  Retained {len(unmapped_food):,} unmapped FAOSTAT aggregate rows "
            f"in Fact_Food (excluded from Fact_Country_Year join)."
        )

    food["Year"] = pd.to_numeric(food["Year"]).astype(int)

    food_fact = food.rename(columns={
        "Value": "Food_Value",
        "Unit": "Food_Unit"
    }).copy()

    food_fact.to_csv(
        MODEL_DIR / "Fact_Food.csv",
        index=False
    )

    # Aggregate by country-year-crop-indicator (mapped standard countries only).
    food_aggregate = food_fact.loc[
        food_fact["Country_ISO3"].notna(),
        ["Country_ISO3", "Year", "Crop", "Indicator", "Food_Value"]
    ].copy()

    food_aggregate["Feature"] = (
        "Food_"
        + food_aggregate["Crop"].map(slug)
        + "_"
        + food_aggregate["Indicator"].map(slug)
    )

    food_wide = food_aggregate.pivot(
        index=["Country_ISO3", "Year"],
        columns="Feature",
        values="Food_Value"
    ).reset_index()

    food_wide.columns.name = None

    # --------------------------------------------------------
    # 7. Standardize Fact_Energy
    # --------------------------------------------------------

    print("\n7. Preparing Fact_Energy...")

    energy["Country_ISO3"] = (
        energy["Country_ISO3"].astype(str).str.upper().str.strip()
    )

    energy["Year"] = pd.to_numeric(energy["Year"]).astype(int)

    energy_fact = energy.copy()

    energy_fact.to_csv(
        MODEL_DIR / "Fact_Energy.csv",
        index=False
    )

    # Total generation row only for overall energy metrics.
    total_mask = (
        energy_fact["Electricity_Source"]
        .astype(str).str.strip().str.casefold()
        == "total generation"
    )

    total_generation = energy_fact[total_mask].copy()

    if total_generation.empty:
        raise ValueError(
            "No 'Total generation' rows found in Ember dataset."
        )

    validate_unique(
        total_generation,
        ["Country_ISO3", "Year"],
        "energy_total_generation"
    )

    energy_metrics = total_generation[
        [
            "Country_ISO3",
            "Year",
            "Generation_TWh",
            "Capacity_GW",
            "Emissions_MtCO2e",
            "Emissions_Intensity_gCO2e_kWh"
        ]
    ].rename(columns={
        "Generation_TWh": "Energy_Total_Generation_TWh",
        "Capacity_GW": "Energy_Total_Capacity_GW",
        "Emissions_MtCO2e": "Energy_Total_Emissions_MtCO2e",
        "Emissions_Intensity_gCO2e_kWh":
            "Energy_Total_Intensity_gCO2e_kWh"
    })

    # Individual source records only for generation mix.
    individual = energy_fact[
        energy_fact["Is_Aggregated_Source"] == False
    ].copy()

    # Demand and net imports are not generation sources.
    excluded_sources = {
        "demand",
        "net imports"
    }

    individual = individual[
        ~individual["Electricity_Source"]
        .astype(str).str.strip().str.casefold()
        .isin(excluded_sources)
    ]

    individual["Feature"] = (
        "Energy_Share_"
        + individual["Electricity_Source"].map(slug)
        + "_Percent"
    )

    energy_mix = individual.pivot(
        index=["Country_ISO3", "Year"],
        columns="Feature",
        values="Generation_Share_Percent"
    ).reset_index()

    energy_mix.columns.name = None

    energy_wide = energy_metrics.merge(
        energy_mix,
        on=["Country_ISO3", "Year"],
        how="outer",
        validate="one_to_one"
    )

    # --------------------------------------------------------
    # 8. Prepare Fact_Trade
    # --------------------------------------------------------

    print("\n8. Preparing Fact_Trade...")

    trade_fact = trade.copy()

    trade_fact["Country_ISO3"] = (
        trade_fact["Country_ISO3"].astype(str).str.upper().str.strip()
    )

    trade_fact["Year"] = pd.to_numeric(
        trade_fact["Year"]
    ).astype(int)

    trade_fact.to_csv(
        MODEL_DIR / "Fact_Trade.csv",
        index=False
    )

    trade_aggregate = (
        trade_fact.groupby(
            [
                "Country_ISO3",
                "Year",
                "Commodity_Code",
                "Flow_Code"
            ],
            as_index=False
        )
        .agg(
            Trade_Value_USD=("Trade_Value_USD", "sum")
        )
    )

    trade_aggregate["Feature"] = (
        trade_aggregate["Flow_Code"].map({
            "M": "Imports",
            "X": "Exports"
        })
        + "_"
        + trade_aggregate["Commodity_Code"]
        .astype(str).map(COMMODITIES)
        + "_USD"
    )

    trade_wide = trade_aggregate.pivot(
        index=["Country_ISO3", "Year"],
        columns="Feature",
        values="Trade_Value_USD"
    ).reset_index()

    trade_wide.columns.name = None

    import_columns = [
        c for c in trade_wide.columns
        if c.startswith("Imports_")
    ]

    export_columns = [
        c for c in trade_wide.columns
        if c.startswith("Exports_")
    ]

    trade_wide["Trade_Selected_Commodities_Imports_USD"] = (
        trade_wide[import_columns].sum(axis=1, min_count=1)
    )

    trade_wide["Trade_Selected_Commodities_Exports_USD"] = (
        trade_wide[export_columns].sum(axis=1, min_count=1)
    )

    # --------------------------------------------------------
    # 9. Integrate all aggregated features
    # --------------------------------------------------------

    print("\n9. Integrating country-year features...")

    integrated = base.copy()

    for feature_table, name in [
        (food_wide, "Food"),
        (energy_wide, "Energy"),
        (trade_wide, "Trade")
    ]:

        integrated = integrated.merge(
            feature_table,
            on=["Country_ISO3", "Year"],
            how="left",
            validate="one_to_one"
        )

        print(
            f"  {name} features integrated. "
            f"Columns now: {len(integrated.columns)}"
        )

    integrated = integrated.sort_values(
        ["Country_ISO3", "Year"]
    ).reset_index(drop=True)

    # --------------------------------------------------------
    # 10. Final grain and coverage validation
    # --------------------------------------------------------

    print("\n10. Validating integrated fact table...")

    validate_unique(
        integrated,
        ["Country_ISO3", "Year"],
        "integrated_country_year"
    )

    if len(integrated) != 480:
        raise ValueError(
            f"Expected 480 integrated rows, found {len(integrated)}."
        )

    if integrated["Country_ISO3"].nunique() != 30:
        raise ValueError("Integrated table does not contain 30 countries.")

    if integrated["Year"].nunique() != 16:
        raise ValueError("Integrated table does not contain 16 years.")

    # --------------------------------------------------------
    # 11. Missingness report
    # --------------------------------------------------------

    missingness = pd.DataFrame([
        {
            "Column": column,
            "Missing_Records": int(integrated[column].isna().sum()),
            "Missing_Percent": round(
                integrated[column].isna().mean() * 100, 2
            )
        }
        for column in integrated.columns
        if column not in ["Country_ISO3", "Country_Name", "Year"]
    ])

    missingness.to_csv(
        REPORT_DIR / "integrated_feature_missingness.csv",
        index=False
    )

    # --------------------------------------------------------
    # 12. Country-year coverage
    # --------------------------------------------------------

    coverage = (
        integrated.groupby("Country_ISO3")
        .agg(
            Rows=("Year", "size"),
            First_Year=("Year", "min"),
            Last_Year=("Year", "max"),
            Unique_Years=("Year", "nunique")
        )
        .reset_index()
    )

    coverage.to_csv(
        REPORT_DIR / "integrated_country_coverage.csv",
        index=False
    )

    # --------------------------------------------------------
    # 13. Source integration summary
    # --------------------------------------------------------

    source_summary = pd.DataFrame([
        {
            "Source": "World Bank",
            "Input_Records": len(wb),
            "Integration_Method": "Country-year base",
            "Integrated_Grain": "Country-year"
        },
        {
            "Source": "FAOSTAT",
            "Input_Records": len(food_fact),
            "Integration_Method": "Pivot by crop and indicator",
            "Integrated_Grain": "Country-year"
        },
        {
            "Source": "Ember",
            "Input_Records": len(energy_fact),
            "Integration_Method": (
                "Total generation metrics plus individual "
                "generation-source shares"
            ),
            "Integrated_Grain": "Country-year"
        },
        {
            "Source": "UN Comtrade",
            "Input_Records": len(trade_fact),
            "Integration_Method": (
                "Trade value pivot by selected commodity and flow"
            ),
            "Integrated_Grain": "Country-year"
        }
    ])

    source_summary.to_csv(
        REPORT_DIR / "source_integration_summary.csv",
        index=False
    )

    # --------------------------------------------------------
    # 14. Save integrated table
    # --------------------------------------------------------

    output_file = MODEL_DIR / "Fact_Country_Year.csv"

    integrated.to_csv(
        output_file,
        index=False
    )

    # --------------------------------------------------------
    # 15. Final summary
    # --------------------------------------------------------

    summary = pd.DataFrame([{
        "Integrated_Records": len(integrated),
        "Integrated_Columns": len(integrated.columns),
        "Countries": integrated["Country_ISO3"].nunique(),
        "First_Year": integrated["Year"].min(),
        "Last_Year": integrated["Year"].max(),
        "Expected_Rows": 480,
        "Duplicate_Country_Year_Keys": int(
            integrated.duplicated(
                ["Country_ISO3", "Year"]
            ).sum()
        ),
        "Food_Records": len(food_fact),
        "Energy_Records": len(energy_fact),
        "Trade_Records": len(trade_fact),
        "Fact_Country_Year_Saved": True
    }])

    summary.to_csv(
        REPORT_DIR / "integrated_model_validation_summary.csv",
        index=False
    )

    print("\n" + "=" * 78)
    print("INTEGRATED DATA MODEL VALIDATION")
    print("=" * 78)

    print(summary.to_string(index=False))

    print("\nGenerated model files:")

    for file in sorted(MODEL_DIR.glob("*.csv")):
        print(f"  {file.name} ({file.stat().st_size:,} bytes)")

    print("\nValidation reports:")

    for file in sorted(REPORT_DIR.glob("*.csv")):
        print(f"  {file.name}")

    print("\nNo missing values were imputed.")
    print("Original processed source datasets were not modified.")

    print("=" * 78)
    print("INTEGRATED DATA MODEL BUILD COMPLETED")
    print("=" * 78)


if __name__ == "__main__":
    main()
