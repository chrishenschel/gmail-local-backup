from backend.app.attachment_writer import write_attachment
from backend.app.config import settings


def test_write_attachment_preserves_filename():
    info = write_attachment("message1", "file.txt", b"hello", "text/plain", "inbox")
    assert info["filename"] == "file.txt"
    assert info["size_bytes"] == 5
    assert info["file_path"].startswith(str(settings.attachments_dir))


def test_write_attachment_sanitizes_filename():
    info = write_attachment("message2", "../bad:name?.pdf", b"x", "application/pdf", "spam")
    assert ".." not in info["filename"]
    assert "/" not in info["filename"]
