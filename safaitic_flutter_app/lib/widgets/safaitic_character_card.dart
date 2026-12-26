import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import '../utils/safaitic_alphabet_data.dart';
import '../services/audio_service.dart';
import '../theme/app_theme.dart';

/// Clean, responsive Card for a single Safaitic character with SVG vector rendering
class SafaiticCharacterCard extends StatelessWidget {
  final SafaiticGlyphItem item;
  final bool isSquareVariant;
  final VoidCallback? onTap;

  const SafaiticCharacterCard({
    super.key,
    required this.item,
    this.isSquareVariant = false,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final svgAsset = isSquareVariant ? item.squareSvgPath : item.normalSvgPath;
    final hasAudio = AudioService.instance.hasAudio(item.englishName);

    return Card(
      elevation: 1.5,
      color: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: AppTheme.borderStone, width: 1.0),
      ),
      child: InkWell(
        onTap: onTap ?? () => _showDetailsModal(context, svgAsset),
        borderRadius: BorderRadius.circular(16),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              // Character SVG Icon Container
              Expanded(
                child: Center(
                  child: Container(
                    padding: const EdgeInsets.all(6),
                    decoration: BoxDecoration(
                      color: AppTheme.background,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: SvgPicture.asset(
                      svgAsset,
                      fit: BoxFit.contain,
                      placeholderBuilder: (_) => Text(
                        item.unicodeChar,
                        style: const TextStyle(
                          fontFamily: 'Safaitic-Normal',
                          fontSize: 34,
                          color: AppTheme.primaryDark,
                        ),
                      ),
                    ),
                  ),
                ),
              ),

              const SizedBox(height: 8),

              // Arabic letter and name
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    item.arabicLetter,
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.primaryDark,
                    ),
                  ),
                  const SizedBox(width: 4),
                  Text(
                    '(${item.arabicName})',
                    style: const TextStyle(
                      fontSize: 11,
                      color: AppTheme.textMuted,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),

              const SizedBox(height: 2),

              // English name & Unicode
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    item.englishName,
                    style: const TextStyle(
                      fontSize: 11,
                      fontFamily: 'monospace',
                      fontWeight: FontWeight.w600,
                      color: AppTheme.accentGold,
                    ),
                  ),
                  if (hasAudio) ...[
                    const SizedBox(width: 6),
                    GestureDetector(
                      onTap: () => AudioService.instance.playCharacterAudio(item.englishName),
                      child: const Icon(
                        Icons.volume_up_rounded,
                        size: 15,
                        color: AppTheme.primaryDark,
                      ),
                    ),
                  ],
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _showDetailsModal(BuildContext context, String currentSvg) {
    showModalBottomSheet(
      context: context,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 40,
              height: 4,
              decoration: BoxDecoration(
                color: AppTheme.borderStone,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
            const SizedBox(height: 20),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                  width: 90,
                  height: 90,
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: AppTheme.background,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppTheme.borderStone),
                  ),
                  child: SvgPicture.asset(item.normalSvgPath),
                ),
                const SizedBox(width: 16),
                Container(
                  width: 90,
                  height: 90,
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: AppTheme.background,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppTheme.borderStone),
                  ),
                  child: SvgPicture.asset(item.squareSvgPath),
                ),
              ],
            ),
            const SizedBox(height: 8),
            const Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: [
                Text('النمط العادي (Normal)', style: TextStyle(fontSize: 11, color: AppTheme.textMuted)),
                Text('النمط المربع (Square)', style: TextStyle(fontSize: 11, color: AppTheme.textMuted)),
              ],
            ),
            const SizedBox(height: 16),
            Text(
              'حرف ${item.arabicName} (${item.arabicLetter})',
              style: const TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: AppTheme.primaryDark,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              'Class ID: ${item.classId} • Unicode: ${item.unicode}',
              style: const TextStyle(
                fontSize: 13,
                fontFamily: 'monospace',
                color: AppTheme.textMuted,
              ),
            ),
            const SizedBox(height: 20),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('إغلاق'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
