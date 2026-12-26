import '../models/detection.dart';
import '../models/ocr_result.dart';
import '../utils/character_mapping.dart';
import '../utils/character_ordering.dart';
import '../utils/line_sorter.dart';
import '../utils/word_grouping.dart';

/// Text Service converting raw detections into structured Safaitic words, lines, and text
class TextService {
  static final TextService instance = TextService._();
  TextService._();

  /// Execute complete OCR text generation pipeline
  Future<OcrResult> processDetections(
    List<Detection> detections, {
    bool rtl = true,
    int executionTimeMs = 0,
    int imageWidth = 800,
    int imageHeight = 600,
  }) async {
    if (detections.isEmpty) {
      return OcrResult(
        text: '',
        lines: const [],
        detections: const [],
        executionTimeMs: executionTimeMs,
        imageWidth: imageWidth,
        imageHeight: imageHeight,
      );
    }

    // 1. Line Detection (Adaptive Vertical Clustering)
    final linesDetections = LineSorter.sortIntoLines(detections);

    final List<List<String>> resultLines = [];
    final List<Map<String, dynamic>> allWords = [];
    final List<String> allSafaiticWords = [];
    final List<String> allArabicWords = [];
    final List<String> allTranslitWords = [];

    // 2. Process each line individually
    for (final line in linesDetections) {
      // 3. Character Ordering inside line
      final orderedLine = CharacterOrdering.orderLine(line, rtl: rtl);

      // 4. Word Grouping inside line
      final wordGroups = WordGrouping.groupLineIntoWords(orderedLine, rtl: rtl);

      final List<String> lineSafaiticWords = [];

      for (final wordBoxes in wordGroups) {
        final List<String> glyphs = [];
        final List<String> arabicLetters = [];
        final List<String> translitLetters = [];

        for (int i = 0; i < wordBoxes.length; i++) {
          final box = wordBoxes[i];
          final pos = CharacterMapping.instance.getContextualPosition(i, wordBoxes.length);

          glyphs.add(CharacterMapping.instance.getGlyph(box.classId, position: pos));
          arabicLetters.add(CharacterMapping.instance.getArabic(box.classId));
          translitLetters.add(CharacterMapping.instance.getTransliteration(box.classId));
        }

        final safaiticWordStr = glyphs.join('');
        final arabicWordStr = arabicLetters.join('');
        final translitWordStr = translitLetters.join('');

        lineSafaiticWords.add(safaiticWordStr);
        allSafaiticWords.add(safaiticWordStr);
        allArabicWords.add(arabicWordStr);
        allTranslitWords.add(translitWordStr);

        // Archaeological meaning deduction
        final meaningInfo = _deduceMeaning(arabicWordStr);
        allWords.add({
          'safaitic': safaiticWordStr,
          'arabic': arabicWordStr,
          'transliteration': translitWordStr,
          'meaning': meaningInfo['meaning']!,
          'tag': meaningInfo['tag']!,
        });
      }

      resultLines.add(lineSafaiticWords);
    }

    final fullSafaiticText = allSafaiticWords.join(' ');
    final fullArabicText = allArabicWords.join(' ');
    final fullTranslitText = allTranslitWords.join(' ');

    return OcrResult(
      text: fullSafaiticText,
      lines: resultLines,
      detections: detections,
      arabicTransliteration: fullArabicText,
      phoneticTransliteration: fullTranslitText,
      words: allWords,
      executionTimeMs: executionTimeMs,
      imageWidth: imageWidth,
      imageHeight: imageHeight,
    );
  }

  Map<String, String> _deduceMeaning(String arabic) {
    if (arabic == 'ل') {
      return {'meaning': 'لام النسبة والمِلكية والتأليف (By / For)', 'tag': 'حرف جر'};
    } else if (arabic == 'بن' || arabic == 'ابن') {
      return {'meaning': 'ابن (Son of / Lineage)', 'tag': 'صيغة نسب'};
    } else if (arabic == 'سنة' || arabic == 'سنت') {
      return {'meaning': 'سَنَة (In the year of)', 'tag': 'ظرف زمان'};
    } else if (arabic == 'وجد' || arabic == 'ووجد') {
      return {'meaning': 'وَجَدَ أثر (Found traces)', 'tag': 'فعل ماض'};
    } else if (arabic == 'رعي' || arabic == 'ورعي') {
      return {'meaning': 'رَعَى الإبل (Pastured)', 'tag': 'فعل ماض'};
    } else if (arabic == 'بني' || arabic == 'وبني') {
      return {'meaning': 'بَنَى رَجماً (Built a cairn)', 'tag': 'فعل ماض'};
    } else if (arabic == 'تشوق' || arabic == 'وتشوق') {
      return {'meaning': 'اشتاق إلى أهله (Longed for)', 'tag': 'فعل وجداني'};
    } else if (arabic == 'اللات' || arabic == 'اللت') {
      return {'meaning': 'الإلهة اللات (Goddess Allat)', 'tag': 'اسم إله'};
    } else if (arabic == 'رضو' || arabic == 'رضي') {
      return {'meaning': 'الإله رضو (God Ruda)', 'tag': 'اسم إله'};
    }
    return {'meaning': 'اسم عَلَم صفائي (Proper Name)', 'tag': 'اسم'};
  }
}
