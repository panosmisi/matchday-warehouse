"""Read API over the mart. The page talks only to these routes."""

from datetime import date, datetime

import psycopg
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel

from matchday.config import load_settings
from matchday.logging_config import configure_logging
from matchday.paths import WEB_ROOT

settings = load_settings()
app = FastAPI(title="Matchday", version="0.1.0")


class Competition(BaseModel):
    competition_name: str
    season_name: str
    matches: int


class Team(BaseModel):
    team_id: int
    team_name: str
    country_name: str | None


class Shot(BaseModel):
    shot_id: str
    minute: int
    location_x: float
    location_y: float
    xg: float
    outcome: str
    is_goal: bool
    chance_origin: str
    game_state: str
    player_id: int
    player_name: str
    setup_type: str | None
    setup_player_name: str | None
    pass_height: str | None
    setup_x: float | None
    setup_y: float | None
    setup_end_x: float | None
    setup_end_y: float | None
    shot_zone: str


class Fixture(BaseModel):
    fixture_id: int
    kickoff_at: datetime
    status: str
    competition_name: str
    home_team_name: str
    away_team_name: str


class TeamMatch(BaseModel):
    match_id: int
    match_date: date
    stage_name: str
    opponent: str
    is_home: bool
    goals: int
    goals_against: int
    xg: float
    xg_against: float
    xg_open_play: float
    xg_set_piece: float
    xg_share_set_piece: float | None
    xg_leading: float
    xg_drawing: float
    xg_trailing: float
    xg_difference_previous_5: float | None


def fetch_all(query: str, params: tuple = ()) -> list[dict]:
    with psycopg.connect(settings.database_url, row_factory=dict_row) as conn:
        return list(conn.execute(query, params).fetchall())


def fetch_one(query: str, params: tuple = ()) -> dict | None:
    rows = fetch_all(query, params)
    return rows[0] if rows else None


@app.get("/api/health")
def health() -> dict[str, str]:
    fetch_one("select 1 as ok")
    return {"status": "ok"}


@app.get("/api/competition", response_model=Competition)
def competition() -> Competition:
    row = fetch_one(
        """
        select
            competition_name,
            season_name,
            count(*)::integer as matches
        from mart.dim_match
        group by competition_name, season_name
        """
    )
    if row is None:
        raise HTTPException(status_code=404, detail="No matches in the mart")
    return Competition.model_validate(row)


@app.get("/api/teams", response_model=list[Team])
def teams() -> list[Team]:
    rows = fetch_all(
        """
        select team_id, team_name, country_name
        from mart.dim_team
        order by team_name
        """
    )
    return [Team.model_validate(row) for row in rows]


@app.get("/api/teams/{team_id}/matches", response_model=list[TeamMatch])
def team_matches(team_id: int) -> list[TeamMatch]:
    team = fetch_one("select team_id from mart.dim_team where team_id = %s", (team_id,))
    if team is None:
        raise HTTPException(status_code=404, detail="Unknown team")
    rows = fetch_all(
        """
        select
            f.match_id,
            f.match_date,
            m.stage_name,
            opponent.team_name as opponent,
            f.is_home,
            f.goals,
            f.goals_against,
            f.xg,
            f.xg_against,
            f.xg_open_play,
            f.xg_set_piece,
            f.xg_share_set_piece,
            f.xg_leading,
            f.xg_drawing,
            f.xg_trailing,
            f.xg_difference_previous_5
        from mart.fact_team_match as f
        join mart.dim_match as m on m.match_id = f.match_id
        join mart.dim_team as opponent on opponent.team_id = f.opponent_team_id
        where f.team_id = %s
        order by f.match_date, f.match_id
        """,
        (team_id,),
    )
    return [TeamMatch.model_validate(row) for row in rows]


@app.get("/api/teams/{team_id}/matches/{match_id}/shots", response_model=list[Shot])
def match_shots(team_id: int, match_id: int) -> list[Shot]:
    played = fetch_one(
        """
        select 1 as ok
        from mart.fact_team_match
        where team_id = %s and match_id = %s
        """,
        (team_id, match_id),
    )
    if played is None:
        raise HTTPException(status_code=404, detail="Team did not play this match")
    rows = fetch_all(
        """
        select
            s.shot_id,
            s.minute,
            s.location_x,
            s.location_y,
            s.xg,
            s.outcome,
            s.is_goal,
            s.chance_origin,
            s.game_state,
            s.player_id,
            p.player_name,
            s.setup_type,
            s.pass_height,
            s.setup_x,
            s.setup_y,
            s.setup_end_x,
            s.setup_end_y,
            s.shot_zone,
            setup_player.player_name as setup_player_name
        from mart.fact_shot as s
        join mart.dim_player as p on p.player_id = s.player_id
        left join mart.dim_player as setup_player
            on setup_player.player_id = s.setup_player_id
        where s.team_id = %s
          and s.match_id = %s
          and not s.is_shootout
        order by s.period, s.minute, s.second
        """,
        (team_id, match_id),
    )
    return [Shot.model_validate(row) for row in rows]


@app.get("/api/fixtures", response_model=list[Fixture])
def fixtures() -> list[Fixture]:
    rows = fetch_all(
        """
        select
            fixture_id,
            kickoff_at,
            status,
            competition_name,
            home_team_name,
            away_team_name
        from mart.fact_fixture
        order by kickoff_at, fixture_id
        """
    )
    return [Fixture.model_validate(row) for row in rows]


app.mount("/", StaticFiles(directory=WEB_ROOT, html=True), name="web")


def main() -> None:
    configure_logging()
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
