from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Phase 2: exploratory data analysis tables and plots from frozen snapshot

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "analysis" / "Fact_Country_Year_snapshot.csv"
MODEL_DIR = ROOT / "data" / "processed" / "model"
OUT = ROOT / "reports" / "eda"
PLOTS = OUT / "plots"

OUT.mkdir(parents=True, exist_ok=True)
PLOTS.mkdir(parents=True, exist_ok=True)

CORE_FEATURES = [
    "water_stress",
    "average_precipitation",
    "gdp_current_usd",
    "inflation",
    "population",
    "Energy_Total_Generation_TWh",
    "Energy_Total_Intensity_gCO2e_kWh",
    "Food_Wheat_Production",
    "Food_Wheat_Yield",
    "Food_Maize_Production",
    "Food_Rice_Production",
    "Trade_Selected_Commodities_Imports_USD",
    "Trade_Selected_Commodities_Exports_USD",
]

CROPS = ["Wheat", "Maize", "Rice", "Soybeans", "Sugar_cane"]
PEERS = ["PAK", "IND", "BGD", "NPL", "IRN", "IDN", "TUR", "EGY"]


# Plot global annual median trends and value histograms for core features
def plot_trends_and_distributions(df: pd.DataFrame) -> None:
    for col in CORE_FEATURES:
        if col not in df.columns:
            print(f"Skipping absent column: {col}")
            continue

        annual = df.groupby("Year")[col].median().dropna()
        if not annual.empty:
            fig, ax = plt.subplots(figsize=(9, 4.5))
            ax.plot(annual.index, annual.values, marker="o", linewidth=2)
            ax.set_title(f"Global median trend — {col}")
            ax.set_xlabel("Year")
            ax.set_ylabel(col)
            ax.grid(True, alpha=0.25)
            fig.tight_layout()
            fig.savefig(PLOTS / f"trend_{col}.png", dpi=160)
            plt.close(fig)

        values = df[col].dropna()
        if not values.empty:
            fig, ax = plt.subplots(figsize=(7, 4.5))
            ax.hist(values, bins=25, edgecolor="black", alpha=0.8)
            ax.set_title(f"Distribution — {col}")
            ax.set_xlabel(col)
            ax.set_ylabel("Country-year count")
            ax.grid(True, alpha=0.2)
            fig.tight_layout()
            fig.savefig(PLOTS / f"distribution_{col}.png", dpi=160)
            plt.close(fig)


# Summarize crop production and yield by country and rank top/bottom performers
def eda_food(df: pd.DataFrame) -> None:
    rows = []
    top_bottom_rows = []
    for crop in CROPS:
        prod_col = f"Food_{crop}_Production"
        yield_col = f"Food_{crop}_Yield"
        area_col = f"Food_{crop}_Area_harvested"

        sub = df[["Country_ISO3", "Country_Name", "Year", prod_col, yield_col, area_col]].copy()
        grp = (
            sub.groupby(["Country_ISO3", "Country_Name"], as_index=False)
            .agg(
                years_prod_non_null=(prod_col, lambda s: int(s.notna().sum())),
                mean_production_t=(prod_col, "mean"),
                median_production_t=(prod_col, "median"),
                latest_production_t=(prod_col, lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
                years_yield_non_null=(yield_col, lambda s: int(s.notna().sum())),
                mean_yield_kg_ha=(yield_col, "mean"),
                median_yield_kg_ha=(yield_col, "median"),
                latest_yield_kg_ha=(yield_col, lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
            )
        )
        grp.insert(0, "Crop", crop.replace("_", " "))
        rows.append(grp)

        valid_prod = grp.dropna(subset=["mean_production_t"]).sort_values("mean_production_t", ascending=False)
        for rank_type, slice_df in [("Top 5 Production", valid_prod.head(5)), ("Bottom 5 Production", valid_prod.tail(5))]:
            tmp = slice_df[["Crop", "Country_ISO3", "Country_Name", "mean_production_t", "mean_yield_kg_ha"]].copy()
            tmp["Category"] = rank_type
            top_bottom_rows.append(tmp)

        valid_yield = grp.dropna(subset=["mean_yield_kg_ha"]).sort_values("mean_yield_kg_ha", ascending=False)
        for rank_type, slice_df in [("Top 5 Yield", valid_yield.head(5)), ("Bottom 5 Yield", valid_yield.tail(5))]:
            tmp = slice_df[["Crop", "Country_ISO3", "Country_Name", "mean_production_t", "mean_yield_kg_ha"]].copy()
            tmp["Category"] = rank_type
            top_bottom_rows.append(tmp)

    pd.concat(rows, ignore_index=True).to_csv(OUT / "food_crop_country_summary.csv", index=False)
    pd.concat(top_bottom_rows, ignore_index=True).to_csv(OUT / "food_top_bottom_by_crop.csv", index=False)


# Summarize water stress and precipitation coverage and plot latest water stress
def eda_water_climate(df: pd.DataFrame) -> None:
    wc = (
        df.groupby(["Country_ISO3", "Country_Name"], as_index=False)
        .agg(
            water_stress_non_null=("water_stress", lambda s: int(s.notna().sum())),
            water_stress_mean=("water_stress", "mean"),
            water_stress_median=("water_stress", "median"),
            water_stress_min=("water_stress", "min"),
            water_stress_max=("water_stress", "max"),
            water_stress_latest=("water_stress", lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
            precip_non_null=("average_precipitation", lambda s: int(s.notna().sum())),
            precip_mean_mm=("average_precipitation", "mean"),
            precip_latest_mm=("average_precipitation", lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
        )
        .sort_values("water_stress_median", ascending=False)
    )
    wc.to_csv(OUT / "water_climate_country_summary.csv", index=False)

    missing_wc = (
        df.groupby("Year", as_index=False)
        .agg(
            total_countries=("Country_ISO3", "nunique"),
            water_stress_missing=("water_stress", lambda s: int(s.isna().sum())),
            precip_missing=("average_precipitation", lambda s: int(s.isna().sum())),
        )
    )
    missing_wc.to_csv(OUT / "water_climate_missing_by_year.csv", index=False)

    # Bar chart of latest available water stress by country (log scale for readability due to Gulf states)
    latest_ws = wc.dropna(subset=["water_stress_latest"]).sort_values("water_stress_latest", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 8))
    ax.barh(latest_ws["Country_ISO3"], latest_ws["water_stress_latest"], color="#2b7bba")
    ax.set_xscale("log")
    ax.axvline(25, color="orange", linestyle="--", linewidth=1, label="25% threshold")
    ax.axvline(100, color="red", linestyle="--", linewidth=1, label="100% threshold")
    ax.set_title("Latest Available Water Stress (%) by Country (Log Scale)")
    ax.set_xlabel("Water Stress (%) [log scale]")
    ax.legend()
    fig.tight_layout()
    fig.savefig(PLOTS / "water_stress_by_country.png", dpi=160)
    plt.close(fig)


# Summarize electricity generation, emissions intensity, and mix shares by country
def eda_energy(df: pd.DataFrame) -> None:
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
    tmp = df.copy()
    tmp["Renewable_Share_Percent"] = tmp[ren_cols].sum(axis=1, min_count=1)
    tmp["Fossil_Share_Percent"] = tmp[fos_cols].sum(axis=1, min_count=1)

    energy_summary = (
        tmp.groupby(["Country_ISO3", "Country_Name"], as_index=False)
        .agg(
            years_energy_non_null=("Energy_Total_Generation_TWh", lambda s: int(s.notna().sum())),
            mean_generation_twh=("Energy_Total_Generation_TWh", "mean"),
            latest_generation_twh=("Energy_Total_Generation_TWh", lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
            mean_intensity_gco2_kwh=("Energy_Total_Intensity_gCO2e_kWh", "mean"),
            latest_intensity_gco2_kwh=("Energy_Total_Intensity_gCO2e_kWh", lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
            mean_renewable_share_pct=("Renewable_Share_Percent", "mean"),
            latest_renewable_share_pct=("Renewable_Share_Percent", lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
            mean_fossil_share_pct=("Fossil_Share_Percent", "mean"),
            latest_fossil_share_pct=("Fossil_Share_Percent", lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
            latest_nuclear_share_pct=("Energy_Share_Nuclear_Percent", lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
        )
        .sort_values("latest_generation_twh", ascending=False)
    )
    energy_summary.to_csv(OUT / "energy_country_summary.csv", index=False)

    # Stacked horizontal bar chart of latest generation mix
    mix = (
        tmp.dropna(subset=["Renewable_Share_Percent", "Fossil_Share_Percent"])
        .sort_values("Year")
        .groupby("Country_ISO3", as_index=False)
        .tail(1)
        .sort_values("Renewable_Share_Percent", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(9, 8))
    nuc = mix["Energy_Share_Nuclear_Percent"].fillna(0)
    ax.barh(mix["Country_ISO3"], mix["Renewable_Share_Percent"], label="Renewables (%)", color="#2ca02c")
    ax.barh(mix["Country_ISO3"], nuc, left=mix["Renewable_Share_Percent"], label="Nuclear (%)", color="#1f77b4")
    ax.barh(mix["Country_ISO3"], mix["Fossil_Share_Percent"], left=mix["Renewable_Share_Percent"] + nuc, label="Fossil (%)", color="#7f7f7f")
    ax.set_title("Latest Available Electricity Generation Mix by Country")
    ax.set_xlabel("Share of Total Generation (%)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(PLOTS / "energy_mix_by_country.png", dpi=160)
    plt.close(fig)


# Summarize selected-commodity trade totals by country, year, and commodity
def eda_trade(df: pd.DataFrame) -> None:
    tmp = df.copy()
    tmp["Selected_Trade_Balance_USD"] = (
        tmp["Trade_Selected_Commodities_Exports_USD"] - tmp["Trade_Selected_Commodities_Imports_USD"]
    )

    trade_country = (
        tmp.groupby(["Country_ISO3", "Country_Name"], as_index=False)
        .agg(
            years_trade_non_null=("Trade_Selected_Commodities_Imports_USD", lambda s: int(s.notna().sum())),
            mean_selected_imports_usd=("Trade_Selected_Commodities_Imports_USD", "mean"),
            mean_selected_exports_usd=("Trade_Selected_Commodities_Exports_USD", "mean"),
            mean_selected_balance_usd=("Selected_Trade_Balance_USD", "mean"),
            total_selected_imports_usd=("Trade_Selected_Commodities_Imports_USD", "sum"),
            total_selected_exports_usd=("Trade_Selected_Commodities_Exports_USD", "sum"),
        )
        .sort_values("mean_selected_exports_usd", ascending=False)
    )
    trade_country.to_csv(OUT / "trade_country_summary.csv", index=False)

    trade_annual = (
        tmp.groupby("Year", as_index=False)
        .agg(
            countries_reporting_imports=("Trade_Selected_Commodities_Imports_USD", lambda s: int(s.notna().sum())),
            countries_reporting_exports=("Trade_Selected_Commodities_Exports_USD", lambda s: int(s.notna().sum())),
            total_selected_imports_usd=("Trade_Selected_Commodities_Imports_USD", "sum"),
            total_selected_exports_usd=("Trade_Selected_Commodities_Exports_USD", "sum"),
            median_selected_imports_usd=("Trade_Selected_Commodities_Imports_USD", "median"),
            median_selected_exports_usd=("Trade_Selected_Commodities_Exports_USD", "median"),
            median_selected_balance_usd=("Selected_Trade_Balance_USD", "median"),
        )
    )
    trade_annual.to_csv(OUT / "trade_annual_trends.csv", index=False)

    # Commodity breakdown from Fact_Trade
    ft = pd.read_csv(MODEL_DIR / "Fact_Trade.csv")
    comm_sum = (
        ft.groupby(["Commodity_Code", "Commodity", "Flow_Code", "Flow"], as_index=False)
        .agg(
            records=("Trade_Value_USD", "size"),
            countries=("Country_ISO3", "nunique"),
            total_value_usd=("Trade_Value_USD", "sum"),
            median_value_usd=("Trade_Value_USD", "median"),
        )
        .sort_values(["Commodity_Code", "Flow_Code"])
    )
    comm_sum.to_csv(OUT / "trade_commodity_summary.csv", index=False)

    # Plot annual selected-commodity imports & exports (median per reporting country + reporting count)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    ax1.plot(trade_annual["Year"], trade_annual["median_selected_imports_usd"] / 1e9, marker="o", label="Median Selected Imports (Billion USD)")
    ax1.plot(trade_annual["Year"], trade_annual["median_selected_exports_usd"] / 1e9, marker="s", label="Median Selected Exports (Billion USD)")
    ax1.set_title("Annual Selected-Commodity Trade Trends (Median per Reporting Country, 7 Commodities)")
    ax1.set_ylabel("Billion USD (Median)")
    ax1.legend()
    ax1.grid(True, alpha=0.25)

    ax2.bar(trade_annual["Year"], trade_annual["countries_reporting_imports"], color="#6baed6")
    ax2.set_ylabel("Countries (n)")
    ax2.set_xlabel("Year")
    ax2.set_ylim(0, 34)
    ax2.grid(True, alpha=0.2)
    fig.tight_layout()
    fig.savefig(PLOTS / "trend_selected_trade_totals.png", dpi=160)
    plt.close(fig)


# Compare cross-domain country means and Pakistan vs regional peer trends
def eda_cross_domain_and_pakistan(df: pd.DataFrame) -> None:
    # Latest country comparison (Section 6.3 output)
    candidate = "gdp_current_usd"
    latest = (
        df[["Country_ISO3", "Country_Name", "Year", candidate]]
        .dropna()
        .sort_values("Year")
        .groupby("Country_ISO3", as_index=False)
        .tail(1)
        .sort_values(candidate, ascending=False)
    )
    latest.to_csv(OUT / "latest_country_comparison.csv", index=False)

    # Cross-domain overview over 2010-2022 common window (before 2023-2025 water/climate gaps)
    ren_cols = [
        "Energy_Share_Bioenergy_Percent",
        "Energy_Share_Hydro_Percent",
        "Energy_Share_Other_renewables_Percent",
        "Energy_Share_Solar_Percent",
        "Energy_Share_Wind_Percent",
    ]
    sub = df[df["Year"].between(2010, 2022)].copy()
    sub["Renewable_Share_Percent"] = sub[ren_cols].sum(axis=1, min_count=1)
    sub["Selected_Trade_Balance_USD"] = (
        sub["Trade_Selected_Commodities_Exports_USD"] - sub["Trade_Selected_Commodities_Imports_USD"]
    )
    sub["GDP_Per_Capita_USD"] = sub["gdp_current_usd"] / sub["population"]

    metrics = [
        "water_stress",
        "average_precipitation",
        "GDP_Per_Capita_USD",
        "Food_Wheat_Yield",
        "Food_Rice_Yield",
        "Energy_Total_Intensity_gCO2e_kWh",
        "Renewable_Share_Percent",
        "Selected_Trade_Balance_USD",
    ]
    cross = sub.groupby(["Country_ISO3", "Country_Name"], as_index=False)[metrics].mean()
    cross.to_csv(OUT / "cross_domain_2010_2022_country_means.csv", index=False)

    # Pakistan vs regional peers & global 30-country distribution (2010-2022 window + latest)
    pak_rows = []
    for m in metrics:
        s = cross[m].dropna()
        pak_val = cross.loc[cross["Country_ISO3"] == "PAK", m].iloc[0]
        peer_med = cross.loc[cross["Country_ISO3"].isin(PEERS) & (cross["Country_ISO3"] != "PAK"), m].median()
        glob_med = s.median()
        glob_mean = s.mean()
        pct_rank = float((s <= pak_val).mean() * 100) if pd.notna(pak_val) and len(s) > 0 else np.nan
        pak_rows.append({
            "Indicator": m,
            "Window": "2010-2022 mean",
            "PAK_Value": pak_val,
            "Regional_Peers_Median": peer_med,
            "Global_30_Median": glob_med,
            "Global_30_Mean": glob_mean,
            "PAK_Percentile_In_Sample": round(pct_rank, 1),
            "Countries_With_Data": int(len(s)),
        })
    pd.DataFrame(pak_rows).to_csv(OUT / "pakistan_vs_peers_summary.csv", index=False)

    # Pakistan vs peer time-series comparison plot for 4 key cross-domain metrics
    peer_df = df.copy()
    peer_df["Renewable_Share_Percent"] = peer_df[ren_cols].sum(axis=1, min_count=1)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    plot_specs = [
        ("water_stress", "Water Stress (%)"),
        ("Food_Wheat_Yield", "Wheat Yield (kg/ha)"),
        ("Energy_Total_Intensity_gCO2e_kWh", "Power Emissions Intensity (gCO2e/kWh)"),
        ("Renewable_Share_Percent", "Renewable Electricity Share (%)"),
    ]
    focus_peers = ["PAK", "IND", "BGD", "TUR", "EGY"]
    for ax, (col, title) in zip(axes.flat, plot_specs):
        for iso in focus_peers:
            csub = peer_df[peer_df["Country_ISO3"] == iso].dropna(subset=[col])
            lw = 2.6 if iso == "PAK" else 1.4
            alpha = 1.0 if iso == "PAK" else 0.75
            ax.plot(csub["Year"], csub[col], marker="o", markersize=3, linewidth=lw, alpha=alpha, label=iso)
        ax.set_title(title)
        ax.set_xlabel("Year")
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8)
    fig.suptitle("Pakistan vs Selected Peers — Cross-Domain Trends", fontsize=13)
    fig.tight_layout()
    fig.savefig(PLOTS / "pakistan_vs_peers_trends.png", dpi=160)
    plt.close(fig)


def main():
    df = pd.read_csv(DATA)
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype(int)
    df = df.sort_values(["Country_ISO3", "Year"]).reset_index(drop=True)

    plot_trends_and_distributions(df)
    eda_food(df)
    eda_water_climate(df)
    eda_energy(df)
    eda_trade(df)
    eda_cross_domain_and_pakistan(df)

    print("EDA tables and plots saved to:", OUT)


if __name__ == "__main__":
    main()
