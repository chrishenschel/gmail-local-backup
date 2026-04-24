from backend.app.config import Settings


def test_ignore_labels_set_normalizes_values():
    settings = Settings(ignore_labels="spam, trash ,CATEGORY_UPDATES")
    assert settings.ignore_labels_set == {"SPAM", "TRASH", "CATEGORY_UPDATES"}
