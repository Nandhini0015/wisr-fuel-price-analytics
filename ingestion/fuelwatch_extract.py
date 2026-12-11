
import requests
import pandas as pd
from datetime import datetime, timezone
from pathlib import Path

API_URL = "https://fuelwatch.oss.bhodges.me/v1"

def extract_fuelwatch_data():

    print("Starting FuelWatch extraction...")

    params = {
        
        "expand": "all"
    }

    headers = {
        "Accept": "application/vnd.api+json",
        "User-Agent": "WisrFuelAnalytics/1.0"
    }

    response = requests.get(
        API_URL,
        params=params,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    result = response.json()

    records = []

    metadata = result.get("meta", {})
    source_date = metadata.get("sourceDate")

    ingestion_time = datetime.now(
        timezone.utc
    ).isoformat()

    for station in result.get("data", []):

        attributes = station.get("attributes", {})

        address = attributes.get("address") or {}

        price_details = attributes.get("price") or {}

        products = price_details.get("products") or {}

        for product_code, product_info in products.items():

            records.append({
                "station_id": station.get("id"),
                "station_name": attributes.get("name"),
                "trading_name": attributes.get("tradingName"),
                "brand": (attributes.get("brand") or {}).get("name"),
                "address": address.get("street"),
                "suburb": address.get("suburb"),
                "state": address.get("state"),
                "postcode": address.get("postcode"),
                "product_code": product_code,
                "product": product_info.get("name"),
                "price": product_info.get("amount"),
                "effective_date": source_date,
                "source_name": "WA_FUELWATCH",
                "source_provider": "Independent FuelWatch API",
                "source_fetched_at": metadata.get("fetchedAt"),
                "ingested_at": ingestion_time
            })

    if not records:
        raise ValueError("No fuel price records returned")

    df = pd.DataFrame(records)

    df["price"] = pd.to_numeric(
        df["price"], errors="coerce"
    )
# Generate one unique Batch ID for this extraction
    import uuid
    batch_id = str(uuid.uuid4())

# Assign the same Batch ID to all records in this batch
    df["batch_id"] = batch_id
    
    output_dir = Path("data")
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "fuelwatch_raw.csv"

    df.to_csv(output_file, index=False)

    print("\nExtraction completed!")
    print("Total records:", len(df))
    print("Source date:", source_date)
    print("Products:", df["product"].unique())
    print("\nSample records:")
    print(df.head())

    return df


if __name__ == "__main__":
    extract_fuelwatch_data()
