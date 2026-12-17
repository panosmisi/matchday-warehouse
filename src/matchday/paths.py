"""Project paths used by the pipeline and the page."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_SQL = PROJECT_ROOT / "sql" / "001_raw.sql"
WEB_ROOT = PROJECT_ROOT / "web"
