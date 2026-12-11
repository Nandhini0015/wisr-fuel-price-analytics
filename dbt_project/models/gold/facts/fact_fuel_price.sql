{{ config(
    materialized='table',
    schema='GOLD'
) }}

WITH source_data AS (

    SELECT *
    FROM {{ ref('fct_fuelwatch_prices') }}

),

prepared AS (

    SELECT
        *,

        TO_NUMBER(TO_CHAR(EFFECTIVE_DATE, 'YYYYMMDD')) AS DATE_KEY,

        MD5(UPPER(TRIM(STANDARD_PRODUCT))) AS PRODUCT_KEY,

        MD5(CONCAT(
            COALESCE(UPPER(TRIM(STATE)), ''), '|',
            COALESCE(UPPER(TRIM(COALESCE(LOCATION, SUBURB))), ''), '|',
            COALESCE(POSTCODE, ''), '|',
            COALESCE(UPPER(TRIM(AREA_DESCRIPTION)), ''), '|',
            COALESCE(UPPER(TRIM(REGION_DESCRIPTION)), '')
        )) AS LOCATION_KEY,

        MD5(CONCAT(
            UPPER(TRIM(COALESCE(TRADING_NAME, ''))), '|',
            UPPER(TRIM(COALESCE(BRAND, ''))), '|',
            UPPER(TRIM(COALESCE(STATE, ''))), '|',
            UPPER(TRIM(COALESCE(ADDRESS, ''))), '|',
            UPPER(TRIM(COALESCE(COALESCE(LOCATION, SUBURB), ''))), '|',
            COALESCE(POSTCODE, '')
        )) AS BUSINESS_KEY

    FROM source_data

),

final AS (

    SELECT
        MD5(CONCAT(
            COALESCE(SOURCE_TYPE, ''), '|',
            COALESCE(TO_VARCHAR(EFFECTIVE_DATE), ''), '|',
            COALESCE(TRADING_NAME, ''), '|',
            COALESCE(BRAND, ''), '|',
            COALESCE(ADDRESS, ''), '|',
            COALESCE(LOCATION, SUBURB, ''), '|',
            COALESCE(POSTCODE, ''), '|',
            COALESCE(STANDARD_PRODUCT, ''), '|',
            COALESCE(TO_VARCHAR(PRICE), ''), '|',
            COALESCE(SOURCE_FILE, ''), '|',
            COALESCE(STATION_ID, ''), '|',
            COALESCE(PRODUCT_CODE, ''), '|',
            COALESCE(BATCH_ID, '')
        )) AS FUEL_PRICE_KEY,

        DATE_KEY,
        PRODUCT_KEY,
        LOCATION_KEY,
        BUSINESS_KEY,

        EFFECTIVE_DATE,
        STANDARD_PRODUCT,
        PRODUCT AS SOURCE_PRODUCT,
        PRICE,

        TRADING_NAME,
        BRAND,
        ADDRESS,
        COALESCE(LOCATION, SUBURB) AS LOCATION_NAME,
        STATE,
        POSTCODE,

        SOURCE_TYPE,
        STATION_ID,
        PRODUCT_CODE,
        SOURCE_FILE,
        BATCH_ID,
        INGESTED_AT,

        NOT COALESCE(INVALID_PRICE_FLAG, FALSE) AS IS_VALID_PRICE

    FROM prepared
)

SELECT *
FROM final