from backend.app.db import init_db, transaction, upsert_message


def test_upsert_message_roundtrip():
    init_db()
    with transaction() as conn:
        upsert_message(
            conn,
            gmail_id="abc123",
            thread_id="thread1",
            primary_folder="inbox",
            label_ids="INBOX,IMPORTANT",
            subject="hello",
            sender="sender@example.com",
            recipients="to@example.com",
            date_iso="2026-01-01T00:00:00+00:00",
            snippet="snippet",
            body_text="plain text",
            body_html="<p>plain text</p>",
            eml_path="/tmp/abc123.eml",
            internal_date=123,
            has_attachments=False,
        )
    with transaction() as conn:
        row = conn.execute("SELECT gmail_id, subject FROM messages WHERE gmail_id='abc123'").fetchone()
        assert row is not None
        assert row["subject"] == "hello"
