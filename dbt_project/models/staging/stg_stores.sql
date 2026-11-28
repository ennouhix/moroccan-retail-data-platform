with source as (
    select * from {{ source('bronze', 'stores') }}
),

ranked as (
    select
        *,
        row_number() over (
            partition by store_id
            order by _run_id desc, _ingested_at desc
        ) as rn
    from source
)

select
    store_id,
    trim(store_code) as store_code,
    initcap(trim(city)) as city,
    trim(region) as region,
    opened_on,
    _run_id as source_run_id,
    _object_key as source_object_key,
    _ingested_at as source_ingested_at
from ranked
where rn = 1
