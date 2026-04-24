from email.header import Header

from backend.app.email_decode import decode_mime_header


def test_decode_mime_header_handles_unknown_8bit_charset():
    value = "=?unknown-8bit?Q?M=C3=BCnchen?="
    decoded = decode_mime_header(value)
    assert isinstance(decoded, str)
    assert decoded != ""


def test_decode_mime_header_handles_header_object_input():
    header_obj = Header("Hello World", "utf-8")
    decoded = decode_mime_header(header_obj)
    assert isinstance(decoded, str)
    assert "Hello World" in decoded
