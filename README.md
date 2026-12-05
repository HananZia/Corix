# Corix — Global Food, Energy, Water & Climate Security Intelligence (2010–2025)

Corix is a multi-domain analytical data engineering, exploratory analysis, statistical modeling, and machine learning pipeline integrating **World Bank**, **FAOSTAT**, **Ember**, and **UN Comtrade** indicators across **30 countries** from **2010 to 2025** (`480` country-year records), along with Power BI-ready star-schema exports.

---

## Key Capabilities & Pipeline Results

- **Validated Star-Schema Data Model**: `480` unique country-year rows (`30` countries × `16` years, `52` base columns, `0` duplicate keys) plus detailed grain fact tables (`Fact_Food` `6,300` rows, `Fact_Energy` `7,492` rows, `Fact_Trade` `6,075` rows).
- **Geography Integrity Fix (China M49 `159`)**: Retained `225` FAOSTAT `Country_M49 = 159` China aggregate rows inside `Fact_Food` with explicit `Geography_Status` traceability while excluding them from mainland `CHN` joins in `Fact_Country_Year`.
- **Feature Engineering (`77` Columns)**: Derived per-capita economy metrics, selected-crop totals, mutually exclusive Ember renewable/fossil/low-carbon shares (`99.99%–100.01%` verified), selected-commodity trade balances with validity flags, and UN SDG 6.4.2 water-stress categories.
- **Panel Statistical Analysis**: Pooled, between-country (`2010–2022` means), and two-way country/year demeaned Spearman correlations with pairwise sample sizes (`n`), `p`-values, and Mann-Whitney water-stress comparisons.
- **Chronological ML Forecasting (`t+1`, Leakage-Free)**:
  - **Electricity Generation (`Energy_Total_Generation_TWh`, `29` countries, `2012–2025`)**: `RandomForest_Delta_Multi` cuts test MAE from `35.90 TWh` (Persistence baseline) to **`18.01 TWh`** (`3.80%` sMAPE); `RandomForest_LogGrowth_v2` achieves **`3.65%`** test sMAPE and beats persistence on both MAE and RMSE.
  - **Power Carbon Intensity (`Energy_Total_Intensity_gCO2e_kWh`)**: `RandomForest_Delta_v2` beats persistence on test MAE (`14.76` vs. `15.90 gCO2e/kWh`) and RMSE (`21.27` vs. `22.45`).
  - **Wheat Yield (`Food_Wheat_Yield`, `23` countries, `2012–2024`)**: `Ridge_Delta_v2` beats persistence on test MAE (`287.96` vs. `308.83 kg/ha`) and RMSE (`449.83` vs. `467.22`).
- **Country Clustering (`2018–2022`)**: KMeans (`k = 4`, silhouette = `0.4440`) segments `29` countries into four interpretable sustainability/economic archetypes.
- **Power BI Ready Package (`data/powerbi/`)**: Enriched dimensions, engineered country-year fact table, drill-down facts, ML predictions, correlations, and a relationship guide.

---

## Repository Structure

```text
Corix/
├── data/
│   ├── processed/              # Cleaned domain datasets & star-schema model (model/)
│   ├── analysis/               # Frozen snapshot, engineered dataset, feature dict, forecast data
│   ├── powerbi/                # Power BI-ready star-schema CSVs & relationship guide
│   └── raw/                    # Raw API/source downloads (gitignored due to ~320 MB size)
├── docs/
│   └── Corix_Technical_Analysis_Report.pdf
├── models/                     # Saved scikit-learn .joblib pipelines & JSON metadata
├── reports/
│   ├── eda/                    # Profiling tables, data dictionary, EDA summaries & 30 PNG plots
│   ├── statistical_analysis/   # Spearman correlation matrices, pairwise stats & group tests
│   ├── model_evaluation/       # Forecast metrics, country/year errors, clustering & plots
│   └── *_validation/           # Source ingestion, schema & model integration audits
├── scripts/
│   ├── run_full_pipeline.py    # End-to-end pipeline runner (Phases 0-8)
│   ├── ingestion/              # Raw data download & recovery scripts
│   ├── processing/             # Domain cleaning, integrated model & Power BI export builders
│   ├── inspection/             # Schema, grain, coverage & source audit scripts
│   ├── analysis/               # Profiling, EDA, feature engineering & statistical analysis
│   ├── ml/                     # Forecast dataset prep, v1/v2 ML training & clustering
│   └── reporting/              # PDF technical report generator
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup & Reproduction

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the complete pipeline (Phases 0-8)
python scripts\run_full_pipeline.py
```

### Pipeline Execution Order (Handled Automatically by `run_full_pipeline.py`)
1. `scripts/processing/build_integrated_data_model.py` — Rebuild star schema with China M49 `159` handling
2. `scripts/analysis/profile_integrated_data.py` — Freeze snapshot, data dictionary, coverage & missingness register
3. `scripts/analysis/run_eda.py` — Generate EDA summary tables & plots
4. `scripts/analysis/build_engineered_features.py` — Build `country_year_engineered.csv` (`480 × 77`) & feature dictionary
5. `scripts/analysis/run_statistical_analysis.py` — Pooled, between-country & two-way within-panel correlations
6. `scripts/ml/build_forecast_dataset.py` — Leakage-free `t+1` forecasting table
7. `scripts/ml/train_forecast_model.py` — v1 baseline vs. ML forecasting evaluation
8. `scripts/ml/run_country_clustering.py` — Country clustering (`2018–2022`)
9. `scripts/ml/train_forecast_v2.py` — v2 log-growth & multi-target ML evaluation
10. `scripts/processing/build_powerbi_exports.py` — Generate `data/powerbi/` export package
11. `scripts/reporting/generate_pdf_report.py` — Build `docs/Corix_Technical_Analysis_Report.pdf`

---

## Power BI Integration

Import the CSVs in `data/powerbi/` into Power BI Desktop and link fact tables to `Dim_Country` (`Country_ISO3`) and `Dim_Year` (`Year`) as documented in `data/powerbi/PowerBI_Model_Relationships.csv`:
- **Core**: `Dim_Country.csv`, `Dim_Year.csv`, `Fact_Country_Year_PowerBI.csv`
- **Drill-Downs**: `Fact_Food_PowerBI.csv` (exclude blank `Country_ISO3` for country charts), `Fact_Energy_PowerBI.csv` (filter `Is_Aggregated_Source = False` for generation mix), `Fact_Trade_PowerBI.csv`
- **ML & Statistics**: `Fact_ML_Forecast_Predictions_PowerBI.csv`, `Fact_ML_Model_Metrics_PowerBI.csv`, `Fact_Correlations_PowerBI.csv`

---

## Methodological Caveats

- **No Fake Imputation**: Source missing values (e.g., `2023–2025` World Bank water/precipitation gaps, absent `AUS`/`MEX` in FAOSTAT, absent `PHL` in Ember) are preserved as `null`/`NaN` in base tables.
- **Selected-Commodity Trade Only**: UN Comtrade covers `7` selected HS4 commodities (`1001`, `1005`, `1006`, `1201`, `2709`, `2710`, `2711`) against `World` partner totals — not total national trade or bilateral supplier HHI.
- **Non-Causal Inference**: Observational panel correlations and ML permutation importances measure statistical/predictive association, not causal impact.
