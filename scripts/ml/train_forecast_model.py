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
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# Phase 5 & 6: train and evaluate t+1 electricity generation forecast models (v1)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "analysis" / "forecast_dataset.csv"
EVAL_DIR = ROOT / "reports" / "model_evaluation"
MODELS_DIR = ROOT / "models"

EVAL_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
TARGET = "target_next_year"
YEAR = "year_to_predict"

LAG_FEATURES = ["target_lag_1", "target_lag_2"]
MULTI_FEATURES = [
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
    "capacity_t_missing",
    "gdp_yoy_t_missing",
    "trade_t_missing",
]


# Compute symmetric mean absolute percentage error (sMAPE) in percent
def smape(actual: np.ndarray, predicted: np.ndarray) -> float:
    denom = np.abs(actual) + np.abs(predicted)
    mask = denom > 0
    if not mask.any():
        return np.nan
    return float(np.mean(200.0 * np.abs(predicted[mask] - actual[mask]) / denom[mask]))


# Compute standard regression metrics for one model on a chronological split
def evaluate(model_name: str, split_name: str, part: pd.DataFrame, predicted: np.ndarray) -> dict:
    actual = part[TARGET].to_numpy(dtype=float)
    pred = np.asarray(predicted, dtype=float)
    return {
        "model": model_name,
        "split": split_name,
        "years": f"{int(part[YEAR].min())}-{int(part[YEAR].max())}",
        "n": int(len(part)),
        "countries": int(part["Country_ISO3"].nunique()),
        "MAE_TWh": float(mean_absolute_error(actual, pred)),
        "RMSE_TWh": float(mean_squared_error(actual, pred) ** 0.5),
        "sMAPE_Percent": smape(actual, pred),
        "Mean_Bias_TWh": float(np.mean(pred - actual)),
    }


def main():
    # Load forecast dataset and partition chronologically into train, validation, and test
    df = pd.read_csv(DATA)

    train = df[df[YEAR] <= 2018].copy()
    valid = df[df[YEAR].between(2019, 2021)].copy()
    test = df[df[YEAR].between(2022, 2025)].copy()

    if train.empty or valid.empty or test.empty:
        raise ValueError("A chronological split is empty; revise cut-off years after checking coverage.")

    split_summary = pd.DataFrame([
        {
            "split": name,
            "year_to_predict_min": int(part[YEAR].min()),
            "year_to_predict_max": int(part[YEAR].max()),
            "rows": int(len(part)),
            "countries": int(part["Country_ISO3"].nunique()),
        }
        for name, part in [("train", train), ("validation", valid), ("test", test)]
    ])
    split_summary.to_csv(EVAL_DIR / "forecast_split_summary.csv", index=False)

    # Candidate definitions (model selection uses validation ONLY)
    candidates = {}

    # 1. Starter RandomForest on lags only
    rf_lags = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("regressor", RandomForestRegressor(n_estimators=400, max_depth=5, min_samples_leaf=3, random_state=SEED, n_jobs=1)),
    ])
    rf_lags.fit(train[LAG_FEATURES], train[TARGET])
    candidates["RandomForest_Direct_Lags"] = {
        "pipeline": rf_lags,
        "features": LAG_FEATURES,
        "target_mode": "direct",
        "predict": lambda m, part: m.predict(part[LAG_FEATURES]),
    }

    # 2. RandomForest direct on multi-domain features
    rf_multi = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("regressor", RandomForestRegressor(n_estimators=400, max_depth=6, min_samples_leaf=3, random_state=SEED, n_jobs=1)),
    ])
    rf_multi.fit(train[MULTI_FEATURES], train[TARGET])
    candidates["RandomForest_Direct_Multi"] = {
        "pipeline": rf_multi,
        "features": MULTI_FEATURES,
        "target_mode": "direct",
        "predict": lambda m, part: m.predict(part[MULTI_FEATURES]),
    }

    # 3. Ridge regression direct on multi-domain features
    ridge_direct = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("regressor", Ridge(alpha=1.0, random_state=SEED)),
    ])
    ridge_direct.fit(train[MULTI_FEATURES], train[TARGET])
    candidates["Ridge_Direct_Multi"] = {
        "pipeline": ridge_direct,
        "features": MULTI_FEATURES,
        "target_mode": "direct",
        "predict": lambda m, part: m.predict(part[MULTI_FEATURES]),
    }

    # 4. RandomForest predicting YoY delta (reconstructed = target_lag_1 + pred_delta)
    y_train_delta = train[TARGET] - train["target_lag_1"]
    rf_delta = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("regressor", RandomForestRegressor(n_estimators=400, max_depth=5, min_samples_leaf=3, random_state=SEED, n_jobs=1)),
    ])
    rf_delta.fit(train[MULTI_FEATURES], y_train_delta)
    candidates["RandomForest_Delta_Multi"] = {
        "pipeline": rf_delta,
        "features": MULTI_FEATURES,
        "target_mode": "delta",
        "predict": lambda m, part: part["target_lag_1"].to_numpy() + m.predict(part[MULTI_FEATURES]),
    }

    # 5. Ridge predicting YoY log-growth (reconstructed = target_lag_1 * exp(pred_log_growth))
    y_train_log = np.log(train[TARGET] / train["target_lag_1"])
    ridge_log = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("regressor", Ridge(alpha=10.0, random_state=SEED)),
    ])
    ridge_log.fit(train[MULTI_FEATURES], y_train_log)
    candidates["Ridge_LogGrowth_Multi"] = {
        "pipeline": ridge_log,
        "features": MULTI_FEATURES,
        "target_mode": "log_growth",
        "predict": lambda m, part: part["target_lag_1"].to_numpy() * np.exp(m.predict(part[MULTI_FEATURES])),
    }

    # Evaluate Persistence baseline + all candidates on validation and test
    rows = []
    val_baseline = evaluate("Persistence_Baseline", "validation", valid, valid["target_lag_1"])
    test_baseline = evaluate("Persistence_Baseline", "test", test, test["target_lag_1"])
    rows.extend([val_baseline, test_baseline])

    val_mae_by_model = {}
    for name, spec in candidates.items():
        val_pred = spec["predict"](spec["pipeline"], valid)
        test_pred = spec["predict"](spec["pipeline"], test)
        val_res = evaluate(name, "validation", valid, val_pred)
        test_res = evaluate(name, "test", test, test_pred)
        rows.extend([val_res, test_res])
        val_mae_by_model[name] = val_res["MAE_TWh"]

    metrics_df = pd.DataFrame(rows)
    base_mae = {"validation": val_baseline["MAE_TWh"], "test": test_baseline["MAE_TWh"]}
    base_rmse = {"validation": val_baseline["RMSE_TWh"], "test": test_baseline["RMSE_TWh"]}
    metrics_df["Beats_Persistence_MAE"] = metrics_df.apply(lambda r: r["MAE_TWh"] < base_mae[r["split"]], axis=1)
    metrics_df["Beats_Persistence_RMSE"] = metrics_df.apply(lambda r: r["RMSE_TWh"] < base_rmse[r["split"]], axis=1)
    metrics_df.to_csv(EVAL_DIR / "forecast_model_metrics.csv", index=False)

    # Select best model strictly on validation MAE
    selected_name = min(val_mae_by_model, key=val_mae_by_model.get)
    selected_spec = candidates[selected_name]
    selected_pipeline = selected_spec["pipeline"]

    # Error breakdown on test split for selected model vs persistence
    test_eval = test[["Country_ISO3", "Country_Name", "Year", YEAR, "target_lag_1", TARGET]].copy()
    test_eval["Persistence_Pred_TWh"] = test_eval["target_lag_1"]
    test_eval["Selected_Model_Pred_TWh"] = selected_spec["predict"](selected_pipeline, test)
    test_eval["Persistence_Error_TWh"] = test_eval["Persistence_Pred_TWh"] - test_eval[TARGET]
    test_eval["Selected_Error_TWh"] = test_eval["Selected_Model_Pred_TWh"] - test_eval[TARGET]
    test_eval["Persistence_Abs_Error_TWh"] = test_eval["Persistence_Error_TWh"].abs()
    test_eval["Selected_Abs_Error_TWh"] = test_eval["Selected_Error_TWh"].abs()
    test_eval.to_csv(EVAL_DIR / "forecast_test_predictions.csv", index=False)

    err_by_country = (
        test_eval.groupby(["Country_ISO3", "Country_Name"], as_index=False)
        .agg(
            n=("Year", "size"),
            mean_actual_twh=(TARGET, "mean"),
            persistence_mae_twh=("Persistence_Abs_Error_TWh", "mean"),
            selected_mae_twh=("Selected_Abs_Error_TWh", "mean"),
            selected_bias_twh=("Selected_Error_TWh", "mean"),
        )
        .sort_values("selected_mae_twh", ascending=False)
    )
    total_abs_err = err_by_country["selected_mae_twh"].mul(err_by_country["n"]).sum()
    err_by_country["share_of_total_abs_error_pct"] = (
        (err_by_country["selected_mae_twh"] * err_by_country["n"]) / total_abs_err * 100.0
    ).round(2)
    err_by_country.to_csv(EVAL_DIR / "error_by_country_test.csv", index=False)

    err_by_year = (
        test_eval.groupby(YEAR, as_index=False)
        .agg(
            n=("Country_ISO3", "size"),
            persistence_mae_twh=("Persistence_Abs_Error_TWh", "mean"),
            selected_mae_twh=("Selected_Abs_Error_TWh", "mean"),
            selected_bias_twh=("Selected_Error_TWh", "mean"),
        )
    )
    err_by_year.to_csv(EVAL_DIR / "error_by_year_test.csv", index=False)

    # Plots: Actual vs Predicted and Residuals (Test set)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.scatter(test_eval[TARGET], test_eval["Selected_Model_Pred_TWh"], alpha=0.75, label=selected_name)
    max_val = max(test_eval[TARGET].max(), test_eval["Selected_Model_Pred_TWh"].max())
    ax.plot([0, max_val], [0, max_val], "r--", linewidth=1.5, label="Ideal y = x")
    ax.set_title(f"Test Set Actual vs Predicted — {selected_name} (2022-2025)")
    ax.set_xlabel("Actual Generation (TWh)")
    ax.set_ylabel("Predicted Generation (TWh)")
    ax.legend()
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(EVAL_DIR / "actual_vs_predicted_test.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(test_eval["Selected_Model_Pred_TWh"], test_eval["Selected_Error_TWh"], alpha=0.75)
    ax.axhline(0.0, color="red", linestyle="--", linewidth=1.2)
    ax.set_title(f"Test Residuals (Pred - Actual) — {selected_name}")
    ax.set_xlabel("Predicted Generation (TWh)")
    ax.set_ylabel("Residual (TWh)")
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(EVAL_DIR / "residuals_vs_predicted_test.png", dpi=160)
    plt.close(fig)

    top_err = err_by_country.head(12).sort_values("selected_mae_twh", ascending=True)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    y_pos = np.arange(len(top_err))
    ax.barh(y_pos - 0.18, top_err["persistence_mae_twh"], height=0.35, label="Persistence MAE")
    ax.barh(y_pos + 0.18, top_err["selected_mae_twh"], height=0.35, label=f"{selected_name} MAE")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(top_err["Country_ISO3"])
    ax.set_xlabel("Test MAE (TWh)")
    ax.set_title("Top-12 Highest Error Countries on Test Set (2022-2025)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(EVAL_DIR / "country_mae_comparison_test.png", dpi=160)
    plt.close(fig)

    # Permutation importance on validation set (computed in original TWh MAE space)
    feat_list = selected_spec["features"]

    def neg_mae_scorer(estimator, X_val, y_val_unused):
        part_tmp = valid.copy()
        # Replace feature slice with permuted X_val
        for idx, col in enumerate(feat_list):
            part_tmp[col] = X_val[:, idx] if isinstance(X_val, np.ndarray) else X_val[col].values
        preds = selected_spec["predict"](estimator, part_tmp)
        return -mean_absolute_error(valid[TARGET], preds)

    perm = permutation_importance(
        selected_pipeline,
        valid[feat_list],
        valid[TARGET],
        scoring=neg_mae_scorer,
        n_repeats=20,
        random_state=SEED,
    )
    perm_df = pd.DataFrame({
        "feature": feat_list,
        "importance_mean_twh_mae": perm.importances_mean,
        "importance_std_twh_mae": perm.importances_std,
    }).sort_values("importance_mean_twh_mae", ascending=False)
    perm_df.to_csv(EVAL_DIR / "permutation_importance_validation.csv", index=False)

    top_perm = perm_df.head(12).sort_values("importance_mean_twh_mae", ascending=True)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(top_perm["feature"], top_perm["importance_mean_twh_mae"], xerr=top_perm["importance_std_twh_mae"])
    ax.set_title(f"Validation Permutation Importance (Full Pipeline TWh MAE) — {selected_name}")
    ax.set_xlabel("Mean Increase in Validation MAE (TWh) when Permuted")
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(EVAL_DIR / "permutation_importance_validation.png", dpi=160)
    plt.close(fig)

    # Also compute permutation importance directly on the YoY delta target (for delta/log_growth models)
    if selected_spec["target_mode"] == "delta":
        y_val_delta = valid[TARGET] - valid["target_lag_1"]
        perm_delta = permutation_importance(
            selected_pipeline,
            valid[feat_list],
            y_val_delta,
            scoring="neg_mean_absolute_error",
            n_repeats=20,
            random_state=SEED,
        )
        perm_delta_df = pd.DataFrame({
            "feature": feat_list,
            "importance_mean_delta_twh_mae": perm_delta.importances_mean,
            "importance_std_delta_twh_mae": perm_delta.importances_std,
        }).sort_values("importance_mean_delta_twh_mae", ascending=False)
        perm_delta_df.to_csv(EVAL_DIR / "permutation_importance_delta_validation.csv", index=False)

        top_delta = perm_delta_df.head(12).sort_values("importance_mean_delta_twh_mae", ascending=True)
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.barh(top_delta["feature"], top_delta["importance_mean_delta_twh_mae"], xerr=top_delta["importance_std_delta_twh_mae"])
        ax.set_title(f"Validation Permutation Importance (YoY Delta Component) — {selected_name}")
        ax.set_xlabel("Mean Increase in YoY Delta MAE (TWh) when Permuted")
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        fig.savefig(EVAL_DIR / "permutation_importance_delta_validation.png", dpi=160)
        plt.close(fig)

    # Save fitted model artifact and full reproducibility metadata
    model_path = MODELS_DIR / "forecast_model_pipeline.joblib"
    joblib.dump(selected_pipeline, model_path)

    metadata = {
        "project": "Corix",
        "selected_model": selected_name,
        "target_column_in_model": "Energy_Total_Generation_TWh",
        "target_unit": "TWh",
        "forecast_horizon": "1 year ahead (t+1)",
        "target_mode": selected_spec["target_mode"],
        "features": feat_list,
        "random_seed": SEED,
        "splits": split_summary.to_dict(orient="records"),
        "metrics": metrics_df.to_dict(orient="records"),
        "environment": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "joblib": joblib.__version__,
        },
        "caveat": "Permutation importance reflects predictive contribution in this panel, not causal effect.",
    }
    with (MODELS_DIR / "forecast_model_metadata.json").open("w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print("Selected model (by validation MAE):", selected_name)
    print(metrics_df.to_string(index=False))
    print("Saved model to:", model_path)
    print("Saved evaluation outputs to:", EVAL_DIR)


if __name__ == "__main__":
    main()
