# Unicode Native-Output Migration

## Implemented

The project now targets native Old North Arabian Unicode output instead of Latin transliteration. The Unicode charset is defined in `data/charset/safaitic_unicode_charset.py`, the default font is `fonts/NotoSansOldNorthArabian-Regular.ttf`, and the configuration target is `native_text`.

The organized dataset now separates `native_text` from `latin_reference`. The latter remains a scholarly reference and is not a training target. The native field is blank until an expert supplies or verifies the Unicode glyph sequence for each inscription.

The initial training variant is `common`. The project records `fine`, `formal`, and `square` as supported Safaitic shape variants for later experiments.

## Verification

The Unicode charset contains 28 Safaitic glyphs. Native text round-trips through the CTC label mapping, Latin transliteration is rejected by the native-text validator, and the full glyph sequence renders successfully with the bundled font. The test suite passed five tests.

## Important limitation

The code and structure now support the correct output representation, but the existing OCIANA records do not automatically become verified `native_text` labels. Those labels require expert transcription or a validated Unicode transcription source. The Latin readings remain available for reference only.
