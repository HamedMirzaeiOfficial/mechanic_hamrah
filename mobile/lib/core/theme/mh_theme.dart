import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

class MhFonts {
  static const family = 'Shabnam';
}

class MhColors {
  static const primary = Color(0xFF1A56DB);
  static const primaryDark = Color(0xFF1341B0);
  static const primaryLight = Color(0xFF3B82F6);
  static const accent = Color(0xFFF59E0B);
  static const accentLight = Color(0xFFFBBF24);
  static const dark = Color(0xFF0F172A);
  static const text = Color(0xFF475569);
  static const textLight = Color(0xFF94A3B8);
  static const textMuted = textLight;
  static const background = Color(0xFFF8FAFC);
  static const surface = Color(0xFFFFFFFF);
  static const border = Color(0xFFE2E8F0);
  static const danger = Color(0xFFEF4444);
  static const success = Color(0xFF10B981);
  static const purple = Color(0xFF8B5CF6);
  static const teal = Color(0xFF14B8A6);
}

class MhRadii {
  static const sm = 10.0;
  static const md = 14.0;
  static const lg = 18.0;
  static const xl = 24.0;
}

class MhShadows {
  static List<BoxShadow> get soft => [
        BoxShadow(
          color: MhColors.dark.withValues(alpha: 0.05),
          blurRadius: 20,
          offset: const Offset(0, 8),
        ),
      ];

  static List<BoxShadow> get card => [
        BoxShadow(
          color: MhColors.dark.withValues(alpha: 0.07),
          blurRadius: 28,
          offset: const Offset(0, 12),
        ),
      ];

  static List<BoxShadow> get elevated => [
        BoxShadow(
          color: MhColors.primary.withValues(alpha: 0.22),
          blurRadius: 24,
          offset: const Offset(0, 10),
        ),
      ];
}

class MhText {
  static const display = TextStyle(
    fontFamily: MhFonts.family,
    fontSize: 28,
    fontWeight: FontWeight.w800,
    color: MhColors.dark,
    height: 1.35,
    letterSpacing: -0.3,
  );

  static const h1 = TextStyle(
    fontFamily: MhFonts.family,
    fontSize: 24,
    fontWeight: FontWeight.w800,
    color: MhColors.dark,
    height: 1.35,
  );

  static const h2 = TextStyle(
    fontFamily: MhFonts.family,
    fontSize: 18,
    fontWeight: FontWeight.w700,
    color: MhColors.dark,
    height: 1.4,
  );

  static const body = TextStyle(
    fontFamily: MhFonts.family,
    fontSize: 15,
    fontWeight: FontWeight.w400,
    color: MhColors.text,
    height: 1.75,
  );

  static const caption = TextStyle(
    fontFamily: MhFonts.family,
    fontSize: 13,
    fontWeight: FontWeight.w500,
    color: MhColors.textLight,
    height: 1.5,
  );

  static const label = TextStyle(
    fontFamily: MhFonts.family,
    fontSize: 14,
    fontWeight: FontWeight.w600,
    color: MhColors.dark,
  );
}

class MhTheme {
  static ThemeData light() {
    const radius = BorderRadius.all(Radius.circular(MhRadii.md));
    final baseText = ThemeData.light().textTheme.apply(
          fontFamily: MhFonts.family,
          bodyColor: MhColors.text,
          displayColor: MhColors.dark,
        );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      fontFamily: MhFonts.family,
      textTheme: baseText,
      primaryTextTheme: baseText,
      scaffoldBackgroundColor: MhColors.background,
      colorScheme: ColorScheme.fromSeed(
        seedColor: MhColors.primary,
        primary: MhColors.primary,
        surface: MhColors.surface,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: Colors.transparent,
        foregroundColor: MhColors.dark,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        systemOverlayStyle: SystemUiOverlayStyle.dark,
        titleTextStyle: TextStyle(
          fontFamily: MhFonts.family,
          fontSize: 18,
          fontWeight: FontWeight.w700,
          color: MhColors.dark,
        ),
      ),
      cardTheme: CardThemeData(
        color: MhColors.surface,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(MhRadii.lg),
          side: const BorderSide(color: MhColors.border),
        ),
        margin: EdgeInsets.zero,
      ),
      dividerTheme: const DividerThemeData(color: MhColors.border, thickness: 1),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: MhColors.surface,
        indicatorColor: MhColors.primary.withValues(alpha: 0.12),
        elevation: 0,
        height: 68,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return TextStyle(
            fontFamily: MhFonts.family,
            fontSize: 12,
            fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
            color: selected ? MhColors.primary : MhColors.textLight,
          );
        }),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: const Color(0xFFF8FAFC),
        hintStyle: MhText.caption,
        labelStyle: MhText.label,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
        border: OutlineInputBorder(borderRadius: radius, borderSide: const BorderSide(color: MhColors.border)),
        enabledBorder: OutlineInputBorder(borderRadius: radius, borderSide: const BorderSide(color: MhColors.border)),
        focusedBorder: OutlineInputBorder(
          borderRadius: radius,
          borderSide: const BorderSide(color: MhColors.primary, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: radius,
          borderSide: const BorderSide(color: MhColors.danger),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: radius,
          borderSide: const BorderSide(color: MhColors.danger, width: 1.5),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: MhColors.primary,
          foregroundColor: Colors.white,
          elevation: 0,
          minimumSize: const Size.fromHeight(52),
          padding: const EdgeInsets.symmetric(horizontal: 20),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(MhRadii.md)),
          textStyle: const TextStyle(fontFamily: MhFonts.family, fontWeight: FontWeight.w700, fontSize: 15),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: MhColors.primary,
          minimumSize: const Size.fromHeight(48),
          side: const BorderSide(color: MhColors.border),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(MhRadii.md)),
          textStyle: const TextStyle(fontFamily: MhFonts.family, fontWeight: FontWeight.w700, fontSize: 14),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: MhColors.primary,
          textStyle: const TextStyle(fontFamily: MhFonts.family, fontWeight: FontWeight.w600),
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(MhRadii.md)),
      ),
    );
  }
}
