import 'package:flutter/material.dart';
import '../theme/app_theme.dart';
import '../utils/safaitic_alphabet_data.dart';
import '../widgets/app_drawer.dart';
import '../widgets/safaitic_character_card.dart';

/// Full Interactive Alphabet Browser Screen
class AlphabetScreen extends StatefulWidget {
  const AlphabetScreen({super.key});

  @override
  State<AlphabetScreen> createState() => _AlphabetScreenState();
}

class _AlphabetScreenState extends State<AlphabetScreen> {
  bool _isSquare = false;
  String _searchQuery = '';

  @override
  Widget build(BuildContext context) {
    const all = SafaiticGlyphItem.allCharacters;
    final filtered = _searchQuery.trim().isEmpty
        ? all
        : all.where((c) {
            final q = _searchQuery.trim().toLowerCase();
            return c.englishName.toLowerCase().contains(q) ||
                c.arabicName.contains(q) ||
                c.arabicLetter.contains(q) ||
                c.unicode.toLowerCase().contains(q);
          }).toList();

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: const Text('أبجدية النقوش (Safaitic Alphabet)'),
        backgroundColor: AppTheme.background,
      ),
      drawer: const AppDrawer(currentRoute: '/alphabet'),
      body: Column(
        children: [
          // Filter & Variant Bar
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
            color: Colors.white,
            child: Column(
              children: [
                // Search Input
                TextField(
                  onChanged: (val) => setState(() => _searchQuery = val),
                  decoration: InputDecoration(
                    hintText: 'ابحث عن حرف (اسم الحرف، المقابل العربي، أو الرمز)...',
                    hintStyle: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
                    prefixIcon: const Icon(Icons.search, size: 20, color: AppTheme.primaryDark),
                    suffixIcon: _searchQuery.isNotEmpty
                        ? IconButton(
                            icon: const Icon(Icons.clear, size: 18),
                            onPressed: () => setState(() => _searchQuery = ''),
                          )
                        : null,
                    filled: true,
                    fillColor: AppTheme.background,
                    contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(12),
                      borderSide: const BorderSide(color: AppTheme.borderStone),
                    ),
                    enabledBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(12),
                      borderSide: const BorderSide(color: AppTheme.borderStone),
                    ),
                  ),
                ),

                const SizedBox(height: 10),

                // Variant selector & count
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'المعروض: ${filtered.length} من 28 حرفاً',
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.primaryDark,
                      ),
                    ),
                    Container(
                      decoration: BoxDecoration(
                        color: AppTheme.background,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: AppTheme.borderStone),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          _buildTab('النمط العادي', !_isSquare, () => setState(() => _isSquare = false)),
                          _buildTab('النمط المربع', _isSquare, () => setState(() => _isSquare = true)),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),

          // Character Cards Grid
          Expanded(
            child: filtered.isEmpty
                ? const Center(
                    child: Text(
                      'لا توجد حروف مطابقة لنتائج البحث',
                      style: TextStyle(color: AppTheme.textMuted, fontSize: 14),
                    ),
                  )
                : GridView.builder(
                    padding: const EdgeInsets.all(16),
                    itemCount: filtered.length,
                    gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                      crossAxisCount: 3,
                      crossAxisSpacing: 10,
                      mainAxisSpacing: 10,
                      childAspectRatio: 0.88,
                    ),
                    itemBuilder: (context, index) {
                      final item = filtered[index];
                      return SafaiticCharacterCard(
                        item: item,
                        isSquareVariant: _isSquare,
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }

  Widget _buildTab(String label, bool isSelected, VoidCallback onTap) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(
          color: isSelected ? AppTheme.primaryDark : Colors.transparent,
          borderRadius: BorderRadius.circular(8),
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
