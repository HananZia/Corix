import json
from pathlib import Path
import platform
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# Phase 6c: train and evaluate v2 log-growth and multi-target forecast models

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "analysis" / "country_year_engineered.csv"
EVAL_DIR = ROOT / "reports" / "model_evaluation"
MODELS_DIR = ROOT / "models"

EVAL_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42


# Compute symmetric mean absolute percentage error (sMAPE) in percent
def smape(actual: np.ndarray, predicted: np.ndarray) -> float:
    denom = np.abs(actual) + np.abs(predicted)
    mask = denom > 0
    if not mask.any():
        return np.nan
    return float(np.mean(200.0 * np.abs(predicted[mask] - actual[mask]) / denom[mask]))


# Compute MAE, RMSE, sMAPE, and bias for one target/model/split evaluation
def eval_row(target_name: str, unit: str, model_name: str, split_name: str, part: pd.DataFrame, pred: np.ndarray) -> dict:
    actual = part["target_next_year"].to_numpy(dtype=float)
    pred_arr = np.asarray(pred, dtype=float)
    return {
        "target": target_name,
        "unit": unit,
        "model": model_name,
        "split": split_name,
        "years": f"{int(part['year_to_predict'].min())}-{int(part['year_to_predict'].max())}",
        "n": int(len(part)),
        "countries": int(part["Country_ISO3"].nunique()),
        "MAE": float(mean_absolute_error(actual, pred_arr)),
        "RMSE": float(mean_squared_error(actual, pred_arr) ** 0.5),
        "sMAPE_Percent": smape(actual, pred_arr),
        "Mean_Bias": float(np.mean(pred_arr - actual)),
    }


# Build leakage-free t+1 target and strictly contemporaneous/lagged predictors
def build_common_lagged_frame(df: pd.DataFrame, target_col: str) -> pd.DataFrame:
    work = df.sort_values(["Country_ISO3", "Year"]).reset_index(drop=True).copy()
    work[target_col] = pd.to_numeric(work[target_col], errors="coerce")
    g = work.groupby("Country_ISO3", group_keys=False)

    work["target_next_year"] = g[target_col].shift(-1)
    work["target_lag_1"] = g[target_col].shift(0)
    work["target_lag_2"] = g[target_col].shift(1)
    work["year_to_predict"] = work["Year"] + 1
    work["target_yoy_diff_t"] = work["target_lag_1"] - work["target_lag_2"]
    work["target_yoy_pct_t"] = np.where(
        work["target_lag_2"] > 0,
        (work["target_lag_1"] - work["target_lag_2"]) / work["target_lag_2"],
        np.nan,
    )

    work["gdp_lag_1"] = g["gdp_current_usd"].shift(0)
    work["gdp_lag_2"] = g["gdp_current_usd"].shift(1)
    work["gdp_yoy_pct_t"] = np.where(
        work["gdp_lag_2"] > 0,
        (work["gdp_lag_1"] - work["gdp_lag_2"]) / work["gdp_lag_2"],
        np.nan,
    )
    work["log_gdp_t"] = np.where(work["gdp_lag_1"] > 0, np.log1p(work["gdp_lag_1"]), np.nan)
    work["log_gdp_per_capita_t"] = np.where(
        work["GDP_Per_Capita_USD"] > 0, np.log1p(work["GDP_Per_Capita_USD"]), np.nan
    )

    work["pop_lag_1"] = g["population"].shift(0)
    work["pop_lag_2"] = g["population"].shift(1)
    work["pop_yoy_pct_t"] = np.where(
        work["pop_lag_2"] > 0,
        (work["pop_lag_1"] - work["pop_lag_2"]) / work["pop_lag_2"],
        np.nan,
    )
    work["log_population_t"] = np.where(work["pop_lag_1"] > 0, np.log1p(work["pop_lag_1"]), np.nan)

    work["inflation_t"] = work["inflation"]
    work["water_stress_t"] = work["water_stress"]
    work["precip_t"] = work["average_precipitation"]
    work["capacity_gw_t"] = work["Energy_Total_Capacity_GW"]
    work["gen_per_cap_mwh_t"] = work["Energy_Generation_Per_Capita_MWh"]
    work["renewable_share_t"] = work["Energy_Renewable_Share_Percent"]
    work["fossil_share_t"] = work["Energy_Fossil_Share_Percent"]
    work["nuclear_share_t"] = work["Energy_Share_Nuclear_Percent"].fillna(0.0)
    work["coal_share_t"] = work["Energy_Share_Coal_Percent"]
    work["gas_share_t"] = work["Energy_Share_Gas_Percent"]
    work["intensity_gco2_kwh_t"] = work["Energy_Total_Intensity_gCO2e_kWh"]
    work["wheat_area_ha_t"] = work["Food_Wheat_Area_harvested"]
    work["log_trade_imports_t"] = np.where(
        work["Trade_Selected_Commodities_Imports_USD"] > 0,
        np.log1p(work["Trade_Selected_Commodities_Imports_USD"]),
        np.nan,
    )
    work["log_trade_exports_t"] = np.where(
        work["Trade_Selected_Commodities_Exports_USD"] > 0,
        np.log1p(work["Trade_Selected_Commodities_Exports_USD"]),
        np.nan,
    )

    return work.dropna(subset=["target_next_year", "target_lag_1", "target_lag_2"]).copy()


# Train and compare v2 log-growth models against v1 delta and persistence on electricity generation
def run_generation_v2(df: pd.DataFrame) -> tuple[list[dict], pd.DataFrame, pd.DataFrame, dict]:
    target_col = "Energy_Total_Generation_TWh"
    fc = build_common_lagged_frame(df, target_col)

    train = fc[fc["year_to_predict"] <= 2018].copy()
    valid = fc[fc["year_to_predict"].between(2019, 2021)].copy()
    test = fc[fc["year_to_predict"].between(2022, 2025)].copy()

    # Scale-free + macro/energy features for log-growth models (avoids big-country scale dominance)
    growth_features = [
        "target_yoy_pct_t",
        "log_gdp_per_capita_t",
        "gdp_yoy_pct_t",
        "pop_yoy_pct_t",
        "inflation_t",
        "renewable_share_t",
        "fossil_share_t",
        "nuclear_share_t",
        "intensity_gco2_kwh_t",
        "gen_per_cap_mwh_t",
    ]
    # Full features for delta comparison
    delta_features = [
        "target_lag_1",
        "target_lag_2",
        "target_yoy_diff_t",
        "target_yoy_pct_t",
        "log_gdp_t",
        "gdp_yoy_pct_t",
        "log_population_t",
        "pop_yoy_pct_t",
        "inflation_t",
        "capacity_gw_t",
        "renewable_share_t",
        "fossil_share_t",
        "intensity_gco2_kwh_t",
        "log_trade_imports_t",
        "log_trade_exports_t",
    ]

    y_train_delta = train["target_next_year"] - train["target_lag_1"]
    y_train_log = np.log(train["target_next_year"] / train["target_lag_1"])

    models = {}

    rf_delta = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("regressor", RandomForestRegressor(n_estimators=400, max_depth=5, min_samples_leaf=3, random_state=SEED, n_jobs=1)),
    ])
    rf_delta.fit(train[delta_features], y_train_delta)
    models["RandomForest_Delta_Multi_v1"] = {
        "pipe": rf_delta,
        "feats": delta_features,
        "mode": "delta",
        "pred": lambda m, part: part["target_lag_1"].to_numpy() + m.predict(part[delta_features]),
    }

    ridge_log = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("regressor", Ridge(alpha=10.0, random_state=SEED)),
    ])
    ridge_log.fit(train[growth_features], y_train_log)
    models["Ridge_LogGrowth_v2"] = {
        "pipe": ridge_log,
        "feats": growth_features,
        "mode": "log_growth",
        "pred": lambda m, part: part["target_lag_1"].to_numpy() * np.exp(m.predict(part[growth_features])),
    }

    rf_log = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("regressor", RandomForestRegressor(n_estimators=400, max_depth=5, min_samples_leaf=4, random_state=SEED, n_jobs=1)),
    ])
    rf_log.fit(train[growth_features], y_train_log)
    models["RandomForest_LogGrowth_v2"] = {
        "pipe": rf_log,
        "feats": growth_features,
        "mode": "log_growth",
        "pred": lambda m, part: part["target_lag_1"].to_numpy() * np.exp(m.predict(part[growth_features])),
    }

    hgb_log = HistGradientBoostingRegressor(
        max_depth=3,
        learning_rate=0.05,
        max_iter=150,
        min_samples_leaf=10,
        random_state=SEED,
    )
    hgb_log.fit(train[growth_features], y_train_log)
    models["HistGB_LogGrowth_v2"] = {
        "pipe": hgb_log,
        "feats": growth_features,
        "mode": "log_growth",
        "pred": lambda m, part: part["target_lag_1"].to_numpy() * np.exp(m.predict(part[growth_features])),
    }

    rows = [
        eval_row(target_col, "TWh", "Persistence_Baseline", "validation", valid, valid["target_lag_1"]),
        eval_row(target_col, "TWh", "Persistence_Baseline", "test", test, test["target_lag_1"]),
    ]
    test_preds = test[["Country_ISO3", "Country_Name", "Year", "year_to_predict", "target_lag_1", "target_next_year"]].copy()
    test_preds["target"] = target_col
    test_preds["Persistence_Pred"] = test_preds["target_lag_1"]

    val_scores = {}
    for name, spec in models.items():
        vp = spec["pred"](spec["pipe"], valid)
        tp = spec["pred"](spec["pipe"], test)
        vr = eval_row(target_col, "TWh", name, "validation", valid, vp)
        tr = eval_row(target_col, "TWh", name, "test", test, tp)
        rows.extend([vr, tr])
        val_scores[name] = vr["MAE"]
        test_preds[f"{name}_Pred"] = tp

    # Select best v2 log-growth model on validation MAE
    v2_names = [n for n in models if n.endswith("_v2")]
    best_v2_name = min(v2_names, key=lambda n: val_scores[n])
    best_v2 = models[best_v2_name]
    joblib.dump(best_v2["pipe"], MODELS_DIR / "v2_generation_loggrowth_pipeline.joblib")

    # Country-level comparison on test split (Persistence vs Delta_v1 vs Best LogGrowth_v2)
    country_comp = test_preds[["Country_ISO3", "Country_Name", "year_to_predict", "target_next_year", "Persistence_Pred", "RandomForest_Delta_Multi_v1_Pred", f"{best_v2_name}_Pred"]].copy()
    country_comp["Persist_AE"] = (country_comp["Persistence_Pred"] - country_comp["target_next_year"]).abs()
    country_comp["Delta_v1_AE"] = (country_comp["RandomForest_Delta_Multi_v1_Pred"] - country_comp["target_next_year"]).abs()
    country_comp["LogGrowth_v2_AE"] = (country_comp[f"{best_v2_name}_Pred"] - country_comp["target_next_year"]).abs()
    country_summary = (
        country_comp.groupby(["Country_ISO3", "Country_Name"], as_index=False)
        .agg(
            n=("year_to_predict", "size"),
            mean_actual_twh=("target_next_year", "mean"),
            persistence_mae=("Persist_AE", "mean"),
            delta_v1_mae=("Delta_v1_AE", "mean"),
            loggrowth_v2_mae=("LogGrowth_v2_AE", "mean"),
        )
        .sort_values("mean_actual_twh", ascending=False)
    )
    country_summary["v2_model_name"] = best_v2_name
    country_summary["v2_beats_persistence"] = country_summary["loggrowth_v2_mae"] < country_summary["persistence_mae"]
    country_summary["v2_beats_delta_v1"] = country_summary["loggrowth_v2_mae"] < country_summary["delta_v1_mae"]

    pred_out = test[["Country_ISO3", "Country_Name", "Year", "year_to_predict", "target_lag_1", "target_next_year"]].copy()
    pred_out["target"] = target_col
    pred_out["unit"] = "TWh"
    pred_out["best_v2_model"] = best_v2_name
    pred_out["persistence_pred"] = test_preds["Persistence_Pred"]
    pred_out["model_pred"] = test_preds[f"{best_v2_name}_Pred"]

    meta = {
        "target": target_col,
        "best_v2_model": best_v2_name,
        "features": best_v2["feats"],
        "mode": best_v2["mode"],
        "countries_beating_persistence_v2": int(country_summary["v2_beats_persistence"].sum()),
        "countries_beating_persistence_delta_v1": int((country_summary["delta_v1_mae"] < country_summary["persistence_mae"]).sum()),
        "total_test_countries": int(len(country_summary)),
    }
    return rows, country_summary, pred_out, meta


# Train and evaluate delta-based models for a secondary forecast target
def run_secondary_target(
    df: pd.DataFrame,
    target_col: str,
    unit: str,
    features: list[str],
    test_end_year: int,
    artifact_name: str,
) -> tuple[list[dict], pd.DataFrame, dict]:
    fc = build_common_lagged_frame(df, target_col)
    train = fc[fc["year_to_predict"] <= 2018].copy()
    valid = fc[fc["year_to_predict"].between(2019, 2021)].copy()
    test = fc[fc["year_to_predict"].between(2022, test_end_year)].copy()

    y_train_delta = train["target_next_year"] - train["target_lag_1"]

    ridge_delta = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("regressor", Ridge(alpha=10.0, random_state=SEED)),
    ])
    ridge_delta.fit(train[features], y_train_delta)

    rf_delta = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("regressor", RandomForestRegressor(n_estimators=400, max_depth=4, min_samples_leaf=4, random_state=SEED, n_jobs=1)),
    ])
    rf_delta.fit(train[features], y_train_delta)

    hgb_delta = HistGradientBoostingRegressor(
        max_depth=3,
        learning_rate=0.05,
        max_iter=120,
        min_samples_leaf=10,
        random_state=SEED,
    )
    hgb_delta.fit(train[features], y_train_delta)

    candidates = {
        "Ridge_Delta_v2": ridge_delta,
        "RandomForest_Delta_v2": rf_delta,
        "HistGB_Delta_v2": hgb_delta,
    }

    rows = [
        eval_row(target_col, unit, "Persistence_Baseline", "validation", valid, valid["target_lag_1"]),
        eval_row(target_col, unit, "Persistence_Baseline", "test", test, test["target_lag_1"]),
    ]
    val_mae = {}
    for name, mdl in candidates.items():
        vp = valid["target_lag_1"].to_numpy() + mdl.predict(valid[features])
        tp = test["target_lag_1"].to_numpy() + mdl.predict(test[features])
        vr = eval_row(target_col, unit, name, "validation", valid, vp)
        tr = eval_row(target_col, unit, name, "test", test, tp)
        rows.extend([vr, tr])
        val_mae[name] = vr["MAE"]

    best_name = min(val_mae, key=val_mae.get)
    best_mdl = candidates[best_name]
    joblib.dump(best_mdl, MODELS_DIR / artifact_name)

    pred_out = test[["Country_ISO3", "Country_Name", "Year", "year_to_predict", "target_lag_1", "target_next_year"]].copy()
    pred_out["target"] = target_col
    pred_out["unit"] = unit
    pred_out["best_v2_model"] = best_name
    pred_out["persistence_pred"] = test["target_lag_1"]
    pred_out["model_pred"] = test["target_lag_1"].to_numpy() + best_mdl.predict(test[features])

    meta = {
        "target": target_col,
        "unit": unit,
        "best_v2_model": best_name,
        "features": features,
        "train_n": int(len(train)),
        "valid_n": int(len(valid)),
        "test_n": int(len(test)),
    }
    return rows, pred_out, meta


def main():
    df = pd.read_csv(DATA)

    # 1. Primary target v2 (log-growth vs delta_v1 vs persistence)
    gen_rows, gen_country, gen_preds, gen_meta = run_generation_v2(df)

    # 2. Secondary target 1: Power grid carbon emissions intensity
    intensity_features = [
        "target_lag_1",
        "target_lag_2",
        "target_yoy_diff_t",
        "target_yoy_pct_t",
        "renewable_share_t",
        "fossil_share_t",
        "nuclear_share_t",
        "coal_share_t",
        "gas_share_t",
        "log_gdp_per_capita_t",
        "gdp_yoy_pct_t",
        "gen_per_cap_mwh_t",
    ]
    int_rows, int_preds, int_meta = run_secondary_target(
        df,
        "Energy_Total_Intensity_gCO2e_kWh",
        "gCO2e/kWh",
        intensity_features,
        2025,
        "v2_intensity_pipeline.joblib",
    )

    # 3. Secondary target 2: Wheat yield (23 countries, 2010-2024)
    wheat_features = [
        "target_lag_1",
        "target_lag_2",
        "target_yoy_diff_t",
        "target_yoy_pct_t",
        "wheat_area_ha_t",
        "water_stress_t",
        "precip_t",
        "log_gdp_per_capita_t",
        "log_population_t",
        "log_trade_imports_t",
        "log_trade_exports_t",
    ]
    wht_rows, wht_preds, wht_meta = run_secondary_target(
        df,
        "Food_Wheat_Yield",
        "kg/ha",
        wheat_features,
        2024,
        "v2_wheat_yield_pipeline.joblib",
    )

    metrics_df = pd.DataFrame(gen_rows + int_rows + wht_rows)
    base_lookup = (
        metrics_df[metrics_df["model"] == "Persistence_Baseline"]
        .set_index(["target", "split"])[["MAE", "RMSE"]]
        .to_dict("index")
    )
    metrics_df["Beats_Persistence_MAE"] = metrics_df.apply(
        lambda r: r["MAE"] < base_lookup[(r["target"], r["split"])]["MAE"], axis=1
    )
    metrics_df["Beats_Persistence_RMSE"] = metrics_df.apply(
        lambda r: r["RMSE"] < base_lookup[(r["target"], r["split"])]["RMSE"], axis=1
    )
    metrics_df.to_csv(EVAL_DIR / "v2_multi_target_metrics.csv", index=False)
    gen_country.to_csv(EVAL_DIR / "v2_generation_country_comparison.csv", index=False)

    all_preds = pd.concat([gen_preds, int_preds, wht_preds], ignore_index=True)
    all_preds.to_csv(EVAL_DIR / "v2_all_target_test_predictions.csv", index=False)

    # Comparison plot across the 3 targets (Test sMAPE %: Persistence vs Best v2)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5))
    for ax, tgt in zip(axes, ["Energy_Total_Generation_TWh", "Energy_Total_Intensity_gCO2e_kWh", "Food_Wheat_Yield"]):
        sub = metrics_df[(metrics_df["target"] == tgt) & (metrics_df["split"] == "test")].copy()
        ax.barh(sub["model"], sub["sMAPE_Percent"], color=["#7f7f7f" if "Persistence" in m else "#2b7bba" for m in sub["model"]])
        ax.set_title(tgt.replace("_", " "), fontsize=9)
        ax.set_xlabel("Test sMAPE (%)")
        ax.grid(True, alpha=0.2)
    fig.suptitle("v2 Multi-Target Test sMAPE Comparison (Lower is Better)", fontsize=11)
    fig.tight_layout()
    fig.savefig(EVAL_DIR / "v2_multi_target_comparison.png", dpi=160)
    plt.close(fig)

    v2_meta = {
        "project": "Corix",
        "version": "v2",
        "random_seed": SEED,
        "targets": [gen_meta, int_meta, wht_meta],
        "environment": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
        },
    }
    with (MODELS_DIR / "v2_models_metadata.json").open("w", encoding="utf-8") as f:
        json.dump(v2_meta, f, indent=2)

    print("=== V2 MULTI-TARGET METRICS ===")
    print(metrics_df.to_string(index=False))
    print("\n=== V2 GENERATION COUNTRY WINS ===")
    print(
        f"Countries beating persistence (LogGrowth v2 '{gen_meta['best_v2_model']}'): "
        f"{gen_meta['countries_beating_persistence_v2']}/{gen_meta['total_test_countries']} | "
        f"(Delta v1): {gen_meta['countries_beating_persistence_delta_v1']}/{gen_meta['total_test_countries']}"
    )


if __name__ == "__main__":
    main()
