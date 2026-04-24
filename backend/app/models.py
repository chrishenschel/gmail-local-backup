from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class MessageSummary(BaseModel):
    gmail_id: str
    thread_id: str
    subject: str
    sender: str
    recipients: str
    date_iso: str
    snippet: str
    has_attachments: bool


class MessageDetail(BaseModel):
    gmail_id: str
    thread_id: str
    subject: str
    sender: str
    recipients: str
    date_iso: str
    body_text: str
    body_html: str
    snippet: str
    eml_path: str


class AttachmentInfo(BaseModel):
    id: int
    gmail_message_id: str
    filename: str
    mime_type: str
    size_bytes: int
    file_path: str


class SyncStatus(BaseModel):
    is_running: bool
    last_synced_at: Optional[datetime]
    last_history_id: Optional[str]
    last_error: Optional[str]
