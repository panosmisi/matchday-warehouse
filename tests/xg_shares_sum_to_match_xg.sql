select match_id, team_id, xg, xg_leading, xg_drawing, xg_trailing
from {{ ref('fact_team_match') }}
where abs(xg - (xg_leading + xg_drawing + xg_trailing)) > 0.0001

union all

select match_id, team_id, xg, xg_open_play, xg_corner, xg_free_kick
from {{ ref('fact_team_match') }}
where abs(xg - (xg_open_play + xg_corner + xg_free_kick + xg_penalty)) > 0.0001
