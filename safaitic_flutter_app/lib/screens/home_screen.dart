import 'package:flutter/material.dart';
import '../theme/app_theme.dart';
import '../utils/safaitic_alphabet_data.dart';
import '../widgets/app_drawer.dart';
import '../widgets/safaitic_character_card.dart';
import 'scanner_screen.dart';

/// Clean, Academic Home Page with Language Overview, 28 Character Cards (SVG), and Scanner CTA
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  bool _isSquare = false;

  @override
  Widget build(BuildContext context) {
    const characters = SafaiticGlyphItem.allCharacters;

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: const Text('النقوش الصفائية • Safaitic OCR'),
        backgroundColor: AppTheme.background,
        actions: [
          IconButton(
            icon: const Icon(Icons.camera_enhance_outlined, color: AppTheme.primaryDark),
            tooltip: 'بدء فحص نقش صخري',
            onPressed: () {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const ScannerScreen()),
              );
            },
          ),
        ],
      ),
      drawer: const AppDrawer(currentRoute: '/'),
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // 1. Language Overview Hero Card
            Card(
              elevation: 2,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
              color: Colors.white,
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Top Badge
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                          decoration: BoxDecoration(
                            color: AppTheme.primaryDark,
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: const Row(
                            children: [
                              Icon(Icons.history_edu, size: 14, color: AppTheme.accentGold),
                              SizedBox(width: 6),
                              Text(
                                'نبذة عن اللغة والمنظومة',
                                style: TextStyle(
                                  color: Colors.white,
                                  fontSize: 11,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: AppTheme.accentGold.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: const Text(
                            '28 حرفاً أصيلاً',
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.primaryDark,
                            ),
                          ),
                        ),
                      ],
                    ),

                    const SizedBox(height: 14),

                    // Title
                    const Text(
                      'اللغة الصفائية (Safaitic Script)',
                      style: TextStyle(
                        fontFamily: 'Georgia',
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.primaryDark,
                      ),
                    ),

                    const SizedBox(height: 8),

                    // Historical Overview Paragraph
                    const Text(
                      'الصفائية هي إحدى أهم لهجات العربية الشمالية القديمة، نقشت على صخور وبازلت بادية الشام والجزيرة العربية بين القرن الأول قبل الميلاد والقرن الرابع الميلادي. تمثل هذه النقوش سجلاً تاريخياً ولغوياً نادراً لأسماء القبائل وحياة الصحراء.',
                      style: TextStyle(
                        fontSize: 13,
                        height: 1.6,
                        color: AppTheme.textDark,
                      ),
                      textDirection: TextDirection.rtl,
                    ),

                    const SizedBox(height: 12),

                    // Project Role Paragraph
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: AppTheme.background,
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: AppTheme.borderStone),
                      ),
                      child: const Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Icon(Icons.auto_awesome, color: AppTheme.accentGold, size: 20),
                          SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              'فكرة المشروع: التعرف البصري الآلي (OCR) على النقوش الصخرية وترجمتها فورياً إلى العربية الفصحى واللاتينية باستخدام الذكاء الاصطناعي على الهاتف محلياً وبدون إنترنت.',
                              style: TextStyle(
                                fontSize: 12,
                                height: 1.5,
                                color: AppTheme.textDark,
                                fontWeight: FontWeight.w600,
                              ),
                              textDirection: TextDirection.rtl,
                            ),
                          ),
                        ],
                      ),
                    ),

                    const SizedBox(height: 16),

                    // CTA Button to Scanner
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton.icon(
                        onPressed: () {
                          Navigator.push(
                            context,
                            MaterialPageRoute(builder: (_) => const ScannerScreen()),
                          );
                        },
                        icon: const Icon(Icons.camera_enhance, size: 20),
                        label: const Text(
                          'بدء فحص صخرة أو نقش (OCR Scanner)',
                          style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold),
                        ),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppTheme.primaryDark,
                          padding: const EdgeInsets.symmetric(vertical: 14),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),

            const SizedBox(height: 24),

            // 2. Section Header: Characters Grid
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'أحرف اللغة الصفائية الـ 28',
                      style: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.primaryDark,
                      ),
                    ),
                    SizedBox(height: 2),
                    Text(
                      'صور المتجهات الأصلية (SVG) والرموز الأثرية',
                      style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                    ),
                  ],
                ),

                // Variant Toggle (Normal vs Square)
                Container(
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: AppTheme.borderStone),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      _buildVariantTab('عادي', !_isSquare, () => setState(() => _isSquare = false)),
                      _buildVariantTab('مربع', _isSquare, () => setState(() => _isSquare = true)),
                    ],
                  ),
                ),
              ],
            ),

            const SizedBox(height: 14),

            // 3. Responsive 28 Character Cards Grid
            GridView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: characters.length,
              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 3,
                crossAxisSpacing: 10,
                mainAxisSpacing: 10,
                childAspectRatio: 0.88,
              ),
              itemBuilder: (context, index) {
                final item = characters[index];
                return SafaiticCharacterCard(
                  item: item,
                  isSquareVariant: _isSquare,
                );
              },
            ),

            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildVariantTab(String label, bool isSelected, VoidCallback onTap) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(
          color: isSelected ? AppTheme.primaryDark : Colors.transparent,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 11,
            fontWeight: FontWeight.bold,
            color: isSelected ? Colors.white : AppTheme.textMuted,
          ),
        ),
      ),
    );
  }
}
