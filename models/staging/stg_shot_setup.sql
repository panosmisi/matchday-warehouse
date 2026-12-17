-- The action that produced the shot.
-- A StatsBomb key pass wins. Otherwise the nearest earlier on-ball
-- action by the same team: pass, carry, goalkeeper, or their own shot.
-- A penalty or a direct free kick is the shot itself, so it borrows nothing.

with events as (
    select
        e.match_id,
        event ->> 'id' as event_id,
        (event ->> 'index')::integer as event_index,
        event -> 'type' ->> 'name' as event_type,
        (event -> 'team' ->> 'id')::integer as team_id,
        (event -> 'player' ->> 'id')::integer as player_id,
        event -> 'shot' ->> 'key_pass_id' as key_pass_id,
        event -> 'shot' -> 'type' ->> 'name' as shot_type,
        event -> 'pass' -> 'height' ->> 'name' as pass_height,
        (event -> 'pass' ->> 'length')::numeric as pass_length,
        (event -> 'location' ->> 0)::numeric as location_x,
        (event -> 'location' ->> 1)::numeric as location_y,
        coalesce(
            event -> 'pass' -> 'end_location' ->> 0,
            event -> 'carry' -> 'end_location' ->> 0
        )::numeric as end_x,
        coalesce(
            event -> 'pass' -> 'end_location' ->> 1,
            event -> 'carry' -> 'end_location' ->> 1
        )::numeric as end_y
    from {{ source('raw', 'statsbomb_event') }} as e
    cross join lateral jsonb_array_elements(e.payload) as event
),

shots as (
    select *
    from events
    where event_type = 'Shot'
),

from_key_pass as (
    select
        shots.event_id as shot_id,
        key_pass.event_id as setup_event_id,
        'pass' as setup_type,
        key_pass.player_id as setup_player_id,
        key_pass.pass_height,
        key_pass.pass_length,
        key_pass.location_x,
        key_pass.location_y,
        key_pass.end_x,
        key_pass.end_y
    from shots
    join events as key_pass
        on key_pass.match_id = shots.match_id
        and key_pass.event_id = shots.key_pass_id
    where coalesce(shots.shot_type, '') not in ('Penalty', 'Free Kick')
),

earlier_action as (
    select
        shots.event_id as shot_id,
        earlier.event_id as setup_event_id,
        case earlier.event_type
            when 'Pass' then 'pass'
            when 'Carry' then 'carry'
            when 'Goal Keeper' then 'goalkeeper'
            when 'Shot' then 'rebound'
        end as setup_type,
        earlier.player_id as setup_player_id,
        earlier.pass_height,
        earlier.pass_length,
        earlier.location_x,
        earlier.location_y,
        earlier.end_x,
        earlier.end_y,
        row_number() over (
            partition by shots.event_id
            order by earlier.event_index desc
        ) as action_rank
    from shots
    join events as earlier
        on earlier.match_id = shots.match_id
        and earlier.team_id = shots.team_id
        and earlier.event_index < shots.event_index
        and earlier.event_type in ('Pass', 'Carry', 'Goal Keeper', 'Shot')
    where shots.key_pass_id is null
        and coalesce(shots.shot_type, '') not in ('Penalty', 'Free Kick')
)

select
    shot_id,
    setup_event_id,
    setup_type,
    setup_player_id,
    pass_height,
    pass_length,
    location_x,
    location_y,
    end_x,
    end_y
from from_key_pass

union all

select
    shot_id,
    setup_event_id,
    setup_type,
    setup_player_id,
    pass_height,
    pass_length,
    location_x,
    location_y,
    end_x,
    end_y
from earlier_action
where action_rank = 1
