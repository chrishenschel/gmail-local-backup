from pathlib import Path

from .config import settings


def _sanitize_folder(folder: str) -> str:
    clean = (folder or "other").strip().lower().replace("/", "_").replace("\\", "_")
    return clean or "other"


def write_eml(gmail_id: str, folder: str, date_prefix: str, raw_bytes: bytes) -> Path:
    safe_folder = _sanitize_folder(folder)
    safe_prefix = (date_prefix or "unknown-date").replace("/", "-")
    target_dir = settings.eml_dir / safe_folder / safe_prefix
    target_dir.mkdir(parents=True, exist_ok=True)
    file_path = target_dir / f"{gmail_id}.eml"
    file_path.write_bytes(raw_bytes)
    return file_path
