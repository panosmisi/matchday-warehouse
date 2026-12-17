from matchday.config import settings_from_env
from matchday.fixtures import matches_url


def test_fixtures_url_is_not_the_statsbomb_feed(tmp_path):
    settings = settings_from_env(
        {"FOOTBALL_DATA_COMPETITION": "PL", "FOOTBALL_DATA_API_TOKEN": "token"},
        tmp_path,
    )
    url = matches_url(settings)
    assert url == "https://api.football-data.org/v4/competitions/PL/matches"
    assert "statsbomb" not in url
    assert "github" not in url