import 'package:flutter/material.dart';
import '../models/detected_box.dart';
import '../theme/app_theme.dart';

class BoundingBoxPainter extends CustomPainter {
  final List<DetectedBox> boxes;
  final int? selectedBoxOrder;
  final bool showPath;
  final double? imageWidth;
  final double? imageHeight;

  BoundingBoxPainter({
    required this.boxes,
    this.selectedBoxOrder,
    this.showPath = false,
    this.imageWidth,
    this.imageHeight,
  });

  @override
  void paint(Canvas canvas, Size size) {
    if (boxes.isEmpty) return;

    // Calculate exact rendered rect of the image under BoxFit.contain
    final double containerAspect = size.width / size.height;
    final double imgAspect = (imageWidth != null && imageHeight != null && imageHeight! > 0)
        ? (imageWidth! / imageHeight!)
        : containerAspect;

    double renderW;
    double renderH;
    double offsetX = 0.0;
    double offsetY = 0.0;

    if (containerAspect > imgAspect) {
      // Container is wider than the image: height fills container, horizontal letterbox bars
      renderH = size.height;
      renderW = size.height * imgAspect;
      offsetX = (size.width - renderW) / 2.0;
    } else {
      // Container is taller than the image: width fills container, vertical letterbox bars
      renderW = size.width;
      renderH = size.width / imgAspect;
      offsetY = (size.height - renderH) / 2.0;
    }

    // 1. Draw reading sequence path (if enabled)
    if (showPath && boxes.length > 1) {
      final pathPaint = Paint()
        ..color = AppTheme.gold.withValues(alpha: 0.75)
        ..strokeWidth = 2.0
        ..style = PaintingStyle.stroke;

      final path = Path();
      for (int i = 0; i < boxes.length; i++) {
        final b = boxes[i];
        final center = Offset(offsetX + b.xc * renderW, offsetY + b.yc * renderH);
        if (i == 0) {
          path.moveTo(center.dx, center.dy);
        } else {
          path.lineTo(center.dx, center.dy);
        }
      }
      canvas.drawPath(path, pathPaint);
    }

    // 2. Draw each bounding box directly over the carved glyph
    for (final b in boxes) {
      final isSelected = (b.order == selectedBoxOrder);

      final left   = offsetX + (b.xc - b.w / 2.0) * renderW;
      final top    = offsetY + (b.yc - b.h / 2.0) * renderH;
      final width  = b.w * renderW;
      final height = b.h * renderH;
      final rect   = Rect.fromLTWH(left, top, width, height);

      final boxColor = isSelected ? AppTheme.goldLight : _getClassColor(b.classId);

      // Semi-transparent fill
      final fillPaint = Paint()
        ..color = boxColor.withValues(alpha: isSelected ? 0.35 : 0.20)
        ..style = PaintingStyle.fill;
      canvas.drawRect(rect, fillPaint);

      // Crisp outline
      final strokePaint = Paint()
        ..color = boxColor
        ..strokeWidth = isSelected ? 2.5 : 1.5
        ..style = PaintingStyle.stroke;
      canvas.drawRect(rect, strokePaint);

      // Label background & text
      final labelText = '#${b.order} ${b.arabicChar} ${(b.confidence * 100).toInt()}%';
      final textSpan = TextSpan(
        text: labelText,
        style: const TextStyle(
          color: Colors.white,
          fontSize: 9.5,
          fontWeight: FontWeight.bold,
        ),
      );
      final textPainter = TextPainter(
        text: textSpan,
        textDirection: TextDirection.rtl,
      )..layout();

      final labelTop = (rect.top - 15 < 0) ? rect.top : rect.top - 15;
      final labelBgRect = Rect.fromLTWH(
        rect.left,
        labelTop,
        textPainter.width + 6,
        14,
      );
      canvas.drawRRect(
        RRect.fromRectAndRadius(labelBgRect, const Radius.circular(3)),
        Paint()..color = boxColor,
      );
      textPainter.paint(canvas, Offset(rect.left + 3, labelTop));
    }
  }

  Color _getClassColor(int classId) {
    const colors = [
      Color(0xFFE5B842), Color(0xFF00E5FF), Color(0xFF10B981), Color(0xFFF59E0B),
      Color(0xFFA78BFA), Color(0xFFEC4899), Color(0xFF3B82F6), Color(0xFF14B8A6),
      Color(0xFF8B5CF6), Color(0xFFF97316), Color(0xFF06B6D4), Color(0xFF84CC16),
      Color(0xFF6366F1), Color(0xFFE11D48), Color(0xFFD97706), Color(0xFF059669),
      Color(0xFF2563EB), Color(0xFF7C3AED), Color(0xFFDB2777), Color(0xFFEA580C),
      Color(0xFF0D9488), Color(0xFF65A30D), Color(0xFF4F46E5), Color(0xFFBE123C),
      Color(0xFFB45309), Color(0xFF047857), Color(0xFF1D4ED8), Color(0xFF6D28D9),
    ];
    return colors[classId % colors.length];
  }

  @override
  bool shouldRepaint(covariant BoundingBoxPainter oldDelegate) {
    return oldDelegate.boxes != boxes ||
        oldDelegate.selectedBoxOrder != selectedBoxOrder ||
        oldDelegate.showPath != showPath ||
        oldDelegate.imageWidth != imageWidth ||
        oldDelegate.imageHeight != imageHeight;
  }
}
