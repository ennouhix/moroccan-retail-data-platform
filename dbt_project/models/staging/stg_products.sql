with source as (
    select * from {{ source('bronze', 'products') }}
),

ranked as (
    select
        *,
        row_number() over (
            partition by product_id
            order by _run_id desc, _ingested_at desc
        ) as rn
    from source
)

select
    product_id,
    trim(sku) as sku,
    trim(label) as label,
    initcap(trim(category)) as category,
    unit_price_mad::numeric(10, 2) as unit_price_mad,
    _run_id as source_run_id,
    _object_key as source_object_key,
    _ingested_at as source_ingested_at
from ranked
where rn = 1
