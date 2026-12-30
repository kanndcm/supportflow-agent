import pytest
from pydantic import ValidationError

from app.core.config import Settings


def create_settings(secret_key: str) -> Settings:
    return Settings(
        _env_file=None,
        DATABASE_URL="postgresql+psycopg://test:test@localhost:5432/test",
        SECRET_KEY=secret_key,
    )


def test_accepts_valid_secret_key():
    settings = create_settings("a" * 43)

    assert len(settings.SECRET_KEY) == 43


def test_rejects_secret_key_shorter_than_32_characters():
    with pytest.raises(ValidationError):
        create_settings("short-secret")


@pytest.mark.parametrize(
    "secret_key",
    [
        "replace-with-a-random-secret-key",
        "your-secret-key",
        "change-me",
        "changeme",
    ],
)
def test_rejects_placeholder_secret_keys(secret_key):
    with pytest.raises(ValidationError):
        create_settings(secret_key)


def test_strips_surrounding_whitespace_from_secret_key():
    settings = create_settings("  " + ("a" * 43) + "  ")

    assert settings.SECRET_KEY == "a" * 43