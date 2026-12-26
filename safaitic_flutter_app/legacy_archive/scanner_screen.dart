import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import '../theme/app_theme.dart';
import '../models/detected_box.dart';
import '../models/safaitic_word.dart';
import '../services/safaitic_data_service.dart';
import '../widgets/bounding_box_painter.dart';

class ScannerScreen extends StatefulWidget {
  const ScannerScreen({super.key});

  @override
  State<ScannerScreen> createState() => _ScannerScreenState();
}

class _ScannerScreenState extends State<ScannerScreen> {
  final ImagePicker _picker = ImagePicker();
  final SafaiticDataService _dataService = SafaiticDataService.instance;

  File? _selectedImageFile;
  Uint8List? _uploadedImageBytes;
  String? _selectedAssetPath;
  int _selectedSampleIndex = 0;

  double _currentImageWidth = 640.0;
  double _currentImageHeight = 480.0;

  bool _isProcessing = false;
  bool _showBoxes = true;
  String _modelSourceLabel = 'محرك الذكاء الاصطناعي المحلي';

  List<DetectedBox> _detectedBoxes = [];
  List<SafaiticWord> _extractedWords = [];
  String _fullSafaiticText = '';
  String _fullArabicText = '';
  String _fullTransliteration = '';

  @override
  void initState() {
    super.initState();
    _loadSampleStone(0);
  }

  void _loadSampleStone(int index) {
    setState(() {
      _selectedImageFile = null;
      _uploadedImageBytes = null;
      _selectedSampleIndex = index;
      _selectedAssetPath = 'assets/stones/stone_${index + 1}.jpg';
      _isProcessing = true;
    });

    Future.delayed(const Duration(milliseconds: 150), () {
      final stoneData = _dataService.getSampleStoneData(index);
      final boxes = stoneData['boxes'] as List<DetectedBox>;
      final words = _dataService.segmentWords(boxes);

      setState(() {
        _detectedBoxes = boxes;
        _extractedWords = words;
        _fullSafaiticText = _dataService.buildFullSafaiticText(words);
        _fullArabicText = _dataService.buildFullArabicText(words);
        _fullTransliteration = _dataService.buildFullTransliteration(words);
        _currentImageWidth = stoneData['width'] as double;
        _currentImageHeight = stoneData['height'] as double;
        _modelSourceLabel = stoneData['title'] as String;
        _isProcessing = false;
      });
    });
  }

  Future<void> _pickImage(ImageSource source) async {
    try {
      final XFile? picked = await _picker.pickImage(source: source);
      if (picked != null) {
        final bytes = await picked.readAsBytes();
        
        // Decode image width/height in memory
        final decodedImage = await decodeImageFromList(bytes);

        setState(() {
          _selectedAssetPath = null;
          _selectedImageFile = kIsWeb ? null : File(picked.path);
          _uploadedImageBytes = bytes;
          _currentImageWidth = decodedImage.width.toDouble();
          _currentImageHeight = decodedImage.height.toDouble();
          _isProcessing = true;
        });

        // Run real dynamic inference
        final res = await _dataService.detectImageOnlineOrLocal(bytes);
        if (!mounted) return;

        setState(() {
          _detectedBoxes = res['boxes'] as List<DetectedBox>;
          _extractedWords = res['words'] as List<SafaiticWord>;
          _fullSafaiticText = res['safaiticText'] as String;
          _fullArabicText = res['arabicText'] as String;
          _fullTransliteration = res['transliteration'] as String;
          final fromLive = res['fromLiveModel'] as bool? ?? false;
          _modelSourceLabel = fromLive 
              ? '✨ نموذج Super Hybrid Champion (دقة 92.6%)' 
              : 'استدلال محلي ديناميكي مدمج';
          _isProcessing = false;
        });

        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: AppTheme.darkNavy,
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
            content: Text('تم استخراج ${_detectedBoxes.length} حرفاً من الصورة بدقة!'),
            duration: const Duration(seconds: 2),
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('تعذر فحص الصورة: $e')),
      );
      setState(() => _isProcessing = false);
    }
  }

  void _copyToClipboard(String text, String label) {
    if (text.isEmpty) return;
    Clipboard.setData(ClipboardData(text: text));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        backgroundColor: AppTheme.darkNavy,
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        content: Text('تم نسخ $label بنجاح إلى الحافظة!'),
        duration: const Duration(seconds: 2),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.desertSand,
      appBar: AppBar(
        title: Text(
          'فحص واستخراج النقوش الصفائية',
          style: AppTheme.headingSerif(fontSize: 20),
        ),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios, color: AppTheme.darkNavy),
          onPressed: () => Navigator.pop(context),
        ),
        actions: [
          IconButton(
            icon: Icon(_showBoxes ? Icons.visibility : Icons.visibility_off, color: AppTheme.darkNavy),
            tooltip: _showBoxes ? 'إخفاء المربعات' : 'إظهار المربعات',
            onPressed: () => setState(() => _showBoxes = !_showBoxes),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [

            // ──────────────────────────────────────────────────
            // 1. مكان لرفع الصور وعرضها (Image Upload & Display)
            // ──────────────────────────────────────────────────
            _buildImageUploadAndDisplaySection(),
            const SizedBox(height: 24),

            // ──────────────────────────────────────────────────
            // 2. النص المستخرج بالخط الصفائي (Safaitic Font Text)
            // ──────────────────────────────────────────────────
            _buildExtractedSafaiticTextSection(),
            const SizedBox(height: 24),

            // ──────────────────────────────────────────────────
            // 3. الكلمات المستخرجة (Extracted Words Breakdown)
            // ──────────────────────────────────────────────────
            _buildExtractedWordsSection(),
            const SizedBox(height: 24),

            // ──────────────────────────────────────────────────
            // 4. الصوتيات (Phonetics / Transliteration)
            // ──────────────────────────────────────────────────
            _buildPhoneticsSection(),
            const SizedBox(height: 36),
          ],
        ),
      ),
    );
  }

  // ──────────────────────────────────────────────────────────
  // SECTION 1: مكان لرفع الصور وعرضها
  // ──────────────────────────────────────────────────────────
  Widget _buildImageUploadAndDisplaySection() {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: AppTheme.cardWhite,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.cardBorder, width: 1),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                '📷 1. صورة النقش الصخري والمعاينة:',
                style: AppTheme.headingSerif(fontSize: 18),
              ),
              Row(
                children: [
                  TextButton.icon(
                    onPressed: () => _pickImage(ImageSource.gallery),
                    icon: const Icon(Icons.photo_library, size: 18, color: AppTheme.darkNavy),
                    label: const Text('المعرض', style: TextStyle(color: AppTheme.darkNavy, fontWeight: FontWeight.bold)),
                  ),
                  TextButton.icon(
                    onPressed: () => _pickImage(ImageSource.camera),
                    icon: const Icon(Icons.camera_alt, size: 18, color: AppTheme.darkNavy),
                    label: const Text('الكاميرا', style: TextStyle(color: AppTheme.darkNavy, fontWeight: FontWeight.bold)),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 10),

          // Preset Quick Stones Chips
          Wrap(
            spacing: 8,
            runSpacing: 6,
            children: List.generate(4, (idx) {
              final isSelected = _selectedSampleIndex == idx && _uploadedImageBytes == null;
              return ChoiceChip(
                label: Text('صخرة AAEK-${idx + 1}'),
                selected: isSelected,
                selectedColor: AppTheme.darkNavy,
                backgroundColor: AppTheme.pillGrey,
                labelStyle: TextStyle(
                  color: isSelected ? Colors.white : AppTheme.darkNavy,
                  fontWeight: FontWeight.w600,
                  fontSize: 12,
                ),
                onSelected: (sel) {
                  if (sel) _loadSampleStone(idx);
                },
              );
            }),
          ),
          const SizedBox(height: 14),

          // Image Display Box with Bounding Box Overlay exactly aligned
          Container(
            height: 280,
            decoration: BoxDecoration(
              color: Colors.black.withValues(alpha: 0.04),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.cardBorder),
            ),
            clipBehavior: Clip.antiAlias,
            child: Stack(
              fit: StackFit.expand,
              children: [
                if (_uploadedImageBytes != null)
                  Image.memory(_uploadedImageBytes!, fit: BoxFit.contain)
                else if (_selectedImageFile != null)
                  Image.file(_selectedImageFile!, fit: BoxFit.contain)
                else if (_selectedAssetPath != null)
                  Image.asset(_selectedAssetPath!, fit: BoxFit.contain)
                else
                  const Center(child: Text('اختر صورة للبدء في الفحص')),

                // Mathematically-aligned bounding boxes overlay
                if (_showBoxes && _detectedBoxes.isNotEmpty && !_isProcessing)
                  CustomPaint(
                    painter: BoundingBoxPainter(
                      boxes: _detectedBoxes,
                      selectedBoxOrder: null,
                      showPath: true,
                      imageWidth: _currentImageWidth,
                      imageHeight: _currentImageHeight,
                    ),
                  ),

                if (_isProcessing)
                  Container(
                    color: Colors.black26,
                    child: const Center(
                      child: CircularProgressIndicator(color: AppTheme.darkNavy),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 8),

          // Detection summary badge
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'الحروف المكتشفة: ${_detectedBoxes.length} حرفاً • $_modelSourceLabel',
                style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: AppTheme.textBody),
              ),
              InkWell(
                onTap: () => setState(() => _showBoxes = !_showBoxes),
                child: Text(
                  _showBoxes ? '🟢 كشف المربعات مفعّل' : '⚪ إظهار الصورة بدون مربعات',
                  style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: AppTheme.darkNavy),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  // ──────────────────────────────────────────────────────────
  // SECTION 2: النص المستخرج بالخط الصفائي
  // ──────────────────────────────────────────────────────────
  Widget _buildExtractedSafaiticTextSection() {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: AppTheme.cardWhite,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.cardBorder, width: 1),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                '🪨 2. النص المستخرج بالخط الصفائي الرقمي:',
                style: AppTheme.headingSerif(fontSize: 18),
              ),
              IconButton(
                icon: const Icon(Icons.copy, size: 20, color: AppTheme.darkNavy),
                tooltip: 'نسخ الخط الصفائي',
                onPressed: () => _copyToClipboard(_fullSafaiticText, 'النص بالخط الصفائي'),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppTheme.desertSand,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.cardBorder),
            ),
            child: SelectableText(
              _fullSafaiticText.isEmpty ? 'في انتظار فحص الصورة...' : _fullSafaiticText,
              textAlign: TextAlign.center,
              style: AppTheme.safaiticText(
                fontSize: 34,
                color: AppTheme.darkNavy,
              ),
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'نص رقمي حقيقي 100% بخط Safaitic-Normal - محاذاة تلقائية مع مسافات طبيعية بين الكلمات.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
          ),
        ],
      ),
    );
  }

  // ──────────────────────────────────────────────────────────
  // SECTION 3: الكلمات المستخرجة
  // ──────────────────────────────────────────────────────────
  Widget _buildExtractedWordsSection() {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: AppTheme.cardWhite,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.cardBorder, width: 1),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                '🧩 3. الكلمات المستخرجة وبناء المعاني:',
                style: AppTheme.headingSerif(fontSize: 18),
              ),
              IconButton(
                icon: const Icon(Icons.copy, size: 20, color: AppTheme.darkNavy),
                tooltip: 'نسخ الكلمات',
                onPressed: () {
                  final txt = _extractedWords.map((w) => '${w.arabicText} (${w.meaning})').join(' • ');
                  _copyToClipboard(txt, 'الكلمات المستخرجة');
                },
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (_extractedWords.isEmpty)
            const Padding(
              padding: EdgeInsets.all(16.0),
              child: Center(child: Text('لم يتم استخراج كلمات بعد')),
            )
          else
            Wrap(
              spacing: 12,
              runSpacing: 12,
              children: _extractedWords.map((word) => _buildWordCard(word)).toList(),
            ),
        ],
      ),
    );
  }

  Widget _buildWordCard(SafaiticWord word) {
    return Container(
      width: 145,
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
      decoration: BoxDecoration(
        color: AppTheme.desertSand,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.cardBorder),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Text(
            word.safaiticUnicode,
            style: AppTheme.safaiticText(fontSize: 26, color: AppTheme.darkNavy),
          ),
          const SizedBox(height: 6),
          Text(
            word.arabicText,
            style: const TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.bold,
              color: AppTheme.darkNavy,
            ),
          ),
          const SizedBox(height: 6),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
            decoration: BoxDecoration(
              color: AppTheme.badgeYellowBg,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Text(
              word.categoryTag,
              style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: AppTheme.badgeYellowIcon),
            ),
          ),
          const SizedBox(height: 6),
          Text(
            word.meaning,
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 11, color: AppTheme.textBody),
          ),
        ],
      ),
    );
  }

  // ──────────────────────────────────────────────────────────
  // SECTION 4: الصوتيات
  // ──────────────────────────────────────────────────────────
  Widget _buildPhoneticsSection() {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: AppTheme.cardWhite,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.cardBorder, width: 1),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                '🔡 4. الصوتيات والنقحرة اللاتينية (Phonetics):',
                style: AppTheme.headingSerif(fontSize: 18),
              ),
              IconButton(
                icon: const Icon(Icons.copy, size: 20, color: AppTheme.darkNavy),
                tooltip: 'نسخ الصوتيات',
                onPressed: () => _copyToClipboard(_fullTransliteration, 'الصوتيات اللاتينية'),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
            decoration: BoxDecoration(
              color: AppTheme.desertSand,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.cardBorder),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SelectableText(
                  _fullTransliteration.isEmpty ? '—' : _fullTransliteration,
                  style: const TextStyle(
                    fontFamily: 'monospace',
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: AppTheme.darkNavy,
                    letterSpacing: 1.2,
                  ),
                ),
                const Divider(height: 16, color: AppTheme.cardBorder),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text('المعادل العربي المشكول:', style: TextStyle(fontSize: 12, color: AppTheme.textMuted)),
                    SelectableText(
                      _fullArabicText.isEmpty ? '—' : _fullArabicText,
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: AppTheme.darkNavy),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
