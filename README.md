# Corix — Global Food, Energy, Water & Climate Security Intelligence (2010–2025)

![Python](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.x-F7931E?logo=scikitlearn&logoColor=white)
![Panel](https://img.shields.io/badge/panel-30%20countries%20%C3%97%2016%20years-informational)
![License](https://img.shields.io/badge/license-MIT-green)

Corix is an end-to-end, reproducible **data engineering → analytics → statistical modeling → machine
learning → BI serving** pipeline for food, energy, water, and climate security. It integrates
**World Bank**, **FAOSTAT**, **Ember**, and **UN Comtrade** into one validated country-year star schema
covering **30 countries** from **2010 to 2025** (`480` country-year observations), then layers engineered
features, panel statistics, leakage-free forecasting, country clustering, a Power BI export package, and a
generated technical report on top of it.

> **Design principle:** every number below is produced by a script in `scripts/` and written to a file in
> `data/` or `reports/`. Missing source data is preserved as `null`/`NaN` — never imputed.

---

## Table of Contents

1. [What Corix Delivers](#what-corix-delivers)
2. [System Architecture](#system-architecture)
3. [Data Flow & Pipeline Phases](#data-flow--pipeline-phases)
4. [Data Model — Star Schema](#data-model--star-schema)
5. [Data Sources & Coverage](#data-sources--coverage)
6. [Feature Engineering](#feature-engineering)
7. [Statistical Analysis](#statistical-analysis)
8. [Machine Learning](#machine-learning)
9. [Power BI Serving Layer](#power-bi-serving-layer)
10. [Repository Layout](#repository-layout)
11. [Setup & Configuration](#setup--configuration)
12. [Reproducing the Pipeline](#reproducing-the-pipeline)
13. [Quality Gates & Validation](#quality-gates--validation)
14. [Methodological Caveats](#methodological-caveats)
15. [Roadmap](#roadmap)
16. [Contributing](#contributing)
17. [Acknowledgements](#acknowledgements)
18. [License](#license)

---

## What Corix Delivers

| Axis | Delivered |
| --- | --- |
| **Scope** | `30` countries × `16` years (`2010–2025`) = `480` country-years, `52` base columns |
| **Sources** | World Bank (5 indicators), FAOSTAT (5 crops × 3 elements), Ember (generation, mix, capacity, emissions), UN Comtrade (7 HS4 commodities × imports/exports, World partner) |
| **Data model** | Validated star schema: `Dim_Country`, `Dim_Year`, `Fact_Country_Year`, plus drill-down facts `Fact_Food` (`6,300`), `Fact_Energy` (`7,492`), `Fact_Trade` (`6,075`) |
| **Feature layer** | Engineered panel of `480 × 77` with a machine-readable feature dictionary and validity flags |
| **Statistics** | Pooled, between-country, and two-way demeaned within-panel Spearman correlations with pairwise `n`, `p`-values, and Mann-Whitney water-stress comparisons |
| **ML forecasting** | `t+1` leakage-free forecasts for electricity generation, power carbon intensity, and wheat yield; every model benchmarked against a persistence baseline |
| **Segmentation** | KMeans (`k = 4`, silhouette `0.4440`) country archetypes over the `2018–2022` window |
| **Serving** | Power BI-ready CSVs with relationship guide, plus a generated technical report PDF |
| **Auditability** | `14` validation/summary report directories, `30` EDA plots, frozen snapshot SHA-256 manifest, `38` scripts |

The narrative write-up — method, validation, EDA, statistics, model comparison, and caveats — is rendered to
[docs/Corix_Technical_Analysis_Report.pdf](docs/Corix_Technical_Analysis_Report.pdf) by
`scripts/reporting/generate_pdf_report.py`, so the report and this README never diverge from the underlying tables.

### Headline results

- **Validated star schema** — `480` unique country-year rows (`30 × 16`), `0` duplicate keys, enforced by
  hard assertions inside the build script.
- **Geography integrity fix (China M49 `159`)** — `225` FAOSTAT `Country_M49 = 159` China aggregate rows are
  retained in `Fact_Food` with explicit `Geography_Status` traceability, but excluded from mainland `CHN`
  joins in `Fact_Country_Year`.
- **Feature engineering (`77` columns)** — per-capita economy metrics, selected-crop totals, mutually
  exclusive Ember renewable/fossil/low-carbon shares (verified in the `99.99%–100.01%` range), and
  validity-flagged trade balances.
- **Chronological, leakage-free ML (`t+1`)**:
  - **Electricity generation** (`Energy_Total_Generation_TWh`, `29` countries): `RandomForest_Delta_Multi`
    cuts test MAE from `35.90 TWh` (persistence) to **`18.01 TWh`** at `3.80%` sMAPE;
    `RandomForest_LogGrowth_v2` reaches **`3.65%`** test sMAPE and beats persistence on both MAE and RMSE.
  - **Power carbon intensity** (`Energy_Total_Intensity_gCO2e_kWh`): `RandomForest_Delta_v2` beats
    persistence on test MAE (`14.76` vs `15.90 gCO2e/kWh`) and RMSE (`21.27` vs `22.45`).
  - **Wheat yield** (`Food_Wheat_Yield`, `23` countries): `Ridge_Delta_v2` beats persistence on test MAE
    (`287.96` vs `308.83 kg/ha`) and RMSE (`449.83` vs `467.22`).
- **Country clustering** — KMeans (`k = 4`, silhouette `0.4440`) over `29` countries resolves four
  interpretable archetypes spanning hyper-arid fossil exporters to hydro-dominated low-income systems and
  high-income OECD transitions.

---

## System Architecture

Corix is organized as a **layered pipeline with a pure-file contract between layers**: each layer reads
files produced by the previous one and writes new files. There is no database server, no hidden state, and
no notebook-only step, so any layer can be re-run or replaced independently.

```mermaid
flowchart TB
    subgraph L1["1 — External data providers"]
        direction LR
        WB["World Bank<br/>Indicators API v2"]
        FA["FAOSTAT<br/>bulk crop CSV"]
        EM["Ember<br/>yearly electricity CSV"]
        CT["UN Comtrade<br/>API v1 · HS"]
    end

    subgraph L2["2 — Ingestion · scripts/ingestion"]
        direction LR
        I1["download_world_bank.py"]
        I2["download_comtrade.py<br/>batched · resumable · retried"]
        I3["recover_mexico_world_bank.py"]
        I4["documented manual drops<br/>FAOSTAT · Ember"]
    end

    subgraph L3["3 — Raw zone · data/raw (gitignored)"]
        direction LR
        R1["world_bank/*.csv"]
        R2["faostat/faostat_crops.csv"]
        R3["ember/ember_yearly_global.csv"]
        R4["comtrade/**"]
    end

    subgraph L4["4 — Processing · scripts/processing"]
        direction LR
        P1["process_world_bank.py"]
        P2["process_faostat.py"]
        P3["process_ember.py"]
        P4["build_comtrade_world_totals.py<br/>process_comtrade_fact.py"]
        P5["build_integrated_data_model.py"]
    end

    subgraph L5["5 — Conformed zone · data/processed"]
        direction LR
        D1["world_bank_country_year<br/>_2010_2025.csv"]
        D2["food/ · energy/ · trade/"]
        D3["model/<br/>star schema CSVs"]
    end

    subgraph L6["6 — Analytics · scripts/analysis"]
        direction LR
        A1["profile_integrated_data.py<br/>freeze + profile"]
        A2["run_eda.py"]
        A3["build_engineered_features.py"]
        A4["run_statistical_analysis.py"]
    end

    subgraph L7["7 — Machine learning · scripts/ml"]
        direction LR
        M1["build_forecast_dataset.py"]
        M2["train_forecast_model.py<br/>v1"]
        M3["train_forecast_v2.py<br/>multi-target"]
        M4["run_country_clustering.py"]
    end

    subgraph L8["8 — Serving · data/powerbi · docs"]
        direction LR
        S1["build_powerbi_exports.py"]
        S2["generate_pdf_report.py"]
        S3["Power BI CSVs<br/>+ relationship guide"]
        S4["Technical report PDF"]
    end

    subgraph L9["Cross-cutting — orchestration & quality"]
        direction LR
        O1["run_full_pipeline.py<br/>fail-fast phase runner"]
        O2["scripts/inspection/*<br/>17 audit scripts"]
        O3["reports/*_validation<br/>audit tables"]
    end

    L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> L7 --> L8
    L9 -.-> L2
    L9 -.-> L4
    L9 -.-> L7

    WB --> I1
    CT --> I2
    WB --> I3
    FA --> I4
    EM --> I4

    I1 --> R1
    I2 --> R4
    I3 --> R1
    I4 --> R2
    I4 --> R3

    R1 --> P1
    R2 --> P2
    R3 --> P3
    R4 --> P4
    P1 --> D1
    P2 --> D2
    P3 --> D2
    P4 --> D2
    D1 --> P5
    D2 --> P5
    P5 --> D3

    D3 --> A1 --> A2 --> A3 --> A4
    A3 --> M1
    M1 --> M2
    M1 --> M3
    A3 --> M4

    D3 --> S1
    A3 --> S1
    M3 --> S1
    A4 --> S1
    S1 --> S3
    S3 --> S2
    A2 --> S2
    M2 --> S2
    M3 --> S2
    M4 --> S2
    S2 --> S4

    classDef src fill:#eef6ff,stroke:#4a7ebb,color:#101828
    classDef raw fill:#f6f0ff,stroke:#8a63c9,color:#101828
    classDef proc fill:#eafaf1,stroke:#2f8f5b,color:#101828
    classDef model fill:#fff6e5,stroke:#c98a1f,color:#101828
    classDef serve fill:#fdecec,stroke:#c05555,color:#101828
    classDef meta fill:#f2f4f7,stroke:#667085,color:#101828

    class WB,FA,EM,CT src
    class R1,R2,R3,R4 raw
    class P1,P2,P3,P4,P5 proc
    class D1,D2,D3 model
    class S3,S4 serve
    class O1,O2,O3 meta
```

### Layer responsibilities

| # | Layer | Scripts | Responsibility | Contract |
| --- | --- | --- | --- | --- |
| 1 | **Providers** | — | World Bank Indicators API v2, FAOSTAT bulk download, Ember yearly CSV, UN Comtrade API v1 | External, rate-limited |
| 2 | **Ingestion** | `scripts/ingestion/` | Fetch and land raw payloads; batched, idempotent, resumable; retries on `429`/`5xx` | `data/raw/` |
| 3 | **Raw zone** | — | Byte-faithful source snapshots plus extraction metadata columns (`Corix_reporter`, `Corix_batch`, `Corix_extracted_at_utc`) | Gitignored (~320 MB+) |
| 4 | **Processing** | `scripts/processing/` | Schema standardization, country/commodity mapping, duplicate and grain validation, per-domain validation reports | `data/processed/` |
| 5 | **Semantic model** | `build_integrated_data_model.py` | Conform every domain onto the `Country_ISO3 × Year` grain; emit star schema | `data/processed/model/` |
| 6 | **Analytics** | `scripts/analysis/` | Freeze + SHA-256 manifest, profiling, EDA, feature engineering, panel statistics | `data/analysis/`, `reports/eda/`, `reports/statistical_analysis/` |
| 7 | **ML** | `scripts/ml/` | Leakage-free forecast table, v1/v2 training and evaluation, KMeans segmentation | `models/`, `reports/model_evaluation/` |
| 8 | **Serving** | `build_powerbi_exports.py`, `generate_pdf_report.py` | Power BI star-schema package with relationship guide; rendered technical report | `data/powerbi/`, `docs/` |
| 9 | **Quality / orchestration** | `run_full_pipeline.py`, `scripts/inspection/` | Fail-fast phase runner; 17 standalone audit scripts writing evidence tables | `reports/*_validation/` |

### Technology stack

| Concern | Tooling |
| --- | --- |
| Language | Python `3.11` |
| Data manipulation | `pandas`, `numpy`, `pyarrow` |
| Modeling | `scikit-learn` (`RandomForestRegressor`, `Ridge`, `HistGradientBoostingRegressor`, `KMeans`, `PCA`), `scipy` (Spearman, Mann-Whitney) |
| Visualization | `matplotlib`, `seaborn`, `Pillow` |
| Persistence | `joblib` for fitted pipelines, CSV for all tabular artifacts |
| Reporting | `reportlab` (PDF), `openpyxl` (workbook support) |
| Ingestion | `requests`, `python-dotenv`, `tqdm` |
| Serving | Power BI Desktop over CSV imports (no server component) |

---

## Data Flow & Pipeline Phases

Eleven deliberately ordered phases, driven by `scripts/run_full_pipeline.py`, which executes each step in a
subprocess and **halts on the first non-zero exit code** — a broken upstream phase can never be silently
compensated by a stale downstream artifact.

```mermaid
flowchart LR
    P0["Phase 0<br/>Build integrated<br/>data model"]
    P1["Phase 1<br/>Freeze snapshot<br/>and profile"]
    P2["Phase 2<br/>Exploratory<br/>data analysis"]
    P3["Phase 3<br/>Build engineered<br/>features"]
    P4["Phase 4<br/>Statistical<br/>analysis"]
    P5["Phase 5<br/>Build forecast<br/>dataset"]
    P6A["Phase 6a<br/>Train and evaluate<br/>v1 forecasts"]
    P6B["Phase 6b<br/>Country<br/>clustering"]
    P6C["Phase 6c<br/>Multi-target<br/>v2 forecasts"]
    P7["Phase 7<br/>Power BI<br/>exports"]
    P8["Phase 8<br/>PDF technical<br/>report"]

    P0 --> P1 --> P2 --> P3 --> P4 --> P5 --> P6A --> P6B --> P6C --> P7 --> P8

    P0 -.-> O0["data/processed/model<br/>Dim_* + Fact_*"]
    P1 -.-> O1["data/analysis<br/>snapshot + manifest<br/>data dictionary"]
    P2 -.-> O2["reports/eda<br/>tables + 30 plots"]
    P3 -.-> O3["country_year_engineered.csv<br/>480 x 77 + feature dict"]
    P4 -.-> O4["reports/statistical_analysis<br/>rho / n / p tables"]
    P5 -.-> O5["forecast_dataset.csv<br/>t+1 rows"]
    P6A -.-> O6["models/*.joblib<br/>reports/model_evaluation"]
    P6B -.-> O7["country_clusters.csv<br/>cluster_profiles.csv"]
    P6C -.-> O8["v2_* metrics<br/>per-target predictions"]
    P7 -.-> O9["data/powerbi<br/>9 tables + guide"]
    P8 -.-> O10["docs/Corix_Technical<br/>_Analysis_Report.pdf"]

    classDef phase fill:#eef6ff,stroke:#4a7ebb,color:#101828
    classDef out fill:#f2f4f7,stroke:#667085,color:#101828
    class P0,P1,P2,P3,P4,P5,P6A,P6B,P6C,P7,P8 phase
    class O0,O1,O2,O3,O4,O5,O6,O7,O8,O9,O10 out
```

### Phase reference

| Phase | Script | Consumes | Produces | Guardrail |
| --- | --- | --- | --- | --- |
| 0 | `processing/build_integrated_data_model.py` | Processed food, energy, World Bank, trade | `data/processed/model/` star schema + `reports/integrated_model_validation/` | Exactly `480` rows, `30` countries, `16` years, unique keys per grain |
| 1 | `analysis/profile_integrated_data.py` | `Fact_Country_Year.csv` | Frozen snapshot, `model_freeze_manifest.csv` (SHA-256), data dictionary, missingness register, coverage matrix | Row/key assertions before profiling |
| 2 | `analysis/run_eda.py` | Frozen snapshot | `reports/eda/*.csv` + `30` PNG plots | Read-only over the snapshot |
| 3 | `analysis/build_engineered_features.py` | Frozen snapshot | `country_year_engineered.csv` (`480 × 77`), `feature_dictionary.csv` | Required source columns must exist |
| 4 | `analysis/run_statistical_analysis.py` | Engineered panel | `reports/statistical_analysis/` (`ρ`, `p`, `n`, group tests) | `min_periods=20`; pairwise `n ≥ 10` |
| 5 | `ml/build_forecast_dataset.py` | Engineered panel | `forecast_dataset.csv` | All predictors observed at `≤ t`; target rows dropped, never imputed |
| 6a | `ml/train_forecast_model.py` | Forecast dataset | `models/forecast_model_pipeline.joblib`, `forecast_model_metadata.json`, v1 evaluation tables | Chronological splits; persistence baseline always reported |
| 6b | `ml/run_country_clustering.py` | Engineered panel | `country_clusters.csv`, `cluster_profiles.csv`, `cluster_k_selection.csv`, plots | `k` selected by silhouette; `≥ 4/5` indicators required per country |
| 6c | `ml/train_forecast_v2.py` | Engineered panel | `models/v2_*.joblib`, `v2_models_metadata.json`, multi-target evaluation | Same splits as v1; delta and log-growth reconstruction modes |
| 7 | `processing/build_powerbi_exports.py` | Model, engineered panel, ML + stats reports | `data/powerbi/` (9 tables + relationship guide) | Only copies/derives, never mutates upstream files |
| 8 | `reporting/generate_pdf_report.py` | All report tables | `docs/Corix_Technical_Analysis_Report.pdf` | Skips absent artifacts rather than fabricating |

**Idempotency.** Phases overwrite their own outputs deterministically (fixed `random_state = 42`), so
re-running the pipeline reproduces byte-comparable tables. Raw ingestion is resume-aware: an existing
successful batch CSV is skipped, so interrupted Comtrade downloads continue where they stopped.

---

## Data Model — Star Schema

Every domain is conformed onto one grain — **one row per `Country_ISO3` × `Year`** — with drill-down facts for
the underlying detail grain.

```mermaid
erDiagram
    Dim_Country ||--o{ Fact_Country_Year : Country_ISO3
    Dim_Year ||--o{ Fact_Country_Year : Year
    Dim_Country ||--o{ Fact_Food : Country_ISO3
    Dim_Year ||--o{ Fact_Food : Year
    Dim_Country ||--o{ Fact_Energy : Country_ISO3
    Dim_Year ||--o{ Fact_Energy : Year
    Dim_Country ||--o{ Fact_Trade : Country_ISO3
    Dim_Year ||--o{ Fact_Trade : Year
```

| Table | Grain | Rows | Key | Notes |
| --- | --- | ---: | --- | --- |
| `Dim_Country` | Country | `30` | `Country_ISO3` | also carries `Country_M49`; region, cluster, and peer-group enrichment only in the Power BI copy |
| `Dim_Year` | Year | `16` | `Year` | `Decade`, `Year_Label`; Power BI copy adds data-availability and split flags |
| `Fact_Country_Year` | Country × Year | `480` | `Country_ISO3`, `Year` | `52` columns: identifiers + World Bank + aggregated food/energy/trade features |
| `Fact_Food` | Country × Year × Crop × Indicator | `6,300` | composite | retains the `225` FAOSTAT M49 `159` rows with `Geography_Status` |
| `Fact_Energy` | Country × Year × Source | `7,492` | composite | mixes total aggregates and individual sources, discriminated by `Is_Aggregated_Source` |
| `Fact_Trade` | Country × Year × Commodity × Flow | `6,075` | composite | 7 HS4 commodities × imports/exports, World partner only |

`Fact_Country_Year` column groups:

| Group | Examples |
| --- | --- |
| **Keys** | `Country_ISO3`, `Country_Name`, `Year` |
| **Water & climate** | `water_stress`, `average_precipitation` |
| **Economy** | `gdp_current_usd`, `inflation`, `population` |
| **Food** | `Food_<Crop>_<Production \| Area_harvested \| Yield>` for Maize, Rice, Soybeans, Sugar cane, Wheat |
| **Energy totals** | `Energy_Total_Generation_TWh`, `Energy_Total_Capacity_GW`, `Energy_Total_Emissions_MtCO2e`, `Energy_Total_Intensity_gCO2e_kWh` |
| **Energy mix** | `Energy_Share_<Source>_Percent` for Coal, Gas, Other fossil, Nuclear, Bioenergy, Hydro, Other renewables, Solar, Wind |
| **Trade** | `Imports_<Commodity>_USD`, `Exports_<Commodity>_USD`, plus `Trade_Selected_Commodities_{Imports,Exports}_USD` |

---

## Data Sources & Coverage

| Source | Access | Indicators | Native grain | Coverage | Integrated as |
| --- | --- | --- | --- | --- | --- |
| **World Bank** | `api.worldbank.org/v2` (JSON, paginated) | `ER.H2O.FWST.ZS` water stress, `AG.LND.PRCP.MM` precipitation, `NY.GDP.MKTP.CD` GDP, `FP.CPI.TOTL.ZG` inflation, `SP.POP.TOTL` population | Country-year | `2010–2025`, `30` countries | Base table (the spine) |
| **FAOSTAT** | Bulk CSV download | Maize, Rice, Soybeans, Sugar cane, Wheat × area harvested / production / yield | Country × item × element × year | `2010–2024` | Pivoted to country-year wide features |
| **Ember** | Yearly electricity CSV | Generation (TWh), generation share (%), capacity (GW), emissions (MtCO2e), emissions intensity (gCO2e/kWh) per source | Country × source × year | `2010–2025`, `29` countries | Total metrics + individual-source shares |
| **UN Comtrade** | `comtradeapi.un.org/data/v1/get/C/A/HS` (API key required) | HS4 `1001` wheat, `1005` maize, `1006` rice, `1201` soybeans, `2709` crude petroleum, `2710` refined petroleum, `2711` petroleum gases; flows `M`/`X`; partner `World (0)` | Reporter × commodity × flow × year | `2010–2025`, `29–30` reporters | Fact table + selected-commodity totals |

### Panel composition

| Region group | Countries |
| --- | --- |
| South Asia | PAK, IND, BGD, NPL |
| East Asia & Pacific | CHN, JPN, IDN, VNM, THA, PHL, AUS |
| Middle East & North Africa | SAU, ARE, IRN, EGY |
| Europe & Central Asia | TUR, DEU, FRA, GBR, ITA, ESP |
| Sub-Saharan Africa | NGA, ZAF, KEN, ETH |
| North America | USA, CAN |
| Latin America | BRA, ARG, MEX |

The panel intentionally mixes one focus economy (Pakistan) with regional peers and global comparators, which
is why the Power BI `Dim_Country` exposes both `Region_Group` and `Pakistan_Peer_Group`.

---

## Feature Engineering

`build_engineered_features.py` extends the `52`-column fact table to a `77`-column analytics panel and writes
`data/analysis/feature_dictionary.csv` documenting formula, unit, validity rule, and limitation per feature.

| Feature | Formula | Why it exists |
| --- | --- | --- |
| `GDP_Per_Capita_USD` | `gdp_current_usd / population` | Comparable economic scale across heterogeneous country sizes |
| `Food_Selected_Crops_Production_Sum_t` | `sum(5 selected crops)`, `min_count=1` | Aggregate food supply signal without inventing missing crops |
| `Food_3Cereals_Production_Sum_t` | `Maize + Rice + Wheat` when all three present | Stable cereal metric for cross-country comparison |
| `Energy_Renewable_Share_Percent` | `sum(Bioenergy, Hydro, Other renewables, Solar, Wind)` | Clean-share signal from mutually exclusive sources only |
| `Energy_Fossil_Share_Percent` | `sum(Coal, Gas, Other fossil)` | Fossil dependence, never mixed with aggregate rows |
| `Energy_Low_Carbon_Share_Percent` | `Renewable + fillna(Nuclear, 0)` | Matches Ember's "Clean" definition |
| `Energy_Generation_Per_Capita_MWh` | `TWh × 1e6 / population` | Scale-free electricity access intensity |
| `Selected_Trade_Balance_USD` | `Exports − Imports` over 7 commodities | Trade exposure direction for food and fuel |
| `Selected_Import_Export_Ratio` | `Imports / Exports`, guarded | Dependence ratio with explicit zero-export guards |
| `Trade_Selected_{Food,Energy}_Balance_USD` | 4 crop / 3 fuel sub-balances | Separates food security from fuel security |
| `Water_Stress_SDG642_Category` | `<25 / 25–50 / 50–75 / 75–100 / ≥100%` | UN SDG 6.4.2 physical water-stress brackets |

Every derived feature ships with a companion `*_Valid_Flag`, so downstream models and dashboards can exclude
undefined ratios instead of silently treating them as zero.

---

## Statistical Analysis

Three deliberately different correlation views over the `2010–2022` window prevent the classic panel
pseudo-replication error:

| View | Construction | Purpose |
| --- | --- | --- |
| **Pooled** | All country-year observations | Maximum power, inflated significance — reported as a cautionary baseline |
| **Between-country** | Country means `2010–2022` (`n ≤ 30`) | Cross-sectional structure without repeated observations |
| **Within-panel** | Two-way demeaned by country and year | Isolates co-movement *inside* countries after removing common shocks |

Each view emits a heatmap plus a long-form table carrying `spearman_rho`, `p_value`, `pairwise_n`, and
`countries_represented`, so every reported association can be audited for sample size. A Mann-Whitney
comparison then contrasts countries with mean water stress `≥ 50%` against `< 50%` across wheat yield, rice
yield, carbon intensity, renewable share, and GDP per capita.

---

## Machine Learning

### Leakage-free framing

For each observation year `t`, predictors are strictly observed at `≤ t` and the target is
`y(t+1)`:

```mermaid
flowchart LR
    T0["Year t-1<br/>features observed"] --> T1["Year t<br/>lag_1 · lag_2 · macro · energy mix"]
    T1 --> T2["Year t+1<br/>TARGET only"]
    T1 -. no target-derived feature may cross this line .-> T2
```

- Lags are built per country with `groupby(...).shift()`, so no country's future leaks into another's past.
- Rows without a resolvable target or both lags are **dropped**, never imputed.
- Chronological splits replace random splits: `train = 2012–2018` (`203` rows), `validation = 2019–2021`
  (`87` rows), `test = 2022–2025` (`115` rows), `29` countries, `random_state = 42`.
- A **persistence baseline** (`ŷ(t+1) = y(t)`) is reported alongside every model. The metadata records
  `Beats_Persistence_MAE` and `Beats_Persistence_RMSE` separately; the tables below mark "beats persistence"
  only where **both** improve, and call out partial wins explicitly.

### Model families

| Family | Reconstruction | Rationale |
| --- | --- | --- |
| `Persistence_Baseline` | `ŷ = target_lag_1` | Hard-to-beat reference for smooth physical series |
| `RandomForest_Direct_*` | `ŷ = f(features_t)` | Level regression; struggles with trending scale |
| `Ridge_Direct_Multi` | `ŷ = f(features_t)` | Regularized linear level model |
| `*_Delta_*` | `ŷ = target_lag_1 + f(delta features)` | Models year-over-year change, keeps level anchored |
| `*_LogGrowth_*` | `ŷ = target_lag_1 × exp(f(growth features))` | Scale-free growth modeling, resists big-country dominance |

### Electricity generation — v1 test split (`2022–2025`, `n = 115`)

| Model | MAE (TWh) | RMSE (TWh) | sMAPE (%) | Beats persistence |
| --- | ---: | ---: | ---: | :---: |
| `Persistence_Baseline` | 35.90 | 102.52 | 4.70 | — |
| `RandomForest_Direct_Lags` | 171.85 | 698.70 | 11.25 | ✗ |
| `RandomForest_Direct_Multi` | 195.27 | 745.50 | 12.07 | ✗ |
| `Ridge_Direct_Multi` | 42.31 | 105.49 | 13.96 | ✗ |
| **`RandomForest_Delta_Multi`** | **18.01** | **43.94** | **3.80** | ✓ |
| `Ridge_LogGrowth_Multi` | 20.68 | 49.30 | 3.94 | ✓ |

### Multi-target — v2 test split

| Target | Model | MAE | RMSE | sMAPE (%) | Persistence MAE / RMSE | Beats persistence |
| --- | --- | ---: | ---: | ---: | ---: | :---: |
| Generation (TWh) | `RandomForest_Delta_Multi_v1` | 18.41 | 44.11 | 3.83 | 35.90 / 102.52 | ✓ |
| Generation (TWh) | `RandomForest_LogGrowth_v2` | 28.84 | 90.66 | **3.65** | 35.90 / 102.52 | ✓ |
| Generation (TWh) | `HistGB_LogGrowth_v2` | 35.89 | 124.33 | 3.82 | 35.90 / 102.52 | MAE only |
| Carbon intensity (gCO2e/kWh) | `RandomForest_Delta_v2` | **14.76** | **21.27** | 5.37 | 15.90 / 22.45 | ✓ |
| Wheat yield (kg/ha) | `Ridge_Delta_v2` | 287.96 | 449.83 | 8.54 | 308.83 / 467.22 | ✓ |
| Wheat yield (kg/ha) | `RandomForest_Delta_v2` | 275.58 | 442.67 | 8.11 | 308.83 / 467.22 | ✓ |

**Selection rule.** `best_v2_model` in `models/v2_models_metadata.json` is chosen on **validation-split MAE**,
never on test performance; test columns are reported for honest held-out comparison. The same model family can
therefore differ marginally between harnesses (e.g. delta generation `18.01` in v1 with `18` predictors vs
`18.41` in v2 with `15` predictors, the informative-missingness flags having been dropped) — the difference is a
feature-set artifact, not a data change.

Machine-readable metrics live in `models/forecast_model_metadata.json`, `models/v2_models_metadata.json`, and
`reports/model_evaluation/v2_multi_target_metrics.csv`; permutation importance is computed on the validation
split and is explicitly **predictive, not causal**.

### Country clustering (secondary analysis)

KMeans over `2018–2022` country means of five indicators — water stress, GDP per capita, renewable share,
carbon intensity, and generation per capita — where the three strictly positive, right-skewed indicators are
`log1p`-transformed and all five are median-imputed then standardized. Countries must supply `≥ 4/5`
non-missing indicators to be retained. Silhouette selection chose `k = 4` (`0.4440`; `k = 5` scored `0.4285`).

| Cluster | Members | Archetype | Median water stress | Median GDP/capita | Median renewable share |
| --- | --- | --- | ---: | ---: | ---: |
| 0 | ARE, SAU (2) | Hyper-Arid Fossil-Heavy Exporters | `1279.7%` | `$37,964` | `1.75%` |
| 1 | ARG, BGD, CHN, EGY, IDN, IND, IRN, MEX, NGA, PAK, THA, TUR, VNM, ZAF (14) | Emerging & Industrializing Economies | `43.5%` | `$4,215` | `19.55%` |
| 2 | BRA, ETH, KEN, NPL (4) | High-Renewable / Hydro-Dominated | `20.3%` | `$1,607` | `94.74%` |
| 3 | AUS, CAN, DEU, ESP, FRA, GBR, ITA, JPN, USA (9) | High-Income Transitioning OECD | `28.2%` | `$44,482` | `38.81%` |

Labels are descriptive, not normative — no cluster is "better" than another.

---

## Power BI Serving Layer

`data/powerbi/` is a self-contained import package: nine tables plus a relationship guide
(`PowerBI_Model_Relationships.csv`) that specifies from/to columns, cardinality (`*:1`), and cross-filter
direction for every join.

| File | Role |
| --- | --- |
| `Dim_Country.csv` | Enriched dimension: `Cluster_ID`, `Cluster_Archetype`, `Region_Group`, `Pakistan_Peer_Group` |
| `Dim_Year.csv` | Enriched dimension: `Has_Water_Climate_Data`, `Has_FAOSTAT_Data`, `ML_Forecast_Split` |
| `Fact_Country_Year_PowerBI.csv` | Engineered `480 × 77` country-year fact |
| `Fact_Food_PowerBI.csv` | Drill-down food grain (filter out blank `Country_ISO3` for country charts) |
| `Fact_Energy_PowerBI.csv` | Drill-down energy grain (filter `Is_Aggregated_Source = False` for mix charts) |
| `Fact_Trade_PowerBI.csv` | Drill-down trade grain |
| `Fact_ML_Forecast_Predictions_PowerBI.csv` | Actual vs predicted vs persistence, with residuals and absolute errors |
| `Fact_ML_Model_Metrics_PowerBI.csv` | Multi-target model scorecard |
| `Fact_Correlations_PowerBI.csv` | Pairwise Spearman details for correlation visuals |

**Suggested import order:** dimensions → core fact → drill-down facts → ML/statistics tables, then apply the
relationships from the guide.

---

## Repository Layout

```text
Corix/
├── data/
│   ├── processed/                    # Cleaned domain datasets
│   │   ├── economy/                  # GDP, inflation, population (2010-2025)
│   │   ├── energy/                   # Ember electricity (2010-2025)
│   │   ├── food/                     # FAOSTAT crop production (2010-2024)
│   │   ├── trade/                    # Comtrade fact, dims, world totals
│   │   ├── water/                    # Water stress (2010-2025)
│   │   ├── climate/                  # Average precipitation (2010-2025)
│   │   └── model/                    # Star schema: Dim_* and Fact_* CSVs
│   ├── analysis/                     # Frozen snapshot, engineered panel, feature dict, forecast table
│   ├── powerbi/                      # Power BI-ready CSVs + relationship guide
│   ├── raw/                          # Raw API/source downloads (gitignored, ~320 MB)
│   └── *_2010_2025.csv               # Conformed World Bank long/wide extracts
├── docs/
│   └── Corix_Technical_Analysis_Report.pdf
├── models/                           # Fitted scikit-learn pipelines (.joblib) + JSON metadata
├── reports/
│   ├── comtrade_*/                   # Dimension, HS-classification, grain, final validation audits
│   ├── eda/                          # Profiles, data dictionary, summaries, 30 PNG plots
│   ├── ember_validation/             # Source coverage, duplicates, missingness
│   ├── faostat_validation/           # Crop-element coverage and missingness
│   ├── integrated_model_validation/  # Integration summary, feature missingness, source summary
│   ├── model_evaluation/             # Metrics, error tables, predictions, clustering, plots
│   ├── schema_inspection/            # Processed dataset inventory and schema details
│   ├── statistical_analysis/         # Spearman matrices, pairwise stats, group tests
│   └── world_bank_validation/        # Coverage audit and Mexico recovery summary
├── scripts/
│   ├── run_full_pipeline.py          # Fail-fast runner for Phases 0-8
│   ├── ingestion/                    # World Bank + Comtrade downloaders, Mexico recovery
│   ├── processing/                   # Domain cleaners, integrated model & Power BI builders
│   ├── inspection/                   # 17 standalone schema, grain, coverage, HS audits
│   ├── analysis/                     # Profiling, EDA, feature engineering, statistics
│   ├── ml/                           # Forecast dataset, v1/v2 training, clustering
│   └── reporting/                    # PDF technical report generator
├── .env                              # UN Comtrade API key (gitignored)
├── .gitignore
├── LICENSE                           # MIT
├── README.md
└── requirements.txt
```

---

## Setup & Configuration

### Prerequisites

- Python `3.11+`
- `~320 MB` of free disk under `data/raw/` if you re-download everything (the raw zone and the 44 MB
  intermediate Comtrade merge are gitignored)
- A **UN Comtrade API key** for re-downloading trade data (not needed to reproduce from committed processed files)

### Installation

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate          # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure secrets
#    Create .env in the project root with:
#    UN_COMTRADE_API_KEY=your_key_here
```

`scripts/ingestion/download_comtrade.py` loads `.env` via `python-dotenv` and fails fast with a clear message if
the key is missing. World Bank requires no key. FAOSTAT and Ember are bulk CSV downloads placed manually at
`data/raw/faostat/faostat_crops.csv` and `data/raw/ember/ember_yearly_global.csv`.

### Environment variables

| Variable | Required by | Purpose |
| --- | --- | --- |
| `UN_COMTRADE_API_KEY` | `scripts/ingestion/download_comtrade.py` | Sent as `Ocp-Apim-Subscription-Key`; the API rejects unauthenticated calls |

---

## Reproducing the Pipeline

```powershell
# Full run: Phases 0-8, fail-fast
python scripts\run_full_pipeline.py
```

**Execution order (handled automatically):**

1. `scripts/processing/build_integrated_data_model.py` — rebuild star schema with China M49 `159` handling
2. `scripts/analysis/profile_integrated_data.py` — freeze snapshot, data dictionary, coverage & missingness register
3. `scripts/analysis/run_eda.py` — EDA summary tables and plots
4. `scripts/analysis/build_engineered_features.py` — `country_year_engineered.csv` (`480 × 77`) + feature dictionary
5. `scripts/analysis/run_statistical_analysis.py` — pooled, between-country, and two-way within-panel correlations
6. `scripts/ml/build_forecast_dataset.py` — leakage-free `t+1` forecasting table
7. `scripts/ml/train_forecast_model.py` — v1 baseline vs. ML forecasting evaluation
8. `scripts/ml/run_country_clustering.py` — country clustering (`2018–2022`)
9. `scripts/ml/train_forecast_v2.py` — v2 log-growth and multi-target evaluation
10. `scripts/processing/build_powerbi_exports.py` — generate the `data/powerbi/` package
11. `scripts/reporting/generate_pdf_report.py` — build `docs/Corix_Technical_Analysis_Report.pdf`

**Rebuild from raw sources** (order matters, first run only):

```powershell
python scripts\ingestion\download_world_bank.py     # World Bank indicators
python scripts\ingestion\download_comtrade.py       # Comtrade batches (resumable)
python scripts\processing\process_world_bank.py     # -> data/processed/world_bank_*.csv
python scripts\processing\process_faostat.py         # -> data/processed/food/
python scripts\processing\process_ember.py           # -> data/processed/energy/
python scripts\processing\build_comtrade_world_totals.py
python scripts\processing\process_comtrade_fact.py   # -> data/processed/trade/Fact_Trade.csv
python scripts\run_full_pipeline.py
```

Because the frozen snapshot is written in Phase 1, downstream phases never touch the processed model directly —
upstream reprocessing cannot silently change a published analysis.

**Mexico provenance repair.** The original World Bank extract was missing `MEX`. Rather than hand-editing the raw
files, the gap is repaired through a two-step, auditable path:
`ingestion/recover_mexico_world_bank.py` re-fetches the missing indicator into
`data/raw/world_bank/mexico_recovery/`, then `processing/integrate_mexico_world_bank.py` merges it into the raw
indicator files — writing a timestamped backup to `data/raw/world_bank/backups/` first and logging the outcome to
`reports/world_bank_validation/mexico_integration_validation.csv`.

---

## Quality Gates & Validation

Validation is not a final step here; each layer refuses to emit output that violates its contract.

| Gate | Location | Checks |
| --- | --- | --- |
| Grain uniqueness | `build_integrated_data_model.py` | Raises on duplicate keys at every source grain and at `Country_ISO3 × Year` |
| Fixed panel shape | same | Raises unless `480` rows, `30` countries, `16` years |
| Country scope | same | Raises on unexpected/missing World Bank countries |
| Geography mapping | same | Only M49 `159` may remain unmapped; any other unmapped code aborts |
| Energy total uniqueness | same | Exactly one `Total generation` row per country-year |
| Snapshot integrity | `profile_integrated_data.py` | SHA-256 manifest per model CSV |
| Source validation | `scripts/inspection/` | Comtrade aggregation/HS/dimension audits, Ember/FAOSTAT/World Bank coverage, schema inspection |
| Model hygiene | ML scripts | Persistence baseline, chronological splits, informative-missingness flags |

Key evidence tables: `reports/integrated_model_validation/integrated_model_validation_summary.csv`,
`reports/comtrade_final_validation/final_validation_summary.csv`,
`reports/ember_validation/missing_values_summary.csv`,
`reports/faostat_validation/missing_values_by_crop_indicator.csv`,
`reports/world_bank_validation/mexico_integration_validation.csv`.

---

## Methodological Caveats

- **No fake imputation.** Source missing values (e.g. `2023–2025` World Bank water/precipitation gaps, absent
  `AUS`/`MEX` in FAOSTAT, absent `PHL` in Ember) are preserved as `null`/`NaN` in base tables. Median imputation
  occurs *inside* scikit-learn pipelines for modeling only, and only on predictors.
- **Selected-commodity trade only.** UN Comtrade coverage is `7` HS4 commodities against `World` partner totals —
  not total national trade, and not bilateral supplier concentration.
- **Physical water stress, not water safety.** `ER.H2O.FWST.ZS` is a withdrawal-to-availability ratio; a low value
  does not imply safe drinking water, and `≥ 100%` implies withdrawal beyond renewable availability.
- **Non-causal inference.** Panel correlations and ML permutation importances measure statistical/predictive
  association only. No causal identification strategy (instrument, DiD, RDD) is used.
- **Chronological evaluation, not deployment.** Test years `2022–2025` include incomplete source reporting;
  beating persistence on this panel is evidence of useful signal, not a production forecast guarantee.
- **Cluster labels are descriptive.** Archetype names summarize median profiles and imply no ranking.
- **Nominal USD.** Economic features use current-dollar GDP; no PPP or constant-price adjustment is applied.

---

## Roadmap

| Area | Next step |
| --- | --- |
| Data breadth | Total national trade alongside selected commodities; bilateral partners for supplier concentration |
| Modeling | Quantile/interval forecasts, proper scoring rules, and rolling-origin backtests beyond one split |
| Inference | Panel fixed-effects regression with clustered standard errors for the associations currently reported as correlations |
| Engineering | Typed config layer, schema contracts (Pandera/Great Expectations), and CI running Phases 0–7 on every push |
| Serving | A dbt/SQL mart mirroring the CSV star schema for warehouse-based BI |

---

## Contributing

1. Create a feature branch from `main`.
2. Keep the file-contract architecture intact: new logic belongs in a phase script that reads upstream files and
   writes to `data/` or `reports/`, never in an ad-hoc notebook.
3. Preserve the no-imputation rule for base tables and keep the persistence baseline in any new model evaluation.
4. Re-run `python scripts\run_full_pipeline.py` and confirm all validation reports regenerate without assertions firing.
5. Open a pull request describing the phase(s) touched and the artifacts regenerated.

---

## Acknowledgements

Built on open data from the **World Bank** (World Development Indicators), the **Food and Agriculture Organization**
(FAOSTAT), **Ember** (yearly electricity data), and the **United Nations Statistics Division** (UN Comtrade).
Modeling and reporting rely on **pandas**, **NumPy**, **scikit-learn**, **SciPy**, **matplotlib**/**seaborn**, and
**ReportLab**.

---

## License

Released under the **MIT License** — see [LICENSE](LICENSE) for the full text.

```text
MIT License

Copyright (c) 2026 HananZia

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

The MIT license covers the **code** in this repository. The underlying datasets remain subject to each provider's
own terms: World Bank (CC BY 4.0), FAO (CC BY 4.0 with attribution), Ember (CC BY 4.0), and UN Comtrade (UN Comtrade
terms of use). Cite the original providers when reusing any numbers derived from their data.
