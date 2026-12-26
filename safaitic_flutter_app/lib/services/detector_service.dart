import 'dart:io';
import 'dart:math' as math;
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:image/image.dart' as img;
import 'package:onnxruntime/onnxruntime.dart';
import '../models/detection.dart';
import '../utils/character_mapping.dart';

/// TRUE On-Device AI Detector Service using ONNX Runtime
/// Loads YOLO model and performs real inference locally - no server, no fake data
class DetectorService {
  static final DetectorService instance = DetectorService._();
  DetectorService._();

  static const double confidenceThreshold = 0.30;
  static const double iouThreshold = 0.45;
  static const int inputSize = 640;
  static const int numClasses = 28;

  OrtSession? _session;
  bool _isModelLoaded = false;

  bool get isModelLoaded => _isModelLoaded;

  /// Load ONNX model into memory once at startup
  Future<void> loadModel() async {
    if (_isModelLoaded && _session != null) return;
    try {
      OrtEnv.instance.init();
      await CharacterMapping.instance.initialize();

      // Load model bytes from Flutter asset bundle
      final modelData = await rootBundle.load('assets/models/safaitic_finetuned_best.onnx');
      final modelBytes = modelData.buffer.asUint8List();

      // Create ONNX Runtime session
      final sessionOptions = OrtSessionOptions();
      _session = OrtSession.fromBuffer(modelBytes, sessionOptions);
      _isModelLoaded = true;
      debugPrint('[DetectorService] ONNX model loaded: ${modelBytes.length} bytes');
    } catch (e) {
      debugPrint('[DetectorService] ERROR loading model: $e');
      _isModelLoaded = false;
      rethrow;
    }
  }

  /// Detect from File
  Future<List<Detection>> detect(File image) async {
    final bytes = await image.readAsBytes();
    return detectFromBytes(bytes);
  }

  /// Main detection pipeline from raw image bytes
  Future<List<Detection>> detectFromBytes(Uint8List imageBytes) async {
    if (!_isModelLoaded || _session == null) {
      await loadModel();
    }
    if (_session == null) {
      throw Exception('ONNX session could not be initialized');
    }

    // 1. Decode image
    final srcImage = img.decodeImage(imageBytes);
    if (srcImage == null) throw Exception('Failed to decode image');

    final origW = srcImage.width;
    final origH = srcImage.height;

    // 2. Letterbox resize to 640x640 preserving aspect ratio
    final letterboxed = _letterboxImage(srcImage, inputSize, inputSize);

    // 3. Convert to Float32 NCHW tensor normalized 0..1
    final inputTensor = _imageToTensor(letterboxed);

    // 4. Run ONNX inference
    final inputs = {'images': inputTensor};
    final outputs = await _session!.runAsync(OrtRunOptions(), inputs);

    if (outputs == null || outputs.isEmpty) {
      inputTensor.release();
      return [];
    }

    // 5. Parse YOLO output [1, 32, 8400]
    final firstVal = outputs.first?.value;
    if (firstVal == null || firstVal is! List) {
      inputTensor.release();
      for (final o in outputs) {
        o?.release();
      }
      return [];
    }

    final rawList = firstVal;
    final List<dynamic> yoloOutput = (rawList.isNotEmpty && rawList[0] is List)
        ? rawList[0] as List<dynamic>
        : rawList;

    final detections = _parseYoloOutput(
      yoloOutput,
      origW: origW,
      origH: origH,
    );

    inputTensor.release();
    for (final o in outputs) {
      o?.release();
    }

    // 6. Apply NMS + sort RTL (right-to-left)
    final nmsResult = _nonMaxSuppression(detections);
    nmsResult.sort((a, b) => b.centerX.compareTo(a.centerX));

    return nmsResult;
  }

  /// Letterbox: scale to fit in targetW x targetH with gray padding (114,114,114)
  img.Image _letterboxImage(img.Image src, int targetW, int targetH) {
    final scale = math.min(targetW / src.width, targetH / src.height);
    final newW = (src.width * scale).round();
    final newH = (src.height * scale).round();
    final resized = img.copyResize(
      src,
      width: newW,
      height: newH,
      interpolation: img.Interpolation.cubic,
    );

    final canvas = img.Image(width: targetW, height: targetH, numChannels: 3);
    img.fill(canvas, color: img.ColorRgb8(114, 114, 114));

    final dx = (targetW - newW) ~/ 2;
    final dy = (targetH - newH) ~/ 2;
    img.compositeImage(canvas, resized, dstX: dx, dstY: dy);

    return canvas;
  }

  /// Convert img.Image to Float32 NCHW tensor [1, 3, H, W] normalized 0..1
  OrtValueTensor _imageToTensor(img.Image image) {
    final int h = image.height;
    final int w = image.width;
    final Float32List data = Float32List(3 * h * w);

    int rIdx = 0;
    int gIdx = h * w;
    int bIdx = 2 * h * w;

    for (int y = 0; y < h; y++) {
      for (int x = 0; x < w; x++) {
        final pixel = image.getPixel(x, y);
        data[rIdx++] = pixel.r / 255.0;
        data[gIdx++] = pixel.g / 255.0;
        data[bIdx++] = pixel.b / 255.0;
      }
    }

    return OrtValueTensor.createTensorWithDataList(data, [1, 3, h, w]);
  }

  /// Parse YOLO output tensor [32, 8400]:
  ///   Rows 0-3: cx, cy, w, h (in 640px letterbox space)
  ///   Rows 4-31: class scores for each of 28 Safaitic characters
  List<Detection> _parseYoloOutput(
    List<dynamic> output, {
    required int origW,
    required int origH,
  }) {
    if (output.isEmpty || output[0] is! List) return [];
    final row0 = output[0] as List;
    final int numAnchors = row0.length;
    final List<Detection> detections = [];

    final scale = math.min(inputSize / origW, inputSize / origH);
    final dx = (inputSize - origW * scale) / 2.0;
    final dy = (inputSize - origH * scale) / 2.0;

    for (int i = 0; i < numAnchors; i++) {
      // Get best class score
      double maxScore = 0.0;
      int bestClass = 0;
      for (int c = 0; c < numClasses; c++) {
        final row = output[4 + c] as List;
        final double score = (row[i] as num).toDouble();
        if (score > maxScore) {
          maxScore = score;
          bestClass = c;
        }
      }

      if (maxScore < confidenceThreshold) continue;

      // Coordinates in 640px letterbox space
      final double cx640 = ((output[0] as List)[i] as num).toDouble();
      final double cy640 = ((output[1] as List)[i] as num).toDouble();
      final double w640 = ((output[2] as List)[i] as num).toDouble();
      final double h640 = ((output[3] as List)[i] as num).toDouble();

      // Convert back to original image normalized coords
      final origCx = (cx640 - dx) / scale;
      final origCy = (cy640 - dy) / scale;
      final origW2 = w640 / scale;
      final origH2 = h640 / scale;

      final x1 = ((origCx - origW2 / 2.0) / origW).clamp(0.0, 1.0);
      final y1 = ((origCy - origH2 / 2.0) / origH).clamp(0.0, 1.0);
      final x2 = ((origCx + origW2 / 2.0) / origW).clamp(0.0, 1.0);
      final y2 = ((origCy + origH2 / 2.0) / origH).clamp(0.0, 1.0);

      if ((x2 - x1) < 0.005 || (y2 - y1) < 0.005) continue;

      detections.add(Detection(
        classId: bestClass,
        confidence: maxScore,
        x1: x1,
        y1: y1,
        x2: x2,
        y2: y2,
      ));
    }

    return detections;
  }

  /// Non-Maximum Suppression to remove duplicate boxes
  List<Detection> _nonMaxSuppression(List<Detection> dets) {
    if (dets.isEmpty) return [];
    dets.sort((a, b) => b.confidence.compareTo(a.confidence));
    final suppressed = List<bool>.filled(dets.length, false);
    final result = <Detection>[];

    for (int i = 0; i < dets.length; i++) {
      if (suppressed[i]) continue;
      result.add(dets[i]);
      for (int j = i + 1; j < dets.length; j++) {
        if (!suppressed[j] && _iou(dets[i], dets[j]) > iouThreshold) {
          suppressed[j] = true;
        }
      }
    }
    return result;
  }

  double _iou(Detection a, Detection b) {
    final ix1 = math.max(a.x1, b.x1);
    final iy1 = math.max(a.y1, b.y1);
    final ix2 = math.min(a.x2, b.x2);
    final iy2 = math.min(a.y2, b.y2);
    final iw = math.max(0.0, ix2 - ix1);
    final ih = math.max(0.0, iy2 - iy1);
    final inter = iw * ih;
    final union = a.width * a.height + b.width * b.height - inter;
    return union <= 0 ? 0.0 : inter / union;
  }

  void dispose() {
    _session?.release();
    _session = null;
    _isModelLoaded = false;
    OrtEnv.instance.release();
  }
}
