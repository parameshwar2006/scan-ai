import 'package:flutter/material.dart';

class AppTheme {
  static const Color forestGreen = Color(0xFF1B5E20);
  static const Color leafGreen = Color(0xFF2E7D32);
  static const Color lightGreen = Color(0xFF81C784);
  static const Color mintSurface = Color(0xFFE8F5E9);
  static const Color creamBg = Color(0xFFF8FAF5);

  static const Color statusGreen = Color(0xFF2E7D32);
  static const Color statusOrange = Color(0xFFEF6C00);
  static const Color statusRed = Color(0xFFC62828);
  static const Color statusGrey = Color(0xFF616161);

  static ThemeData lightTheme() {
    final scheme = ColorScheme.fromSeed(
      seedColor: forestGreen,
      primary: forestGreen,
      secondary: lightGreen,
      surface: Colors.white,
      brightness: Brightness.light,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: creamBg,
      appBarTheme: const AppBarTheme(
        backgroundColor: creamBg,
        foregroundColor: forestGreen,
        elevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardTheme(
        color: Colors.white,
        elevation: 1,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: forestGreen,
          foregroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        ),
      ),
    );
  }

  static ThemeData darkTheme() {
    final scheme = ColorScheme.fromSeed(
      seedColor: lightGreen,
      primary: lightGreen,
      secondary: leafGreen,
      brightness: Brightness.dark,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: const Color(0xFF0F1711),
      cardTheme: CardTheme(
        color: const Color(0xFF18241B),
        elevation: 1,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
      ),
    );
  }

  static Color healthColor(String status) {
    switch (status.toUpperCase()) {
      case 'GREEN':
        return statusGreen;
      case 'ORANGE':
        return statusOrange;
      case 'RED':
        return statusRed;
      default:
        return statusGrey;
    }
  }

  static IconData healthIcon(String status) {
    switch (status.toUpperCase()) {
      case 'GREEN':
        return Icons.check_circle_rounded;
      case 'ORANGE':
        return Icons.warning_amber_rounded;
      case 'RED':
        return Icons.error_rounded;
      default:
        return Icons.help_outline_rounded;
    }
  }
}
