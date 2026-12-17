from matchday.pipeline import dbt_command, dbt_env


def test_dbt_command_uses_the_console_script_next_to_python():
    command = dbt_command("test")
    assert command[0].endswith("dbt.exe") or command[0].endswith("dbt")
    assert command[1:] == ["test"]


def test_dbt_env_follows_the_database_url():
    env = dbt_env("postgresql://ci:secret@db.internal:5432/warehouse")
    assert env["POSTGRES_HOST"] == "db.internal"
    assert env["POSTGRES_PORT"] == "5432"
    assert env["POSTGRES_USER"] == "ci"
    assert env["POSTGRES_PASSWORD"] == "secret"
    assert env["POSTGRES_DB"] == "warehouse"
    assert env["DBT_PROFILES_DIR"]
