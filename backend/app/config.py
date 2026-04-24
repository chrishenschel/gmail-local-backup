from pathlib import Path
from typing import Set

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_redirect_uri: str = "http://localhost:8000/api/auth/callback"
    app_account_email: str = "me"
    data_dir: Path = Path("/app/data")
    sync_batch_size: int = 100
    ignore_labels: str = "spam,trash"

    @property
    def auth_token_path(self) -> Path:
        return self.data_dir / "auth" / "token.json"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "gmail_backup.db"

    @property
    def eml_dir(self) -> Path:
        return self.data_dir / "eml"

    @property
    def attachments_dir(self) -> Path:
        return self.data_dir / "attachments"

    @property
    def ignore_labels_set(self) -> Set[str]:
        labels = [item.strip().upper() for item in self.ignore_labels.split(",")]
        return {item for item in labels if item}


settings = Settings()
