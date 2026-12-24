import os
from pathlib import Path

from platformdirs import user_data_dir
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
DEFAULT_DATA_DIR = Path(
    os.environ.get("CAREEROS_DATA_DIR")
    or user_data_dir("CareerOS", "CareerOS")
).expanduser()


class Settings(BaseSettings):
    app_name: str = "CareerOS"
    data_dir: Path = DEFAULT_DATA_DIR
    database_url: str = ""
    api_prefix: str = "/api"

    @model_validator(mode="after")
    def configure_default_database(self):
        if not self.database_url:
            self.database_url = f"sqlite:///{self.data_dir / 'career_dashboard.db'}"
        return self

    @property
    def documents_dir(self) -> Path:
        return self.data_dir / "documents"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
