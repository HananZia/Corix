
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "data" / "processed"
    / "world_bank_country_year_2010_2025.csv"
)

df = pd.read_csv(FILE)

indicators = [
    "water_stress",
    "average_precipitation",
    "gdp_current_usd",
    "inflation",
    "population"
]

print("=" * 70)
print("WORLD BANK — EXACT MISSING YEARS")
print("=" * 70)

for indicator in indicators:
    print(f"\n{indicator.upper()}")

    missing = df[df[indicator].isna()]

    if missing.empty:
        print("No missing values.")
        continue

    report = (
        missing.groupby(["ISO3", "Country"])["Year"]
        .apply(lambda x: ", ".join(map(str, sorted(x))))
        .reset_index(name="Missing_Years")
    )

    print(report.to_string(index=False))

print("\n" + "=" * 70)
