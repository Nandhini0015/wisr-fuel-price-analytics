
{{ config(
    materialized='table',
    schema='SILVER'
) }}

WITH live_data AS (

    SELECT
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
        CAST(NULL AS VARCHAR) AS SOURCE_FILE,

        INGESTED_AT,
        BATCH_ID,

        INVALID_PRICE_FLAG,

        'LIVE_API' AS SOURCE_TYPE,

        CAST(NULL AS VARCHAR) AS LOCATION,
        CAST(NULL AS VARCHAR) AS AREA_DESCRIPTION,
        CAST(NULL AS VARCHAR) AS REGION_DESCRIPTION

    FROM {{ ref('stg_fuelwatch_prices') }}

),

historical_data AS (

    SELECT
        CAST(NULL AS VARCHAR) AS STATION_ID,
        CAST(NULL AS VARCHAR) AS STATION_NAME,
        TRADING_NAME,
        BRAND,
        ADDRESS,
        CAST(NULL AS VARCHAR) AS SUBURB,
        CAST(NULL AS VARCHAR) AS STATE,
        POSTCODE,

        CAST(NULL AS VARCHAR) AS PRODUCT_CODE,
        PRODUCT,
        PRICE,
        EFFECTIVE_DATE,

        SOURCE_NAME,
        CAST(NULL AS VARCHAR) AS SOURCE_PROVIDER,
        CAST(NULL AS TIMESTAMP_TZ) AS SOURCE_FETCHED_AT,
        SOURCE_FILE,

        INGESTED_AT,
        BATCH_ID,

        INVALID_PRICE_FLAG,

        'HISTORICAL_CSV' AS SOURCE_TYPE,

        LOCATION,
        AREA_DESCRIPTION,
        REGION_DESCRIPTION

    FROM {{ ref('stg_fuelwatch_historical') }}

),

combined_data AS (

    SELECT * FROM live_data

    UNION ALL

    SELECT * FROM historical_data

),

standardized_data AS (

    SELECT
        *,

        CASE
            WHEN UPPER(TRIM(PRODUCT)) IN (
                'ULP',
                'UNLEADED PETROL'
            )
                THEN 'UNLEADED PETROL'

            WHEN UPPER(TRIM(PRODUCT)) IN (
                'PULP',
                'PREMIUM UNLEADED'
            )
                THEN 'PREMIUM UNLEADED'

            WHEN UPPER(TRIM(PRODUCT)) IN (
                '98 RON',
                'PREMIUM UNLEADED 98'
            )
                THEN 'PREMIUM UNLEADED 98'

            WHEN UPPER(TRIM(PRODUCT)) IN (
                'PREMIUM UNLEADED 95'
            )
                THEN 'PREMIUM UNLEADED 95'

            WHEN UPPER(TRIM(PRODUCT)) = 'DIESEL'
                THEN 'DIESEL'

            WHEN UPPER(TRIM(PRODUCT)) = 'BRAND DIESEL'
                 AND EFFECTIVE_DATE < '2018-02-06'
                THEN 'DIESEL'

            WHEN UPPER(TRIM(PRODUCT)) = 'BRAND DIESEL'
                THEN 'BRAND DIESEL'

            WHEN UPPER(TRIM(PRODUCT)) = 'LPG'
                THEN 'LPG'

            WHEN UPPER(TRIM(PRODUCT)) = 'E10'
                THEN 'E10'

            WHEN UPPER(TRIM(PRODUCT)) = 'E85'
                THEN 'E85'

            WHEN UPPER(TRIM(PRODUCT)) = 'B20'
                THEN 'B20'

            WHEN UPPER(TRIM(PRODUCT)) = 'LRP'
                THEN 'LRP'

            WHEN UPPER(TRIM(PRODUCT)) = 'P100'
                THEN 'P100'

            ELSE UPPER(TRIM(PRODUCT))
        END AS STANDARD_PRODUCT

    FROM combined_data

)

SELECT *
FROM standardized_data
