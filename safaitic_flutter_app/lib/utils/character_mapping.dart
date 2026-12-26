import 'dart:convert';
import 'package:flutter/services.dart';
import '../models/character.dart';

/// Centralized Character Mapping engine loaded from assets/config/characters.json
class CharacterMapping {
  static final CharacterMapping instance = CharacterMapping._();
  CharacterMapping._();

  final Map<int, Character> _byClassId = {};
  bool _isLoaded = false;
  double _confidenceThreshold = 0.45;
  int _inputSize = 640;

  bool get isLoaded => _isLoaded;
  double get defaultConfidenceThreshold => _confidenceThreshold;
  int get defaultInputSize => _inputSize;

  Future<void> initialize() async {
    if (_isLoaded) return;
    try {
      final jsonStr = await rootBundle.loadString('assets/config/characters.json');
      final data = json.decode(jsonStr) as Map<String, dynamic>;

      _confidenceThreshold = (data['confidence_threshold'] as num?)?.toDouble() ?? 0.45;
      _inputSize = data['input_size'] as int? ?? 640;

      final charList = data['characters'] as List<dynamic>? ?? [];
      _byClassId.clear();
      for (final item in charList) {
        final c = Character.fromJson(item as Map<String, dynamic>);
        _byClassId[c.classId] = c;
      }
      _isLoaded = true;
    } catch (_) {
      // Fallback in-memory dictionary if bundle load is delayed
      _populateFallback();
      _isLoaded = true;
    }
  }

  Character? getCharacter(int classId) => _byClassId[classId];

  String getGlyph(int classId, {String position = 'isolated'}) {
    final c = _byClassId[classId];
    if (c == null) return '';
    return c.getForm(position);
  }

  String getArabic(int classId) {
    return _byClassId[classId]?.arabicLetter ?? '';
  }

  String getTransliteration(int classId) {
    return _byClassId[classId]?.transliteration ?? '';
  }

  /// Contextual position detection inside a word: isolated, initial, medial, final
  String getContextualPosition(int index, int wordLength) {
    if (wordLength <= 1) return 'isolated';
    if (index == 0) return 'initial';
    if (index == wordLength - 1) return 'final';
    return 'medial';
  }

  void _populateFallback() {
    final names = ['alif', 'ba', 'gim', 'dal', 'dhal', 'ha', 'waw', 'zayn', 'hha', 'tta', 'ya', 'kaf', 'lam', 'mim', 'nun', 'sin', 'ayn', 'fa', 'sad', 'qaf', 'ra', 'shin', 'ta', 'tha', 'kha', 'dhad', 'za', 'ghayn'];
    final ar = ['ا', 'ب', 'ج', 'د', 'ذ', 'هـ', 'و', 'ز', 'ح', 'ط', 'ي', 'ك', 'ل', 'م', 'ن', 'س', 'ع', 'ف', 'ص', 'ق', 'ر', 'ش', 'ت', 'ث', 'خ', 'ض', 'ظ', 'غ'];
    for (int i = 0; i < names.length; i++) {
      _byClassId[i] = Character(
        classId: i,
        glyphName: names[i],
        arabicLetter: ar[i],
        transliteration: names[i],
        unicode: 'U+10A',
        glyphChar: String.fromCharCode(0x10A80 + i),
      );
    }
  }
}
