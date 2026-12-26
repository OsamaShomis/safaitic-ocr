import 'dart:math' as math;
import '../models/detected_box.dart';

/// Raw candidate box before NMS filtering
class CandidateBox {
  final double xc;
  final double yc;
  final double w;
  final double h;
  final double x1;
  final double y1;
  final double x2;
  final double y2;
  final double score;
  final int classId;

  CandidateBox({
    required this.xc,
    required this.yc,
    required this.w,
    required this.h,
    required this.x1,
    required this.y1,
    required this.x2,
    required this.y2,
    required this.score,
    required this.classId,
  });
}

/// Mathematical post-processor for YOLOv8/v11 on-device tensors in pure Dart
class OnnxPostProcessor {
  /// Calculate Intersection over Union (IoU) between two boxes
  static double calculateIoU(CandidateBox a, CandidateBox b) {
    final interX1 = math.max(a.x1, b.x1);
    final interY1 = math.max(a.y1, b.y1);
    final interX2 = math.min(a.x2, b.x2);
    final interY2 = math.min(a.y2, b.y2);

    final interW = math.max(0.0, interX2 - interX1);
    final interH = math.max(0.0, interY2 - interY1);
    final interArea = interW * interH;

    if (interArea <= 0.0) return 0.0;

    final areaA = (a.x2 - a.x1) * (a.y2 - a.y1);
    final areaB = (b.x2 - b.x1) * (b.y2 - b.y1);
    final unionArea = areaA + areaB - interArea;

    return unionArea > 0 ? interArea / unionArea : 0.0;
  }

  /// Run Non-Maximum Suppression (NMS) over raw candidate detections
  static List<CandidateBox> nonMaximumSuppression(
    List<CandidateBox> candidates, {
    double iouThreshold = 0.45,
    int maxDetections = 50,
  }) {
    if (candidates.isEmpty) return [];

    // Sort descending by confidence score
    candidates.sort((a, b) => b.score.compareTo(a.score));

    final List<CandidateBox> selected = [];
    final List<bool> suppressed = List.filled(candidates.length, false);

    for (int i = 0; i < candidates.length; i++) {
      if (suppressed[i]) continue;

      final current = candidates[i];
      selected.add(current);
      if (selected.length >= maxDetections) break;

      for (int j = i + 1; j < candidates.length; j++) {
        if (suppressed[j]) continue;
        if (calculateIoU(current, candidates[j]) > iouThreshold) {
          suppressed[j] = true;
        }
      }
    }

    return selected;
  }

  /// Parse raw YOLO output tensor: shape [32, 8400]
  static List<DetectedBox> parseYoloOutput({
    required List<double> tensorData,
    required int numClasses,
    required int numAnchors,
    required Map<int, Map<String, String>> classMetadata,
    double confThreshold = 0.25,
    double iouThreshold = 0.45,
    bool rtl = true,
  }) {
    final List<CandidateBox> candidates = [];

    // The tensor is in row-major order: 32 rows, each has 8400 columns
    for (int col = 0; col < numAnchors; col++) {
      double maxScore = 0.0;
      int bestClassId = 0;

      for (int c = 0; c < numClasses; c++) {
        final score = tensorData[(4 + c) * numAnchors + col];
        if (score > maxScore) {
          maxScore = score;
          bestClassId = c;
        }
      }

      if (maxScore >= confThreshold) {
        final xc = tensorData[0 * numAnchors + col] / 640.0;
        final yc = tensorData[1 * numAnchors + col] / 640.0;
        final w = tensorData[2 * numAnchors + col] / 640.0;
        final h = tensorData[3 * numAnchors + col] / 640.0;

        final x1 = xc - w / 2.0;
        final y1 = yc - h / 2.0;
        final x2 = xc + w / 2.0;
        final y2 = yc + h / 2.0;

        candidates.add(CandidateBox(
          xc: xc,
          yc: yc,
          w: w,
          h: h,
          x1: x1,
          y1: y1,
          x2: x2,
          y2: y2,
          score: maxScore,
          classId: bestClassId,
        ));
      }
    }

    final nmsResult = nonMaximumSuppression(candidates, iouThreshold: iouThreshold);

    if (rtl) {
      nmsResult.sort((a, b) => b.xc.compareTo(a.xc));
    } else {
      nmsResult.sort((a, b) => a.xc.compareTo(b.xc));
    }

    final List<DetectedBox> output = [];
    for (int i = 0; i < nmsResult.length; i++) {
      final b = nmsResult[i];
      final meta = classMetadata[b.classId] ?? {'name': 'alif', 'arabic': 'ا'};

      output.add(DetectedBox(
        order: i + 1,
        classId: b.classId,
        className: meta['name'] ?? 'alif',
        arabicChar: meta['arabic'] ?? 'ا',
        confidence: b.score,
        xc: b.xc.clamp(0.0, 1.0),
        yc: b.yc.clamp(0.0, 1.0),
        w: b.w.clamp(0.0, 1.0),
        h: b.h.clamp(0.0, 1.0),
      ));
    }

    return output;
  }
}
