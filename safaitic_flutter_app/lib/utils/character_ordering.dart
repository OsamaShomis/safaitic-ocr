import '../models/detection.dart';

/// Spatial ordering of characters inside a single inscription line
class CharacterOrdering {
  /// Order characters horizontally based on reading direction
  static List<Detection> orderLine(
    List<Detection> line, {
    bool rtl = true,
  }) {
    if (line.length <= 1) return List.from(line);

    final sorted = List<Detection>.from(line);
    if (rtl) {
      // Right-to-Left: Higher X (rightmost) comes first
      sorted.sort((a, b) => b.centerX.compareTo(a.centerX));
    } else {
      // Left-to-Right: Lower X (leftmost) comes first
      sorted.sort((a, b) => a.centerX.compareTo(b.centerX));
    }
    return sorted;
  }
}
