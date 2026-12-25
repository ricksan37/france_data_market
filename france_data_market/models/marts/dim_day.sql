{{ config(materialized='table') }}

-- dim_day: calendar of the semantic layer (its time spine).
-- Grain: one row per day. Key: day.
-- The bounds follow the offers of the latest dump, so every publication day
-- has a row and there is no end date to extend by hand.

with bounds as (

    select
        cast(min(job_offer_creation_date) as date) as first_day,
        cast(max(job_offer_creation_date) as date) as last_day

    from {{ ref('stg_raw__ft_job_offers') }}

)

select
    cast(unnest(generate_series(first_day, last_day, interval 1 day)) as date) as day

from bounds
