import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// One English type system (Inter).
class AppText {
  static TextStyle _base(
    Color color, {
    double size = 15,
    FontWeight weight = FontWeight.w400,
    double height = 1.35,
    double letterSpacing = 0,
  }) {
    return GoogleFonts.inter(
      color: color,
      fontSize: size,
      fontWeight: weight,
      height: height,
      letterSpacing: letterSpacing,
    );
  }

  static TextStyle h1(Color c) => _base(c, size: 28, weight: FontWeight.w700, height: 1.2);
  static TextStyle h2(Color c) => _base(c, size: 22, weight: FontWeight.w600, height: 1.25);
  static TextStyle h3(Color c) => _base(c, size: 18, weight: FontWeight.w600, height: 1.3);
  static TextStyle body(Color c) => _base(c, size: 16, height: 1.45);
  static TextStyle bodyMedium(Color c) => _base(c, size: 15, weight: FontWeight.w500, height: 1.4);
  static TextStyle small(Color c) => _base(c, size: 13, height: 1.4);
  static TextStyle button(Color c) => _base(c, size: 16, weight: FontWeight.w600, letterSpacing: 0.2);

  /// English only: no script fallback needed. Kept so existing callers still compile.
  static TextStyle withScriptFallback(TextStyle style, String locale) => style;
}
