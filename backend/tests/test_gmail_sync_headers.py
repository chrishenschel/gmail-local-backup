from backend.app.email_decode import decode_mime_header


def test_decode_mime_header_decodes_encoded_words():
    subject = "=?UTF-8?Q?Dein_Smartes_Heizk=C3=B6rper-Thermostat?="
    sender = "=?ISO-8859-1?Q?tado=B0?= <noreply@my.tado.com>"
    recipient = "=?UTF-8?Q?chris=40example.com?="

    assert "=?UTF-8?" not in decode_mime_header(subject)
    assert "Heizk" in decode_mime_header(subject)
    assert "tado" in decode_mime_header(sender)
    assert "chris@example.com" in decode_mime_header(recipient)
