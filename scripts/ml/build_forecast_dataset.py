from pathlib import Path
import numpy as np
import pandas as pd

# ============================================================
# Corix — PHASE 5: BUILD FORECAST DATASET (NO LEAKAGE)
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "data" / "analysis" / "country_year_engineered.csv"
OUT = ROOT / "data" / "analysis"
OUT.mkdir(parents=True, exist_ok=True)

TARGET = "Energy_Total_Generation_TWh"


def main():
    df = pd.read_csv(INPUT).sort_values(["Country_ISO3", "Year"]).reset_index(drop=True)
    if TARGET not in df.columns:
        raise KeyError(f"Target not found: {TARGET}")

    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    g = df.groupby("Country_ISO3", group_keys=False)

    # Target at t+1; all predictors strictly observed at <= t
    df["target_next_year"] = g[TARGET].shift(-1)
    df["target_lag_1"] = g[TARGET].shift(0)
    df["target_lag_2"] = g[TARGET].shift(1)
    df["year_to_predict"] = df["Year"] + 1

    df["target_yoy_diff_t"] = df["target_lag_1"] - df["target_lag_2"]
    df["target_yoy_pct_t"] = np.where(
        df["target_lag_2"] > 0,
        (df["target_lag_1"] - df["target_lag_2"]) / df["target_lag_2"],
        np.nan,
    )

    # Lagged macro/energy/trade predictors (observed at year t)
    df["gdp_lag_1"] = g["gdp_current_usd"].shift(0)
    df["gdp_lag_2"] = g["gdp_current_usd"].shift(1)
    df["gdp_yoy_pct_t"] = np.where(
        df["gdp_lag_2"] > 0,
        (df["gdp_lag_1"] - df["gdp_lag_2"]) / df["gdp_lag_2"],
        np.nan,
    )
    df["log_gdp_t"] = np.where(df["gdp_lag_1"] > 0, np.log1p(df["gdp_lag_1"]), np.nan)

    df["pop_lag_1"] = g["population"].shift(0)
    df["pop_lag_2"] = g["population"].shift(1)
    df["pop_yoy_pct_t"] = np.where(
        df["pop_lag_2"] > 0,
        (df["pop_lag_1"] - df["pop_lag_2"]) / df["pop_lag_2"],
        np.nan,
    )
    df["log_population_t"] = np.where(df["pop_lag_1"] > 0, np.log1p(df["pop_lag_1"]), np.nan)

    df["inflation_t"] = df["inflation"]
    df["capacity_gw_t"] = df["Energy_Total_Capacity_GW"]
    df["renewable_share_t"] = df["Energy_Renewable_Share_Percent"]
    df["fossil_share_t"] = df["Energy_Fossil_Share_Percent"]
    df["intensity_gco2_kwh_t"] = df["Energy_Total_Intensity_gCO2e_kWh"]
    df["log_trade_imports_t"] = np.where(
        df["Trade_Selected_Commodities_Imports_USD"] > 0,
        np.log1p(df["Trade_Selected_Commodities_Imports_USD"]),
        np.nan,
    )
    df["log_trade_exports_t"] = np.where(
        df["Trade_Selected_Commodities_Exports_USD"] > 0,
        np.log1p(df["Trade_Selected_Commodities_Exports_USD"]),
        np.nan,
    )

    # Informative missingness flags for optional predictors
    df["capacity_t_missing"] = df["capacity_gw_t"].isna().astype(int)
    df["gdp_yoy_t_missing"] = df["gdp_yoy_pct_t"].isna().astype(int)
    df["trade_t_missing"] = df["log_trade_imports_t"].isna().astype(int)

    # Keep only rows where target_next_year and target lags are present (never impute target)
    forecast = df.dropna(subset=["target_next_year", "target_lag_1", "target_lag_2"]).copy()
    forecast = forecast.sort_values(["year_to_predict", "Country_ISO3"]).reset_index(drop=True)

    out_path = OUT / "forecast_dataset.csv"
    forecast.to_csv(out_path, index=False)

    print("Target:", TARGET)
    print("Forecast examples:", len(forecast))
    print("Countries represented:", forecast["Country_ISO3"].nunique())
    print("Prediction years:", int(forecast["year_to_predict"].min()), "-", int(forecast["year_to_predict"].max()))
    print("Saved:", out_path)


if __name__ == "__main__":
    main()
