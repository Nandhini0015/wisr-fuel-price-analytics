
{{ config(
    materialized='table',
    schema='SILVER'
) }}

WITH source_data AS (

    SELECT *
    FROM {{ source('fuelwatch_bronze', 'raw_fuelwatch_prices') }}

),

cleaned_data AS (

    SELECT
        TRIM(STATION_ID) AS STATION_ID,
        TRIM(STATION_NAME) AS STATION_NAME,
        TRIM(TRADING_NAME) AS TRADING_NAME,
        TRIM(BRAND) AS BRAND,
        TRIM(ADDRESS) AS ADDRESS,
        TRIM(SUBURB) AS SUBURB,
        UPPER(TRIM(STATE)) AS STATE,
        TRIM(POSTCODE) AS POSTCODE,

        TRIM(PRODUCT_CODE) AS PRODUCT_CODE,
        TRIM(PRODUCT) AS PRODUCT,

        TRY_TO_DECIMAL(PRICE, 10, 3) AS PRICE,
        TRY_TO_DATE(EFFECTIVE_DATE) AS EFFECTIVE_DATE,

        SOURCE_NAME,
        SOURCE_PROVIDER,
        SOURCE_FETCHED_AT,
        INGESTED_AT,
        BATCH_ID,

        CASE
            WHEN TRY_TO_DECIMAL(PRICE, 10, 3) IS NULL
         OR TRY_TO_DECIMAL(PRICE, 10, 3) <= 0 THEN TRUE
        ELSE FALSE
        END AS INVALID_PRICE_FLAG

    FROM source_data

)

SELECT *
FROM cleaned_data
