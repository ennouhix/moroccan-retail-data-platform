with source as (
    select * from {{ source('bronze', 'sales') }}
),

ranked as (
    select
        *,
        row_number() over (
            partition by sale_id
            order by _run_id desc, _ingested_at desc
        ) as rn
    from source
)

select
    sale_id,
    sale_ts,
    customer_id,
    product_id,
    store_id,
    quantity,
    discount_pct,
    amount_mad,
    _run_id as source_run_id,
    _object_key as source_object_key,
    _ingested_at as source_ingested_at
from ranked
where rn = 1
  and quantity > 0
  and discount_pct between 0 and 1
