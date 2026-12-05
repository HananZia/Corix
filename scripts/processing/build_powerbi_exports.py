from pathlib import Path
import shutil
import pandas as pd

# ============================================================
# Corix — BUILD POWER BI READY DATA EXPORTS (data/powerbi/)
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "data" / "processed" / "model"
ANALYSIS_DIR = ROOT / "data" / "analysis"
EVAL_DIR = ROOT / "reports" / "model_evaluation"
STAT_DIR = ROOT / "reports" / "statistical_analysis"
PBI_DIR = ROOT / "data" / "powerbi"

PBI_DIR.mkdir(parents=True, exist_ok=True)

REGION_MAP = {
    "PAK": "South Asia",
    "IND": "South Asia",
    "BGD": "South Asia",
    "NPL": "South Asia",
    "CHN": "East Asia & Pacific",
    "JPN": "East Asia & Pacific",
    "IDN": "East Asia & Pacific",
    "VNM": "East Asia & Pacific",
    "THA": "East Asia & Pacific",
    "PHL": "East Asia & Pacific",
    "AUS": "East Asia & Pacific",
    "SAU": "Middle East & North Africa",
    "ARE": "Middle East & North Africa",
    "IRN": "Middle East & North Africa",
    "EGY": "Middle East & North Africa",
    "TUR": "Europe & Central Asia",
    "DEU": "Europe & Central Asia",
    "FRA": "Europe & Central Asia",
    "GBR": "Europe & Central Asia",
    "ITA": "Europe & Central Asia",
    "ESP": "Europe & Central Asia",
    "NGA": "Sub-Saharan Africa",
    "ZAF": "Sub-Saharan Africa",
    "KEN": "Sub-Saharan Africa",
    "ETH": "Sub-Saharan Africa",
    "USA": "North America",
    "CAN": "North America",
    "BRA": "Latin America",
    "ARG": "Latin America",
    "MEX": "Latin America",
}

REGIONAL_PEERS = {"IND", "BGD", "NPL", "IRN", "IDN", "TUR", "EGY"}


def assign_cluster_labels(clusters_df: pd.DataFrame, profiles_df: pd.DataFrame) -> dict[int, str]:
    """Derive descriptive, non-ranking labels for each KMeans cluster ID."""
    labels = {}
    for _, row in profiles_df.iterrows():
        cid = int(row["Cluster"])
        if row["water_stress_median"] >= 500:
            labels[cid] = "Hyper-Arid Fossil-Heavy Exporters"
        elif row["renewable_share_median"] >= 70:
            labels[cid] = "High-Renewable / Hydro-Dominated"
        elif row["gdp_per_capita_median"] >= 25000:
            labels[cid] = "High-Income Transitioning OECD"
        else:
            labels[cid] = "Emerging & Industrializing Economies"
    return labels


def main():
    # 1. Enriched Dim_Country
    dim_country = pd.read_csv(MODEL_DIR / "Dim_Country.csv")
    clusters = pd.read_csv(EVAL_DIR / "country_clusters.csv")[["Country_ISO3", "Cluster"]]
    profiles = pd.read_csv(EVAL_DIR / "cluster_profiles.csv")
    cluster_labels = assign_cluster_labels(clusters, profiles)

    dim_country = dim_country.merge(clusters, on="Country_ISO3", how="left")
    dim_country["Cluster_ID"] = dim_country["Cluster"].astype("Int64")
    dim_country["Cluster_Archetype"] = (
        dim_country["Cluster_ID"]
        .map(cluster_labels)
        .fillna("Unclustered (Incomplete Energy Data)")
    )
    dim_country = dim_country.drop(columns=["Cluster"])
    dim_country["Region_Group"] = dim_country["Country_ISO3"].map(REGION_MAP)
    dim_country["Pakistan_Peer_Group"] = dim_country["Country_ISO3"].apply(
        lambda iso: "Pakistan" if iso == "PAK" else ("Regional Peer" if iso in REGIONAL_PEERS else "Global Comparison")
    )
    dim_country.to_csv(PBI_DIR / "Dim_Country.csv", index=False)

    # 2. Enriched Dim_Year
    dim_year = pd.read_csv(MODEL_DIR / "Dim_Year.csv")
    dim_year["Has_Water_Climate_Data"] = dim_year["Year"] <= 2022
    dim_year["Has_FAOSTAT_Data"] = dim_year["Year"] <= 2024
    dim_year["ML_Forecast_Split"] = dim_year["Year"].apply(
        lambda y: "Lag Warmup (2010-2011)"
        if y <= 2011
        else ("Train (2012-2018)" if y <= 2018 else ("Validation (2019-2021)" if y <= 2021 else "Test (2022-2025)"))
    )
    dim_year.to_csv(PBI_DIR / "Dim_Year.csv", index=False)

    # 3. Engineered Country-Year Fact Table (480 x 77)
    shutil.copy2(ANALYSIS_DIR / "country_year_engineered.csv", PBI_DIR / "Fact_Country_Year_PowerBI.csv")

    # 4. Detailed Grain Fact Tables (Food, Energy, Trade)
    shutil.copy2(MODEL_DIR / "Fact_Food.csv", PBI_DIR / "Fact_Food_PowerBI.csv")
    shutil.copy2(MODEL_DIR / "Fact_Energy.csv", PBI_DIR / "Fact_Energy_PowerBI.csv")
    shutil.copy2(MODEL_DIR / "Fact_Trade.csv", PBI_DIR / "Fact_Trade_PowerBI.csv")

    # 5. ML Forecast Predictions & Model Metrics (v2 multi-target)
    preds = pd.read_csv(EVAL_DIR / "v2_all_target_test_predictions.csv")
    preds["Residual_Model"] = preds["model_pred"] - preds["target_next_year"]
    preds["Abs_Error_Model"] = preds["Residual_Model"].abs()
    preds["Abs_Error_Persistence"] = (preds["persistence_pred"] - preds["target_next_year"]).abs()
    preds.to_csv(PBI_DIR / "Fact_ML_Forecast_Predictions_PowerBI.csv", index=False)

    shutil.copy2(EVAL_DIR / "v2_multi_target_metrics.csv", PBI_DIR / "Fact_ML_Model_Metrics_PowerBI.csv")

    # 6. Statistical Correlations Table
    shutil.copy2(STAT_DIR / "spearman_pairwise_details.csv", PBI_DIR / "Fact_Correlations_PowerBI.csv")

    # 7. Power BI Model Relationship Guide
    rel_guide = pd.DataFrame([
        {
            "From_Table": "Fact_Country_Year_PowerBI",
            "From_Column": "Country_ISO3",
            "To_Table": "Dim_Country",
            "To_Column": "Country_ISO3",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "Primary geographic dimension join (30 countries).",
        },
        {
            "From_Table": "Fact_Country_Year_PowerBI",
            "From_Column": "Year",
            "To_Table": "Dim_Year",
            "To_Column": "Year",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "Primary time dimension join (2010-2025).",
        },
        {
            "From_Table": "Fact_Food_PowerBI",
            "From_Column": "Country_ISO3",
            "To_Table": "Dim_Country",
            "To_Column": "Country_ISO3",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "Note: 225 FAOSTAT M49=159 China aggregate rows have blank Country_ISO3.",
        },
        {
            "From_Table": "Fact_Food_PowerBI",
            "From_Column": "Year",
            "To_Table": "Dim_Year",
            "To_Column": "Year",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "2010-2024 coverage.",
        },
        {
            "From_Table": "Fact_Energy_PowerBI",
            "From_Column": "Country_ISO3",
            "To_Table": "Dim_Country",
            "To_Column": "Country_ISO3",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "29 countries (PHL absent). Filter Is_Aggregated_Source=False for mix stacked charts.",
        },
        {
            "From_Table": "Fact_Energy_PowerBI",
            "From_Column": "Year",
            "To_Table": "Dim_Year",
            "To_Column": "Year",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "2010-2025 coverage.",
        },
        {
            "From_Table": "Fact_Trade_PowerBI",
            "From_Column": "Country_ISO3",
            "To_Table": "Dim_Country",
            "To_Column": "Country_ISO3",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "7 selected commodities, World partner only.",
        },
        {
            "From_Table": "Fact_Trade_PowerBI",
            "From_Column": "Year",
            "To_Table": "Dim_Year",
            "To_Column": "Year",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "2010-2025 coverage.",
        },
        {
            "From_Table": "Fact_ML_Forecast_Predictions_PowerBI",
            "From_Column": "Country_ISO3",
            "To_Table": "Dim_Country",
            "To_Column": "Country_ISO3",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "Join on Country_ISO3 for forecast actual-vs-predicted country slicers.",
        },
        {
            "From_Table": "Fact_ML_Forecast_Predictions_PowerBI",
            "From_Column": "year_to_predict",
            "To_Table": "Dim_Year",
            "To_Column": "Year",
            "Cardinality": "Many-to-One (*:1)",
            "Cross_Filter": "Single",
            "Notes": "Links predicted year (2022-2025) to Dim_Year.",
        },
    ])
    rel_guide.to_csv(PBI_DIR / "PowerBI_Model_Relationships.csv", index=False)

    print("Power BI export files written to:", PBI_DIR)
    for f in sorted(PBI_DIR.glob("*.csv")):
        print(f"  {f.name} ({f.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
