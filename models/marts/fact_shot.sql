with shots as (
    select * from {{ ref('stg_shot') }}
),

goals as (
    select
        match_id,
        team_id as scoring_team_id,
        period,
        minute,
        second,
        event_index
    from shots
    where is_goal and period < 5

    union all

    select
        match_id,
        team_id,
        period,
        minute,
        second,
        event_index
    from {{ ref('stg_own_goal') }}
    where period < 5
),

with_score as (
    select
        shots.*,
        (
            select count(*)
            from goals
            where goals.match_id = shots.match_id
                and goals.scoring_team_id = shots.team_id
                and (goals.period, goals.minute, goals.second, goals.event_index)
                    < (shots.period, shots.minute, shots.second, shots.event_index)
        ) as goals_for_before,
        (
            select count(*)
            from goals
            where goals.match_id = shots.match_id
                and goals.scoring_team_id <> shots.team_id
                and (goals.period, goals.minute, goals.second, goals.event_index)
                    < (shots.period, shots.minute, shots.second, shots.event_index)
        ) as goals_against_before
    from shots
)

select
    with_score.shot_id,
    match_id,
    team_id,
    player_id,
    period,
    minute,
    second,
    with_score.location_x,
    with_score.location_y,
    case
        when with_score.location_x >= 114 and with_score.location_y between 30 and 50 then 'six_yard_box'
        when with_score.location_x >= 102 and with_score.location_y between 18 and 62 then 'penalty_area'
        else 'outside_box'
    end as shot_zone,
    xg,
    outcome,
    shot_type,
    body_part,
    play_pattern,
    is_goal,
    period = 5 as is_shootout,
    case
        when period = 5 then 'shootout'
        when shot_type = 'Penalty' then 'penalty'
        when play_pattern = 'From Corner' then 'corner'
        when play_pattern = 'From Free Kick' then 'free_kick'
        else 'open_play'
    end as chance_origin,
    goals_for_before,
    goals_against_before,
    case
        when period = 5 then 'shootout'
        when goals_for_before > goals_against_before then 'leading'
        when goals_for_before = goals_against_before then 'drawing'
        else 'trailing'
    end as game_state,
    setup.setup_event_id,
    setup.setup_type,
    setup.setup_player_id,
    setup.pass_height,
    setup.pass_length,
    setup.location_x as setup_x,
    setup.location_y as setup_y,
    setup.end_x as setup_end_x,
    setup.end_y as setup_end_y
from with_score
left join {{ ref('stg_shot_setup') }} as setup
    on setup.shot_id = with_score.shot_id
