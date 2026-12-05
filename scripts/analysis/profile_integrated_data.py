from datetime import datetime, timezone
import hashlib
from pathlib import Path
import shutil
import pandas as pd

# ============================================================
# Corix — PHASE 1: FREEZE SNAPSHOT & PROFILE INTEGRATED DATA
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "data" / "processed" / "model"
ANALYSIS_DIR = ROOT / "data" / "analysis"
OUT = ROOT / "reports" / "eda"

ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def infer_column_metadata(col: str) -> dict:
    """Return structured domain, unit, source, and definition for Fact_Country_Year columns."""
    static_meta = {
        "Country_Name": ("Identifier", "Text", "World Bank", "Country display name", "Country"),
        "Country_ISO3": ("Identifier", "ISO 3166-1 alpha-3", "World Bank", "Primary country key", "Country"),
        "Year": ("Identifier", "Calendar year", "Model dimension", "Observation year (2010-2025)", "Year"),
        "water_stress": (
            "Water",
            "Percent (%)",
            "World Bank (ER.H2O.FWST.ZS)",
            "Freshwater withdrawal as a proportion of available freshwater resources",
            "Country-year",
        ),
        "average_precipitation": (
            "Climate",
            "mm per year",
            "World Bank (AG.LND.PRCP.MM)",
            "Long-term or annual average precipitation in depth",
            "Country-year",
        ),
        "gdp_current_usd": (
            "Economy",
            "Current USD",
            "World Bank (NY.GDP.MKTP.CD)",
            "Gross domestic product in current US dollars",
            "Country-year",
        ),
        "inflation": (
            "Economy",
            "Percent (%)",
            "World Bank (FP.CPI.TOTL.ZG)",
            "Consumer price inflation, annual percentage",
            "Country-year",
        ),
        "population": (
            "Economy",
            "Persons",
            "World Bank (SP.POP.TOTL)",
            "Total national population",
            "Country-year",
        ),
        "Energy_Total_Generation_TWh": (
            "Energy",
            "TWh",
            "Ember",
            "Total annual electricity generation",
            "Country-year",
        ),
        "Energy_Total_Capacity_GW": (
            "Energy",
            "GW",
            "Ember",
            "Total installed electricity generation capacity",
            "Country-year",
        ),
        "Energy_Total_Emissions_MtCO2e": (
            "Energy",
            "MtCO2e",
            "Ember",
            "Total power-sector greenhouse gas emissions",
            "Country-year",
        ),
        "Energy_Total_Intensity_gCO2e_kWh": (
            "Energy",
            "gCO2e/kWh",
            "Ember",
            "Power-sector carbon emissions intensity per kWh generated",
            "Country-year",
        ),
        "Trade_Selected_Commodities_Imports_USD": (
            "Trade",
            "USD",
            "UN Comtrade (World partner)",
            "Sum of import values across the 7 selected commodities (not total national imports)",
            "Country-year",
        ),
        "Trade_Selected_Commodities_Exports_USD": (
            "Trade",
            "USD",
            "UN Comtrade (World partner)",
            "Sum of export values across the 7 selected commodities (not total national exports)",
            "Country-year",
        ),
    }

    if col in static_meta:
        domain, unit, source, definition, grain = static_meta[col]
        return {
            "column": col,
            "domain": domain,
            "unit": unit,
            "source": source,
            "grain": grain,
            "definition": definition,
        }

    if col.startswith("Food_"):
        rest = col[len("Food_"):]
        if rest.endswith("_Area_harvested"):
            crop = rest[: -len("_Area_harvested")].replace("_", " ")
            return {
                "column": col,
                "domain": "Food",
                "unit": "ha",
                "source": "FAOSTAT",
                "grain": "Country-year",
                "definition": f"{crop} area harvested (standard M49-mapped countries only; CHN M49=159 excluded)",
            }
        if rest.endswith("_Production"):
            crop = rest[: -len("_Production")].replace("_", " ")
            return {
                "column": col,
                "domain": "Food",
                "unit": "tonnes (t)",
                "source": "FAOSTAT",
                "grain": "Country-year",
                "definition": f"{crop} production quantity (standard M49-mapped countries only; CHN M49=159 excluded)",
            }
        if rest.endswith("_Yield"):
            crop = rest[: -len("_Yield")].replace("_", " ")
            return {
                "column": col,
                "domain": "Food",
                "unit": "kg/ha",
                "source": "FAOSTAT",
                "grain": "Country-year",
                "definition": f"{crop} yield per hectare (standard M49-mapped countries only; CHN M49=159 excluded)",
            }

    if col.startswith("Energy_Share_") and col.endswith("_Percent"):
        source_name = col[len("Energy_Share_") : -len("_Percent")].replace("_", " ")
        return {
            "column": col,
            "domain": "Energy",
            "unit": "Percent (%)",
            "source": "Ember",
            "grain": "Country-year",
            "definition": f"Share of total electricity generation from {source_name} (individual non-aggregated source)",
        }

    if col.startswith("Imports_") and col.endswith("_USD"):
        comm = col[len("Imports_") : -len("_USD")].replace("_", " ")
        return {
            "column": col,
            "domain": "Trade",
            "unit": "USD",
            "source": "UN Comtrade (World partner)",
            "grain": "Country-year",
            "definition": f"Imports of {comm} from World partner",
        }

    if col.startswith("Exports_") and col.endswith("_USD"):
        comm = col[len("Exports_") : -len("_USD")].replace("_", " ")
        return {
            "column": col,
            "domain": "Trade",
            "unit": "USD",
            "source": "UN Comtrade (World partner)",
            "grain": "Country-year",
            "definition": f"Exports of {comm} to World partner",
        }

    return {
        "column": col,
        "domain": "Unknown",
        "unit": "Unknown",
        "source": "Unknown",
        "grain": "Country-year",
        "definition": col,
    }


def classify_missingness(col: str, missing_count: int) -> tuple[str, str]:
    """Classify structural vs source missingness reasons for the missingness register."""
    if missing_count == 0:
        return "Complete", "No missing observations in 2010-2025 panel."

    if col.startswith("Food_"):
        return (
            "Structural + Source",
            "FAOSTAT covers 2010-2024 (2025 absent: 30 rows); AUS and MEX absent in source (30 rows); "
            "CHN M49=159 aggregate excluded from mainland CHN join (15 rows); plus crop-specific non-production/source gaps.",
        )

    if col.startswith("Energy_"):
        return (
            "Structural + Source",
            "PHL absent in processed Ember dataset (16 rows); NPL has incomplete annual/source coverage; "
            "2025 capacity/emissions/source shares are incomplete across some countries.",
        )

    if col in {"water_stress", "average_precipitation"}:
        return (
            "Structural reporting lag",
            "World Bank water_stress and average_precipitation have substantial 2023-2025 reporting gaps across countries.",
        )

    if col in {"gdp_current_usd", "inflation", "population"}:
        return (
            "Source reporting gap",
            "Sparse country-year gaps (e.g., latest year or specific country reporting gaps in World Bank).",
        )

    if col.startswith(("Imports_", "Exports_", "Trade_")):
        return (
            "Structural + Source",
            "UN Comtrade selected-commodity world-partner totals; missing indicates unreported flow/commodity-year "
            "or 2025 reporting lag (not automatically zero).",
        )

    return "Source", "Observed missing values in source dataset."


def freeze_snapshot() -> Path:
    """Create stable frozen snapshot of Fact_Country_Year and manifest without touching source model."""
    src_fact = MODEL_DIR / "Fact_Country_Year.csv"
    dst_fact = ANALYSIS_DIR / "Fact_Country_Year_snapshot.csv"
    shutil.copy2(src_fact, dst_fact)

    manifest_rows = []
    for csv_path in sorted(MODEL_DIR.glob("*.csv")):
        df_tmp = pd.read_csv(csv_path)
        manifest_rows.append({
            "file_name": csv_path.name,
            "rows": len(df_tmp),
            "columns": len(df_tmp.columns),
            "sha256": sha256_file(csv_path),
            "snapshot_created_utc": datetime.now(timezone.utc).isoformat(),
        })
    pd.DataFrame(manifest_rows).to_csv(ANALYSIS_DIR / "model_freeze_manifest.csv", index=False)
    return dst_fact


def main():
    snapshot_path = freeze_snapshot()
    df = pd.read_csv(snapshot_path)

    key = ["Country_ISO3", "Year"]
    assert set(key).issubset(df.columns), "Required key columns are missing."
    assert not df.duplicated(key).any(), "Duplicate country-year keys found."
    assert len(df) == 480, f"Expected 480 rows, got {len(df)}"
    assert df["Country_ISO3"].nunique() == 30, "Expected 30 countries."

    # 1. Column profile
    profile_rows = []
    dict_rows = []
    reg_rows = []

    for c in df.columns:
        non_null = int(df[c].notna().sum())
        missing = int(df[c].isna().sum())
        missing_pct = round(float(df[c].isna().mean() * 100), 2)
        unique_vals = int(df[c].nunique(dropna=True))

        is_num = pd.api.types.is_numeric_dtype(df[c])
        min_val = float(df[c].min()) if is_num and non_null > 0 else None
        med_val = float(df[c].median()) if is_num and non_null > 0 else None
        max_val = float(df[c].max()) if is_num and non_null > 0 else None

        profile_rows.append({
            "column": c,
            "dtype": str(df[c].dtype),
            "non_null": non_null,
            "missing": missing,
            "missing_pct": missing_pct,
            "unique_values": unique_vals,
            "min": min_val,
            "median": med_val,
            "max": max_val,
        })

        meta = infer_column_metadata(c)
        meta["non_null"] = non_null
        meta["missing"] = missing
        meta["missing_pct"] = missing_pct
        meta["min"] = min_val
        meta["max"] = max_val
        dict_rows.append(meta)

        m_type, m_reason = classify_missingness(c, missing)
        reg_rows.append({
            "column": c,
            "domain": meta["domain"],
            "missing_records": missing,
            "missing_pct": missing_pct,
            "missingness_type": m_type,
            "explanation": m_reason,
        })

    pd.DataFrame(profile_rows).to_csv(OUT / "integrated_column_profile.csv", index=False)
    pd.DataFrame(dict_rows).to_csv(OUT / "data_dictionary.csv", index=False)
    pd.DataFrame(reg_rows).to_csv(OUT / "missingness_register.csv", index=False)

    # 2. Country-year coverage
    coverage = (
        df.groupby("Country_ISO3")["Year"]
        .agg(first_year="min", last_year="max", years_present="nunique")
        .reset_index()
    )
    coverage.to_csv(OUT / "country_year_coverage.csv", index=False)

    # 3. Missingness by year
    missing_by_year = (
        df.groupby("Year")
        .apply(lambda x: x.isna().mean().mul(100), include_groups=False)
        .reset_index()
    )
    missing_by_year.to_csv(OUT / "missingness_by_year.csv", index=False)

    # 4. Domain coverage matrix by country
    food_cols = [c for c in df.columns if c.startswith("Food_")]
    energy_cols = [c for c in df.columns if c.startswith("Energy_")]
    trade_cols = [c for c in df.columns if c.startswith(("Imports_", "Exports_", "Trade_"))]

    matrix_rows = []
    for iso, grp in df.groupby("Country_ISO3"):
        matrix_rows.append({
            "Country_ISO3": iso,
            "Country_Name": grp["Country_Name"].iloc[0],
            "Total_Rows": len(grp),
            "Water_Stress_NonNull": int(grp["water_stress"].notna().sum()),
            "Precipitation_NonNull": int(grp["average_precipitation"].notna().sum()),
            "GDP_NonNull": int(grp["gdp_current_usd"].notna().sum()),
            "Inflation_NonNull": int(grp["inflation"].notna().sum()),
            "Population_NonNull": int(grp["population"].notna().sum()),
            "Food_Years_Any_NonNull": int(grp[food_cols].notna().any(axis=1).sum()),
            "Energy_Years_Any_NonNull": int(grp[energy_cols].notna().any(axis=1).sum()),
            "Trade_Years_Any_NonNull": int(grp[trade_cols].notna().any(axis=1).sum()),
            "Energy_Total_Gen_NonNull": int(grp["Energy_Total_Generation_TWh"].notna().sum()),
            "Energy_Total_Intensity_NonNull": int(grp["Energy_Total_Intensity_gCO2e_kWh"].notna().sum()),
        })
    pd.DataFrame(matrix_rows).to_csv(OUT / "domain_coverage_matrix.csv", index=False)

    print("Rows:", len(df))
    print("Countries:", df["Country_ISO3"].nunique())
    print("Years:", df["Year"].min(), "-", df["Year"].max())
    print("Columns:", len(df.columns))
    print("Frozen snapshot:", snapshot_path)
    print("Saved profiling outputs to:", OUT)


if __name__ == "__main__":
    main()
