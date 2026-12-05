from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# ============================================================
# Corix — PHASE 5B: COUNTRY CLUSTERING (SECONDARY ANALYSIS)
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "analysis" / "country_year_engineered.csv"
OUT = ROOT / "reports" / "model_evaluation"
OUT.mkdir(parents=True, exist_ok=True)

SEED = 42


def main():
    df = pd.read_csv(DATA)

    # Documented 5-year reference window prior to 2023-2025 water_stress reporting gaps
    period = df[df["Year"].between(2018, 2022)].copy()

    raw_features = [
        "water_stress",
        "GDP_Per_Capita_USD",
        "Energy_Renewable_Share_Percent",
        "Energy_Total_Intensity_gCO2e_kWh",
        "Energy_Generation_Per_Capita_MWh",
    ]

    country = period.groupby(["Country_ISO3", "Country_Name"], as_index=False)[raw_features].mean()
    # Require at least 4 of 5 indicators present so we don't impute an entire missing domain (e.g. PHL energy)
    before_n = len(country)
    country = country.dropna(thresh=4 + 2).reset_index(drop=True)  # +2 for ISO3 and Name
    print(f"Clustering countries retained (2018-2022, >=4/5 features): {len(country)} of {before_n}")

    # Log-transform right-skewed positive indicators before standardization
    X = pd.DataFrame({
        "log_water_stress": np.log1p(country["water_stress"]),
        "log_GDP_Per_Capita_USD": np.log1p(country["GDP_Per_Capita_USD"]),
        "Energy_Renewable_Share_Percent": country["Energy_Renewable_Share_Percent"],
        "Energy_Total_Intensity_gCO2e_kWh": country["Energy_Total_Intensity_gCO2e_kWh"],
        "log_Energy_Generation_Per_Capita_MWh": np.log1p(country["Energy_Generation_Per_Capita_MWh"]),
    })

    prep = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
    ])
    X_scaled = prep.fit_transform(X)

    # Compare multiple cluster counts k = 2..6
    k_rows = []
    for k in range(2, 7):
        km = KMeans(n_clusters=k, random_state=SEED, n_init=20)
        labels_k = km.fit_predict(X_scaled)
        sil = float(silhouette_score(X_scaled, labels_k))
        k_rows.append({
            "k": k,
            "inertia": float(km.inertia_),
            "silhouette_score": round(sil, 4),
        })
    k_df = pd.DataFrame(k_rows)
    k_df.to_csv(OUT / "cluster_k_selection.csv", index=False)

    best_k = int(k_df.sort_values(["silhouette_score", "k"], ascending=[False, True]).iloc[0]["k"])
    final_km = KMeans(n_clusters=best_k, random_state=SEED, n_init=20)
    country["Cluster"] = final_km.fit_predict(X_scaled)
    country["Reference_Window"] = "2018-2022"
    country.to_csv(OUT / "country_clusters.csv", index=False)

    # Cluster profiles on original interpretable units (cluster IDs are descriptive, not rankings)
    profile = (
        country.groupby("Cluster", as_index=False)
        .agg(
            country_count=("Country_ISO3", "size"),
            countries=("Country_ISO3", lambda s: ", ".join(sorted(s))),
            water_stress_median=("water_stress", "median"),
            gdp_per_capita_median=("GDP_Per_Capita_USD", "median"),
            renewable_share_median=("Energy_Renewable_Share_Percent", "median"),
            intensity_gco2_kwh_median=("Energy_Total_Intensity_gCO2e_kWh", "median"),
            gen_per_capita_mwh_median=("Energy_Generation_Per_Capita_MWh", "median"),
        )
    )
    profile.to_csv(OUT / "cluster_profiles.csv", index=False)

    # Visualization: Silhouette by k + PCA 2D projection
    pca = PCA(n_components=2, random_state=SEED)
    coords = pca.fit_transform(X_scaled)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    ax1.plot(k_df["k"], k_df["silhouette_score"], marker="o", linewidth=2)
    ax1.axvline(best_k, color="red", linestyle="--", label=f"Selected k={best_k}")
    ax1.set_title("Silhouette Score by Number of Clusters (k)")
    ax1.set_xlabel("k")
    ax1.set_ylabel("Silhouette Score")
    ax1.legend()
    ax1.grid(True, alpha=0.25)

    for cl in sorted(country["Cluster"].unique()):
        mask = country["Cluster"] == cl
        ax2.scatter(coords[mask, 0], coords[mask, 1], s=70, alpha=0.85, label=f"Cluster {cl}")
    for i, iso in enumerate(country["Country_ISO3"]):
        ax2.annotate(iso, (coords[i, 0], coords[i, 1]), fontsize=7, xytext=(4, 2), textcoords="offset points")
    ax2.set_title(
        f"Country Clusters (2018-2022 Means, PCA 2D: "
        f"{pca.explained_variance_ratio_.sum()*100:.1f}% var)"
    )
    ax2.set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0]*100:.1f}%)")
    ax2.set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1]*100:.1f}%)")
    ax2.legend()
    ax2.grid(True, alpha=0.25)

    fig.tight_layout()
    fig.savefig(OUT / "clustering_evaluation.png", dpi=160)
    plt.close(fig)

    print("Cluster k selection:")
    print(k_df.to_string(index=False))
    print("\nCluster profiles:")
    print(profile.to_string(index=False))


if __name__ == "__main__":
    main()
