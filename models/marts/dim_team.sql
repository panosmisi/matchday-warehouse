with teams as (
    select
        (payload -> 'home_team' ->> 'home_team_id')::integer as team_id,
        payload -> 'home_team' ->> 'home_team_name' as team_name,
        payload -> 'home_team' -> 'country' ->> 'name' as country_name
    from {{ source('raw', 'statsbomb_match') }}

    union

    select
        (payload -> 'away_team' ->> 'away_team_id')::integer as team_id,
        payload -> 'away_team' ->> 'away_team_name' as team_name,
        payload -> 'away_team' -> 'country' ->> 'name' as country_name
    from {{ source('raw', 'statsbomb_match') }}
)

select distinct on (team_id)
    team_id,
    team_name,
    country_name
from teams
order by team_id
