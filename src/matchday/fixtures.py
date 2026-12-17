"""A second feed. football-data.org fixtures, stored whole, never joined to StatsBomb."""

import json
import logging
from urllib.request import Request, urlopen

import psycopg
from psycopg.types.json import Jsonb

from matchday.config import Settings
from matchday.runs import finish_run, start_run

log = logging.getLogger(__name__)


def matches_url(settings: Settings) -> str:
    return (
        f"{settings.football_data_url}/competitions/"
        f"{settings.football_data_competition}/matches"
    )


def fetch_matches(settings: Settings) -> dict:
    request = Request(
        matches_url(settings),
        headers={"X-Auth-Token": settings.football_data_token or ""},
    )
    with urlopen(request, timeout=60) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError("football-data response was not an object")
    return payload


def load_fixtures(conn: psycopg.Connection, settings: Settings) -> str:
    run_id = start_run(conn, "football-data")
    conn.commit()
    if not settings.football_data_token:
        finish_run(conn, run_id, "skipped", 0, "FOOTBALL_DATA_API_TOKEN is unset")
        conn.commit()
        log.info("fixtures skipped: no token")
        return "fixtures=skipped"
    try:
        payload = fetch_matches(settings)
        conn.execute(
            """
            INSERT INTO raw.football_data_fixture (competition_code, payload)
            VALUES (%s, %s)
            ON CONFLICT (competition_code) DO UPDATE
            SET payload = EXCLUDED.payload,
                loaded_at = now()
            """,
            (settings.football_data_competition, Jsonb(payload)),
        )
        count = len(payload.get("matches") or [])
        finish_run(conn, run_id, "success", count, settings.football_data_competition)
        conn.commit()
        log.info("fixtures loaded competition=%s matches=%s", settings.football_data_competition, count)
        return f"fixtures={count}"
    except Exception as exc:
        conn.rollback()
        finish_run(conn, run_id, "failed", 0, f"{type(exc).__name__}: {exc}")
        conn.commit()
        raise
