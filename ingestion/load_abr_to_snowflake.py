
import pandas as pd
import snowflake.connector

from pathlib import Path
from dotenv import load_dotenv
from snowflake.connector.pandas_tools import write_pandas

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
ABR_FILE = PROJECT_DIR / "data" / "abr" / "abr_matches_full.csv"

load_dotenv(PROJECT_DIR / ".env")

DATABASE = "FUEL_ANALYTICS"
SCHEMA = "BRONZE"
TABLE = "RAW_ABR_MATCHES"

# --------------------------------------------------
# READ ABR MATCHES
# --------------------------------------------------

df = pd.read_csv(
    ABR_FILE,
    dtype={
        "ABN": "string",
        "ABR_POSTCODE": "string",
        "FUELWATCH_TRADING_NAME": "string",
        "FUELWATCH_BRAND": "string",
    }
)

# Convert date fields
df["RECORD_UPDATED_DATE"] = pd.to_datetime(
    df["RECORD_UPDATED_DATE"],
    format="%Y%m%d",
    errors="coerce"
).dt.date

df["EXTRACT_DATE"] = pd.to_datetime(
    df["EXTRACT_DATE"],
    errors="coerce"
).dt.date

df = df.where(pd.notnull(df), None)

print("ABR records to load:", len(df))

# --------------------------------------------------
# CONNECT TO SNOWFLAKE
# --------------------------------------------------

conn = snowflake.connector.connect(
    account=__import__("os").getenv("SNOWFLAKE_ACCOUNT"),
    user=__import__("os").getenv("SNOWFLAKE_USER"),
    password=__import__("os").getenv("SNOWFLAKE_PASSWORD"),
    warehouse=__import__("os").getenv("SNOWFLAKE_WAREHOUSE"),
    database=DATABASE,
    schema=SCHEMA,
    role=__import__("os").getenv("SNOWFLAKE_ROLE"),
)

try:
    cursor = conn.cursor()

    # --------------------------------------------------
    # CREATE BRONZE TABLE
    # --------------------------------------------------

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS {DATABASE}.{SCHEMA}.{TABLE} (
            ABN VARCHAR(11),
            ABN_STATUS VARCHAR(10),
            ENTITY_TYPE_CODE VARCHAR(20),
            ENTITY_TYPE VARCHAR(200),
            LEGAL_OR_MAIN_NAME VARCHAR(500),
            MATCHED_NAME_TYPE VARCHAR(20),
            MATCHED_NAME_SOURCE VARCHAR(50),
            FUELWATCH_TRADING_NAME VARCHAR(500),
            FUELWATCH_BRAND VARCHAR(200),
            ABR_STATE VARCHAR(10),
            FUELWATCH_STATE VARCHAR(10),
            ABR_POSTCODE VARCHAR(10),
            GST_STATUS VARCHAR(10),
            RECORD_UPDATED_DATE DATE,
            EXTRACT_DATE DATE,
            MATCH_CONFIDENCE VARCHAR(20),
            MATCH_METHOD VARCHAR(100),
            LOADED_AT TIMESTAMP_TZ DEFAULT CURRENT_TIMESTAMP()
        )
    """)

    # Full snapshot reload: avoids duplicate rows on reruns
    cursor.execute(
        f"TRUNCATE TABLE {DATABASE}.{SCHEMA}.{TABLE}"
    )

    # --------------------------------------------------
    # LOAD DATA
    # --------------------------------------------------

    success, chunks, rows, output = write_pandas(
        conn=conn,
        df=df,
        table_name=TABLE,
        database=DATABASE,
        schema=SCHEMA,
        auto_create_table=False,
        overwrite=False
    )

    if not success:
        raise RuntimeError(f"ABR load failed: {output}")

    print("\nABR LOAD COMPLETED")
    print("Rows loaded:", rows)
    print("Chunks:", chunks)

    # --------------------------------------------------
    # VALIDATE
    # --------------------------------------------------

    cursor.execute(f"""
        SELECT
            COUNT(*) AS TOTAL_MATCHES,
            COUNT(DISTINCT ABN) AS UNIQUE_ABNS,
            COUNT(DISTINCT FUELWATCH_TRADING_NAME) AS UNIQUE_BUSINESSES
        FROM {DATABASE}.{SCHEMA}.{TABLE}
    """)

    print("\nSnowflake validation:")
    print(cursor.fetchone())

finally:
    conn.close()
