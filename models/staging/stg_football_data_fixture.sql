select
    (match ->> 'id')::bigint as fixture_id,
    (match ->> 'utcDate')::timestamptz as kickoff_at,
    match ->> 'status' as status,
    coalesce(
        fixture.payload -> 'competition' ->> 'name',
        fixture.competition_code
    ) as competition_name,
    match -> 'homeTeam' ->> 'name' as home_team_name,
    match -> 'awayTeam' ->> 'name' as away_team_name
from {{ source('raw', 'football_data_fixture') }} as fixture
cross join lateral jsonb_array_elements(fixture.payload -> 'matches') as match
