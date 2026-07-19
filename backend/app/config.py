from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resuelve la ruta al .env relativa a este archivo (backend/.env),
# sin importar desde qué directorio se arranque el servidor.
_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/detecser_db"
    secret_key: str = "change-this-to-a-long-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480  # 8h
    cors_origins: str = "http://localhost:5173"
    max_failed_logins: int = 5
    lockout_minutes: int = 15

    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
