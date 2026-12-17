-- A penalty or a direct free kick is the action. The pass before it is not an assist.

select f.shot_id
from {{ ref('fact_shot') }} as f
join {{ ref('stg_shot') }} as s on s.shot_id = f.shot_id
where s.shot_type in ('Penalty', 'Free Kick')
    and f.setup_type is not null
