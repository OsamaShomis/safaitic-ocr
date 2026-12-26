import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../models/ocr_result.dart';
import '../theme/app_theme.dart';

/// Balanced, accessible Extracted Text and Linguistic View
/// Eliminates right-side overload by ensuring symmetrical spacing and balanced typography
class ResultTextView extends StatelessWidget {
  final OcrResult result;
  final VoidCallback onRetry;
  final VoidCallback onClear;

  const ResultTextView({
    super.key,
    required this.result,
    required this.onRetry,
    required this.onClear,
  });

  void _copyToClipboard(BuildContext context, String text, String label) {
    Clipboard.setData(ClipboardData(text: text));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('تم نسخ $label إلى الحافظة بنجاح'),
        duration: const Duration(seconds: 2),
        backgroundColor: AppTheme.primaryDark,
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // -----------------------------------------------------------------
        // 1. Primary Extracted Text Card (Safaitic & Arabic)
        // -----------------------------------------------------------------
        Card(
          elevation: 2,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
          color: Colors.white,
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // Header row
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Row(
                      children: [
                        Icon(Icons.translate, size: 18, color: AppTheme.primaryDark),
                        SizedBox(width: 8),
                        Text(
                          'النص الصفائي المستخرج',
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.primaryDark,
                          ),
                        ),
                      ],
                    ),
                    IconButton(
                      icon: const Icon(Icons.copy, size: 18, color: AppTheme.accentGold),
                      onPressed: () => _copyToClipboard(context, result.text, 'النص الصفائي'),
                      tooltip: 'نسخ النص الصفائي',
                      visualDensity: VisualDensity.compact,
                    ),
                  ],
                ),

                const SizedBox(height: 10),

                // Safaitic glyph display container
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                  decoration: BoxDecoration(
                    color: AppTheme.background,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: AppTheme.borderStone),
                  ),
                  child: Center(
                    child: Text(
                      result.text.isNotEmpty ? result.text : '—',
                      style: const TextStyle(
                        fontFamily: 'Safaitic-Normal',
                        fontSize: 34,
                        height: 1.4,
                        color: AppTheme.primaryDark,
                        letterSpacing: 2.0,
                      ),
                      textAlign: TextAlign.center,
                      textDirection: TextDirection.rtl,
                    ),
                  ),
                ),

                const SizedBox(height: 14),

                // Arabic translation subtitle
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'المقابل بالعربية الفصحى:',
                      style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: AppTheme.textMuted),
                    ),
                    IconButton(
                      icon: const Icon(Icons.copy, size: 16, color: AppTheme.accentGold),
                      onPressed: () => _copyToClipboard(context, result.arabicTransliteration, 'الترجمة العربية'),
                      tooltip: 'نسخ الترجمة',
                      visualDensity: VisualDensity.compact,
                    ),
                  ],
                ),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: AppTheme.borderStone),
                  ),
                  child: Text(
                    result.arabicTransliteration.isNotEmpty ? result.arabicTransliteration : '—',
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.primaryDark,
                      height: 1.4,
                    ),
                    textAlign: TextAlign.right,
                    textDirection: TextDirection.rtl,
                  ),
                ),
              ],
            ),
          ),
        ),

        const SizedBox(height: 16),

        // -----------------------------------------------------------------
        // 2. Extracted Words & Morphological Breakdown (Balanced Cards)
        // -----------------------------------------------------------------
        if (result.words.isNotEmpty) ...[
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 4),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'تفكيك الكلمات والتحليل اللغوي',
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.bold,
                    color: AppTheme.primaryDark,
                  ),
                ),
                Text(
                  '${result.words.length} كلمات',
                  style: const TextStyle(fontSize: 12, color: AppTheme.textMuted, fontWeight: FontWeight.w600),
                ),
              ],
            ),
          ),
          const SizedBox(height: 6),

          ...result.words.map((w) {
            final translit = w['transliteration'] ?? '';
            final arabic = w['arabic'] ?? '';
            final safaitic = w['safaitic'] ?? '';
            final meaning = w['meaning'] ?? '';
            final tag = w['tag'] ?? '';

            return Card(
              elevation: 1,
              margin: const EdgeInsets.only(bottom: 8),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
              color: Colors.white,
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  children: [
                    // Top Row: Tag badge and meaning
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                          decoration: BoxDecoration(
                            color: AppTheme.accentGold.withValues(alpha: 0.18),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Text(
                            tag,
                            style: const TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.primaryDark,
                            ),
                          ),
                        ),
                        if (meaning.isNotEmpty)
                          Expanded(
                            child: Text(
                              meaning,
                              style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
                              textAlign: TextAlign.end,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                      ],
                    ),

                    const Divider(height: 14),

                    // Bottom Row: Safaitic word + Arabic word + Transliteration (Balanced)
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceAround,
                      children: [
                        // Safaitic glyph
                        Column(
                          children: [
                            const Text('النقش', style: TextStyle(fontSize: 10, color: AppTheme.textMuted)),
                            const SizedBox(height: 2),
                            Text(
                              safaitic,
                              style: const TextStyle(
                                fontFamily: 'Safaitic-Normal',
                                fontSize: 24,
                                color: AppTheme.primaryDark,
                              ),
                            ),
                          ],
                        ),

                        // Arabic translation
                        Column(
                          children: [
                            const Text('المعنى العربي', style: TextStyle(fontSize: 10, color: AppTheme.textMuted)),
                            const SizedBox(height: 2),
                            Text(
                              arabic,
                              style: const TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.bold,
                                color: AppTheme.primaryDark,
                              ),
                            ),
                          ],
                        ),

                        // Phonetic transliteration
                        Column(
                          children: [
                            const Text('الصوتيات', style: TextStyle(fontSize: 10, color: AppTheme.textMuted)),
                            const SizedBox(height: 2),
                            Text(
                              translit,
                              style: const TextStyle(
                                fontSize: 13,
                                fontFamily: 'monospace',
                                color: AppTheme.accentGold,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            );
          }),
          const SizedBox(height: 10),
        ],

        // -----------------------------------------------------------------
        // 3. Phonetic Latin Transliteration Card
        // -----------------------------------------------------------------
        Card(
          elevation: 1.5,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          color: Colors.white,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'الكتابة الصوتية اللاتينية (Phonetic Transliteration)',
                      style: TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.primaryDark,
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.copy, size: 16, color: AppTheme.accentGold),
                      onPressed: () => _copyToClipboard(context, result.phoneticTransliteration, 'الصوتيات اللاتينية'),
                      tooltip: 'نسخ',
                      visualDensity: VisualDensity.compact,
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppTheme.background,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: AppTheme.borderStone),
                  ),
                  child: SelectableText(
                    result.phoneticTransliteration.isNotEmpty ? result.phoneticTransliteration : '—',
                    style: const TextStyle(
                      fontFamily: 'monospace',
                      fontSize: 14,
                      color: AppTheme.primaryDark,
                      letterSpacing: 0.5,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),

        const SizedBox(height: 20),

        // -----------------------------------------------------------------
        // 4. Action Buttons (Symmetrical, Clean Flex)
        // -----------------------------------------------------------------
        Row(
          children: [
            Expanded(
              flex: 2,
              child: ElevatedButton.icon(
                onPressed: () {
                  final fullReport = 'نقوش صفائية:\n${result.text}\n\nالعربية:\n${result.arabicTransliteration}\n\nالصوتيات:\n${result.phoneticTransliteration}';
                  _copyToClipboard(context, fullReport, 'التقرير الكامل');
                },
                icon: const Icon(Icons.copy_all, size: 18),
                label: const Text('نسخ الكل'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primaryDark,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              flex: 2,
              child: OutlinedButton.icon(
                onPressed: onRetry,
                icon: const Icon(Icons.refresh, size: 18),
                label: const Text('إعادة الفحص'),
                style: OutlinedButton.styleFrom(
                  foregroundColor: AppTheme.primaryDark,
                  side: const BorderSide(color: AppTheme.primaryDark),
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
              ),
            ),
            const SizedBox(width: 8),
            IconButton(
              onPressed: onClear,
              icon: const Icon(Icons.delete_outline, color: AppTheme.errorRed),
              tooltip: 'مسح النتائج والعودة',
            ),
          ],
        ),
      ],
    );
  }
}
