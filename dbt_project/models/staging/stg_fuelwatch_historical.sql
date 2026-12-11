
{{ config(
    materialized='table',
    schema='SILVER'
) }}

WITH source_data AS (

    SELECT *
    FROM {{ source('fuelwatch_bronze', 'raw_fuelwatch_historical') }}

),

cleaned_data AS (

    SELECT
        TRY_TO_DATE(PUBLISH_DATE) AS EFFECTIVE_DATE,

        TRIM(TRADING_NAME) AS TRADING_NAME,
        TRIM(BRAND_DESCRIPTION) AS BRAND,
        TRIM(PRODUCT_DESCRIPTION) AS PRODUCT,

        TRY_TO_DECIMAL(PRODUCT_PRICE, 10, 3) AS PRICE,

        TRIM(ADDRESS) AS ADDRESS,
        TRIM(LOCATION) AS LOCATION,
        TRIM(POSTCODE) AS POSTCODE,

        TRIM(AREA_DESCRIPTION) AS AREA_DESCRIPTION,
        TRIM(REGION_DESCRIPTION) AS REGION_DESCRIPTION,

        SOURCE_NAME,
        SOURCE_FILE,
        INGESTED_AT,
        BATCH_ID,

        CASE
            WHEN TRY_TO_DECIMAL(PRODUCT_PRICE, 10, 3) IS NULL
                 OR TRY_TO_DECIMAL(PRODUCT_PRICE, 10, 3) <= 0
            THEN TRUE
            ELSE FALSE
        END AS INVALID_PRICE_FLAG

    FROM source_data

)

SELECT *
FROM cleaned_data
