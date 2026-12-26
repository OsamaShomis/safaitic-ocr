import 'dart:typed_data';
import 'package:flutter/material.dart';

/// Modern card for selecting image from Camera or Gallery with instant preview
class ImagePickerCard extends StatelessWidget {
  final Uint8List? imageBytes;
  final VoidCallback onCameraTap;
  final VoidCallback onGalleryTap;
  final VoidCallback? onSampleTap;
  final VoidCallback? onExtractTap;
  final bool isProcessing;

  const ImagePickerCard({
    super.key,
    required this.imageBytes,
    required this.onCameraTap,
    required this.onGalleryTap,
    this.onSampleTap,
    this.onExtractTap,
    this.isProcessing = false,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      elevation: 3,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      color: Colors.white,
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Preview viewport
            Container(
              height: 240,
              decoration: BoxDecoration(
                color: const Color(0xFFF4F0EA),
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: const Color(0xFFE5DFD5), width: 1.5),
              ),
              clipBehavior: Clip.antiAlias,
              child: imageBytes != null
                  ? Image.memory(
                      imageBytes!,
                      fit: BoxFit.contain,
                      width: double.infinity,
                      height: double.infinity,
                    )
                  : const Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(
                          Icons.camera_enhance_outlined,
                          size: 54,
                          color: Color(0xFFC5A880),
                        ),
                        SizedBox(height: 12),
                        Text(
                          'التقط صورة لصخرة أو اختر من المعرض',
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w600,
                            color: Color(0xFF1E364B),
                          ),
                        ),
                      ],
                    ),
            ),

            const SizedBox(height: 16),

            // Camera and Gallery buttons
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: isProcessing ? null : onCameraTap,
                    icon: const Icon(Icons.camera_alt, size: 18),
                    label: const Text('الكاميرا'),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: const Color(0xFF1E364B),
                      side: const BorderSide(color: Color(0xFF1E364B)),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: isProcessing ? null : onGalleryTap,
                    icon: const Icon(Icons.photo_library, size: 18),
                    label: const Text('المعرض'),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: const Color(0xFF1E364B),
                      side: const BorderSide(color: Color(0xFF1E364B)),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                  ),
                ),
              ],
            ),

            if (onExtractTap != null && imageBytes != null) ...[
              const SizedBox(height: 14),
              ElevatedButton.icon(
                onPressed: isProcessing ? null : onExtractTap,
                icon: const Icon(Icons.auto_awesome, size: 20),
                label: const Text(
                  'استخراج النص (Extract Text)',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF1E364B),
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                  elevation: 4,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
