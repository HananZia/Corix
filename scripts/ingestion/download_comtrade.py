
from pathlib import Path
import json
import os
import time

import pandas as pd
import requests
from dotenv import load_dotenv
from tqdm import tqdm


# UN Comtrade world trade data downloader

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

API_KEY = os.getenv("UN_COMTRADE_API_KEY")

BASE_URL = "https://comtradeapi.un.org/data/v1/get/C/A/HS"

START_YEAR = 2010
END_YEAR = 2025

# Four-year batches keep each API response well under the 100k record cap
BATCH_SIZE = 4

# Target HS4 agricultural and energy commodities
COMMODITIES = [
    "1001",  # Wheat
    "1005",  # Maize
    "1006",  # Rice
    "1201",  # Soybeans
    "2709",  # Crude petroleum
    "2710",  # Refined petroleum products
    "2711",  # Petroleum gases
]

FLOWS = ["M", "X"]

# World partner = 0
PARTNER_CODE = 0

MAX_RECORDS = 100000
RETRIES = 3
REQUEST_DELAY = 0.5

COUNTRIES = {
    "PAK": 586,
    "IND": 699,
    "BGD": 50,
    "NPL": 524,
    "CHN": 156,
    "JPN": 392,
    "IDN": 360,
    "VNM": 704,
    "THA": 764,
    "PHL": 608,
    "SAU": 682,
    "ARE": 784,
    "TUR": 792,
    "IRN": 364,
    "EGY": 818,
    "NGA": 566,
    "ZAF": 710,
    "KEN": 404,
    "ETH": 231,
    "DEU": 276,
    "FRA": 251,
    "GBR": 826,
    "ITA": 380,
    "ESP": 724,
    "USA": 842,
    "CAN": 124,
    "BRA": 76,
    "ARG": 32,
    "AUS": 36,
    "MEX": 484,
}

COMTRADE_ROOT = ROOT / "data" / "raw" / "comtrade"
BATCH_DIR = COMTRADE_ROOT / "world_batches"
JSON_DIR = COMTRADE_ROOT / "world_json"
PROCESSED_DIR = ROOT / "data" / "processed" / "trade"

BATCH_DIR.mkdir(parents=True, exist_ok=True)
JSON_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def year_batches():
    # Split the full year range into contiguous multi-year chunks
    batches = []

    for start in range(START_YEAR, END_YEAR + 1, BATCH_SIZE):
        end = min(start + BATCH_SIZE - 1, END_YEAR)
        batches.append(list(range(start, end + 1)))

    return batches


def download_batch(session, country, reporter_code, years):
    # Fetch one country and multi-year batch from the Comtrade API
    year_label = f"{years[0]}_{years[-1]}"

    csv_path = BATCH_DIR / f"{country}_{year_label}.csv"
    json_path = JSON_DIR / f"{country}_{year_label}.json"

    # Resume: don't download a batch that already succeeded.
    if csv_path.exists():
        return "skipped", 0

    params = {
        "reporterCode": reporter_code,
        "period": ",".join(map(str, years)),
        "partnerCode": PARTNER_CODE,
        "cmdCode": ",".join(COMMODITIES),
        "flowCode": ",".join(FLOWS),
        "maxrecords": MAX_RECORDS,
    }

    headers = {
        "Ocp-Apim-Subscription-Key": API_KEY
    }

    for attempt in range(1, RETRIES + 1):
        try:
            response = session.get(
                BASE_URL,
                params=params,
                headers=headers,
                timeout=120,
            )

            if response.status_code != 200:
                message = (
                    f"HTTP {response.status_code}: "
                    f"{response.text[:2000]}"
                )

                # Retry rate limits and server errors.
                if response.status_code == 429 or response.status_code >= 500:
                    if attempt < RETRIES:
                        wait = 5 * attempt
                        print(f"\nRetrying {country} {year_label} "
                              f"in {wait} seconds...")
                        time.sleep(wait)
                        continue

                raise RuntimeError(message)

            payload = response.json()
            records = payload.get("data", [])

            if not isinstance(records, list):
                raise RuntimeError(
                    f"Unexpected API response: {str(payload)[:1000]}"
                )

            df = pd.DataFrame(records)

            if not df.empty:
                df["Corix_reporter"] = country
                df["Corix_requested_partner"] = "World"
                df["Corix_batch"] = year_label
                df["Corix_extracted_at_utc"] = (
                    pd.Timestamp.now(tz="UTC").isoformat()
                )

            # Save raw API response and returned records.
            with open(json_path, "w", encoding="utf-8") as file:
                json.dump(payload, file, ensure_ascii=False, indent=2)

            df.to_csv(csv_path, index=False, encoding="utf-8-sig")

            return "success", len(df)

        except Exception as error:
            if attempt == RETRIES:
                raise

            if isinstance(error, requests.RequestException):
                time.sleep(3 * attempt)
            else:
                raise

    return "failed", 0


def main():
    # Validate API key and iterate through all country-batch download tasks
    print("=" * 62)
    print("Corix - UN COMTRADE WORLD DATA EXTRACTION")
    print("=" * 62)

    if not API_KEY:
        raise SystemExit(
            "\nERROR: UN_COMTRADE_API_KEY not found.\n"
            "Check that your .env file is in the project root."
        )

    batches = year_batches()

    print(f"Countries: {len(COUNTRIES)}")
    print(f"Years: {START_YEAR}-{END_YEAR}")
    print(f"Year batches per country: {len(batches)}")
    print(f"Planned requests: {len(COUNTRIES) * len(batches)}")
    print(f"Commodities: {len(COMMODITIES)}")
    print(f"Flows: {FLOWS}")
    print("Partner: World (0)")
    print("\nExisting successful batches will be skipped.")
    print("=" * 62)

    session = requests.Session()

    total_records = 0
    successful = 0
    skipped = 0
    failed = []

    tasks = [
        (country, code, years)
        for country, code in COUNTRIES.items()
        for years in batches
    ]

    for country, reporter_code, years in tqdm(
        tasks,
        desc="Downloading Comtrade",
        unit="batch",
    ):
        label = f"{country} {years[0]}-{years[-1]}"

        try:
            status, records = download_batch(
                session,
                country,
                reporter_code,
                years,
            )

            if status == "success":
                successful += 1
                total_records += records
                print(f"\n{label}: {records} records downloaded")

            elif status == "skipped":
                skipped += 1
                print(f"\n{label}: already downloaded, skipped")

        except Exception as error:
            failed.append({
                "country": country,
                "reporter_code": reporter_code,
                "years": ",".join(map(str, years)),
                "error": str(error),
            })

            print(f"\nFAILED: {label}")
            print(str(error)[:1500])

        time.sleep(REQUEST_DELAY)

    # Combine all saved batch CSVs, including previous successful runs.
    csv_files = sorted(BATCH_DIR.glob("*.csv"))
    frames = []

    for file in csv_files:
        try:
            df = pd.read_csv(file, low_memory=False)
            if not df.empty:
                frames.append(df)
        except Exception as error:
            print(f"\nCould not read {file.name}: {error}")

    if frames:
        combined = pd.concat(frames, ignore_index=True)
        combined.drop_duplicates(inplace=True)

        combined_path = (
            PROCESSED_DIR / "comtrade_world_totals_2010_2025.csv"
        )

        combined.to_csv(
            combined_path,
            index=False,
            encoding="utf-8-sig",
        )

        print("\nCombined dataset saved:")
        print(combined_path)

        print("\nDATASET SUMMARY")
        print("-" * 45)
        print("Total records:", len(combined))
        print(
            "Countries found:",
            combined["Corix_reporter"].nunique()
            if "Corix_reporter" in combined.columns else 0
        )
        print(
            "Years found:",
            sorted(combined["refYear"].dropna().unique().tolist())
            if "refYear" in combined.columns else []
        )
        print(
            "Trade flows:",
            sorted(combined["flowCode"].dropna().unique().tolist())
            if "flowCode" in combined.columns else []
        )
        print(
            "Reporting flags:",
            combined["isReported"].value_counts(dropna=False).to_dict()
            if "isReported" in combined.columns else {}
        )

    else:
        print("\nNo records were collected.")

    if failed:
        failures_path = COMTRADE_ROOT / "failed_batches.csv"
        pd.DataFrame(failed).to_csv(failures_path, index=False)

        print("\nSome batches failed.")
        print("Failure report:", failures_path)

    print("\n" + "=" * 62)
    print("EXTRACTION FINISHED")
    print("=" * 62)
    print("Successful batches:", successful)
    print("Skipped existing batches:", skipped)
    print("Failed batches:", len(failed))
    print("Records downloaded this run:", total_records)


if __name__ == "__main__":
    main()
