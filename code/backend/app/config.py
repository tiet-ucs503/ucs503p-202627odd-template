from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None
    JWT_SECRET: str = "change-me"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7
    APP_NAME: str = "TravelSphere"
    DEBUG: bool = False
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    UPLOAD_DIR: Path = Path(__file__).resolve().parents[1] / "uploads"
    MAP_API_ENABLED: bool = True
    MAP_API_URL: str = "https://nominatim.openstreetmap.org/search"
    MAP_API_USER_AGENT: str = "TravelSphere/0.1 (travel destination enrichment)"

    @model_validator(mode="after")
    def require_production_secret(self):
        if not self.DEBUG and self.JWT_SECRET.strip() in {"", "change-me"}:
            raise ValueError("JWT_SECRET must be set to a non-default value when DEBUG=false")
        if not self.UPLOAD_DIR.is_absolute():
            self.UPLOAD_DIR = Path(__file__).resolve().parents[1] / self.UPLOAD_DIR
        return self

    @property
    def frontend_origins(self) -> list[str]:
        return list(dict.fromkeys(origin.strip() for origin in self.FRONTEND_ORIGIN.split(",") if origin.strip()))

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
    )


settings = Settings()
