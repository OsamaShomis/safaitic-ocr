import 'package:flutter/material.dart';

class DetectedBox {
  final int order;
  final int classId;
  final String className;
  final String arabicChar;
  final double confidence;
  final double xc; // normalized 0..1
  final double yc; // normalized 0..1
  final double w;  // normalized 0..1
  final double h;  // normalized 0..1

  const DetectedBox({
    required this.order,
    required this.classId,
    required this.className,
    required this.arabicChar,
    required this.confidence,
    required this.xc,
    required this.yc,
    required this.w,
    required this.h,
  });

  Rect toRect(Size imageSize) {
    final left   = (xc - w / 2) * imageSize.width;
    final top    = (yc - h / 2) * imageSize.height;
    final width  = w * imageSize.width;
    final height = h * imageSize.height;
    return Rect.fromLTWH(left, top, width, height);
  }
}
