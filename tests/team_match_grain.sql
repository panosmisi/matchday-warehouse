select 1
where (
    select count(*)
    from {{ ref('fact_team_match') }}
) <> (
    select count(*) * 2
    from {{ ref('dim_match') }}
)

union all

select 1
from {{ ref('fact_team_match') }}
group by match_id, team_id
having count(*) > 1
