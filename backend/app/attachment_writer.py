import mimetypes
import re
from pathlib import Path

from .config import settings


def _sanitize_filename(filename: str) -> str:
    name = (filename or "").strip()
    if not name:
        return "attachment.bin"
    # Avoid path traversal and invalid path separators.
    name = name.replace("/", "_").replace("\\", "_")
    # Keep filenames portable across host filesystems.
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name)
    name = name.replace("..", "_")
    return name or "attachment.bin"


def build_attachment_path(gmail_id: str, filename: str, folder: str) -> Path:
    safe_name = _sanitize_filename(filename)
    safe_folder = (folder or "other").strip().lower().replace("/", "_").replace("\\", "_")
    target_dir = settings.attachments_dir / safe_folder / gmail_id
    target_dir.mkdir(parents=True, exist_ok=True)
    return target_dir / safe_name


def write_attachment(gmail_id: str, filename: str, payload: bytes, mime_type: str, folder: str) -> dict:
    path = build_attachment_path(gmail_id, filename, folder)
    path.write_bytes(payload)
    guessed = mime_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return {
        "filename": path.name,
        "mime_type": guessed,
        "size_bytes": len(payload),
        "file_path": str(path),
    }
