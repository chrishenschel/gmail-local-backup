from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, RedirectResponse

from .db import get_connection
from .config import settings
from .gmail_sync import request_sync_stop, start_incremental_sync_in_background, sync_state_runtime
from .gmail_auth import load_credentials

router = APIRouter(prefix="/api")


@router.get("/messages")
def search_messages(
    q: str = Query(default=""),
    sender: Optional[str] = Query(default=None),
    folder: Optional[str] = Query(default=None),
    has_attachment: Optional[bool] = Query(default=None),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0),
):
    conn = get_connection()
    try:
        params: list = []
        where = ["1=1"]
        if q:
            where.append("messages.gmail_id IN (SELECT gmail_id FROM messages_fts WHERE messages_fts MATCH ?)")
            params.append(q)
        if sender:
            where.append("sender LIKE ?")
            params.append(f"%{sender}%")
        if folder:
            where.append("primary_folder = ?")
            params.append(folder.lower())
        if has_attachment is not None:
            where.append("has_attachments = ?")
            params.append(1 if has_attachment else 0)

        query = f"""
        SELECT gmail_id, thread_id, primary_folder, label_ids, subject, sender, recipients, date_iso, snippet, has_attachments
        FROM messages
        WHERE {' AND '.join(where)}
        ORDER BY internal_date DESC
        LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.get("/messages/{gmail_id}")
def get_message(gmail_id: str):
    conn = get_connection()
    try:
        message = conn.execute(
            """
            SELECT gmail_id, thread_id, primary_folder, label_ids, subject, sender, recipients, date_iso, snippet, body_text, body_html, eml_path
            FROM messages WHERE gmail_id = ?
            """,
            (gmail_id,),
        ).fetchone()
        if not message:
            raise HTTPException(status_code=404, detail="Message not found")
        attachments = conn.execute(
            """
            SELECT id, gmail_message_id, filename, mime_type, size_bytes, file_path
            FROM attachments WHERE gmail_message_id = ?
            """,
            (gmail_id,),
        ).fetchall()
        body = dict(message)
        body["attachments"] = [dict(a) for a in attachments]
        return body
    finally:
        conn.close()


def _resolve_safe_data_path(raw_path: str) -> Path:
    root = settings.data_dir.resolve()
    candidate = Path(raw_path).resolve()
    if root != candidate and root not in candidate.parents:
        raise HTTPException(status_code=400, detail="Invalid file path")
    return candidate


@router.get("/files/attachment/{attachment_id}")
def open_attachment_file(attachment_id: int):
    conn = get_connection()
    try:
        row = conn.execute("SELECT file_path, filename, mime_type FROM attachments WHERE id = ?", (attachment_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Attachment not found")
        file_path = _resolve_safe_data_path(row["file_path"])
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Attachment file missing")
        return FileResponse(path=file_path, media_type=row["mime_type"], filename=row["filename"])
    finally:
        conn.close()


@router.post("/sync/run")
def trigger_sync():
    return start_incremental_sync_in_background()


@router.post("/sync/stop")
def stop_sync():
    return request_sync_stop()


@router.get("/folders")
def list_folders():
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT primary_folder as folder, COUNT(*) as message_count
            FROM messages
            GROUP BY primary_folder
            ORDER BY message_count DESC, folder ASC
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.get("/sync/status")
def sync_status():
    return {
        "is_running": sync_state_runtime["is_running"],
        "last_error": sync_state_runtime["last_error"],
        "last_synced_at": sync_state_runtime["last_synced_at"],
        "last_run_processed": sync_state_runtime["last_run_processed"],
        "last_run_failed": sync_state_runtime["last_run_failed"],
        "last_run_skipped": sync_state_runtime["last_run_skipped"],
        "last_run_pages": sync_state_runtime["last_run_pages"],
        "last_run_failures": sync_state_runtime["last_run_failures"],
        "last_started_at": sync_state_runtime["last_started_at"],
        "last_finished_at": sync_state_runtime["last_finished_at"],
        "stop_requested": sync_state_runtime["stop_requested"],
    }


@router.get("/sync/logs")
def sync_logs(limit: int = Query(default=200, ge=1, le=1000)):
    logs = sync_state_runtime.get("recent_logs", [])
    return {"lines": logs[-limit:]}


@router.get("/auth/status")
def auth_status():
    configured = bool(settings.gmail_client_id and settings.gmail_client_secret and settings.gmail_redirect_uri)
    creds = load_credentials()
    return {
        "configured": configured,
        "authenticated": creds is not None,
    }


@router.get("/auth/start")
def auth_start():
    from .gmail_auth import build_oauth_flow

    flow = build_oauth_flow()
    url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return {"authorization_url": url}


@router.get("/auth/callback")
def auth_callback(code: str):
    from .gmail_auth import build_oauth_flow, save_credentials

    flow = build_oauth_flow()
    flow.fetch_token(code=code)
    save_credentials(flow.credentials)
    return RedirectResponse(url="/?auth=success")
