import pytest

from tests.integration import conftest as database


@pytest.mark.parametrize(
    "unsafe_url",
    [
        "postgresql+asyncpg://test:test@127.0.0.1:55434/forma",
        "postgresql+asyncpg://test:test@db.example.org:5432/forma_test",
        "postgresql+asyncpg://test:test@127.0.0.1:55434/forma_test?host=db.example.org",
        "not-a-database-url",
    ],
)
def test_unsafe_database_url_rejected_before_connection_or_migrations(
    monkeypatch, unsafe_url
):
    def unexpected_call(*args, **kwargs):
        pytest.fail("Unsafe URL was used for a database or migration operation")

    monkeypatch.setattr(database, "ensure_test_database", unexpected_call)
    monkeypatch.setattr(database, "check_database", unexpected_call)
    monkeypatch.setattr(database.subprocess, "run", unexpected_call)

    with pytest.raises(ValueError, match="must point to postgresql"):
        database.migrate_test_database(unsafe_url, create_if_missing=False)
