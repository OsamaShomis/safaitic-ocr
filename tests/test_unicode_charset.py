from data.charset.safaitic_unicode_charset import (
    NATIVE_GLYPHS,
    labels_to_text,
    text_to_labels,
    validate_native_text,
)


def test_native_charset_has_28_glyphs():
    assert len(NATIVE_GLYPHS) == 28


def test_native_round_trip():
    text = ''.join(NATIVE_GLYPHS)
    assert labels_to_text(text_to_labels(text)) == text


def test_latin_output_is_rejected():
    try:
        validate_native_text('l ʾḥlm')
    except ValueError:
        return
    raise AssertionError('Latin transliteration must not be accepted as native_text')
