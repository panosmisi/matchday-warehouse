"""Load landed StatsBomb JSON into raw jsonb tables. A second run updates rows in place."""

import json
import logging
from dataclasses import dataclass

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from matchday.config import Settings, load_settings
from matchday.logging_config import configure_logging
from matchday.paths import SCHEMA_SQL
from matchday.runs import finish_run, start_run

log = logging.getLogger(__name__)

DOCUMENT_TABLES = {
    "events": "statsbomb_event",
    "lineups": "statsbomb_lineup",
}


@dataclass(frozen=True)
class LoadResult:
    competitions: int
    matches: int
    events: int
    lineups: int

    @property
    def loaded_rows(self) -> int:
        return self.competitions + self.matches + self.events + self.lineups

    def detail(self) -> str:
        return (
            f"competitions={self.competitions} matches={self.matches} "
            f"events={self.events} lineups={self.lineups}"
        )


def apply_schema(conn: psycopg.Connection) -> None:
    script = SCHEMA_SQL.read_text(encoding="utf-8")
    for statement in script.split(";"):
        statement = statement.strip()
        if statement:
            conn.execute(statement)


def load_competitions(conn: psycopg.Connection, settings: Settings) -> int:
    rows = json.loads((settings.raw_statsbomb / "competitions.json").read_text(encoding="utf-8"))
    for row in rows:
        conn.execute(
            """
            INSERT INTO raw.statsbomb_competition (competition_id, season_id, payload)
            VALUES (%s, %s, %s)
            ON CONFLICT (competition_id, season_id) DO UPDATE
            SET payload = EXCLUDED.payload,
                loaded_at = now()
            """,
            (row["competition_id"], row["season_id"], Jsonb(row)),
        )
    return len(rows)


def load_matches(conn: psycopg.Connection, settings: Settings) -> int:
    path = (
        settings.raw_statsbomb
        / "matches"
        / str(settings.competition_id)
        / f"{settings.season_id}.json"
    )
    matches = json.loads(path.read_text(encoding="utf-8"))
    for match in matches:
        conn.execute(
            """
            INSERT INTO raw.statsbomb_match (match_id, payload)
            VALUES (%s, %s)
            ON CONFLICT (match_id) DO UPDATE
            SET payload = EXCLUDED.payload,
                loaded_at = now()
            """,
            (match["match_id"], Jsonb(match)),
        )
    return len(matches)


def load_documents(conn: psycopg.Connection, settings: Settings, folder: str) -> int:
    table = DOCUMENT_TABLES[folder]
    statement = sql.SQL(
        """
        INSERT INTO raw.{table} (match_id, payload)
        VALUES (%s, %s)
        ON CONFLICT (match_id) DO UPDATE
        SET payload = EXCLUDED.payload,
            loaded_at = now()
        """
    ).format(table=sql.Identifier(table))
    loaded = 0
    for path in sorted((settings.raw_statsbomb / folder).glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        conn.execute(statement, (int(path.stem), Jsonb(payload)))
        loaded += 1
    return loaded


def load_all(conn: psycopg.Connection, settings: Settings) -> LoadResult:
    return LoadResult(
        competitions=load_competitions(conn, settings),
        matches=load_matches(conn, settings),
        events=load_documents(conn, settings, "events"),
        lineups=load_documents(conn, settings, "lineups"),
    )


def run(*, record: bool = True) -> LoadResult:
    settings = load_settings()
    with psycopg.connect(settings.database_url) as conn:
        apply_schema(conn)
        run_id = start_run(conn, "statsbomb-load") if record else None
        conn.commit()
        try:
            result = load_all(conn, settings)
            if run_id is not None:
                finish_run(conn, run_id, "success", result.loaded_rows, result.detail())
            conn.commit()
        except Exception:
            conn.rollback()
            if run_id is not None:
                finish_run(conn, run_id, "failed", 0, "load failed")
                conn.commit()
            raise
    log.info(result.detail())
    return result


def main() -> None:
    configure_logging()
    run(record=True)


if __name__ == "__main__":
    main()
