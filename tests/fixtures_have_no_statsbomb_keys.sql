-- The fixture mart must not grow a StatsBomb key. Joining the two feeds on a shared id is the mistake this test guards.
{% do ref('fact_fixture') %}

select column_name
from information_schema.columns
where table_schema = 'mart'
    and table_name = 'fact_fixture'
    and column_name in ('team_id', 'home_team_id', 'away_team_id', 'match_id')
