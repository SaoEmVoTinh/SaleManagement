import pytest

from app.core.config import Settings, settings
from app.db.seed import _initial_admin_password


def test_postgresql_url_uses_psycopg_driver():
    settings = Settings(
        DATABASE_URL="postgresql://retail_user:secret@db.example.com:5432/retail"
    )

    assert settings.sync_database_url == (
        "postgresql+psycopg://retail_user:secret@db.example.com:5432/retail"
    )


def test_non_local_seed_requires_a_unique_initial_admin_password(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(
        settings,
        "DATABASE_URL",
        "postgresql+psycopg://retail_user:secret@db.example.com:5432/retail",
    )
    monkeypatch.setattr(settings, "INITIAL_ADMIN_PASSWORD", None)

    with pytest.raises(ValueError, match="INITIAL_ADMIN_PASSWORD"):
        _initial_admin_password()


def test_non_local_seed_uses_the_configured_admin_password(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(
        settings,
        "DATABASE_URL",
        "postgresql+psycopg://retail_user:secret@db.example.com:5432/retail",
    )
    monkeypatch.setattr(settings, "INITIAL_ADMIN_PASSWORD", "StrongPassword2026!")

    assert _initial_admin_password() == "StrongPassword2026!"
