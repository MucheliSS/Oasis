"""
Tests for application configuration and settings.

Pure unit tests — no external services needed.
"""

class TestConfig:
    def test_database_url_format(self):
        from app.config import settings

        url = settings.database_url
        assert url.startswith("postgresql+asyncpg://")
        assert settings.postgres_user in url

    def test_database_url_sync_format(self):
        from app.config import settings

        url = settings.database_url_sync
        assert url.startswith("postgresql://")

    def test_azure_sql_managed_identity_url(self):
        from app.config import Settings

        azure = Settings(
            _env_file=None,
            database_backend="azure_sql",
            azure_sql_server="example.database.windows.net",
            azure_sql_database="oasis-test",
        )

        assert azure.database_url.startswith("mssql+aioodbc://")
        assert "example.database.windows.net" in azure.database_url
        assert "ActiveDirectoryMsi" in azure.database_url
        assert azure.database_url_sync.startswith("mssql+pyodbc://")
        assert azure.is_azure_sql is True

    def test_database_url_override_drives_dialect(self):
        from app.config import Settings

        azure = Settings(
            _env_file=None,
            database_url_override=(
                "mssql+aioodbc://db.example/oasis?"
                "driver=ODBC+Driver+18+for+SQL+Server"
            ),
        )

        assert azure.database_dialect == "mssql"

    def test_cors_origins_are_trimmed(self):
        from app.config import Settings

        configured = Settings(
            _env_file=None,
            cors_origins="https://one.example/, https://two.example",
        )

        assert configured.cors_origin_list == [
            "https://one.example",
            "https://two.example",
        ]

    def test_redis_url_default(self):
        from app.config import settings

        assert "redis://" in settings.redis_url

    def test_auth_default_disabled(self):
        from app.config import settings

        assert settings.auth_enabled is False

    def test_scaleway_api_key_property(self):
        from app.config import settings

        # scaleway_api_key is a property that returns scaleway_secret_key
        assert settings.scaleway_api_key == settings.scaleway_secret_key

    def test_gcp_defaults(self):
        from app.config import settings

        assert settings.gcp_location == "us-central1"

    def test_safe_production_configuration(self, monkeypatch):
        from app.config import settings
        from app.main import production_configuration_errors

        monkeypatch.setattr(settings, "app_env", "production")
        monkeypatch.setattr(settings, "debug", False)
        monkeypatch.setattr(settings, "secret_key", "s" * 32)
        monkeypatch.setattr(settings, "auth_enabled", True)
        monkeypatch.setattr(settings, "auth_password", "p" * 12)
        monkeypatch.setattr(settings, "cors_origins", "https://pechu.vercel.app")
        monkeypatch.setattr(settings, "twilio_auth_token", "")

        assert production_configuration_errors() == []

    def test_unsafe_production_configuration_is_rejected(self, monkeypatch):
        from app.config import settings
        from app.main import production_configuration_errors

        monkeypatch.setattr(settings, "app_env", "production")
        monkeypatch.setattr(settings, "debug", True)
        monkeypatch.setattr(settings, "secret_key", "short")
        monkeypatch.setattr(settings, "auth_enabled", False)
        monkeypatch.setattr(settings, "auth_password", "")
        monkeypatch.setattr(settings, "cors_origins", "http://example.org/path")
        monkeypatch.setattr(settings, "twilio_auth_token", "token")
        monkeypatch.setattr(settings, "public_base_url", "http://api.example.org")

        errors = production_configuration_errors()

        assert "DEBUG must be false" in errors
        assert any("SECRET_KEY" in error for error in errors)
        assert any("AUTH_ENABLED" in error for error in errors)
        assert any("CORS_ORIGINS" in error for error in errors)
        assert any("PUBLIC_BASE_URL" in error for error in errors)
