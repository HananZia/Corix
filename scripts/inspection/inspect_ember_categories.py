
# Validate Ember electricity source categories and target country coverage
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "data" / "raw" / "ember" / "ember_yearly_global.csv"

df = pd.read_csv(FILE, low_memory=False)

print("=" * 65)
print("EMBER — CATEGORY AND COVERAGE VALIDATION")
print("=" * 65)

for column in [
    "Area type",
    "Electricity source",
    "Is aggregated source"
]:
    print(f"\n--- {column} ---")
    print(df[column].value_counts(dropna=False).to_string())

print("\n--- TARGET COUNTRY COVERAGE ---")

countries = [
    "Pakistan", "India", "Bangladesh", "Nepal", "China",
    "Japan", "Indonesia", "Viet Nam", "Thailand", "Philippines",
    "Saudi Arabia", "United Arab Emirates", "Türkiye",
    "Iran", "Egypt", "Nigeria", "South Africa", "Kenya",
    "Ethiopia", "Germany", "France", "United Kingdom",
    "Italy", "Spain", "United States", "Canada",
    "Brazil", "Argentina", "Australia", "Mexico"
]

# Summarize year and source coverage for the 30 target countries
country_df = df[df["Area"].isin(countries)].copy()

coverage = (
    country_df.groupby("Area")
    .agg(
        Records=("Year", "size"),
        First_Year=("Year", "min"),
        Last_Year=("Year", "max"),
        Unique_Years=("Year", "nunique"),
        Electricity_Sources=("Electricity source", "nunique")
    )
    .reset_index()
    .sort_values("Area")
)

print(coverage.to_string(index=False))

missing_countries = sorted(set(countries) - set(coverage["Area"]))

print("\nCountries absent from Ember:")
print(missing_countries if missing_countries else "None")

print("\n--- YEAR COVERAGE BY AREA TYPE ---")

print(
    df.groupby("Area type")
    .agg(
        First_Year=("Year", "min"),
        Last_Year=("Year", "max"),
        Unique_Years=("Year", "nunique"),
        Records=("Year", "size")
    )
    .to_string()
)

print("\n--- TARGET COUNTRY SOURCE CATEGORIES ---")

print(
    country_df["Electricity source"]
    .value_counts(dropna=False)
    .to_string()
)

print("\n--- TARGET COUNTRY 2025 RECORDS ---")

print(
    country_df[country_df["Year"] == 2025]
    .groupby("Area")
    .size()
    .sort_values()
    .to_string()
)

print("\nInspection complete.")
