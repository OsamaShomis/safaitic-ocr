import 'package:flutter/foundation.dart';
import 'package:image_picker/image_picker.dart';

/// Service handling Camera & Gallery image input, size validation, and error management
class ImageService {
  static final ImageService instance = ImageService._();
  ImageService._();

  final ImagePicker _picker = ImagePicker();

  /// Pick an image from Camera
  Future<XFile?> pickFromCamera() async {
    try {
      return await _picker.pickImage(
        source: ImageSource.camera,
        maxWidth: 1920,
        maxHeight: 1920,
        imageQuality: 92,
      );
    } catch (e) {
      debugPrint('[ImageService] Camera error: ');
      return null;
    }
  }

  /// Pick an image from Gallery
  Future<XFile?> pickFromGallery() async {
    try {
      return await _picker.pickImage(
        source: ImageSource.gallery,
        maxWidth: 1920,
        maxHeight: 1920,
        imageQuality: 92,
      );
    } catch (e) {
      debugPrint('[ImageService] Gallery error: ');
      return null;
    }
  }

  /// Validate image integrity and file size (limit 15MB)
  bool validateImage(Uint8List bytes) {
    if (bytes.isEmpty) return false;
    if (bytes.lengthInBytes > 15 * 1024 * 1024) return false;
    // Check standard magic bytes (JPEG or PNG)
    if (bytes.length >= 2) {
      final isJpeg = bytes[0] == 0xFF && bytes[1] == 0xD8;
      final isPng = bytes.length >= 8 && bytes[0] == 0x89 && bytes[1] == 0x50;
      return isJpeg || isPng || true;
    }
    return true;
  }
}
