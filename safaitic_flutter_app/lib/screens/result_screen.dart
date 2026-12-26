import 'dart:typed_data';
import 'package:flutter/material.dart';
import '../models/ocr_result.dart';
import '../theme/app_theme.dart';
import '../widgets/detection_overlay.dart';
import '../widgets/result_text_view.dart';

/// Result Screen showing Original Image and Detection Result in two vertical cards
/// with full Zoom In, Zoom Out, and Pan support via InteractiveViewer
class ResultScreen extends StatefulWidget {
  final Uint8List imageBytes;
  final OcrResult result;

  const ResultScreen({
    super.key,
    required this.imageBytes,
    required this.result,
  });

  @override
  State<ResultScreen> createState() => _ResultScreenState();
}

class _ResultScreenState extends State<ResultScreen> {
  bool _showBoxes = true;
  final TransformationController _origTransformCtrl = TransformationController();
  final TransformationController _detectTransformCtrl = TransformationController();

  @override
  void dispose() {
    _origTransformCtrl.dispose();
    _detectTransformCtrl.dispose();
    super.dispose();
  }

  void _resetZoom(TransformationController controller) {
    controller.value = Matrix4.identity();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        backgroundColor: AppTheme.background,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios, color: AppTheme.primaryDark, size: 20),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'نتائج الفحص والتعرف',
          style: TextStyle(
            color: AppTheme.primaryDark,
            fontSize: 18,
            fontWeight: FontWeight.bold,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // -------------------------------------------------------------
            // CARD 1: Original Image (الصورة الأصلية) with Zoom & Pan
            // -------------------------------------------------------------
            Card(
              elevation: 2,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
              color: Colors.white,
              clipBehavior: Clip.antiAlias,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  // Card Header
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Row(
                          children: [
                            Container(
                              width: 8,
                              height: 8,
                              decoration: const BoxDecoration(
                                color: AppTheme.accentGold,
                                shape: BoxShape.circle,
                              ),
                            ),
                            const SizedBox(width: 8),
                            const Text(
                              'الصورة الأصلية (Original Image)',
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.bold,
                                color: AppTheme.primaryDark,
                              ),
                            ),
                          ],
                        ),
                        Row(
                          children: [
                            const Text(
                              'تكبير/تحريك',
                              style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                            ),
                            IconButton(
                              icon: const Icon(Icons.restart_alt, size: 18, color: AppTheme.primaryDark),
                              tooltip: 'إعادة التعيين',
                              onPressed: () => _resetZoom(_origTransformCtrl),
                              visualDensity: VisualDensity.compact,
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),

                  // Interactive Viewport
                  Container(
                    height: 250,
                    color: const Color(0xFF0F172A),
                    child: InteractiveViewer(
                      transformationController: _origTransformCtrl,
                      minScale: 1.0,
                      maxScale: 5.0,
                      clipBehavior: Clip.hardEdge,
                      child: Center(
                        child: Image.memory(
                          widget.imageBytes,
                          fit: BoxFit.contain,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 16),

            // -------------------------------------------------------------
            // CARD 2: Detection Result (نتيجة الكشف) with Zoom & Pan
            // -------------------------------------------------------------
            Card(
              elevation: 2,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
              color: Colors.white,
              clipBehavior: Clip.antiAlias,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  // Card Header
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Row(
                          children: [
                            Container(
                              width: 8,
                              height: 8,
                              decoration: const BoxDecoration(
                                color: AppTheme.successGreen,
                                shape: BoxShape.circle,
                              ),
                            ),
                            const SizedBox(width: 8),
                            const Text(
                              'نتيجة الكشف (Detection Result)',
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.bold,
                                color: AppTheme.primaryDark,
                              ),
                            ),
                          ],
                        ),
                        Row(
                          children: [
                            const Text(
                              'المربعات',
                              style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: AppTheme.primaryDark),
                            ),
                            Transform.scale(
                              scale: 0.8,
                              child: Switch(
                                value: _showBoxes,
                                activeThumbColor: AppTheme.accentGold,
                                onChanged: (val) => setState(() => _showBoxes = val),
                              ),
                            ),
                            IconButton(
                              icon: const Icon(Icons.restart_alt, size: 18, color: AppTheme.primaryDark),
                              tooltip: 'إعادة التعيين',
                              onPressed: () => _resetZoom(_detectTransformCtrl),
                              visualDensity: VisualDensity.compact,
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),

                  // Interactive Viewport with Overlays
                  Container(
                    height: 250,
                    color: const Color(0xFF0F172A),
                    child: InteractiveViewer(
                      transformationController: _detectTransformCtrl,
                      minScale: 1.0,
                      maxScale: 5.0,
                      clipBehavior: Clip.hardEdge,
                      child: Stack(
                        fit: StackFit.expand,
                        children: [
                          Image.memory(
                            widget.imageBytes,
                            fit: BoxFit.contain,
                          ),
                          if (_showBoxes && widget.result.detections.isNotEmpty)
                            DetectionOverlay(
                              detections: widget.result.detections,
                              originalImageSize: Size(
                                widget.result.imageWidth.toDouble(),
                                widget.result.imageHeight.toDouble(),
                              ),
                            ),
                        ],
                      ),
                    ),
                  ),

                  // Execution telemetry footer
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: AppTheme.primaryDark,
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Text(
                            '⚡ استدلال محلي: ${widget.result.executionTimeMs} ms',
                            style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.bold),
                          ),
                        ),
                        Text(
                          'الحروف: ${widget.result.charactersCount}  |  الكلمات: ${widget.result.wordsCount}',
                          style: const TextStyle(
                            color: AppTheme.primaryDark,
                            fontSize: 12,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 20),

            // -------------------------------------------------------------
            // CARD 3: Full Extracted Text & Linguistic Breakdown
            // -------------------------------------------------------------
            ResultTextView(
              result: widget.result,
              onRetry: () => Navigator.pop(context),
              onClear: () => Navigator.pop(context),
            ),

            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}
