import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../services/image_service.dart';
import '../theme/app_theme.dart';
import '../widgets/app_drawer.dart';
import '../widgets/image_picker_card.dart';
import 'processing_screen.dart';

/// Full OCR Scanner Screen for rock inscriptions
class ScannerScreen extends StatefulWidget {
  const ScannerScreen({super.key});

  @override
  State<ScannerScreen> createState() => _ScannerScreenState();
}

class _ScannerScreenState extends State<ScannerScreen> {
  Uint8List? _selectedImageBytes;
  int _selectedSampleIndex = -1;

  final List<String> _sampleAssets = [
    'assets/stones/stone_1.jpg',
    'assets/stones/stone_2.jpg',
    'assets/stones/stone_3.jpg',
    'assets/stones/stone_4.jpg',
  ];

  @override
  void initState() {
    super.initState();
    // Default load first sample stone for instant testing
    _loadSample(0);
  }

  Future<void> _loadSample(int index) async {
    try {
      final byteData = await rootBundle.load(_sampleAssets[index]);
      setState(() {
        _selectedImageBytes = byteData.buffer.asUint8List();
        _selectedSampleIndex = index;
      });
    } catch (e) {
      debugPrint('[ScannerScreen] Error loading sample stone $index: $e');
    }
  }

  Future<void> _onCameraPick() async {
    final xfile = await ImageService.instance.pickFromCamera();
    if (xfile != null) {
      final bytes = await xfile.readAsBytes();
      if (ImageService.instance.validateImage(bytes)) {
        setState(() {
          _selectedImageBytes = bytes;
          _selectedSampleIndex = -1;
        });
      }
    }
  }

  Future<void> _onGalleryPick() async {
    final xfile = await ImageService.instance.pickFromGallery();
    if (xfile != null) {
      final bytes = await xfile.readAsBytes();
      if (ImageService.instance.validateImage(bytes)) {
        setState(() {
          _selectedImageBytes = bytes;
          _selectedSampleIndex = -1;
        });
      }
    }
  }

  void _onExtractText() {
    if (_selectedImageBytes == null) return;

    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => ProcessingScreen(
          imageBytes: _selectedImageBytes!,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: const Text('فحص النقوش (OCR Scanner)'),
        backgroundColor: AppTheme.background,
      ),
      drawer: const AppDrawer(currentRoute: '/scanner'),
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Sample Stones Row (Balanced selector)
            Card(
              elevation: 1,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
              color: Colors.white,
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'عينات صخور ونقوش أثرية سريعة:',
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.primaryDark,
                          ),
                        ),
                        Text(
                          'اضغط للتجربة',
                          style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Row(
                      children: List.generate(4, (i) {
                        final isSelected = _selectedSampleIndex == i;
                        return Expanded(
                          child: Padding(
                            padding: EdgeInsets.only(right: i < 3 ? 8 : 0),
                            child: ChoiceChip(
                              label: Center(
                                child: Text('صخرة ${i + 1}'),
                              ),
                              selected: isSelected,
                              selectedColor: AppTheme.primaryDark,
                              labelStyle: TextStyle(
                                color: isSelected ? Colors.white : AppTheme.primaryDark,
                                fontSize: 12,
                                fontWeight: FontWeight.bold,
                              ),
                              backgroundColor: AppTheme.background,
                              onSelected: (_) => _loadSample(i),
                            ),
                          ),
                        );
                      }),
                    ),
                  ],
                ),
              ),
            ),

            const SizedBox(height: 16),

            // Main Image Picker & Extract Card
            ImagePickerCard(
              imageBytes: _selectedImageBytes,
              onCameraTap: _onCameraPick,
              onGalleryTap: _onGalleryPick,
              onExtractTap: _onExtractText,
            ),

            const SizedBox(height: 16),

            // Academic On-Device AI Features Strip
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppTheme.borderStone),
              ),
              child: Column(
                children: [
                  _buildFeatureItem(
                    Icons.offline_bolt,
                    'معالجة محلية 100% On-Device',
                    'استدلال الذكاء الاصطناعي يتم داخل معالج هاتفك دون أي خادم خارجي.',
                  ),
                  const Divider(),
                  _buildFeatureItem(
                    Icons.aspect_ratio,
                    'حفظ أبعاد النقوش البصرية (Safe Preprocessing)',
                    'خوارزمية Letterboxing تمنع تشوه الحروف المنحوتة وتضمن أعلى دقة كشف.',
                  ),
                  const Divider(),
                  _buildFeatureItem(
                    Icons.auto_stories,
                    'تفكيك الكلمات والنسب النحوي',
                    'ترتيب الحروف من اليمين إلى اليسار (RTL) واستخراج أسماء القبائل والترجمة.',
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildFeatureItem(IconData icon, String title, String desc) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 20, color: AppTheme.accentGold),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: AppTheme.primaryDark),
              ),
              const SizedBox(height: 2),
              Text(
                desc,
                style: const TextStyle(fontSize: 11, color: AppTheme.textMuted, height: 1.4),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
