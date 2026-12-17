"""Runtime settings. Season and database come from the environment, not from the SQL."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from matchday.paths import PROJECT_ROOT

DEFAULT_DATABASE_URL = "postgresql://matchday:matchday@localhost:5433/matchday"
DEFAULT_OPEN_DATA_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
DEFAULT_COMPETITION_ID = 43
DEFAULT_SEASON_ID = 106
DEFAULT_FOOTBALL_DATA_URL = "https://api.football-data.org/v4"
DEFAULT_FOOTBALL_DATA_COMPETITION = "PL"


@dataclass(frozen=True)
class Settings:
    database_url: str
    competition_id: int
    season_id: int
    open_data_url: str
    football_data_token: str | None
    football_data_url: str
    football_data_competition: str
    project_root: Path

    @property
    def raw_statsbomb(self) -> Path:
        return self.project_root / "data" / "raw" / "statsbomb"


def settings_from_env(env: Mapping[str, str], project_root: Path) -> Settings:
    token = (env.get("FOOTBALL_DATA_API_TOKEN") or "").strip()
    return Settings(
        database_url=env.get("DATABASE_URL") or DEFAULT_DATABASE_URL,
        competition_id=int(env.get("STATSBOMB_COMPETITION_ID") or DEFAULT_COMPETITION_ID),
        season_id=int(env.get("STATSBOMB_SEASON_ID") or DEFAULT_SEASON_ID),
        open_data_url=(env.get("STATSBOMB_OPEN_DATA_URL") or DEFAULT_OPEN_DATA_URL).rstrip("/"),
        football_data_token=token or None,
        football_data_url=(env.get("FOOTBALL_DATA_URL") or DEFAULT_FOOTBALL_DATA_URL).rstrip("/"),
        football_data_competition=(
            env.get("FOOTBALL_DATA_COMPETITION") or DEFAULT_FOOTBALL_DATA_COMPETITION
        ).strip(),
        project_root=project_root,
    )


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")
    return settings_from_env(os.environ, PROJECT_ROOT)
