import 'package:flutter/material.dart';

/// Archeological and Technical Color Palette for Safaitic OCR
class AppTheme {
  // Brand Archeological Colors
  static const Color background = Color(0xFFF8F6F1); // Calm stone parchment
  static const Color primaryDark = Color(0xFF1B3346); // Ancient slate / Obsidian
  static const Color primaryLight = Color(0xFF2B4D68); // Secondary stone blue
  static const Color accentGold = Color(0xFFC5A880); // Inscription bronze / Desert gold
  static const Color accentGoldLight = Color(0xFFEBDDC9); // Soft gold tint
  static const Color surfaceCard = Color(0xFFFFFFFF); // Clean card background
  static const Color borderStone = Color(0xFFE8E2D8); // Gentle border
  static const Color textDark = Color(0xFF1E293B); // High-contrast slate
  static const Color textMuted = Color(0xFF64748B); // Soft secondary text
  static const Color errorRed = Color(0xFFD9534F);
  static const Color successGreen = Color(0xFF388E3C);

  static ThemeData get lightTheme {
    return ThemeData(
      useMaterial3: true,
      scaffoldBackgroundColor: background,
      primaryColor: primaryDark,
      colorScheme: ColorScheme.fromSeed(
        seedColor: primaryDark,
        primary: primaryDark,
        secondary: accentGold,
        surface: surfaceCard,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: background,
        elevation: 0,
        centerTitle: true,
        iconTheme: IconThemeData(color: primaryDark),
        titleTextStyle: TextStyle(
          color: primaryDark,
          fontSize: 18,
          fontWeight: FontWeight.bold,
          letterSpacing: 0.3,
        ),
      ),
      cardTheme: CardThemeData(
        color: surfaceCard,
        elevation: 1.5,
        shadowColor: Colors.black.withValues(alpha: 0.04),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: borderStone, width: 1.0),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: primaryDark,
          foregroundColor: Colors.white,
          elevation: 2,
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          textStyle: const TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.bold,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: primaryDark,
          side: const BorderSide(color: primaryDark, width: 1.2),
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          textStyle: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.bold,
          ),
        ),
      ),
      dividerTheme: const DividerThemeData(
        color: borderStone,
        thickness: 1,
        space: 20,
      ),
    );
  }
}
