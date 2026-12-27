
import time
from pathlib import Path

import pandas as pd
import requests

# Project paths
ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "data" / "raw" / "world_bank"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Provisional 30-country selection
COUNTRIES = {
    "PAK": "Pakistan",
    "IND": "India",
    "BGD": "Bangladesh",
    "NPL": "Nepal",
    "CHN": "China",
    "JPN": "Japan",
    "IDN": "Indonesia",
    "VNM": "Vietnam",
    "THA": "Thailand",
    "PHL": "Philippines",
    "SAU": "Saudi Arabia",
    "ARE": "United Arab Emirates",
    "TUR": "Türkiye",
    "IRN": "Iran",
    "EGY": "Egypt",
    "NGA": "Nigeria",
    "ZAF": "South Africa",
    "KEN": "Kenya",
    "ETH": "Ethiopia",
    "DEU": "Germany",
    "FRA": "France",
    "GBR": "United Kingdom",
    "ITA": "Italy",
    "ESP": "Spain",
    "USA": "United States",
    "CAN": "Canada",
    "BRA": "Brazil",
    "ARG": "Argentina",
    "AUS": "Australia",
}

# World Bank indicator codes mapped to output column names
INDICATORS = {
    "ER.H2O.FWST.ZS": "water_stress",
    "AG.LND.PRCP.MM": "average_precipitation",
    "NY.GDP.MKTP.CD": "gdp_current_usd",
    "FP.CPI.TOTL.ZG": "inflation",
    "SP.POP.TOTL": "population",
}

START_YEAR = 2010
END_YEAR = 2025

BASE_URL = "https://api.worldbank.org/v2"


def fetch_indicator(indicator_code, indicator_name):
    # Query the World Bank v2 API across all target countries and paginate results
    country_codes = ";".join(COUNTRIES.keys())

    url = (
        f"{BASE_URL}/country/{country_codes}/"
        f"indicator/{indicator_code}"
    )

    params = {
        "date": f"{START_YEAR}:{END_YEAR}",
        "format": "json",
        "per_page": 20000,
        "page": 1,
    }

    records = []

    print(f"\nDownloading: {indicator_name}")

    while True:
        response = requests.get(
            url,
            params=params,
            timeout=60
        )

        response.raise_for_status()
        result = response.json()

        if not isinstance(result, list) or len(result) < 2:
            print(f"No usable response for {indicator_name}")
            break

        metadata, observations = result

        if not observations:
            break

        records.extend(observations)

        if params["page"] >= metadata["pages"]:
            break

        params["page"] += 1
        time.sleep(0.2)

    if not records:
        print(f"No records found: {indicator_name}")
        return None

    df = pd.DataFrame(records)

    df = df[[
        "country",
        "countryiso3code",
        "date",
        "value",
        "indicator",
    ]].copy()

    # Standardize column names and coerce year and metric values to numeric
    df.rename(columns={
        "country": "country_name",
        "countryiso3code": "iso3",
        "date": "year",
        "value": indicator_name,
        "indicator": "indicator_metadata",
    }, inplace=True)

    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df[indicator_name] = pd.to_numeric(
        df[indicator_name], errors="coerce"
    )

    # Filter to target countries and year window before saving
    df = df[df["iso3"].isin(COUNTRIES.keys())]
    df = df[
        (df["year"] >= START_YEAR) &
        (df["year"] <= END_YEAR)
    ]

    df.drop(columns=["indicator_metadata"], inplace=True)

    output_file = OUTPUT_DIR / f"{indicator_name}.csv"
    df.to_csv(output_file, index=False, encoding="utf-8-sig")

    print(f"Saved: {output_file}")
    print(f"Records: {len(df)}")
    print(f"Countries found: {df['iso3'].nunique()}")
    print(
        f"Year coverage: "
        f"{df['year'].min()} - {df['year'].max()}"
    )
    print(f"Missing values: {df[indicator_name].isna().sum()}")

    return df


def main():
    # Download each configured World Bank indicator independently
    for code, name in INDICATORS.items():
        try:
            fetch_indicator(code, name)
        except requests.RequestException as error:
            print(f"Request failed for {name}: {error}")
        except Exception as error:
            print(f"Unexpected error for {name}: {error}")

    print("\nWorld Bank acquisition completed.")


if __name__ == "__main__":
    main()
