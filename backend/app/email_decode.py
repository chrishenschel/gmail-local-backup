from email.header import decode_header


def _decode_bytes(value: bytes, charset: str) -> str:
    fallbacks = [charset, "utf-8", "latin-1"]
    for enc in fallbacks:
        try:
            return value.decode(enc, errors="replace")
        except (LookupError, TypeError):
            continue
    return value.decode("utf-8", errors="replace")


def decode_mime_header(value) -> str:
    if not value:
        return ""
    chunks = []
    parsed = decode_header(value if isinstance(value, str) else str(value))
    for chunk, charset in parsed:
        if isinstance(chunk, bytes):
            enc = charset or "utf-8"
            chunks.append(_decode_bytes(chunk, enc))
        else:
            chunks.append(str(chunk))
    return "".join(chunks)
