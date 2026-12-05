from pathlib import Path
import numpy as np
import pandas as pd

# ============================================================
# Corix — PHASE 3: FEATURE ENGINEERING
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "data" / "analysis" / "Fact_Country_Year_snapshot.csv"
OUT = ROOT / "data" / "analysis"
OUT.mkdir(parents=True, exist_ok=True)


def classify_water_stress_sdg642(val: float) -> str | float:
    """UN SDG 6.4.2 / FAO AQUASTAT physical water-stress brackets (not health/safety)."""
    if pd.isna(val):
        return np.nan
    if val < 25.0:
        return "Low (<25%)"
    if val < 50.0:
        return "Low-Medium (25-<50%)"
    if val < 75.0:
        return "Medium-High (50-<75%)"
    if val < 100.0:
        return "High (75-<100%)"
    return "Critical (>=100%)"


def main():
    df = pd.read_csv(INPUT).sort_values(["Country_ISO3", "Year"]).reset_index(drop=True)

    required = [
        "Trade_Selected_Commodities_Imports_USD",
        "Trade_Selected_Commodities_Exports_USD",
        "Energy_Total_Generation_TWh",
        "gdp_current_usd",
        "population",
        "water_stress",
    ]
    missing_req = [c for c in required if c not in df.columns]
    if missing_req:
        raise KeyError(f"Missing expected columns from snapshot schema: {missing_req}")

    # 1. Economy
    df["GDP_Per_Capita_USD"] = np.where(
        df["gdp_current_usd"].notna() & df["population"].notna() & (df["population"] > 0),
        df["gdp_current_usd"] / df["population"],
        np.nan,
    )

    # 2. Food (selected crops in tonnes; yields are NOT summed across crops)
    food_prod_cols = [
        "Food_Maize_Production",
        "Food_Rice_Production",
        "Food_Soybeans_Production",
        "Food_Sugar_cane_Production",
        "Food_Wheat_Production",
    ]
    df["Food_Selected_Crops_Present_Count"] = df[food_prod_cols].notna().sum(axis=1)
    df["Food_Selected_Crops_All_5_Present_Flag"] = df["Food_Selected_Crops_Present_Count"] == 5
    df["Food_Selected_Crops_Production_Sum_t"] = df[food_prod_cols].sum(axis=1, min_count=1)

    cereal_cols = ["Food_Maize_Production", "Food_Rice_Production", "Food_Wheat_Production"]
    df["Food_3Cereals_All_Present_Flag"] = df[cereal_cols].notna().all(axis=1)
    df["Food_3Cereals_Production_Sum_t"] = np.where(
        df["Food_3Cereals_All_Present_Flag"],
        df[cereal_cols].sum(axis=1),
        np.nan,
    )

    # 3. Energy (mutually exclusive individual sources; never mixing aggregates with components)
    ren_cols = [
        "Energy_Share_Bioenergy_Percent",
        "Energy_Share_Hydro_Percent",
        "Energy_Share_Other_renewables_Percent",
        "Energy_Share_Solar_Percent",
        "Energy_Share_Wind_Percent",
    ]
    fos_cols = [
        "Energy_Share_Coal_Percent",
        "Energy_Share_Gas_Percent",
        "Energy_Share_Other_fossil_Percent",
    ]
    df["Energy_Renewable_Share_Percent"] = df[ren_cols].sum(axis=1, min_count=1)
    df["Energy_Fossil_Share_Percent"] = df[fos_cols].sum(axis=1, min_count=1)
    df["Energy_Low_Carbon_Share_Percent"] = np.where(
        df["Energy_Renewable_Share_Percent"].notna(),
        df["Energy_Renewable_Share_Percent"] + df["Energy_Share_Nuclear_Percent"].fillna(0.0),
        np.nan,
    )
    df["Energy_Mix_Shares_Valid_Flag"] = (
        df["Energy_Total_Generation_TWh"].notna()
        & df["Energy_Renewable_Share_Percent"].notna()
        & df["Energy_Fossil_Share_Percent"].notna()
    )
    df["Energy_Generation_Per_Capita_MWh"] = np.where(
        df["Energy_Total_Generation_TWh"].notna() & df["population"].notna() & (df["population"] > 0),
        (df["Energy_Total_Generation_TWh"] * 1_000_000.0) / df["population"],
        np.nan,
    )

    # 4. Trade (7 selected commodities in USD, World partner totals only)
    df["Selected_Trade_Balance_USD"] = (
        df["Trade_Selected_Commodities_Exports_USD"] - df["Trade_Selected_Commodities_Imports_USD"]
    )
    df["Selected_Import_Export_Ratio"] = np.where(
        df["Trade_Selected_Commodities_Exports_USD"].notna()
        & (df["Trade_Selected_Commodities_Exports_USD"] > 0)
        & df["Trade_Selected_Commodities_Imports_USD"].notna(),
        df["Trade_Selected_Commodities_Imports_USD"] / df["Trade_Selected_Commodities_Exports_USD"],
        np.nan,
    )
    df["Trade_Ratio_Valid_Flag"] = (
        df["Trade_Selected_Commodities_Exports_USD"].notna()
        & (df["Trade_Selected_Commodities_Exports_USD"] > 0)
        & df["Trade_Selected_Commodities_Imports_USD"].notna()
    )
    df["Trade_Ratio_Low_Export_Warning_Flag"] = (
        df["Trade_Ratio_Valid_Flag"]
        & (df["Trade_Selected_Commodities_Exports_USD"] < 1_000_000.0)
    )

    food_exp_cols = [
        "Exports_Maize_USD",
        "Exports_Rice_USD",
        "Exports_Soybeans_USD",
        "Exports_Wheat_USD",
    ]
    food_imp_cols = [
        "Imports_Maize_USD",
        "Imports_Rice_USD",
        "Imports_Soybeans_USD",
        "Imports_Wheat_USD",
    ]
    energy_exp_cols = [
        "Exports_Crude_Petroleum_USD",
        "Exports_Refined_Petroleum_USD",
        "Exports_Petroleum_Gases_USD",
    ]
    energy_imp_cols = [
        "Imports_Crude_Petroleum_USD",
        "Imports_Refined_Petroleum_USD",
        "Imports_Petroleum_Gases_USD",
    ]

    df["Trade_Selected_Food_Exports_USD"] = df[food_exp_cols].sum(axis=1, min_count=1)
    df["Trade_Selected_Food_Imports_USD"] = df[food_imp_cols].sum(axis=1, min_count=1)
    df["Trade_Selected_Food_Balance_USD"] = (
        df["Trade_Selected_Food_Exports_USD"] - df["Trade_Selected_Food_Imports_USD"]
    )
    df["Trade_Selected_Food_Balance_Valid_Flag"] = (
        df["Trade_Selected_Food_Exports_USD"].notna()
        & df["Trade_Selected_Food_Imports_USD"].notna()
    )

    df["Trade_Selected_Energy_Exports_USD"] = df[energy_exp_cols].sum(axis=1, min_count=1)
    df["Trade_Selected_Energy_Imports_USD"] = df[energy_imp_cols].sum(axis=1, min_count=1)
    df["Trade_Selected_Energy_Balance_USD"] = (
        df["Trade_Selected_Energy_Exports_USD"] - df["Trade_Selected_Energy_Imports_USD"]
    )
    df["Trade_Selected_Energy_Balance_Valid_Flag"] = (
        df["Trade_Selected_Energy_Exports_USD"].notna()
        & df["Trade_Selected_Energy_Imports_USD"].notna()
    )

    # 5. Water stress documented bracket (UN SDG 6.4.2 / FAO AQUASTAT)
    df["Water_Stress_Valid_Flag"] = df["water_stress"].notna()
    df["Water_Stress_SDG642_Category"] = df["water_stress"].apply(classify_water_stress_sdg642)

    out_data = OUT / "country_year_engineered.csv"
    df.to_csv(out_data, index=False)

    # Save machine-readable feature dictionary
    feature_dict = pd.DataFrame([
        {
            "feature_name": "GDP_Per_Capita_USD",
            "formula": "gdp_current_usd / population",
            "source_columns": "gdp_current_usd; population",
            "unit": "Current USD per person",
            "validity_rule": "population > 0 and both non-null",
            "limitation": "Nominal USD (not PPP or constant-price adjusted).",
        },
        {
            "feature_name": "Food_Selected_Crops_Present_Count",
            "formula": "count non-null across 5 selected crop production columns",
            "source_columns": "; ".join(food_prod_cols),
            "unit": "Count (0-5)",
            "validity_rule": "Always defined",
            "limitation": "Tracks selected 5 crops only; AUS/MEX/CHN excluded or absent in FAOSTAT.",
        },
        {
            "feature_name": "Food_Selected_Crops_Production_Sum_t",
            "formula": "sum(Maize, Rice, Soybeans, Sugar cane, Wheat production) with min_count=1",
            "source_columns": "; ".join(food_prod_cols),
            "unit": "tonnes (t)",
            "validity_rule": "At least 1 selected crop non-null; see Food_Selected_Crops_All_5_Present_Flag",
            "limitation": "Selected 5 crops only, NOT total national agricultural production.",
        },
        {
            "feature_name": "Food_3Cereals_Production_Sum_t",
            "formula": "Maize + Rice + Wheat production when all 3 are non-null",
            "source_columns": "; ".join(cereal_cols),
            "unit": "tonnes (t)",
            "validity_rule": "Food_3Cereals_All_Present_Flag == True",
            "limitation": "Excludes countries missing any of the 3 cereals; not total cereals.",
        },
        {
            "feature_name": "Energy_Renewable_Share_Percent",
            "formula": "sum(Bioenergy, Hydro, Other_renewables, Solar, Wind shares) with min_count=1",
            "source_columns": "; ".join(ren_cols),
            "unit": "Percent (%)",
            "validity_rule": "Energy_Mix_Shares_Valid_Flag == True",
            "limitation": "Uses mutually exclusive individual sources only; PHL absent, NPL incomplete.",
        },
        {
            "feature_name": "Energy_Fossil_Share_Percent",
            "formula": "sum(Coal, Gas, Other_fossil shares) with min_count=1",
            "source_columns": "; ".join(fos_cols),
            "unit": "Percent (%)",
            "validity_rule": "Energy_Mix_Shares_Valid_Flag == True",
            "limitation": "Uses mutually exclusive individual sources only; PHL absent, NPL incomplete.",
        },
        {
            "feature_name": "Energy_Low_Carbon_Share_Percent",
            "formula": "Energy_Renewable_Share_Percent + fillna(Energy_Share_Nuclear_Percent, 0)",
            "source_columns": "Energy_Renewable_Share_Percent; Energy_Share_Nuclear_Percent",
            "unit": "Percent (%)",
            "validity_rule": "Energy_Renewable_Share_Percent non-null",
            "limitation": "Matches Ember Clean aggregate definition (Renewables + Nuclear).",
        },
        {
            "feature_name": "Energy_Generation_Per_Capita_MWh",
            "formula": "(Energy_Total_Generation_TWh * 1e6) / population",
            "source_columns": "Energy_Total_Generation_TWh; population",
            "unit": "MWh per person",
            "validity_rule": "Energy_Total_Generation_TWh non-null and population > 0",
            "limitation": "Electricity generation per capita, not final electricity consumption.",
        },
        {
            "feature_name": "Selected_Trade_Balance_USD",
            "formula": "Trade_Selected_Commodities_Exports_USD - Trade_Selected_Commodities_Imports_USD",
            "source_columns": "Trade_Selected_Commodities_Exports_USD; Trade_Selected_Commodities_Imports_USD",
            "unit": "USD",
            "validity_rule": "Both exports and imports non-null",
            "limitation": "Covers 7 selected commodities (World partner) only; NOT total national trade balance.",
        },
        {
            "feature_name": "Selected_Import_Export_Ratio",
            "formula": "Trade_Selected_Commodities_Imports_USD / Trade_Selected_Commodities_Exports_USD",
            "source_columns": "Trade_Selected_Commodities_Imports_USD; Trade_Selected_Commodities_Exports_USD",
            "unit": "Ratio (dimensionless)",
            "validity_rule": "Trade_Ratio_Valid_Flag == True (Exports > 0 and both non-null); see Trade_Ratio_Low_Export_Warning_Flag (< $1M exports)",
            "limitation": "Undefined when exports are zero or missing; tiny export denominators (e.g. Nepal) produce extreme ratios; selected 7 commodities only.",
        },
        {
            "feature_name": "Trade_Selected_Food_Balance_USD",
            "formula": "Trade_Selected_Food_Exports_USD - Trade_Selected_Food_Imports_USD",
            "source_columns": "; ".join(food_exp_cols + food_imp_cols),
            "unit": "USD",
            "validity_rule": "Trade_Selected_Food_Balance_Valid_Flag == True (both food exports and food imports non-null)",
            "limitation": "Covers 4 selected crops (1001, 1005, 1006, 1201) only; NaN when exports unreported (never imputed as 0).",
        },
        {
            "feature_name": "Trade_Selected_Energy_Balance_USD",
            "formula": "Trade_Selected_Energy_Exports_USD - Trade_Selected_Energy_Imports_USD",
            "source_columns": "; ".join(energy_exp_cols + energy_imp_cols),
            "unit": "USD",
            "validity_rule": "Trade_Selected_Energy_Balance_Valid_Flag == True (both energy exports and energy imports non-null)",
            "limitation": "Covers 3 selected fossil fuel HS4 codes (2709, 2710, 2711) only; NaN when exports unreported (never imputed as 0).",
        },
        {
            "feature_name": "Water_Stress_SDG642_Category",
            "formula": "UN SDG 6.4.2 / FAO brackets: <25, 25-<50, 50-<75, 75-<100, >=100%",
            "source_columns": "water_stress",
            "unit": "Category",
            "validity_rule": "Water_Stress_Valid_Flag == True",
            "limitation": "Measures physical freshwater withdrawal/availability ratio; does not imply drinking water safety; 2023-2025 missing.",
        },
    ])
    feature_dict.to_csv(OUT / "feature_dictionary.csv", index=False)

    print("Saved engineered dataset:", out_data)
    print("Rows:", len(df), "Columns:", len(df.columns))
    print("Saved feature dictionary:", OUT / "feature_dictionary.csv")


if __name__ == "__main__":
    main()
