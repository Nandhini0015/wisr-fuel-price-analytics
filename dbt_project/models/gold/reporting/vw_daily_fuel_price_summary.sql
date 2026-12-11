{{ config(
    materialized='view',
    schema='GOLD'
) }}

WITH daily_prices AS (

    SELECT
        d.FULL_DATE AS PRICE_DATE,
        p.STANDARD_PRODUCT,
        p.PRODUCT_CATEGORY,
        l.STATE,
        l.LOCATION_NAME,
        l.AREA_DESCRIPTION,

        COUNT(*) AS PRICE_OBSERVATIONS,
        COUNT(DISTINCT f.BUSINESS_KEY) AS BUSINESS_COUNT,

        ROUND(AVG(f.PRICE), 3) AS AVG_PRICE,
        MIN(f.PRICE) AS MIN_PRICE,
        MAX(f.PRICE) AS MAX_PRICE

    FROM {{ ref('fact_fuel_price') }} f

    INNER JOIN {{ ref('dim_date') }} d
        ON f.DATE_KEY = d.DATE_KEY

    INNER JOIN {{ ref('dim_product') }} p
        ON f.PRODUCT_KEY = p.PRODUCT_KEY

    INNER JOIN {{ ref('dim_location') }} l
        ON f.LOCATION_KEY = l.LOCATION_KEY

    WHERE f.IS_VALID_PRICE = TRUE

    GROUP BY
        d.FULL_DATE,
        p.STANDARD_PRODUCT,
        p.PRODUCT_CATEGORY,
        l.STATE,
        l.LOCATION_NAME,
        l.AREA_DESCRIPTION
)

SELECT
    *,
    LAG(AVG_PRICE) OVER (
        PARTITION BY STANDARD_PRODUCT, STATE, LOCATION_NAME
        ORDER BY PRICE_DATE
    ) AS PREVIOUS_REPORTED_AVG_PRICE,

    ROUND(
        AVG_PRICE - LAG(AVG_PRICE) OVER (
            PARTITION BY STANDARD_PRODUCT, STATE, LOCATION_NAME
            ORDER BY PRICE_DATE
        ),
        3
    ) AS PRICE_CHANGE_FROM_PREVIOUS_REPORT
FROM daily_prices