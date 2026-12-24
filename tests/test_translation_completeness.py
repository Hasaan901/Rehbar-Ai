from string import Formatter

import pytest

from ui.translations import LANGUAGE_LABELS, TRANSLATIONS, canonical_language, t


def test_language_ids_and_display_labels_resolve_to_distinct_dictionaries():
    assert LANGUAGE_LABELS == {"en": "English", "ur": "اردو", "pa": "پنجابی"}
    assert canonical_language("English") == "en"
    assert canonical_language("اردو") == "ur"
    assert canonical_language("پنجابی") == "pa"
    assert len({id(TRANSLATIONS[code]) for code in ("en", "ur", "pa")}) == 3
    assert canonical_language("pa") == "pa"


def test_all_required_translation_keys_and_placeholders_match():
    required = set(TRANSLATIONS["en"])
    for language in ("en", "ur", "pa"):
        assert set(TRANSLATIONS[language]) >= required
    formatter = Formatter()
    for key in required:
        expected = {name for _, name, _, _ in formatter.parse(TRANSLATIONS["en"][key]) if name}
        for language in ("ur", "pa"):
            actual = {name for _, name, _, _ in formatter.parse(TRANSLATIONS[language][key]) if name}
            assert actual == expected, (key, language, expected, actual)


def test_required_punjabi_labels_and_missing_key_is_detectable():
    for key in ("nav_overview", "nav_farm", "nav_climate", "nav_rotation", "nav_assistant", "nav_dashboard", "crop_wheat", "validation_farm_name", "farm_delete_confirm"):
        assert t("pa", key)
    assert t("pa", "nav_rotation") == "فصلاں دی ادلا بدلی"
    with pytest.raises(KeyError):
        t("pa", "missing_required_key")


def test_unsupported_language_is_rejected():
    with pytest.raises(ValueError):
        t("xx", "nav_overview")


def test_m05_localized_decision_messages_are_distinct_and_complete():
    keys = [key for key in TRANSLATIONS["en"] if key.startswith(("rotation_reason_", "rotation_location_", "rotation_provenance_", "rotation_family_"))]
    assert keys
    for key in keys:
        for language in ("ur", "pa"):
            assert t(language, key) != t("en", key), (language, key)
            assert any("\u0600" <= char <= "\u06ff" for char in t(language, key))
