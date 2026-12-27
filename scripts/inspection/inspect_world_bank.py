
# Inspect raw World Bank indicator CSVs for row counts, columns, and missingness
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "world_bank"

print("=" * 75)
print("NEXUS360 — WORLD BANK DATA INSPECTION")
print("=" * 75)

# Summarize schema and missing counts for each raw indicator file
for file in sorted(RAW_DIR.glob("*.csv")):
    print(f"\n{'=' * 75}")
    print(f"FILE: {file.name}")
    print("=" * 75)

    try:
        df = pd.read_csv(file, low_memory=False)

        print(f"Rows: {len(df):,}")
        print(f"Columns: {len(df.columns)}")
        print("\nColumn names:")
        print(df.columns.tolist())

        print("\nFirst two records:")
        print(df.head(2).to_string(index=False))

        print("\nMissing values:")
        missing = df.isna().sum()
        print(missing[missing > 0].to_string())

    except Exception as e:
        print(f"ERROR: {e}")

print("\n" + "=" * 75)
print("INSPECTION COMPLETED")
print("=" * 75)
