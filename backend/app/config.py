"""
Pechu AI — Application configuration.

All settings are loaded from environment variables (or .env file).
"""

from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Application ──
    app_name: str = "Pechu AI"
    app_env: str = "development"
    secret_key: str = "change-me-to-a-random-secret-key"
    debug: bool = True

    # ── Database ──
    # PostgreSQL is the default. Set DATABASE_BACKEND=azure_sql to use the
    # Azure SQL fields below, or provide a complete async DATABASE_URL.
    database_backend: Literal["postgresql", "azure_sql"] = "postgresql"
    database_url_override: str = Field(
        default="",
        validation_alias=AliasChoices("DATABASE_URL", "database_url_override"),
    )

    # PostgreSQL
    postgres_user: str = "pechu"
    postgres_password: str = "change-me"
    postgres_db: str = "pechu"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    # Azure SQL Database (Microsoft ODBC Driver 18)
    azure_sql_server: str = ""
    azure_sql_database: str = ""
    azure_sql_port: int = 1433
    azure_sql_odbc_driver: str = "ODBC Driver 18 for SQL Server"
    azure_sql_authentication: str = "ActiveDirectoryMsi"
    azure_sql_user: str = ""
    azure_sql_password: str = ""
    # Disable SQLAlchemy and pyodbc connection pooling by default so the free
    # serverless database can reach zero sessions and auto-pause.
    azure_sql_disable_pooling: bool = True

    @property
    def database_url(self) -> str:
        if self.database_url_override:
            return self.database_url_override

        if self.database_backend == "azure_sql":
            if not self.azure_sql_server or not self.azure_sql_database:
                raise ValueError(
                    "AZURE_SQL_SERVER and AZURE_SQL_DATABASE are required when "
                    "DATABASE_BACKEND=azure_sql"
                )

            query = {
                "driver": self.azure_sql_odbc_driver,
                "Encrypt": "yes",
                "TrustServerCertificate": "no",
                "authentication": self.azure_sql_authentication,
                "ConnectRetryCount": "5",
                "ConnectRetryInterval": "10",
                "LongAsMax": "yes",
            }
            return URL.create(
                "mssql+aioodbc",
                username=self.azure_sql_user or None,
                password=self.azure_sql_password or None,
                host=self.azure_sql_server,
                port=self.azure_sql_port,
                database=self.azure_sql_database,
                query=query,
            ).render_as_string(hide_password=False)

        return URL.create(
            "postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        ).render_as_string(hide_password=False)

    @property
    def database_url_sync(self) -> str:
        """Synchronous URL for Alembic migrations."""
        url = make_url(self.database_url)
        if url.drivername == "postgresql+asyncpg":
            url = url.set(drivername="postgresql")
        elif url.drivername == "mssql+aioodbc":
            url = url.set(drivername="mssql+pyodbc")
        return url.render_as_string(hide_password=False)

    @property
    def database_dialect(self) -> str:
        return make_url(self.database_url).get_backend_name()

    @property
    def is_azure_sql(self) -> bool:
        return self.database_dialect == "mssql"

    # Comma-separated browser origins allowed to call the API in production.
    # Example: https://pechu.vercel.app,https://interviews.example.org
    cors_origins: str = ""

    # Canonical public backend origin. This is required when validating Twilio
    # webhook signatures behind a reverse proxy whose internal URL differs
    # from the HTTPS URL configured in Twilio.
    public_base_url: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    # ── Redis ──
    redis_url: str = "redis://redis:6379/0"

    # ── AI Providers ──
    openai_api_key: str = ""
    deepgram_api_key: str = ""
    elevenlabs_api_key: str = ""
    cartesia_api_key: str = ""

    # ── OpenAI data-residency (EU regional API) ──
    # When OPENAI_USE_EU=true, all calls to OpenAI (chat, realtime, STT, TTS,
    # embeddings) are routed through https://eu.api.openai.com instead of the
    # default api.openai.com. Requires that the OpenAI project the API key
    # belongs to has data-residency enabled and a Modified Abuse Monitoring or
    # Zero Data Retention amendment in place. See
    # https://developers.openai.com/api/docs/guides/your-data
    openai_use_eu: bool = False

    # ── Scaleway (OpenAI-compatible LLM API) ──
    # Uses SCALEWAY_SECRET_KEY as the Bearer token (secret part of the API keypair)
    scaleway_secret_key: str = ""          # maps to SCALEWAY_SECRET_KEY in .env
    scaleway_project_id: str = ""          # maps to SCALEWAY_PROJECT_ID in .env
    scaleway_api_url: str = "https://api.scaleway.ai/v1"

    @property
    def scaleway_api_key(self) -> str:
        """Return the Scaleway secret key for use as a Bearer token."""
        return self.scaleway_secret_key

    # ── Google AI (Gemini Live native audio + Gemini text models) ──
    google_api_key: str = ""               # maps to GOOGLE_API_KEY in .env

    # ── Anthropic (Claude text models) ──
    anthropic_api_key: str = ""            # maps to ANTHROPIC_API_KEY in .env

    # ── OpenAI-Compatible Custom LLM (LiteLLM proxy, vLLM, etc.) ──
    # Point at any base URL that speaks the OpenAI Chat Completions protocol.
    # Used by voice pipelines when llm_model starts with "custom/".
    openai_compatible_llm_url: str = ""    # e.g. http://my-litellm:4000/v1
    openai_compatible_llm_api_key: str = ""

    # ── Azure OpenAI (self-hosted) ──
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_api_version: str = "2024-08-01-preview"

    # ── GCP Vertex AI (self-hosted) ──
    gcp_project_id: str = ""
    gcp_location: str = "us-central1"
    gcp_api_key: str = ""  # alternative to Application Default Credentials

    # ── Smart-turn detection (remote endpoint) ──
    # Leave empty to use the bundled on-device model. Set a URL to route
    # agents configured for "remote" turn detection to an HTTP smart-turn
    # service (e.g. a self-hosted smart-turn server).
    smart_turn_remote_url: str = ""     # e.g. http://my-server:8300/predict
    smart_turn_remote_api_key: str = ""  # optional bearer token

    # ── Self-Hosted STT/TTS (OpenAI-compatible endpoints) ──
    self_hosted_stt_url: str = ""       # e.g. http://my-server:8000/v1
    self_hosted_stt_api_key: str = ""   # optional, many local servers ignore this
    self_hosted_stt_model: str = "whisper-1"
    self_hosted_tts_url: str = ""       # e.g. http://my-server:8100/v1
    self_hosted_tts_api_key: str = ""
    self_hosted_tts_model: str = "tts-1"

    # ── Embeddings (RAG knowledge base) ──
    # Leave empty to use OpenAI (text-embedding-3-small). Set a URL to use
    # any OpenAI-compatible embedding server instead (e.g. LocalAI, TEI, vLLM).
    embedding_api_url: str = ""         # e.g. http://my-server:8200/v1
    embedding_api_key: str = ""         # falls back to OPENAI_API_KEY if empty
    embedding_model: str = ""           # falls back to text-embedding-3-small if empty

    # ── Telephony ──
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""

    # ── Authentication ──
    # Set AUTH_ENABLED=true and AUTH_PASSWORD to enable basic auth.
    # Default is OFF — no login required.
    auth_enabled: bool = False
    auth_username: str = "admin"
    auth_password: str = ""  # Must be set when auth_enabled=true

    # ── Voice interview audio recording (web widget only) ──
    # Enabled per agent via store_audio. These settings configure where files go.
    audio_storage_backend: str = "local"  # "local" | "s3"
    audio_storage_local_path: str = "/data/pechu-recordings"
    audio_s3_bucket: str = ""
    audio_s3_prefix: str = "pechu-recordings"
    audio_s3_region: str = "us-east-1"
    audio_s3_access_key_id: str = ""
    audio_s3_secret_access_key: str = ""
    audio_s3_endpoint_url: str = ""  # optional, for MinIO


settings = Settings()
