select shot_id, xg
from {{ ref('fact_shot') }}
where xg is null or xg < 0 or xg > 1
