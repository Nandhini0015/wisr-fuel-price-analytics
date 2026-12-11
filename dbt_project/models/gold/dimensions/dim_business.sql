
{{ config(materialized='table', schema='GOLD') }}

WITH fuelwatch_businesses AS (

    SELECT DISTINCT
        TRIM(TRADING_NAME) AS TRADING_NAME,
        TRIM(BRAND) AS BRAND,
        UPPER(TRIM(STATE)) AS STATE,
        TRIM(ADDRESS) AS ADDRESS,
        TRIM(COALESCE(LOCATION, SUBURB)) AS LOCATION_NAME,
        TRIM(POSTCODE) AS FUELWATCH_POSTCODE

    FROM {{ ref('fct_fuelwatch_prices') }}

    WHERE TRADING_NAME IS NOT NULL

),

business_keys AS (

    SELECT
        *,
        UPPER(REGEXP_REPLACE(TRADING_NAME, '[^A-Z0-9]', '')) AS BUSINESS_NAME_KEY,

        MD5(CONCAT(
            UPPER(TRIM(COALESCE(TRADING_NAME, ''))), '|',
            UPPER(TRIM(COALESCE(BRAND, ''))), '|',
            UPPER(TRIM(COALESCE(STATE, ''))), '|',
            UPPER(TRIM(COALESCE(ADDRESS, ''))), '|',
            UPPER(TRIM(COALESCE(LOCATION_NAME, ''))), '|',
            COALESCE(FUELWATCH_POSTCODE, '')
        )) AS BUSINESS_KEY

    FROM fuelwatch_businesses

),

abr_ranked AS (

    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY
                FUELWATCH_NAME_KEY,
                UPPER(TRIM(COALESCE(FUELWATCH_BRAND, ''))),
                UPPER(TRIM(COALESCE(FUELWATCH_STATE, '')))
            ORDER BY
                CASE MATCH_CONFIDENCE
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    WHEN 'LOW' THEN 3
                    ELSE 4
                END,
                CASE ABN_STATUS
                    WHEN 'ACT' THEN 1
                    WHEN 'CAN' THEN 2
                    ELSE 3
                END,
                RECORD_UPDATED_DATE DESC
        ) AS MATCH_RANK

    FROM {{ ref('stg_abr_business_matches') }}

),

abr_best_match AS (

    SELECT *
    FROM abr_ranked
    WHERE MATCH_RANK = 1

)

SELECT
    b.BUSINESS_KEY,
    b.TRADING_NAME,
    b.BRAND,
    b.STATE,
    b.ADDRESS,
    b.LOCATION_NAME,
    b.FUELWATCH_POSTCODE,
    a.ABN,
    a.ABN_STATUS,
    a.ENTITY_TYPE,
    a.GST_STATUS,
    a.ABR_POSTCODE,
    a.MATCH_CONFIDENCE,
    a.MATCH_METHOD,
    a.EXTRACT_DATE AS ABR_EXTRACT_DATE,
    CASE
        WHEN a.ABN IS NOT NULL THEN 'MATCHED'
        ELSE 'UNMATCHED'
    END AS ABR_MATCH_STATUS
FROM business_keys b
LEFT JOIN abr_best_match a
    ON b.BUSINESS_NAME_KEY = a.FUELWATCH_NAME_KEY
    AND UPPER(TRIM(COALESCE(b.BRAND,''))) =
        UPPER(TRIM(COALESCE(a.FUELWATCH_BRAND,'')))
    AND UPPER(TRIM(COALESCE(b.STATE,''))) =
        UPPER(TRIM(COALESCE(a.FUELWATCH_STATE,'')))

QUALIFY ROW_NUMBER() OVER (
    PARTITION BY b.BUSINESS_KEY
    ORDER BY
        CASE a.MATCH_CONFIDENCE
            WHEN 'HIGH' THEN 1
            WHEN 'MEDIUM' THEN 2
            WHEN 'LOW' THEN 3
            ELSE 4
        END,
        CASE a.ABN_STATUS
            WHEN 'ACT' THEN 1
            WHEN 'CAN' THEN 2
            ELSE 3
        END,
        b.TRADING_NAME,
        b.ADDRESS
) = 1