with shot_goals as (
    select match_id, count(*)::integer as goals
    from {{ ref('fact_shot') }}
    where is_goal and not is_shootout
    group by 1
),

own_goals as (
    select match_id, count(*)::integer as goals
    from {{ ref('stg_own_goal') }}
    group by 1
)

select
    dim_match.match_id,
    dim_match.home_score + dim_match.away_score as score_goals,
    coalesce(shot_goals.goals, 0) + coalesce(own_goals.goals, 0) as event_goals
from {{ ref('dim_match') }} as dim_match
left join shot_goals using (match_id)
left join own_goals using (match_id)
where dim_match.home_score + dim_match.away_score
    <> coalesce(shot_goals.goals, 0) + coalesce(own_goals.goals, 0)
