with from_lineups as (
    select distinct on (player_id)
        (player ->> 'player_id')::integer as player_id,
        player ->> 'player_name' as player_name,
        player -> 'country' ->> 'name' as country_name
    from {{ source('raw', 'statsbomb_lineup') }} as lineup
    cross join lateral jsonb_array_elements(lineup.payload) as side
    cross join lateral jsonb_array_elements(side -> 'lineup') as player
    order by player_id
),

from_shots as (
    select distinct on (player_id)
        player_id,
        player_name
    from {{ ref('stg_shot') }}
    where player_id is not null
    order by player_id
)

select
    coalesce(from_lineups.player_id, from_shots.player_id) as player_id,
    coalesce(from_lineups.player_name, from_shots.player_name) as player_name,
    from_lineups.country_name
from from_lineups
full outer join from_shots using (player_id)
