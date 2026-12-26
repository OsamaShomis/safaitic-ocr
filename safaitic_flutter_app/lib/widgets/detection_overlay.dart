import 'package:flutter/material.dart';
import '../models/detection.dart';
import '../utils/character_mapping.dart';

/// Detection Overlay drawing bounding boxes over the stone image with exact geometric aspect scaling
class DetectionOverlay extends StatelessWidget {
  final List<Detection> detections;
  final Size originalImageSize;
  final bool showLabels;

  const DetectionOverlay({
    super.key,
    required this.detections,
    required this.originalImageSize,
    this.showLabels = true,
  });

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      painter: _DetectionOverlayPainter(
        detections: detections,
        originalImageSize: originalImageSize,
        showLabels: showLabels,
      ),
    );
  }
}

class _DetectionOverlayPainter extends CustomPainter {
  final List<Detection> detections;
  final Size originalImageSize;
  final bool showLabels;

  _DetectionOverlayPainter({
    required this.detections,
    required this.originalImageSize,
    required this.showLabels,
  });

  @override
  void paint(Canvas canvas, Size containerSize) {
    if (detections.isEmpty) return;

    final imgW = originalImageSize.width > 0 ? originalImageSize.width : containerSize.width;
    final imgH = originalImageSize.height > 0 ? originalImageSize.height : containerSize.height;

    final containerAspect = containerSize.width / containerSize.height;
    final imageAspect = imgW / imgH;

    double renderW, renderH, offsetX, offsetY;
    if (containerAspect > imageAspect) {
      renderH = containerSize.height;
      renderW = renderH * imageAspect;
      offsetX = (containerSize.width - renderW) / 2.0;
      offsetY = 0.0;
    } else {
      renderW = containerSize.width;
      renderH = renderW / imageAspect;
      offsetX = 0.0;
      offsetY = (containerSize.height - renderH) / 2.0;
    }

    final boxPaint = Paint()
      ..color = const Color(0xFFC5A880) // Gold desert stroke
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.0;

    final bgPaint = Paint()
      ..color = const Color(0xFF1E364B).withValues(alpha: 0.15)
      ..style = PaintingStyle.fill;

    for (int i = 0; i < detections.length; i++) {
      final det = detections[i];

      final left = offsetX + (det.x1 * renderW);
      final top = offsetY + (det.y1 * renderH);
      final right = offsetX + (det.x2 * renderW);
      final bottom = offsetY + (det.y2 * renderH);

      final rect = Rect.fromLTRB(left, top, right, bottom);
      final rrect = RRect.fromRectAndRadius(rect, const Radius.circular(4));

      canvas.drawRRect(rrect, bgPaint);
      canvas.drawRRect(rrect, boxPaint);

      if (showLabels) {
        final label = '${i + 1}. ${CharacterMapping.instance.getArabic(det.classId)}';
        final textSpan = TextSpan(
          text: label,
          style: const TextStyle(
            color: Colors.white,
            fontSize: 10,
            fontWeight: FontWeight.bold,
            backgroundColor: Color(0xFF1E364B),
          ),
        );
        final textPainter = TextPainter(
          text: textSpan,
          textDirection: TextDirection.rtl,
        )..layout();

        textPainter.paint(canvas, Offset(left, (top - 14).clamp(0.0, containerSize.height)));
      }
    }
  }

  @override
  bool shouldRepaint(covariant _DetectionOverlayPainter oldDelegate) {
    return oldDelegate.detections != detections ||
        oldDelegate.originalImageSize != originalImageSize;
  }
}
