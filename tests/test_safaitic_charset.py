from data.charset.safaitic_charset import (
    CHARSET,
    DAMAGED,
    UNKNOWN,
    get_vocabulary_size,
    labels_to_symbols,
    text_to_labels,
)


def test_charset_contains_special_tokens():
    assert CHARSET[0] == "<blank>"
    assert UNKNOWN in CHARSET
    assert DAMAGED in CHARSET
    assert get_vocabulary_size() == len(CHARSET)


def test_round_trip_symbols():
    symbols = ["G01", "G07", DAMAGED, UNKNOWN]
    assert labels_to_symbols(text_to_labels(symbols)) == symbols
