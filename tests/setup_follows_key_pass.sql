-- A shot that StatsBomb linked to a key pass must keep that pass as its setup.

select s.shot_id
from {{ ref('fact_shot') }} as f
join {{ ref('stg_shot') }} as s on s.shot_id = f.shot_id
where s.key_pass_id is not null
    and f.setup_type is distinct from 'pass'
