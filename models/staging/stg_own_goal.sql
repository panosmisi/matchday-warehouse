select
    e.match_id,
    event ->> 'id' as event_id,
    (event -> 'team' ->> 'id')::integer as team_id,
    (event ->> 'period')::integer as period,
    (event ->> 'minute')::integer as minute,
    (event ->> 'second')::integer as second,
    (event ->> 'index')::integer as event_index
from {{ source('raw', 'statsbomb_event') }} as e
cross join lateral jsonb_array_elements(e.payload) as event
where event -> 'type' ->> 'name' = 'Own Goal For'
