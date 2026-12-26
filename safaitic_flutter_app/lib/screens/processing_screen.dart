import 'dart:typed_data';
import 'package:flutter/material.dart';
import '../services/detector_service.dart';
import '../services/text_service.dart';
import '../widgets/processing_indicator.dart';
import 'result_screen.dart';

/// Non-blocking processing screen displaying live stage updates
class ProcessingScreen extends StatefulWidget {
  final Uint8List imageBytes;

  const ProcessingScreen({
    super.key,
    required this.imageBytes,
  });

  @override
  State<ProcessingScreen> createState() => _ProcessingScreenState();
}

class _ProcessingScreenState extends State<ProcessingScreen> {
  String _currentStage = 'Preparing image...';
  double _progress = 0.15;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _runPipeline();
  }

  Future<void> _runPipeline() async {
    final stopwatch = Stopwatch()..start();
    try {
      // Stage 1: Preparing image
      setState(() {
        _currentStage = 'Preparing image... (معالجة أبعاد الصورة)';
        _progress = 0.25;
      });
      await Future.delayed(const Duration(milliseconds: 150));

      // Stage 2: On-Device AI Inference
      setState(() {
        _currentStage = 'Detecting characters... (تشغيل النموذج محلياً)';
        _progress = 0.50;
      });
      final detections = await DetectorService.instance.detectFromBytes(widget.imageBytes);

      // Stage 3: Analyzing Layout & Grouping Words
      setState(() {
        _currentStage = 'Analyzing layout & grouping words... (تحليل الأسطر والكلمات)';
        _progress = 0.75;
      });
      await Future.delayed(const Duration(milliseconds: 150));

      // Stage 4: Building Safaitic Text
      setState(() {
        _currentStage = 'Building text... (بناء النص بالخط الصفائي الأصلي)';
        _progress = 0.95;
      });
      final result = await TextService.instance.processDetections(
        detections,
        rtl: true,
        executionTimeMs: stopwatch.elapsedMilliseconds,
      );

      if (!mounted) return;

      // Navigate to ResultScreen
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (context) => ResultScreen(
            imageBytes: widget.imageBytes,
            result: result,
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _errorMessage = 'حدث خطأ أثناء معالجة النقش: ';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF4F0EA),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 24),
          child: _errorMessage != null
              ? Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.error_outline, size: 48, color: Colors.red),
                    const SizedBox(height: 16),
                    Text(
                      _errorMessage!,
                      style: const TextStyle(color: Colors.red, fontSize: 14),
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 20),
                    ElevatedButton(
                      onPressed: () => Navigator.pop(context),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFF1E364B),
                        foregroundColor: Colors.white,
                      ),
                      child: const Text('رجوع'),
                    ),
                  ],
                )
              : ProcessingIndicator(
                  stage: _currentStage,
                  progress: _progress,
                ),
        ),
      ),
    );
  }
}
