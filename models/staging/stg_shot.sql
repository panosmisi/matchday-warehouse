with events as (
    select
        e.match_id,
        event
    from {{ source('raw', 'statsbomb_event') }} as e
    cross join lateral jsonb_array_elements(e.payload) as event
    where event -> 'type' ->> 'name' = 'Shot'
)

select
    event ->> 'id' as shot_id,
    match_id,
    (event -> 'team' ->> 'id')::integer as team_id,
    event -> 'team' ->> 'name' as team_name,
    (event -> 'player' ->> 'id')::integer as player_id,
    event -> 'player' ->> 'name' as player_name,
    (event ->> 'period')::integer as period,
    (event ->> 'minute')::integer as minute,
    (event ->> 'second')::integer as second,
    (event ->> 'index')::integer as event_index,
    (event -> 'location' ->> 0)::numeric as location_x,
    (event -> 'location' ->> 1)::numeric as location_y,
    (event -> 'shot' ->> 'statsbomb_xg')::numeric as xg,
    event -> 'shot' -> 'outcome' ->> 'name' as outcome,
    event -> 'shot' -> 'type' ->> 'name' as shot_type,
    event -> 'shot' -> 'body_part' ->> 'name' as body_part,
    event -> 'play_pattern' ->> 'name' as play_pattern,
    event -> 'shot' ->> 'key_pass_id' as key_pass_id,
    (event -> 'shot' -> 'outcome' ->> 'name' = 'Goal') as is_goal
from events
