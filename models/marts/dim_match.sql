select
    match_id,
    (payload ->> 'match_date')::date as match_date,
    payload -> 'competition' ->> 'competition_name' as competition_name,
    payload -> 'season' ->> 'season_name' as season_name,
    payload -> 'competition_stage' ->> 'name' as stage_name,
    (payload -> 'home_team' ->> 'home_team_id')::integer as home_team_id,
    payload -> 'home_team' ->> 'home_team_name' as home_team_name,
    (payload -> 'away_team' ->> 'away_team_id')::integer as away_team_id,
    payload -> 'away_team' ->> 'away_team_name' as away_team_name,
    (payload ->> 'home_score')::integer as home_score,
    (payload ->> 'away_score')::integer as away_score
from {{ source('raw', 'statsbomb_match') }}
