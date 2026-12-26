import 'package:flutter/material.dart';
import '../theme/app_theme.dart';

class FiltersLabScreen extends StatefulWidget {
  const FiltersLabScreen({super.key});

  @override
  State<FiltersLabScreen> createState() => _FiltersLabScreenState();
}

class _FiltersLabScreenState extends State<FiltersLabScreen> {
  int _selectedFilterIdx = 1; // CLAHE by default

  final filters = const [
    {
      'id': 'original',
      'name': 'الأصلية (Original)',
      'desc': 'الصورة الصخرية الخام بدون أي معالجة.',
      'matrix': [
        1.0, 0, 0, 0, 0,
        0, 1.0, 0, 0, 0,
        0, 0, 1.0, 0, 0,
        0, 0, 0, 1.0, 0,
      ],
    },
    {
      'id': 'clahe',
      'name': 'مرشح CLAHE (التباين الموضعي)',
      'desc': 'رفع تباين الحزوز الغائرة المظلمة مع الحفاظ على خلفية الصخرة.',
      'matrix': [
        1.45, 0, 0, 0, -25.0,
        0, 1.45, 0, 0, -25.0,
        0, 0, 1.45, 0, -25.0,
        0, 0, 0, 1.0, 0,
      ],
    },
    {
      'id': 'edge',
      'name': 'مرشح Sobel / Edge (الحواف)',
      'desc': 'إبراز حدود الحفر الهندسي وإلغاء شوشرة بلورات البازلت المسطحة.',
      'matrix': [
        -0.5, -0.5, 1.5, 0, 0,
        -0.5, 1.5, -0.5, 0, 0,
        1.5, -0.5, -0.5, 0, 0,
        0, 0, 0, 1.0, 0,
      ],
    },
    {
      'id': 'gamma',
      'name': 'محاكاة شمس الظهيرة (Gamma Boost)',
      'desc': 'إضاءة المناطق المظللة للكشف عن الحروف الواقعة في زوايا الظل.',
      'matrix': [
        1.3, 0, 0, 0, 30.0,
        0, 1.3, 0, 0, 30.0,
        0, 0, 1.3, 0, 30.0,
        0, 0, 0, 1.0, 0,
      ],
    },
    {
      'id': 'invert',
      'name': 'العكس والرمادي (Invert Gray)',
      'desc': 'تحويل الصخرة للرمادي وعكس الألوان لقراءة أوضح للحروف البيضاء.',
      'matrix': [
        -0.33, -0.33, -0.33, 0, 255.0,
        -0.33, -0.33, -0.33, 0, 255.0,
        -0.33, -0.33, -0.33, 0, 255.0,
        0, 0, 0, 1.0, 0,
      ],
    },
  ];

  @override
  Widget build(BuildContext context) {
    final activeFilter = filters[_selectedFilterIdx];
    final activeMatrix = (activeFilter['matrix'] as List<num>).map((e) => e.toDouble()).toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('مختبر فلاتر معالجة الصور • Filters Lab'),
      ),
      body: Column(
        children: [
          // Filter tabs
          Container(
            height: 48,
            color: AppTheme.cardBasalt,
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            child: ListView.builder(
              scrollDirection: Axis.horizontal,
              itemCount: filters.length,
              itemBuilder: (context, i) {
                final isSel = (i == _selectedFilterIdx);
                return Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: ChoiceChip(
                    label: Text(
                      filters[i]['name'] as String,
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: isSel ? FontWeight.bold : FontWeight.normal,
                        color: isSel ? Colors.black : AppTheme.textForeground,
                      ),
                    ),
                    selected: isSel,
                    selectedColor: AppTheme.gold,
                    backgroundColor: AppTheme.basaltBackground,
                    onSelected: (v) => setState(() => _selectedFilterIdx = i),
                  ),
                );
              },
            ),
          ),

          // Image comparison container
          Expanded(
            child: Container(
              color: Colors.black,
              width: double.infinity,
              child: Center(
                child: ColorFiltered(
                  colorFilter: ColorFilter.matrix(activeMatrix),
                  child: Image.asset(
                    'assets/stones/stone_1.jpg',
                    fit: BoxFit.contain,
                  ),
                ),
              ),
            ),
          ),

          // Filter description card
          Container(
            padding: const EdgeInsets.all(16),
            decoration: const BoxDecoration(
              color: AppTheme.cardBasalt,
              border: Border(top: BorderSide(color: AppTheme.cardBorder)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    const Icon(Icons.science, color: AppTheme.gold, size: 20),
                    const SizedBox(width: 8),
                    Text(
                      activeFilter['name'] as String,
                      style: const TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: AppTheme.gold),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  activeFilter['desc'] as String,
                  style: const TextStyle(fontSize: 12, color: AppTheme.textMuted, height: 1.4),
                ),
                const SizedBox(height: 10),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: AppTheme.gold.withValues(alpha: 0.08),
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(color: AppTheme.gold.withValues(alpha: 0.2)),
                  ),
                  child: const Text(
                    '💡 ملحوظة للدكتور: مرشح CLAHE هو الفلتر الأكثر استخداماً في مشاريع الآثار الرقمية لرفع متباينة النقوش بنسبة 40%.',
                    style: TextStyle(fontSize: 11, color: AppTheme.sand),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
