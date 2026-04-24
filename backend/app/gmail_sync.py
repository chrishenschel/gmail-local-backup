import base64
import email
from datetime import datetime, timezone
from email.message import Message
from email.utils import parsedate_to_datetime
from threading import Lock, Thread
from typing import Any, Dict, List, Tuple

from googleapiclient.discovery import build

from .attachment_writer import write_attachment
from .config import settings
from .db import get_sync_state, replace_attachments, set_sync_state, transaction, upsert_message
from .email_decode import decode_mime_header
from .eml_writer import write_eml
from .gmail_auth import load_credentials

sync_lock = Lock()
sync_state_runtime: Dict[str, Any] = {
    "is_running": False,
    "last_error": None,
    "last_synced_at": None,
    "last_run_processed": 0,
    "last_run_failed": 0,
    "last_run_skipped": 0,
    "last_run_pages": 0,
    "last_run_failures": [],
    "last_started_at": None,
    "last_finished_at": None,
    "recent_logs": [],
    "stop_requested": False,
}


def _decode_base64url(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def _append_log(message: str) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    line = f"[{timestamp}] {message}"
    recent: List[str] = sync_state_runtime.get("recent_logs", [])
    recent.append(line)
    sync_state_runtime["recent_logs"] = recent[-400:]


def _extract_headers(msg: Message) -> Dict[str, str]:
    return {
        "subject": decode_mime_header(msg.get("Subject", "")),
        "sender": decode_mime_header(msg.get("From", "")),
        "recipients": decode_mime_header(msg.get("To", "")),
        "date": decode_mime_header(msg.get("Date", "")),
    }


def _extract_bodies_and_attachments(message: Message) -> Tuple[str, str]:
    body_text = ""
    body_html = ""

    for part in message.walk():
        disposition = (part.get("Content-Disposition") or "").lower()
        content_type = part.get_content_type()
        payload = part.get_payload(decode=True) or b""

        if "attachment" in disposition:
            continue

        charset = part.get_content_charset() or "utf-8"
        if not isinstance(charset, str):
            charset = str(charset)

        if content_type == "text/plain" and not body_text:
            try:
                body_text = payload.decode(charset, errors="replace")
            except LookupError:
                body_text = payload.decode("utf-8", errors="replace")
        if content_type == "text/html" and not body_html:
            try:
                body_html = payload.decode(charset, errors="replace")
            except LookupError:
                body_html = payload.decode("utf-8", errors="replace")

    return body_text, body_html


def _primary_folder_from_labels(label_ids: List[str]) -> str:
    labels = set(label_ids or [])
    if "SPAM" in labels:
        return "spam"
    if "TRASH" in labels:
        return "trash"
    if "SENT" in labels:
        return "sent"
    if "DRAFT" in labels:
        return "draft"
    if "INBOX" in labels:
        return "inbox"
    if "IMPORTANT" in labels:
        return "important"
    if "CATEGORY_PROMOTIONS" in labels:
        return "promotions"
    if "CATEGORY_SOCIAL" in labels:
        return "social"
    if "CATEGORY_UPDATES" in labels:
        return "updates"
    if "CATEGORY_FORUMS" in labels:
        return "forums"
    if "CATEGORY_PERSONAL" in labels:
        return "personal"
    return "other"


def _build_service():
    creds = load_credentials()
    if creds is None:
        raise RuntimeError("No Gmail credentials found. Complete OAuth setup first.")
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _run_incremental_sync_locked() -> Dict[str, Any]:
    sync_state_runtime["is_running"] = True
    sync_state_runtime["stop_requested"] = False
    sync_state_runtime["last_started_at"] = datetime.now(timezone.utc).isoformat()
    sync_state_runtime["last_error"] = None
    processed = 0
    failed = 0
    skipped = 0
    pages = 0
    failures: List[Dict[str, str]] = []
    try:
        _append_log("Sync started.")
        service = _build_service()
        page_token = None
        batch_size = settings.sync_batch_size
        history_id = get_sync_state("last_history_id")

        while True:
            if sync_state_runtime.get("stop_requested"):
                _append_log("Stop requested. Stopping sync at page boundary.")
                break
            response = (
                service.users()
                .messages()
                .list(
                    userId=settings.app_account_email,
                    pageToken=page_token,
                    maxResults=batch_size,
                    includeSpamTrash=True,
                )
                .execute()
            )
            pages += 1
            _append_log(f"Fetched page {pages} from Gmail list API.")
            messages = response.get("messages", [])
            for item in messages:
                if sync_state_runtime.get("stop_requested"):
                    _append_log("Stop requested. Stopping sync between messages.")
                    break
                gmail_id = item.get("id", "")
                try:
                    full_raw = (
                        service.users()
                        .messages()
                        .get(userId=settings.app_account_email, id=gmail_id, format="raw")
                        .execute()
                    )
                    raw_data = _decode_base64url(full_raw["raw"])
                    parsed: Message = email.message_from_bytes(raw_data)
                    label_ids = full_raw.get("labelIds", []) or []
                    label_set = {value.upper() for value in label_ids}
                    if settings.ignore_labels_set.intersection(label_set):
                        skipped += 1
                        continue
                    primary_folder = _primary_folder_from_labels(label_ids)

                    headers = _extract_headers(parsed)
                    try:
                        parsed_date = (
                            parsedate_to_datetime(headers["date"]) if headers["date"] else datetime.now(timezone.utc)
                        )
                    except Exception:
                        parsed_date = datetime.now(timezone.utc)
                    date_bucket = parsed_date.strftime("%Y-%m") if parsed_date else "unknown-date"
                    eml_path = write_eml(gmail_id, primary_folder, date_bucket, raw_data)
                    body_text, body_html = _extract_bodies_and_attachments(parsed)
                    rebuilt_attachments: List[Dict] = []
                    for part in parsed.walk():
                        disposition = (part.get("Content-Disposition") or "").lower()
                        if "attachment" not in disposition:
                            continue
                        filename = part.get_filename() or "attachment.bin"
                        payload = part.get_payload(decode=True) or b""
                        rebuilt_attachments.append(
                            write_attachment(gmail_id, filename, payload, part.get_content_type(), primary_folder)
                        )


                    internal_date = int(full_raw.get("internalDate", "0") or 0)
                    snippet = full_raw.get("snippet", "") or body_text[:250]

                    with transaction() as conn:
                        upsert_message(
                            conn,
                            gmail_id=gmail_id,
                            thread_id=full_raw.get("threadId", ""),
                            primary_folder=primary_folder,
                            label_ids=",".join(label_ids),
                            subject=headers["subject"],
                            sender=headers["sender"],
                            recipients=headers["recipients"],
                            date_iso=(parsed_date or datetime.now(timezone.utc)).isoformat(),
                            snippet=snippet,
                            body_text=body_text,
                            body_html=body_html,
                            eml_path=str(eml_path),
                            internal_date=internal_date,
                            has_attachments=bool(rebuilt_attachments),
                        )
                        replace_attachments(conn, gmail_id, rebuilt_attachments)

                    processed += 1
                    if processed % 25 == 0:
                        _append_log(f"Processed {processed} messages so far.")
                    history_id = full_raw.get("historyId", history_id)
                except Exception as message_exc:
                    failed += 1
                    _append_log(f"Failed message {gmail_id}: {message_exc}")
                    failures.append({"gmail_id": gmail_id, "error": str(message_exc)})
                    continue

            page_token = response.get("nextPageToken")
            if not page_token:
                break

        if history_id:
            with transaction() as conn:
                set_sync_state(conn, "last_history_id", str(history_id))
                set_sync_state(conn, "last_synced_at", datetime.now(timezone.utc).isoformat())

        sync_state_runtime["last_synced_at"] = datetime.now(timezone.utc).isoformat()
        sync_state_runtime["last_run_processed"] = processed
        sync_state_runtime["last_run_failed"] = failed
        sync_state_runtime["last_run_skipped"] = skipped
        sync_state_runtime["last_run_pages"] = pages
        sync_state_runtime["last_run_failures"] = failures[:25]
        sync_state_runtime["last_finished_at"] = datetime.now(timezone.utc).isoformat()
        _append_log(f"Sync finished. processed={processed} failed={failed} skipped={skipped} pages={pages}")
        return {
            "status": "ok",
            "processed": processed,
            "failed": failed,
            "skipped": skipped,
            "pages": pages,
            "sample_failures": failures[:10],
        }
    except Exception as exc:
        sync_state_runtime["last_error"] = str(exc)
        sync_state_runtime["last_finished_at"] = datetime.now(timezone.utc).isoformat()
        _append_log(f"Sync crashed: {exc}")
        return {"status": "error", "error": str(exc)}


def _run_incremental_sync_background() -> None:
    try:
        _run_incremental_sync_locked()
    finally:
        sync_state_runtime["is_running"] = False
        sync_lock.release()


def start_incremental_sync_in_background() -> Dict[str, Any]:
    if not sync_lock.acquire(blocking=False):
        return {"status": "already-running"}

    thread = Thread(target=_run_incremental_sync_background, daemon=True)
    thread.start()
    return {"status": "started"}


def request_sync_stop() -> Dict[str, Any]:
    if not sync_state_runtime.get("is_running"):
        return {"status": "not-running"}
    sync_state_runtime["stop_requested"] = True
    _append_log("Received stop request from API.")
    return {"status": "requested"}


def run_incremental_sync() -> Dict[str, Any]:
    if not sync_lock.acquire(blocking=False):
        return {"status": "already-running"}
    try:
        return _run_incremental_sync_locked()
    finally:
        sync_state_runtime["is_running"] = False
        sync_lock.release()
