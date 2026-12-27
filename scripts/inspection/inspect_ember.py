
# Inspect raw Ember yearly electricity CSV schema, types, and value ranges
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "data" / "raw" / "ember" / "ember_yearly_global.csv"

print("=" * 70)
print("CORIX — EMBER RAW DATA INSPECTION")
print("=" * 70)

if not FILE.exists():
    raise FileNotFoundError(f"File not found: {FILE}")

df = pd.read_csv(FILE, low_memory=False)

print(f"\nFile: {FILE.name}")
print(f"Rows: {len(df):,}")
print(f"Columns: {len(df.columns)}")

print("\n--- COLUMN NAMES ---")
# Profile categorical columns with low cardinality
for col in df.columns:
    print(f"  {col}")

print("\n--- FIRST 5 RECORDS ---")
print(df.head().to_string(index=False))

print("\n--- DATA TYPES ---")
print(df.dtypes.to_string())

print("\n--- MISSING VALUES ---")
missing = df.isna().sum()
missing = missing[missing > 0].sort_values(ascending=False)
if len(missing):
    print(missing.to_string())
else:
    print("No missing values.")

print("\n--- UNIQUE YEAR COVERAGE ---")
year_candidates = [
    col for col in df.columns
    if col.strip().lower() in ["year"]
]

if year_candidates:
    year_col = year_candidates[0]
    years = pd.to_numeric(df[year_col], errors="coerce").dropna()
    print(f"Minimum year: {int(years.min())}")
    print(f"Maximum year: {int(years.max())}")
    print(f"Unique years: {years.nunique()}")
    print(f"Years: {sorted(years.astype(int).unique().tolist())}")
else:
    print("No Year column identified.")

print("\n--- COUNTRY / ENTITY COVERAGE ---")
entity_candidates = [
    col for col in df.columns
    if col.strip().lower() in ["entity", "country", "area"]
]

if entity_candidates:
    entity_col = entity_candidates[0]
    entities = sorted(df[entity_col].dropna().astype(str).unique())
    print(f"Entity column: {entity_col}")
    print(f"Unique entities: {len(entities)}")
    print(entities[:100])
else:
    print("No Entity/Country/Area column identified.")

print("\n--- UNIQUE CATEGORY VALUES ---")
# Profile categorical columns with low cardinality
for col in df.columns:
    if df[col].dtype == "object":
        values = df[col].dropna().unique()
        if len(values) <= 40:
            print(f"\n{col}:")
            print(list(values))

print("\n--- NUMERIC COLUMN SUMMARY ---")
numeric_cols = df.select_dtypes(include="number").columns
if len(numeric_cols):
    print(df[numeric_cols].describe().to_string())

print("\nInspection complete.")
print("=" * 70)
