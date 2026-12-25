import secrets

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_env: str = Field(default="development", validation_alias="APP_ENV")
    app_debug: bool = Field(default=True, validation_alias="APP_DEBUG")
    app_secret_key: str = Field(
        default_factory=lambda: secrets.token_urlsafe(32),
        validation_alias="APP_SECRET_KEY"
    )

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./fincontrol.db",
        validation_alias="DATABASE_URL"
    )

    # Security
    jwt_secret_key: str = Field(
        default_factory=lambda: secrets.token_urlsafe(32),
        validation_alias="JWT_SECRET_KEY"
    )
    jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(default=15, validation_alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_refresh_token_expire_days: int = Field(default=7, validation_alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS")

    # Argon2
    argon2_time_cost: int = Field(default=3, validation_alias="ARGON2_TIME_COST")
    argon2_memory_cost: int = Field(default=65536, validation_alias="ARGON2_MEMORY_COST")
    argon2_parallelism: int = Field(default=4, validation_alias="ARGON2_PARALLELISM")

    # Gmail API
    google_client_id: str | None = Field(default=None, validation_alias="GOOGLE_CLIENT_ID")
    google_client_secret: str | None = Field(default=None, validation_alias="GOOGLE_CLIENT_SECRET")
    gmail_refresh_token: str | None = Field(default=None, validation_alias="GMAIL_REFRESH_TOKEN")
    google_redirect_uri: str = Field(
        default="http://localhost:8000/api/v1/integrations/gmail/callback",
        validation_alias="GOOGLE_REDIRECT_URI"
    )
    davibank_senders: str = Field(
        default="notificaciones@davivienda.com,alertas@davivienda.com",
        validation_alias="DAVIBANK_SENDERS"
    )

    # Gmail token encryption
    gmail_token_encryption_key: str | None = Field(default=None, validation_alias="GMAIL_TOKEN_ENCRYPTION_KEY")

    # Microsoft Graph / Outlook
    outlook_client_id: str | None = Field(default=None, validation_alias="OUTLOOK_CLIENT_ID")
    outlook_client_secret: str | None = Field(
        default=None, validation_alias="OUTLOOK_CLIENT_SECRET"
    )
    outlook_refresh_token: str | None = Field(
        default=None, validation_alias="OUTLOOK_REFRESH_TOKEN"
    )
    outlook_tenant_id: str = Field(default="common", validation_alias="OUTLOOK_TENANT_ID")
    outlook_senders: str = Field(default="", validation_alias="OUTLOOK_SENDERS")
    outlook_token_encryption_key: str | None = Field(
        default=None, validation_alias="OUTLOOK_TOKEN_ENCRYPTION_KEY"
    )

    @property
    def outlook_senders_list(self) -> list[str]:
        return [s.strip() for s in self.outlook_senders.split(",") if s.strip()]

    # LLM
    llm_provider: str = Field(default="openai", validation_alias="LLM_PROVIDER")
    llm_api_key: str | None = Field(default=None, validation_alias="LLM_API_KEY")
    llm_model: str = Field(default="gpt-4o-mini", validation_alias="LLM_MODEL")
    llm_max_tokens: int = Field(default=300, validation_alias="LLM_MAX_TOKENS")
    llm_temperature: float = Field(default=0.0, validation_alias="LLM_TEMPERATURE")

    # Frontend
    frontend_url: str = Field(default="http://localhost:5173", validation_alias="FRONTEND_URL")

    @property
    def davibank_senders_list(self) -> list[str]:
        return [s.strip() for s in self.davibank_senders.split(",") if s.strip()]


settings = Settings()