-- One row per team per match. Shootout shots stay out of xG.
with shot_totals as (
    select
        match_id,
        team_id,
        count(*) filter (where not is_shootout) as shots,
        coalesce(sum(xg) filter (where not is_shootout), 0) as xg,
        count(*) filter (where is_goal and not is_shootout) as shot_goals,
        coalesce(sum(xg) filter (where game_state = 'leading'), 0) as xg_leading,
        coalesce(sum(xg) filter (where game_state = 'drawing'), 0) as xg_drawing,
        coalesce(sum(xg) filter (where game_state = 'trailing'), 0) as xg_trailing,
        coalesce(sum(xg) filter (where chance_origin = 'open_play'), 0) as xg_open_play,
        coalesce(sum(xg) filter (where chance_origin = 'corner'), 0) as xg_corner,
        coalesce(sum(xg) filter (where chance_origin = 'free_kick'), 0) as xg_free_kick,
        coalesce(sum(xg) filter (where chance_origin = 'penalty'), 0) as xg_penalty
    from {{ ref('fact_shot') }}
    group by 1, 2
),

sides as (
    select
        match_id,
        match_date,
        home_team_id as team_id,
        away_team_id as opponent_team_id,
        true as is_home,
        home_score as goals,
        away_score as goals_against
    from {{ ref('dim_match') }}

    union all

    select
        match_id,
        match_date,
        away_team_id as team_id,
        home_team_id as opponent_team_id,
        false as is_home,
        away_score as goals,
        home_score as goals_against
    from {{ ref('dim_match') }}
),

joined as (
    select
        sides.match_id,
        sides.match_date,
        sides.team_id,
        sides.opponent_team_id,
        sides.is_home,
        sides.goals,
        sides.goals_against,
        coalesce(own_shots.shots, 0) as shots,
        coalesce(own_shots.xg, 0) as xg,
        coalesce(own_shots.shot_goals, 0) as shot_goals,
        coalesce(own_shots.xg_leading, 0) as xg_leading,
        coalesce(own_shots.xg_drawing, 0) as xg_drawing,
        coalesce(own_shots.xg_trailing, 0) as xg_trailing,
        coalesce(own_shots.xg_open_play, 0) as xg_open_play,
        coalesce(own_shots.xg_corner, 0) as xg_corner,
        coalesce(own_shots.xg_free_kick, 0) as xg_free_kick,
        coalesce(own_shots.xg_penalty, 0) as xg_penalty,
        coalesce(opponent_shots.xg, 0) as xg_against
    from sides
    left join shot_totals as own_shots
        on own_shots.match_id = sides.match_id
        and own_shots.team_id = sides.team_id
    left join shot_totals as opponent_shots
        on opponent_shots.match_id = sides.match_id
        and opponent_shots.team_id = sides.opponent_team_id
)

select
    match_id,
    team_id,
    opponent_team_id,
    is_home,
    match_date,
    goals,
    goals_against,
    shots,
    xg,
    xg_against,
    xg - xg_against as xg_difference,
    shot_goals,
    xg_leading,
    xg_drawing,
    xg_trailing,
    xg_open_play,
    xg_corner,
    xg_free_kick,
    xg_penalty,
    xg_corner + xg_free_kick + xg_penalty as xg_set_piece,
    case when xg = 0 then null else xg_leading / xg end as xg_share_leading,
    case when xg = 0 then null else xg_drawing / xg end as xg_share_drawing,
    case when xg = 0 then null else xg_trailing / xg end as xg_share_trailing,
    case
        when xg = 0 then null
        else (xg_corner + xg_free_kick + xg_penalty) / xg
    end as xg_share_set_piece,
    sum(xg - xg_against) over (
        partition by team_id
        order by match_date, match_id
        rows between 5 preceding and 1 preceding
    ) as xg_difference_previous_5,
    count(*) over (
        partition by team_id
        order by match_date, match_id
        rows between 5 preceding and 1 preceding
    ) as matches_in_previous_5
from joined
