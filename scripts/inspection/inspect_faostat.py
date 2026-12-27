
# Inspect raw FAOSTAT crop production CSV structure, unique values, and missingness
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "data" / "raw" / "faostat" / "faostat_crops.csv"

print("=" * 65)
print("Corix — FAOSTAT RAW DATA INSPECTION")
print("=" * 65)

if not FILE.exists():
    raise FileNotFoundError(f"FAOSTAT file not found: {FILE}")

df = pd.read_csv(FILE, low_memory=False)

print(f"\nFile: {FILE.name}")
print(f"Rows: {len(df):,}")
print(f"Columns: {len(df.columns)}")

print("\n--- COLUMN NAMES ---")
for column in df.columns:
    print(f"  {column}")

print("\n--- FIRST 5 RECORDS ---")
print(df.head().to_string(index=False))

# Print unique values for key categorical dimensions
for column in ["Area", "Item", "Element", "Year", "Unit", "Flag"]:
    if column in df.columns:
        print(f"\n--- UNIQUE VALUES: {column} ---")
        values = df[column].dropna().unique()
        if len(values) <= 100:
            print(sorted(values, key=str))
        else:
            print(f"Total unique values: {len(values)}")
            print(sorted(values, key=str)[:100])

print("\n--- YEAR COVERAGE ---")
if "Year" in df.columns:
    years = pd.to_numeric(df["Year"], errors="coerce").dropna()
    if not years.empty:
        print(f"Minimum year: {int(years.min())}")
        print(f"Maximum year: {int(years.max())}")
        print(f"Unique years: {years.nunique()}")

print("\n--- MISSING VALUES ---")
missing = df.isna().sum()
print(missing[missing > 0].to_string() if missing.any() else "No missing values.")

print("\nInspection complete.")
