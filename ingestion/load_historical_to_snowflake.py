
import os
import uuid
import glob
from pathlib import Path

import pandas as pd
import snowflake.connector
from dotenv import load_dotenv
from snowflake.connector.pandas_tools import write_pandas


# ==================================================
# 1. CONFIGURATION
# ==================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "historical_raw"

load_dotenv(PROJECT_DIR / ".env")

DATABASE = "FUEL_ANALYTICS"
SCHEMA = "BRONZE"

TARGET_TABLE = "RAW_FUELWATCH_HISTORICAL"
STAGING_TABLE = "STG_FUELWATCH_HISTORICAL"
AUDIT_TABLE = "ETL_LOAD_AUDIT"

SOURCE_NAME = "FuelWatch"
LOAD_TYPE = "HISTORICAL"

EXPECTED_COLUMNS = [
    "PUBLISH_DATE",
    "TRADING_NAME",
    "BRAND_DESCRIPTION",
    "PRODUCT_DESCRIPTION",
    "PRODUCT_PRICE",
    "ADDRESS",
    "LOCATION",
    "POSTCODE",
    "AREA_DESCRIPTION",
    "REGION_DESCRIPTION"
]


# ==================================================
# 2. SNOWFLAKE CONNECTION
# ==================================================

def get_connection():

    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=DATABASE,
        schema=SCHEMA,
        role=os.getenv("SNOWFLAKE_ROLE"),
        autocommit=False
    )


# ==================================================
# 3. READ AND STANDARDIZE CSV
# ==================================================

def read_csv(file_path):

    try:
        df = pd.read_csv(
            file_path,
            dtype=str,
            encoding="utf-8-sig"
        )

    except UnicodeDecodeError:
        df = pd.read_csv(
            file_path,
            dtype=str,
            encoding="cp1252"
        )

    df.columns = df.columns.str.strip().str.upper()

    # Remove old empty column
    df = df.drop(
        columns=["UNNAMED: 10"],
        errors="ignore"
    )

    # Handle both historical schema versions
    for col in EXPECTED_COLUMNS:
        if col not in df.columns:
            df[col] = None

    df = df[EXPECTED_COLUMNS].copy()

    # Date standardization
    df["PUBLISH_DATE"] = pd.to_datetime(
        df["PUBLISH_DATE"],
        dayfirst=True,
        errors="coerce"
    ).dt.date

    # Price standardization
    df["PRODUCT_PRICE"] = pd.to_numeric(
        df["PRODUCT_PRICE"],
        errors="coerce"
    )

    return df


# ==================================================
# 4. CHECK SUCCESSFUL FILES
# ==================================================

def already_loaded(cursor, filename):

    cursor.execute(f"""
        SELECT COUNT(*)
        FROM {DATABASE}.{SCHEMA}.{AUDIT_TABLE}
        WHERE SOURCE_FILE = %s
          AND LOAD_TYPE = %s
          AND LOAD_STATUS = 'SUCCESS'
    """, (filename, LOAD_TYPE))

    return cursor.fetchone()[0] > 0


# ==================================================
# 5. AUDIT MANAGEMENT
# ==================================================

def write_audit(
    cursor,
    load_id,
    filename,
    status,
    started_at,
    completed_at=None,
    start_date=None,
    end_date=None,
    total_records=0,
    inserted_records=0,
    error_message=None
):

    if status == "STARTED":

        cursor.execute(f"""
            INSERT INTO {DATABASE}.{SCHEMA}.{AUDIT_TABLE}
            (
                LOAD_ID,
                LOAD_TYPE,
                SOURCE_NAME,
                SOURCE_FILE,
                SOURCE_START_DATE,
                SOURCE_END_DATE,
                LOAD_STATUS,
                STARTED_AT,
                TOTAL_SOURCE_RECORDS,
                INSERTED_RECORDS,
                REJECTED_RECORDS,
                DUPLICATE_RECORDS
            )
            VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s
            )
        """, (
            load_id,
            LOAD_TYPE,
            SOURCE_NAME,
            filename,
            start_date,
            end_date,
            status,
            started_at,
            0,
            0,
            0,
            0
        ))

    else:

        cursor.execute(f"""
            UPDATE {DATABASE}.{SCHEMA}.{AUDIT_TABLE}
            SET
                LOAD_STATUS = %s,
                COMPLETED_AT = %s,
                TOTAL_SOURCE_RECORDS = %s,
                INSERTED_RECORDS = %s,
                ERROR_MESSAGE = %s
            WHERE LOAD_ID = %s
        """, (
            status,
            completed_at,
            total_records,
            inserted_records,
            error_message,
            load_id
        ))


# ==================================================
# 6. PROCESS ONE MONTHLY FILE
# ==================================================

def process_file(conn, file_path):

    filename = Path(file_path).name
    cursor = conn.cursor()

    load_id = str(uuid.uuid4())
    started_at = None
    total_records = 0
    audit_started = False

    try:

        # Check whether file was already loaded
        if already_loaded(cursor, filename):

            print(f"SKIPPED: {filename} already loaded")
            return

        print(f"Reading: {filename}")

        df = read_csv(file_path)

        if df.empty:
            raise ValueError("CSV file contains no records")

        # Validate dates
        invalid_dates = df["PUBLISH_DATE"].isna().sum()

        if invalid_dates:
            raise ValueError(
                f"{invalid_dates} records have invalid dates"
            )

        total_records = len(df)

        source_start_date = df["PUBLISH_DATE"].min()
        source_end_date = df["PUBLISH_DATE"].max()

        # Add metadata
        df["SOURCE_NAME"] = SOURCE_NAME
        df["SOURCE_FILE"] = filename
        df["INGESTED_AT"] = pd.Timestamp.now(tz="UTC")
        df["BATCH_ID"] = load_id

        # Start audit
        cursor.execute("SELECT CURRENT_TIMESTAMP()")
        started_at = cursor.fetchone()[0]

        write_audit(
            cursor,
            load_id,
            filename,
            "STARTED",
            started_at,
            start_date=source_start_date,
            end_date=source_end_date
        )

        conn.commit()
        audit_started = True

        # ------------------------------------------
        # STEP A: CLEAR STAGING
        # ------------------------------------------

        cursor.execute(f"""
            TRUNCATE TABLE
            {DATABASE}.{SCHEMA}.{STAGING_TABLE}
        """)

        # ------------------------------------------
        # STEP B: LOAD INTO STAGING
        # ------------------------------------------

        success, nchunks, nrows, output = write_pandas(
            conn=conn,
            df=df,
            table_name=STAGING_TABLE,
            database=DATABASE,
            schema=SCHEMA,
            auto_create_table=False,
            overwrite=False,
            quote_identifiers=False,
            chunk_size=100000,
            use_logical_type=True
        )

        if not success or nrows != total_records:

            raise RuntimeError(
                f"Staging upload incomplete. "
                f"Expected {total_records}, loaded {nrows}"
            )

        # ------------------------------------------
        # STEP C: VALIDATE STAGING
        # ------------------------------------------

        cursor.execute(f"""
            SELECT
                COUNT(*),
                COUNT(DISTINCT BATCH_ID),
                MIN(PUBLISH_DATE),
                MAX(PUBLISH_DATE)
            FROM {DATABASE}.{SCHEMA}.{STAGING_TABLE}
            WHERE BATCH_ID = %s
        """, (load_id,))

        staging_count, batch_count, min_date, max_date = (
            cursor.fetchone()
        )

        if staging_count != total_records:
            raise RuntimeError(
                f"Staging count mismatch. "
                f"Expected {total_records}, found {staging_count}"
            )

        if batch_count != 1:
            raise RuntimeError("Staging batch validation failed")

        if min_date != source_start_date or max_date != source_end_date:
            raise RuntimeError("Staging date validation failed")

        print(f"Staging validation passed: {staging_count}")

        # ------------------------------------------
        # STEP D: IDEMPOTENT BRONZE LOAD
        # ------------------------------------------

        # Remove previous partial rows for this source file.
        # This makes a retry safe.
        cursor.execute(f"""
            DELETE FROM {DATABASE}.{SCHEMA}.{TARGET_TABLE}
            WHERE SOURCE_FILE = %s
        """, (filename,))

        # Insert validated staging records
        cursor.execute(f"""
            INSERT INTO {DATABASE}.{SCHEMA}.{TARGET_TABLE}
            SELECT *
            FROM {DATABASE}.{SCHEMA}.{STAGING_TABLE}
            WHERE BATCH_ID = %s
        """, (load_id,))

        inserted_records = cursor.rowcount

        if inserted_records != total_records:

            raise RuntimeError(
                f"Bronze count mismatch. "
                f"Expected {total_records}, "
                f"inserted {inserted_records}"
            )

        # ------------------------------------------
        # STEP E: UPDATE AUDIT
        # ------------------------------------------

        cursor.execute("SELECT CURRENT_TIMESTAMP()")
        completed_at = cursor.fetchone()[0]

        write_audit(
            cursor,
            load_id,
            filename,
            "SUCCESS",
            started_at,
            completed_at,
            source_start_date,
            source_end_date,
            total_records,
            inserted_records
        )

        # Commit final Bronze insert and audit update
        conn.commit()

        print(
            f"SUCCESS: {filename} | "
            f"Records: {inserted_records} | "
            f"Batch: {load_id}"
        )

    except Exception as error:

        conn.rollback()

        print(f"FAILED: {filename}")
        print(f"Error: {error}")

        # Record failed attempt
        if audit_started:

            try:

                cursor.execute("SELECT CURRENT_TIMESTAMP()")
                failed_at = cursor.fetchone()[0]

                write_audit(
                    cursor,
                    load_id,
                    filename,
                    "FAILED",
                    started_at,
                    failed_at,
                    total_records=total_records,
                    inserted_records=0,
                    error_message=str(error)[:5000]
                )

                conn.commit()

            except Exception as audit_error:

                conn.rollback()
                print(f"Audit update failed: {audit_error}")

    finally:

        cursor.close()


# ==================================================
# 7. MAIN EXECUTION
# ==================================================

def main():

    files = sorted(
        glob.glob(str(DATA_DIR / "*.csv"))
    )

    print(f"Total historical files found: {len(files)}")

    # TEST: Process only February 2001.
    # January 2001 was already loaded in the first test.
    # Process all historical files

    if not files:

        print("No files selected")
        return

    print(f"Files selected for processing: {len(files)}")

    conn = get_connection()

    try:

        for file_path in files:
            process_file(conn, file_path)

    finally:

        conn.close()

    print("Historical ingestion process completed.")


if __name__ == "__main__":
    main()
