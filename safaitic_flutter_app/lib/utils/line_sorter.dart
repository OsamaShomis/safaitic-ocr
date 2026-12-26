import '../models/detection.dart';

/// Adaptive Vertical Clustering Algorithm to detect and separate inscription lines
class LineSorter {
  /// Sort detections into vertical lines based on adaptive character height
  static List<List<Detection>> sortIntoLines(
    List<Detection> detections, {
    double heightMultiplier = 0.65,
  }) {
    if (detections.isEmpty) return [];

    // 1. Calculate adaptive line separation threshold based on average height
    final double totalHeight = detections.fold(0.0, (sum, d) => sum + d.height);
    final double avgHeight = totalHeight / detections.length;
    final double lineThreshold = avgHeight * heightMultiplier;

    // 2. Sort all detections by vertical center position (top to bottom)
    final sortedByY = List<Detection>.from(detections)
      ..sort((a, b) => a.centerY.compareTo(b.centerY));

    final List<List<Detection>> lines = [];
    List<Detection> currentLine = [];
    double currentLineCenterY = 0.0;

    for (final det in sortedByY) {
      if (currentLine.isEmpty) {
        currentLine.add(det);
        currentLineCenterY = det.centerY;
      } else {
        // If vertical distance from line center is within threshold -> same line
        if ((det.centerY - currentLineCenterY).abs() <= lineThreshold) {
          currentLine.add(det);
          // Update moving average center of the line
          currentLineCenterY = currentLine.fold(0.0, (s, d) => s + d.centerY) / currentLine.length;
        } else {
          // New line started
          lines.add(List.from(currentLine));
          currentLine = [det];
          currentLineCenterY = det.centerY;
        }
      }
    }

    if (currentLine.isNotEmpty) {
      lines.add(List.from(currentLine));
    }

    return lines;
  }
}
