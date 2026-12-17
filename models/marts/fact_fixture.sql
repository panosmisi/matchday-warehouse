-- One row per fixture that has not finished.
-- home_team_name and away_team_name stay text. They are not foreign keys.

select
    fixture_id,
    kickoff_at,
    status,
    competition_name,
    home_team_name,
    away_team_name
from {{ ref('stg_football_data_fixture') }}
where status in ('SCHEDULED', 'TIMED', 'IN_PLAY')
