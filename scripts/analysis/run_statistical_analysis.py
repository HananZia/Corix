from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

# ============================================================
# Corix — PHASE 4: STATISTICAL ANALYSIS
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "data" / "analysis" / "country_year_engineered.csv"
OUT = ROOT / "reports" / "statistical_analysis"
OUT.mkdir(parents=True, exist_ok=True)

VARS = [
    "water_stress",
    "average_precipitation",
    "GDP_Per_Capita_USD",
    "inflation",
    "population",
    "Food_Wheat_Yield",
    "Food_Maize_Yield",
    "Food_Rice_Yield",
    "Energy_Total_Generation_TWh",
    "Energy_Total_Intensity_gCO2e_kWh",
    "Energy_Renewable_Share_Percent",
    "Energy_Fossil_Share_Percent",
    "Selected_Trade_Balance_USD",
    "Trade_Selected_Food_Balance_USD",
    "Trade_Selected_Energy_Balance_USD",
]


def pairwise_spearman(df: pd.DataFrame, cols: list[str], label: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute Spearman correlation matrix plus pairwise sample sizes and p-values."""
    num = df[cols].apply(pd.to_numeric, errors="coerce")
    corr = num.corr(method="spearman", min_periods=20)

    detail_rows = []
    for i, c1 in enumerate(cols):
        for j, c2 in enumerate(cols):
            if j <= i:
                continue
            pair = df[["Country_ISO3", "Year", c1, c2]].dropna(subset=[c1, c2])
            n_obs = len(pair)
            n_countries = int(pair["Country_ISO3"].nunique()) if n_obs > 0 else 0
            if n_obs >= 10 and pair[c1].nunique() > 1 and pair[c2].nunique() > 1:
                rho, pval = stats.spearmanr(pair[c1], pair[c2])
            else:
                rho, pval = np.nan, np.nan
            detail_rows.append({
                "analysis_level": label,
                "var_x": c1,
                "var_y": c2,
                "spearman_rho": round(float(rho), 4) if pd.notna(rho) else np.nan,
                "p_value": float(pval) if pd.notna(pval) else np.nan,
                "pairwise_n": int(n_obs),
                "countries_represented": n_countries,
            })

    return corr, pd.DataFrame(detail_rows)


def plot_corr_heatmap(corr: pd.DataFrame, title: str, out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 8))
    im = ax.imshow(corr.values, vmin=-1, vmax=1, cmap="coolwarm", aspect="auto")
    ax.set_xticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=65, ha="right", fontsize=8)
    ax.set_yticks(range(len(corr.index)))
    ax.set_yticklabels(corr.index, fontsize=8)
    fig.colorbar(im, ax=ax, label="Spearman correlation (rho)")
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def main():
    df = pd.read_csv(INPUT)
    available = [c for c in VARS if c in df.columns]

    # 1. Pooled Spearman correlations (all available country-year observations)
    pooled_corr, pooled_details = pairwise_spearman(df, available, "Pooled country-year (2010-2025)")
    pooled_corr.to_csv(OUT / "spearman_correlations_pooled.csv")
    plot_corr_heatmap(
        pooled_corr,
        "Pooled Spearman Correlation (Note: panel observations are not independent)",
        OUT / "correlation_matrix_pooled.png",
    )

    # 2. Between-country Spearman correlations (2010-2022 country means; avoids pseudo-replication)
    common = df[df["Year"].between(2010, 2022)].copy()
    country_means = (
        common.groupby("Country_ISO3", as_index=False)[available]
        .mean()
    )
    country_means["Year"] = 2010  # dummy year for helper
    between_corr, between_details = pairwise_spearman(
        country_means, available, "Between-country means (2010-2022, max n=30)"
    )
    between_corr.to_csv(OUT / "spearman_correlations_between_country.csv")
    plot_corr_heatmap(
        between_corr,
        "Between-Country Spearman Correlation (2010-2022 Country Means)",
        OUT / "correlation_matrix_between_country.png",
    )

    # 3. Two-way demeaned (country + year fixed effects) within-panel correlations (2010-2022)
    demeaned = common[["Country_ISO3", "Year"]].copy()
    for c in available:
        s = pd.to_numeric(common[c], errors="coerce")
        # Two-way within transformation on non-missing observations for each variable
        valid_mask = s.notna()
        res = pd.Series(np.nan, index=common.index, dtype=float)
        if valid_mask.sum() >= 30:
            sub = common.loc[valid_mask, ["Country_ISO3", "Year"]].copy()
            sub["val"] = s.loc[valid_mask]
            c_mean = sub.groupby("Country_ISO3")["val"].transform("mean")
            y_mean = sub.groupby("Year")["val"].transform("mean")
            g_mean = sub["val"].mean()
            res.loc[valid_mask] = sub["val"] - c_mean - y_mean + g_mean
        demeaned[c] = res

    within_corr, within_details = pairwise_spearman(
        demeaned, available, "Two-way demeaned within-country/year (2010-2022)"
    )
    within_corr.to_csv(OUT / "spearman_correlations_within_panel.csv")
    plot_corr_heatmap(
        within_corr,
        "Within-Panel Spearman Correlation (Country & Year Demeaned, 2010-2022)",
        OUT / "correlation_matrix_within_panel.png",
    )

    all_details = pd.concat([pooled_details, between_details, within_details], ignore_index=True)
    all_details.to_csv(OUT / "spearman_pairwise_details.csv", index=False)

    # 4. Non-parametric group comparison across SDG 6.4.2 water stress brackets (country-level means 2010-2022)
    ws_groups = (
        common.dropna(subset=["water_stress"])
        .groupby("Country_ISO3", as_index=False)[
            ["water_stress", "Food_Wheat_Yield", "Food_Rice_Yield", "Energy_Total_Intensity_gCO2e_kWh", "Energy_Renewable_Share_Percent", "GDP_Per_Capita_USD"]
        ]
        .mean()
    )
    ws_groups["Water_Stress_Group"] = np.where(
        ws_groups["water_stress"] >= 50.0,
        "High/Critical (>=50%)",
        "Lower (<50%)",
    )
    group_rows = []
    for metric in ["Food_Wheat_Yield", "Food_Rice_Yield", "Energy_Total_Intensity_gCO2e_kWh", "Energy_Renewable_Share_Percent", "GDP_Per_Capita_USD"]:
        g_high = ws_groups.loc[ws_groups["Water_Stress_Group"] == "High/Critical (>=50%)", metric].dropna()
        g_low = ws_groups.loc[ws_groups["Water_Stress_Group"] == "Lower (<50%)", metric].dropna()
        if len(g_high) >= 3 and len(g_low) >= 3:
            u_stat, p_val = stats.mannwhitneyu(g_high, g_low, alternative="two-sided")
        else:
            u_stat, p_val = np.nan, np.nan
        group_rows.append({
            "metric": metric,
            "n_high_critical_countries": int(len(g_high)),
            "median_high_critical": float(g_high.median()) if len(g_high) else np.nan,
            "n_lower_stress_countries": int(len(g_low)),
            "median_lower_stress": float(g_low.median()) if len(g_low) else np.nan,
            "mann_whitney_u": float(u_stat) if pd.notna(u_stat) else np.nan,
            "p_value": float(p_val) if pd.notna(p_val) else np.nan,
            "caveat": "Observational cross-country comparison (2010-2022 means); non-causal.",
        })
    pd.DataFrame(group_rows).to_csv(OUT / "water_stress_group_comparisons.csv", index=False)

    print("Statistical analysis outputs saved to:", OUT)


if __name__ == "__main__":
    main()
