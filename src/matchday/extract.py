"""Download StatsBomb open-data files into data/raw, unchanged."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

from matchday.config import Settings, load_settings
from matchday.logging_config import configure_logging

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ExtractResult:
    matches: int
    events_downloaded: int
    events_skipped: int
    lineups_downloaded: int
    lineups_skipped: int

    def detail(self) -> str:
        return (
            f"matches={self.matches} "
            f"events_downloaded={self.events_downloaded} events_skipped={self.events_skipped} "
            f"lineups_downloaded={self.lineups_downloaded} lineups_skipped={self.lineups_skipped}"
        )


def local_path(raw_root: Path, relative_path: str) -> Path:
    path = raw_root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def already_downloaded(path: Path) -> bool:
    return path.exists() and path.stat().st_size > 0


def download(settings: Settings, relative_path: str) -> Path:
    """Save one provider file exactly as it arrives."""
    destination = local_path(settings.raw_statsbomb, relative_path)
    url = f"{settings.open_data_url}/{relative_path}"
    with urlopen(url, timeout=60) as response:
        destination.write_bytes(response.read())
    return destination


def match_ids(matches_path: Path) -> list[int]:
    matches = json.loads(matches_path.read_text(encoding="utf-8"))
    return [int(match["match_id"]) for match in matches]


def download_match_files(settings: Settings, folder: str, ids: list[int]) -> tuple[int, int]:
    downloaded = 0
    skipped = 0
    for match_id in ids:
        relative_path = f"{folder}/{match_id}.json"
        destination = local_path(settings.raw_statsbomb, relative_path)
        if already_downloaded(destination):
            skipped += 1
            continue
        download(settings, relative_path)
        downloaded += 1
        done = downloaded + skipped
        if downloaded == 1 or done == len(ids) or done % 16 == 0:
            log.info("%s %s/%s", folder, done, len(ids))
    log.info("%s: downloaded=%s already_there=%s", folder, downloaded, skipped)
    return downloaded, skipped


def run(settings: Settings | None = None) -> ExtractResult:
    settings = settings or load_settings()
    download(settings, "competitions.json")
    matches_path = download(
        settings,
        f"matches/{settings.competition_id}/{settings.season_id}.json",
    )
    ids = match_ids(matches_path)
    log.info("matches=%s", len(ids))
    events_downloaded, events_skipped = download_match_files(settings, "events", ids)
    lineups_downloaded, lineups_skipped = download_match_files(settings, "lineups", ids)
    return ExtractResult(
        matches=len(ids),
        events_downloaded=events_downloaded,
        events_skipped=events_skipped,
        lineups_downloaded=lineups_downloaded,
        lineups_skipped=lineups_skipped,
    )


def main() -> None:
    configure_logging()
    result = run()
    log.info(result.detail())


if __name__ == "__main__":
    main()
