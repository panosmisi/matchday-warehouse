"""Run the warehouse from one command: extract, load, dbt, tests."""

import logging
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

import psycopg

from matchday.config import load_settings
from matchday.extract import run as extract_run
from matchday.fixtures import load_fixtures
from matchday.load_raw import apply_schema, load_all
from matchday.logging_config import configure_logging
from matchday.paths import PROJECT_ROOT
from matchday.runs import finish_run, start_run

log = logging.getLogger(__name__)


def dbt_command(*args: str) -> list[str]:
    # dbt installs a console script. It is not runnable as python -m dbt.
    script = Path(sys.executable).with_name("dbt.exe" if os.name == "nt" else "dbt")
    return [str(script), *args]


def dbt_env(database_url: str) -> dict[str, str]:
    """One database URL drives the pipeline and the dbt profile."""
    parsed = urlparse(database_url)
    env = os.environ.copy()
    env["DBT_PROFILES_DIR"] = str(PROJECT_ROOT)
    env["POSTGRES_HOST"] = parsed.hostname or "localhost"
    env["POSTGRES_PORT"] = str(parsed.port or 5432)
    env["POSTGRES_USER"] = unquote(parsed.username or "matchday")
    env["POSTGRES_PASSWORD"] = unquote(parsed.password or "matchday")
    env["POSTGRES_DB"] = parsed.path.lstrip("/") or "matchday"
    return env


def dbt(database_url: str, *args: str) -> None:
    command = dbt_command(*args)
    env = dbt_env(database_url)
    log.info("running %s", " ".join(command))
    subprocess.run(command, cwd=PROJECT_ROOT, env=env, check=True)


def run() -> None:
    settings = load_settings()
    log.info(
        "pipeline start competition=%s season=%s",
        settings.competition_id,
        settings.season_id,
    )
    extracted = extract_run(settings)

    with psycopg.connect(settings.database_url) as conn:
        apply_schema(conn)
        run_id = start_run(conn, "matchday-pipeline")
        conn.commit()
        try:
            loaded = load_all(conn, settings)
            conn.commit()
            fixtures_detail = load_fixtures(conn, settings)
            dbt(settings.database_url, "run")
            dbt(settings.database_url, "test")
            detail = (
                f"extract {extracted.detail()}; load {loaded.detail()}; "
                f"{fixtures_detail}; dbt=ok"
            )
            finish_run(conn, run_id, "success", loaded.loaded_rows, detail)
            conn.commit()
        except Exception as exc:
            conn.rollback()
            finish_run(conn, run_id, "failed", 0, f"{type(exc).__name__}: {exc}")
            conn.commit()
            raise

    log.info("pipeline success run_id=%s %s", run_id, detail)


def main() -> None:
    configure_logging()
    try:
        run()
    except Exception:
        log.exception("pipeline failed")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
