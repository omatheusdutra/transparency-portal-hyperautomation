from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from transparency_portal import __version__


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="Transparency Portal Hyperautomation", alias="APP_NAME")
    app_version: str = Field(default=__version__, alias="APP_VERSION")
    app_env: str = Field(default="local", alias="APP_ENV")
    api_prefix: str = Field(default="", alias="API_PREFIX")
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    default_headless: bool = Field(default=True, alias="DEFAULT_HEADLESS")
    browser_start_maximized: bool = Field(default=True, alias="BROWSER_START_MAXIMIZED")
    chromium_channel: str | None = Field(default=None, alias="CHROMIUM_CHANNEL")
    portal_base_url: str = Field(
        default="https://portaldatransparencia.gov.br", alias="PORTAL_BASE_URL"
    )
    portal_people_overview_url: str = Field(
        default="https://portaldatransparencia.gov.br/pessoa/visao-geral",
        alias="PORTAL_PEOPLE_OVERVIEW_URL",
    )
    portal_search_url: str = Field(
        default=(
            "https://portaldatransparencia.gov.br/pessoa-fisica/busca/lista"
            "?pagina=1&tamanhoPagina=10"
        ),
        alias="PORTAL_SEARCH_URL",
    )
    portal_search_api_url: str = Field(
        default="https://busca.portaldatransparencia.gov.br/busca/pessoa-fisica",
        alias="PORTAL_SEARCH_API_URL",
    )
    user_agent: str = Field(
        default=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        ),
        alias="USER_AGENT",
    )
    locale: str = Field(default="pt-BR", alias="LOCALE")
    timezone_id: str = Field(default="America/Sao_Paulo", alias="TIMEZONE_ID")
    navigation_timeout_ms: int = Field(default=30000, alias="NAVIGATION_TIMEOUT_MS")
    operation_timeout_ms: int = Field(default=12000, alias="OPERATION_TIMEOUT_MS")
    consultation_timeout_seconds: int = Field(default=90, alias="CONSULTATION_TIMEOUT_SECONDS")
    max_concurrent_contexts: int = Field(default=4, alias="MAX_CONCURRENT_CONTEXTS")
    save_artifacts: bool = Field(default=False, alias="SAVE_ARTIFACTS")
    artifacts_dir: Path = Field(default=Path("artifacts"), alias="ARTIFACTS_DIR")
    google_service_account_file: str | None = Field(
        default=None, alias="GOOGLE_SERVICE_ACCOUNT_FILE"
    )
    google_drive_folder_id: str | None = Field(default=None, alias="GOOGLE_DRIVE_FOLDER_ID")
    google_sheets_spreadsheet_id: str | None = Field(
        default=None,
        alias="GOOGLE_SHEETS_SPREADSHEET_ID",
    )
    google_sheets_worksheet_name: str = Field(
        default="consultas",
        alias="GOOGLE_SHEETS_WORKSHEET_NAME",
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.artifacts_dir.mkdir(parents=True, exist_ok=True)
    return settings
