
import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
from dotenv import load_dotenv
from pathlib import Path
import os

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = PROJECT_DIR / "data" / "fuelwatch_raw.csv"

# Load environment variables
load_dotenv(PROJECT_DIR / ".env")

DATABASE = os.getenv("SNOWFLAKE_DATABASE", "FUEL_ANALYTICS")
SCHEMA = "BRONZE"
WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH")
ROLE = os.getenv("SNOWFLAKE_ROLE", "ACCOUNTADMIN")

STAGING_TABLE = "STG_FUELWATCH_LIVE"
TARGET_TABLE = "RAW_FUELWATCH_PRICES"


def load_live_data():

    print("Reading live FuelWatch CSV...")

    df = pd.read_csv(CSV_FILE)

    df.columns = [col.upper() for col in df.columns]

    print("CSV records:", len(df))

    # Validate incoming data
    required_columns = [
        "STATION_ID",
        "PRODUCT_CODE",
        "EFFECTIVE_DATE",
        "BATCH_ID"
    ]

    if df[required_columns].isnull().any().any():
        raise ValueError("Null values found in business key or batch ID")

    if df.duplicated(
        ["STATION_ID", "PRODUCT_CODE", "EFFECTIVE_DATE"]
    ).any():
        raise ValueError("Duplicate business keys found")

    if df["BATCH_ID"].nunique() != 1:
        raise ValueError("Expected exactly one batch ID")

    # Snowflake connection
    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=WAREHOUSE,
        database=DATABASE,
        schema=SCHEMA,
        role=ROLE
    )

    try:
        cursor = conn.cursor()

        # Clear previous staging data
        cursor.execute(
            f"TRUNCATE TABLE {DATABASE}.{SCHEMA}.{STAGING_TABLE}"
        )

        print("Loading data into staging table...")

        success, nchunks, nrows, output = write_pandas(
            conn,
            df,
            STAGING_TABLE,
            database=DATABASE,
            schema=SCHEMA,
            quote_identifiers=False
        )

        if not success or nrows != len(df):
            raise RuntimeError(
                f"Staging load failed. Expected {len(df)}, loaded {nrows}"
            )

        print("Staging records loaded:", nrows)

        # Verify staging count
        cursor.execute(
            f"SELECT COUNT(*) FROM {DATABASE}.{SCHEMA}.{STAGING_TABLE}"
        )

        staging_count = cursor.fetchone()[0]

        if staging_count != len(df):
            raise RuntimeError("Staging record count mismatch")

        # Merge only records not already present
        merge_sql = f"""
        MERGE INTO {DATABASE}.{SCHEMA}.{TARGET_TABLE} T
        USING {DATABASE}.{SCHEMA}.{STAGING_TABLE} S
          ON T.STATION_ID = S.STATION_ID
         AND T.PRODUCT_CODE = S.PRODUCT_CODE
         AND T.EFFECTIVE_DATE = S.EFFECTIVE_DATE

        WHEN NOT MATCHED THEN INSERT (
            STATION_ID,
            STATION_NAME,
            TRADING_NAME,
            BRAND,
            ADDRESS,
            SUBURB,
            STATE,
            POSTCODE,
            PRODUCT_CODE,
            PRODUCT,
            PRICE,
            EFFECTIVE_DATE,
            SOURCE_NAME,
            SOURCE_PROVIDER,
            SOURCE_FETCHED_AT,
            INGESTED_AT,
            BATCH_ID
        )
        VALUES (
            S.STATION_ID,
            S.STATION_NAME,
            S.TRADING_NAME,
            S.BRAND,
            S.ADDRESS,
            S.SUBURB,
            S.STATE,
            S.POSTCODE,
            S.PRODUCT_CODE,
            S.PRODUCT,
            S.PRICE,
            S.EFFECTIVE_DATE,
            S.SOURCE_NAME,
            S.SOURCE_PROVIDER,
            S.SOURCE_FETCHED_AT,
            S.INGESTED_AT,
            S.BATCH_ID
        )
        """

        cursor.execute(merge_sql)

        print("Merge completed.")

        # Final target count
        cursor.execute(
            f"SELECT COUNT(*) FROM {DATABASE}.{SCHEMA}.{TARGET_TABLE}"
        )

        target_count = cursor.fetchone()[0]

        print("Final Bronze record count:", target_count)

    finally:
        conn.close()


if __name__ == "__main__":
    load_live_data()
