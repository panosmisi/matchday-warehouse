# Matchday Warehouse

ELT pipeline for public football data. StatsBomb open data is saved as files, loaded unchanged into Postgres, and modeled with dbt. A small page reads the finished tables.

World Cup 2022 is the configured competition: 64 matches, shot-level xG, and one row per team per match. A stage-by-stage technical guide, written in Greek, is in `TECHNICAL_GUIDE.md`.

![Match sheet for one team](docs/preview.png)

## Architecture

```text
StatsBomb open data
        |
        v
python -m matchday          one command
        |
        +-- extract         JSON saved under data/raw, byte for byte
        +-- load            raw jsonb tables, upsert on the match id
        +-- fixtures        second feed, skipped unless a token is set
        +-- dbt run         staging views, then mart tables
        +-- dbt test        keys, ranges, score reconciliation
        |
        v
ops.pipeline_runs           one row per execution
```

| Schema | Role |
|---|---|
| `raw` | Provider JSON, one document per match |
| `staging` | Shots and own goals, one row per event |
| `mart` | `dim_team`, `dim_player`, `dim_match`, `fact_shot`, `fact_team_match`, `fact_fixture` |
| `ops` | `pipeline_runs`: when it ran, whether it succeeded, how many rows |

`fact_shot` is one row per shot. Game state (`leading`, `drawing`, `trailing`, `shootout`) is the score from the shooting team's point of view before the shot. `chance_origin` splits the shot into `open_play`, `corner`, `free_kick`, `penalty`, or `shootout`. A set piece is a corner, a free kick (the direct shot or the shot that follows it), or a penalty. Throw-ins stay in open play. Shootout kicks stay out of match xG.

`fact_team_match` is one row per team per match: xG by game state, xG by chance origin, the set-piece share, and the xG difference of the previous five matches.

## Layout

```text
src/matchday/          Python package. python -m matchday is the entrypoint.
sql/001_raw.sql        Raw and ops schemas.
models/                dbt models. staging views, then mart tables.
tests/                 dbt data tests, plus tests/unit for pytest.
web/                   The page: index.html, styles.css, app.js.
docker-compose.yml     Postgres 16 on port 5433.
```

Port 5433 keeps this database off a Postgres that may already be running on 5432. The container user and password are both `matchday`.

## Run

```powershell
docker compose up -d
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\python -m matchday
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m matchday.api
```

The last command serves the read API and the match sheet at http://127.0.0.1:8000. The page calls `/api` and never queries the raw JSON. Choosing a match loads that team's shots from `fact_shot` and draws them on the pitch. The three figures above the pitch are that team's xG while leading, drawing, and trailing, taken from `fact_team_match`; choosing one keeps only those shots. Choosing a shot keeps that player's dots and writes the shot itself: minute, shooter, xG, outcome, and the action that produced it. A pass by someone else is named once and drawn on the pitch. A penalty, a direct free kick, or the shooter's own touch does not borrow another name. FastAPI's `/docs` is the contract for those routes.

`/api/fixtures` reads `fact_fixture`, built from football-data.org. Those rows keep the provider's team names and have no key into the StatsBomb tables. Without `FOOTBALL_DATA_API_TOKEN` the pipeline records a skipped run and the page leaves the fixture strip hidden. The GitHub secret of the same name turns the feed on in Actions.

Copy `.env.example` to `.env` to point at another database or another StatsBomb competition and season. Without that file, the defaults are the local Docker database and World Cup 2022.

A second run does not duplicate matches. Raw files that are already on disk are left in place, and loads use `ON CONFLICT`.

GitHub Actions (`.github/workflows/pipeline.yml`) runs the same command against an empty Postgres 16. The database URL in that job is port 5432, because 5433 is only the local mapping. `profiles.yml` reads `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB`, and `python -m matchday` fills those from `DATABASE_URL` before it calls dbt. A failed dbt test fails the workflow.

`data/raw/` is gitignored. The extract step reproduces it.
