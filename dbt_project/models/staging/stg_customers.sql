with source as (
    select * from {{ source('bronze', 'customers') }}
),

ranked as (
    select
        *,
        row_number() over (
            partition by customer_id
            order by _run_id desc, _ingested_at desc
        ) as rn
    from source
)

select
    customer_id,
    initcap(trim(full_name)) as full_name,
    initcap(trim(city)) as city,
    trim(region) as region,
    customer_since,
    _run_id as source_run_id,
    _object_key as source_object_key,
    _ingested_at as source_ingested_at
from ranked
where rn = 1
