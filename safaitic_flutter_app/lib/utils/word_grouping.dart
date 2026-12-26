import '../models/detection.dart';
import 'character_mapping.dart';

/// Adaptive Word Grouping algorithm based on bounding box geometry and linguistic rules
class WordGrouping {
  /// Group ordered characters of a line into word units
  static List<List<Detection>> groupLineIntoWords(
    List<Detection> orderedLine, {
    bool rtl = true,
    double gapMultiplier = 0.85,
  }) {
    if (orderedLine.isEmpty) return [];
    if (orderedLine.length == 1) return [List.from(orderedLine)];

    // Calculate adaptive gap threshold from average character width
    final double totalWidth = orderedLine.fold(0.0, (s, d) => s + d.width);
    final double avgWidth = totalWidth / orderedLine.length;
    final double gapThreshold = avgWidth * gapMultiplier;

    final List<List<Detection>> words = [];
    List<Detection> currentWord = [orderedLine.first];

    for (int i = 1; i < orderedLine.length; i++) {
      final prev = orderedLine[i - 1];
      final curr = orderedLine[i];

      // Horizontal gap calculation
      final double horizontalGap = rtl ? (prev.x1 - curr.x2) : (curr.x1 - prev.x2);

      // Linguistic Safaitic rules check (e.g. prefix 'l' or 'bn')
      final prevAr = CharacterMapping.instance.getArabic(prev.classId);

      bool isLinguisticBreak = false;
      // Preposition 'l' (by / for) at the very start of word
      if (prevAr == 'ل' && currentWord.length == 1) {
        isLinguisticBreak = true;
      } else if (prevAr == 'ن' && currentWord.length >= 2) {
        // 'bn' patronymic boundary
        final beforePrevAr = CharacterMapping.instance.getArabic(currentWord[currentWord.length - 2].classId);
        if (beforePrevAr == 'ب') {
          isLinguisticBreak = true;
        }
      }

      if (horizontalGap > gapThreshold || isLinguisticBreak) {
        words.add(List.from(currentWord));
        currentWord = [curr];
      } else {
        currentWord.add(curr);
      }
    }

    if (currentWord.isNotEmpty) {
      words.add(List.from(currentWord));
    }

    return words;
  }
}
