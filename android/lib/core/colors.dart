import 'package:flutter/material.dart';

/// One accent colour, calm neutrals, two themes.
class AppColors extends ThemeExtension<AppColors> {
  final Color background;
  final Color surface;
  final Color surfaceAlt;
  final Color border;
  final Color text;
  final Color textMuted;
  final Color accent;
  final Color onAccent;
  final Color warning;
  final Color danger;
  final Color success;

  const AppColors({
    required this.background,
    required this.surface,
    required this.surfaceAlt,
    required this.border,
    required this.text,
    required this.textMuted,
    required this.accent,
    required this.onAccent,
    required this.warning,
    required this.danger,
    required this.success,
  });

  static const light = AppColors(
    background: Color(0xFFFAFAFA),
    surface: Color(0xFFFFFFFF),
    surfaceAlt: Color(0xFFF1F3F5),
    border: Color(0xFFE5E7EB),
    text: Color(0xFF111827),
    textMuted: Color(0xFF6B7280),
    accent: Color(0xFF0F766E),        // deep teal
    onAccent: Color(0xFFFFFFFF),
    warning: Color(0xFFB45309),
    danger: Color(0xFFB91C1C),
    success: Color(0xFF15803D),
  );

  static const dark = AppColors(
    background: Color(0xFF0B0F14),
    surface: Color(0xFF141A21),
    surfaceAlt: Color(0xFF1C2530),
    border: Color(0xFF2A3441),
    text: Color(0xFFF1F5F9),
    textMuted: Color(0xFF94A3B8),
    accent: Color(0xFF2DD4BF),        // teal, brighter in dark
    onAccent: Color(0xFF042F2E),
    warning: Color(0xFFF59E0B),
    danger: Color(0xFFF87171),
    success: Color(0xFF4ADE80),
  );

  static AppColors of(BuildContext context) {
    final ext = Theme.of(context).extension<AppColors>();
    return ext ?? light;
  }

  @override
  AppColors copyWith({
    Color? background,
    Color? surface,
    Color? surfaceAlt,
    Color? border,
    Color? text,
    Color? textMuted,
    Color? accent,
    Color? onAccent,
    Color? warning,
    Color? danger,
    Color? success,
  }) {
    return AppColors(
      background: background ?? this.background,
      surface: surface ?? this.surface,
      surfaceAlt: surfaceAlt ?? this.surfaceAlt,
      border: border ?? this.border,
      text: text ?? this.text,
      textMuted: textMuted ?? this.textMuted,
      accent: accent ?? this.accent,
      onAccent: onAccent ?? this.onAccent,
      warning: warning ?? this.warning,
      danger: danger ?? this.danger,
      success: success ?? this.success,
    );
  }

  @override
  AppColors lerp(ThemeExtension<AppColors>? other, double t) {
    if (other is! AppColors) return this;
    return AppColors(
      background: Color.lerp(background, other.background, t)!,
      surface: Color.lerp(surface, other.surface, t)!,
      surfaceAlt: Color.lerp(surfaceAlt, other.surfaceAlt, t)!,
      border: Color.lerp(border, other.border, t)!,
      text: Color.lerp(text, other.text, t)!,
      textMuted: Color.lerp(textMuted, other.textMuted, t)!,
      accent: Color.lerp(accent, other.accent, t)!,
      onAccent: Color.lerp(onAccent, other.onAccent, t)!,
      warning: Color.lerp(warning, other.warning, t)!,
      danger: Color.lerp(danger, other.danger, t)!,
      success: Color.lerp(success, other.success, t)!,
    );
  }
}
