import 'package:flutter/material.dart';
import '../theme/app_theme.dart';
import '../services/safaitic_data_service.dart';
import '../models/safaitic_char.dart';

class LexiconScreen extends StatefulWidget {
  const LexiconScreen({super.key});

  @override
  State<LexiconScreen> createState() => _LexiconScreenState();
}

class _LexiconScreenState extends State<LexiconScreen> {
  bool _useSquareFont = false;
  String _searchQuery = '';

  @override
  Widget build(BuildContext context) {
    final allChars = SafaiticDataService.instance.characters;
    final filtered = allChars.where((c) {
      if (_searchQuery.isEmpty) return true;
      final q = _searchQuery.toLowerCase();
      return c.glyphName.toLowerCase().contains(q) ||
             c.arabicLetter.contains(q) ||
             c.phoneticName.toLowerCase().contains(q);
    }).toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('معجم الحروف الصفائية • 28 Glyphs'),
        actions: [
          Row(
            children: [
              Text(
                _useSquareFont ? 'مربعي Square' : 'عادي Normal',
                style: const TextStyle(fontSize: 11, color: AppTheme.sand),
              ),
              Switch(
                value: _useSquareFont,
                activeThumbColor: AppTheme.gold,
                onChanged: (val) => setState(() => _useSquareFont = val),
              ),
            ],
          ),
        ],
      ),
      body: Column(
        children: [
          // Search input
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
            child: TextField(
              decoration: InputDecoration(
                hintText: 'ابحث باسم الحرف أو صوته (مثل: alif, ba, ك)...',
                hintStyle: const TextStyle(color: AppTheme.textMuted, fontSize: 12),
                prefixIcon: const Icon(Icons.search, color: AppTheme.gold),
                filled: true,
                fillColor: AppTheme.cardBasalt,
                contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(10),
                  borderSide: const BorderSide(color: AppTheme.cardBorder),
                ),
                enabledBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(10),
                  borderSide: const BorderSide(color: AppTheme.cardBorder),
                ),
              ),
              onChanged: (q) => setState(() => _searchQuery = q),
            ),
          ),

          // Grid of 28 characters
          Expanded(
            child: GridView.builder(
              padding: const EdgeInsets.all(16),
              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 4,
                childAspectRatio: 0.82,
                crossAxisSpacing: 10,
                mainAxisSpacing: 10,
              ),
              itemCount: filtered.length,
              itemBuilder: (context, i) {
                final c = filtered[i];
                return _buildCharCard(c);
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCharCard(SafaiticChar c) {
    final fontName = _useSquareFont ? 'Safaitic-Square' : 'Safaitic-Normal';

    return Card(
      child: InkWell(
        onTap: () => _showCharDetail(c),
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              // Glyph in custom Safaitic font
              Expanded(
                child: Center(
                  child: Text(
                    c.charGlyph,
                    style: TextStyle(
                      fontFamily: fontName,
                      fontSize: 32,
                      color: AppTheme.gold,
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 4),
              Text(
                c.arabicLetter,
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: AppTheme.textForeground),
              ),
              Text(
                c.glyphName,
                style: const TextStyle(fontSize: 10, color: AppTheme.textMuted),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _showCharDetail(SafaiticChar c) {
    showModalBottomSheet(
      context: context,
      backgroundColor: AppTheme.cardBasalt,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: [
                Column(
                  children: [
                    const Text('الخط العادي Normal', style: TextStyle(fontSize: 11, color: AppTheme.textMuted)),
                    const SizedBox(height: 6),
                    Text(c.charGlyph, style: const TextStyle(fontFamily: 'Safaitic-Normal', fontSize: 44, color: AppTheme.gold)),
                  ],
                ),
                Column(
                  children: [
                    const Text('الخط المربعي Square', style: TextStyle(fontSize: 11, color: AppTheme.textMuted)),
                    const SizedBox(height: 6),
                    Text(c.charGlyph, style: const TextStyle(fontFamily: 'Safaitic-Square', fontSize: 44, color: AppTheme.sand)),
                  ],
                ),
              ],
            ),
            const Divider(color: AppTheme.cardBorder, height: 32),
            Text(
              'حرف: ${c.arabicLetter} (${c.glyphName})',
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: AppTheme.gold),
            ),
            const SizedBox(height: 6),
            Text(
              'النطق الصوتي: ${c.phoneticName}  •  رمز اليونيكود: ${c.unicode}',
              style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
            ),
            const SizedBox(height: 12),
            Text(
              c.description,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 12, color: AppTheme.textForeground),
            ),
          ],
        ),
      ),
    );
  }
}
