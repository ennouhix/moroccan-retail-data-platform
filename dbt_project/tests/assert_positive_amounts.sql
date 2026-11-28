select
    sale_id,
    amount_mad
from {{ ref('stg_sales') }}
where amount_mad < 0
