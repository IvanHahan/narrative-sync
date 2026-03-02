from __future__ import annotations

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Application
    app_name: str = "narrative-sync"
    debug: bool = False

    # Database
    database_url: str = (
        "postgresql+asyncpg://narrative:narrative@localhost:5432/narrative_sync"
    )

    # File storage
    upload_dir: Path = Path("uploads")

    # OpenAI
    openai_api_key: str = ""

    @property
    def upload_dir_abs(self) -> Path:
        path = (
            self.upload_dir
            if self.upload_dir.is_absolute()
            else Path(os.getcwd()) / self.upload_dir
        )
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()
