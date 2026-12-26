import 'package:flutter_test/flutter_test.dart';
import 'package:safaitic_flutter_app/models/detection.dart';
import 'package:safaitic_flutter_app/services/text_service.dart';
import 'package:safaitic_flutter_app/utils/character_mapping.dart';
import 'package:safaitic_flutter_app/utils/character_ordering.dart';
import 'package:safaitic_flutter_app/utils/line_sorter.dart';
import 'package:safaitic_flutter_app/utils/word_grouping.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() async {
    await CharacterMapping.instance.initialize();
  });

  group('Safaitic OCR Architecture & Pipeline Unit Tests', () {
    test('1. Character Mapping & Contextual Shapes', () {
      final mapping = CharacterMapping.instance;
      final alif = mapping.getCharacter(0);
      expect(alif, isNotNull);
      expect(mapping.getArabic(0), equals('ا'));

      expect(mapping.getContextualPosition(0, 1), equals('isolated'));
      expect(mapping.getContextualPosition(0, 3), equals('initial'));
      expect(mapping.getContextualPosition(1, 3), equals('medial'));
      expect(mapping.getContextualPosition(2, 3), equals('final'));
    });

    test('2. Adaptive Line Sorter correctly separates multi-line inscriptions', () {
      final detections = [
        const Detection(classId: 0, confidence: 0.9, x1: 0.8, y1: 0.15, x2: 0.85, y2: 0.25),
        const Detection(classId: 1, confidence: 0.9, x1: 0.7, y1: 0.16, x2: 0.75, y2: 0.26),
        const Detection(classId: 2, confidence: 0.9, x1: 0.8, y1: 0.45, x2: 0.85, y2: 0.55),
        const Detection(classId: 3, confidence: 0.9, x1: 0.7, y1: 0.46, x2: 0.75, y2: 0.56),
      ];

      final lines = LineSorter.sortIntoLines(detections);
      expect(lines.length, equals(2));
      expect(lines[0].length, equals(2));
      expect(lines[1].length, equals(2));
    });

    test('3. Character Ordering respects RTL direction', () {
      final line = [
        const Detection(classId: 0, confidence: 0.9, x1: 0.2, y1: 0.5, x2: 0.25, y2: 0.6),
        const Detection(classId: 1, confidence: 0.9, x1: 0.8, y1: 0.5, x2: 0.85, y2: 0.6),
        const Detection(classId: 2, confidence: 0.9, x1: 0.5, y1: 0.5, x2: 0.55, y2: 0.6),
      ];

      final rtlOrdered = CharacterOrdering.orderLine(line, rtl: true);
      expect(rtlOrdered[0].classId, equals(1));
      expect(rtlOrdered[1].classId, equals(2));
      expect(rtlOrdered[2].classId, equals(0));
    });

    test('4. Word Grouping identifies word boundaries adaptively', () {
      final orderedLine = [
        const Detection(classId: 12, confidence: 0.9, x1: 0.85, y1: 0.5, x2: 0.90, y2: 0.6),
        const Detection(classId: 6, confidence: 0.9, x1: 0.65, y1: 0.5, x2: 0.70, y2: 0.6),
        const Detection(classId: 5, confidence: 0.9, x1: 0.60, y1: 0.5, x2: 0.64, y2: 0.6),
        const Detection(classId: 1, confidence: 0.9, x1: 0.55, y1: 0.5, x2: 0.59, y2: 0.6),
      ];

      final words = WordGrouping.groupLineIntoWords(orderedLine, rtl: true);
      expect(words.length, greaterThanOrEqualTo(2));
    });

    test('5. Complete TextService Pipeline produces structured OcrResult', () async {
      final detections = [
        const Detection(classId: 12, confidence: 0.95, x1: 0.80, y1: 0.5, x2: 0.85, y2: 0.6),
        const Detection(classId: 1, confidence: 0.92, x1: 0.70, y1: 0.5, x2: 0.75, y2: 0.6),
        const Detection(classId: 14, confidence: 0.90, x1: 0.65, y1: 0.5, x2: 0.69, y2: 0.6),
      ];

      final result = await TextService.instance.processDetections(detections);
      expect(result.isEmpty, isFalse);
      expect(result.charactersCount, equals(3));
      expect(result.wordsCount, greaterThanOrEqualTo(1));
    });
  });
}
