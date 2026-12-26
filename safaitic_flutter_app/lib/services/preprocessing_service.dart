import 'dart:math' as math;
import 'package:flutter/material.dart';

/// Preprocessing service for letterboxing and normalizing images for on-device YOLO models
class PreprocessingService {
  static const int targetSize = 640;

  /// Calculate letterbox transformation scale and offsets
  static Map<String, double> getLetterboxParams(int originalWidth, int originalHeight) {
    final scale = math.min(targetSize / originalWidth, targetSize / originalHeight);
    final newW = originalWidth * scale;
    final newH = originalHeight * scale;
    final dx = (targetSize - newW) / 2.0;
    final dy = (targetSize - newH) / 2.0;

    return {
      'scale': scale,
      'newW': newW,
      'newH': newH,
      'dx': dx,
      'dy': dy,
    };
  }

  /// Map letterbox normalized coordinates back to original image coordinate space
  static Rect mapBoxToOriginal({
    required double xc,
    required double yc,
    required double w,
    required double h,
    required int originalWidth,
    required int originalHeight,
  }) {
    // xc, yc, w, h are normalized 0..1 relative to targetSize (640)
    final boxX = xc * targetSize;
    final boxY = yc * targetSize;
    final boxW = w * targetSize;
    final boxH = h * targetSize;

    final params = getLetterboxParams(originalWidth, originalHeight);
    final dx = params['dx']!;
    final dy = params['dy']!;
    final scale = params['scale']!;

    final origX = (boxX - dx) / scale;
    final origY = (boxY - dy) / scale;
    final origW = boxW / scale;
    final origH = boxH / scale;

    final x1 = (origX - origW / 2.0).clamp(0.0, originalWidth.toDouble());
    final y1 = (origY - origH / 2.0).clamp(0.0, originalHeight.toDouble());
    final x2 = (origX + origW / 2.0).clamp(0.0, originalWidth.toDouble());
    final y2 = (origY + origH / 2.0).clamp(0.0, originalHeight.toDouble());

    return Rect.fromLTRB(
      x1 / originalWidth,
      y1 / originalHeight,
      x2 / originalWidth,
      y2 / originalHeight,
    );
  }
}
