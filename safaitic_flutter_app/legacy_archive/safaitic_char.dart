class SafaiticChar {
  final int classId;
  final String glyphName;
  final String arabicLetter;
  final String unicode;
  final String charGlyph;
  final String phoneticName;
  final String description;

  const SafaiticChar({
    required this.classId,
    required this.glyphName,
    required this.arabicLetter,
    required this.unicode,
    required this.charGlyph,
    required this.phoneticName,
    required this.description,
  });

  factory SafaiticChar.fromJson(Map<String, dynamic> json) {
    return SafaiticChar(
      classId: json['class_id'] as int,
      glyphName: json['glyph_name'] as String,
      arabicLetter: json['arabic_letter'] as String? ?? '؟',
      unicode: json['unicode'] as String? ?? '',
      charGlyph: json['char'] as String? ?? '',
      phoneticName: json['phonetic'] as String? ?? json['glyph_name'] as String,
      description: json['desc'] as String? ?? '',
    );
  }
}
