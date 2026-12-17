from matchday.config import settings_from_env


def test_settings_use_defaults_when_env_is_empty(tmp_path):
    settings = settings_from_env({}, tmp_path)
    assert settings.database_url == "postgresql://matchday:matchday@localhost:5433/matchday"
    assert settings.competition_id == 43
    assert settings.season_id == 106
    assert settings.raw_statsbomb == tmp_path / "data" / "raw" / "statsbomb"


def test_settings_read_env_overrides(tmp_path):
    settings = settings_from_env(
        {
            "DATABASE_URL": "postgresql://u:p@db:5432/warehouse",
            "STATSBOMB_COMPETITION_ID": "11",
            "STATSBOMB_SEASON_ID": "90",
        },
        tmp_path,
    )
    assert settings.database_url == "postgresql://u:p@db:5432/warehouse"
    assert settings.competition_id == 11
    assert settings.season_id == 90


def test_blank_football_data_token_stays_unset(tmp_path):
    settings = settings_from_env({"FOOTBALL_DATA_API_TOKEN": "  "}, tmp_path)
    assert settings.football_data_token is None
    assert settings.football_data_competition == "PL"
