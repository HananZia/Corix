
# Inspect schemas, data types, and missingness across all processed datasets
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "reports" / "schema_inspection"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

files = [
    "food/faostat_crop_production_2010_2024.csv",
    "energy/ember_electricity_2010_2025.csv",
    "water/water_stress_2010_2025.csv",
    "climate/average_precipitation_2010_2025.csv",
    "economy/gdp_current_usd_2010_2025.csv",
    "economy/inflation_2010_2025.csv",
    "economy/population_2010_2025.csv",
    "world_bank_country_year_2010_2025.csv",
    "world_bank_long_2010_2025.csv",
    "trade/Fact_Trade.csv",
]

schema_rows = []
sample_rows = []

print("=" * 75)
print("Corix — PROCESSED DATASET SCHEMA INSPECTION")
print("=" * 75)

# Collect column types and missing counts for each processed CSV
for relative_path in files:

    path = DATA_DIR / relative_path

    print(f"\n{'-' * 75}")
    print(f"FILE: {relative_path}")

    if not path.exists():
        print("STATUS: FILE NOT FOUND")
        continue

    df = pd.read_csv(path, nrows=5)
    full_df = pd.read_csv(path)

    print(f"Rows: {len(full_df):,}")
    print(f"Columns: {len(full_df.columns)}")
    print("\nColumn names and data types:")

    full_df = full_df.convert_dtypes()

    for column in full_df.columns:

        dtype = str(full_df[column].dtype)

        print(f"  {column}: {dtype}")

        schema_rows.append({
            "File": relative_path,
            "Rows": len(full_df),
            "Columns": len(full_df.columns),
            "Column": column,
            "Data_Type": dtype,
            "Missing_Values": int(full_df[column].isna().sum())
        })

    print("\nSample:")
    print(full_df.head(3).to_string(index=False))

    sample_rows.append({
        "File": relative_path,
        "Rows": len(full_df),
        "Columns": len(full_df.columns),
        "Column_Names": " | ".join(full_df.columns)
    })

pd.DataFrame(schema_rows).to_csv(
    REPORT_DIR / "processed_schema_details.csv",
    index=False
)

pd.DataFrame(sample_rows).to_csv(
    REPORT_DIR / "processed_dataset_inventory.csv",
    index=False
)

print("\n" + "=" * 75)
print("SCHEMA INSPECTION COMPLETED")
print(f"Reports: {REPORT_DIR}")
print("=" * 75)
