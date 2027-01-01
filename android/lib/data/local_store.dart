import 'package:shared_preferences/shared_preferences.dart';

/// Simple persisted preferences: locale, theme, voice engine, onboarding flag.
class LocalStore {
  static const _kLocale = 'locale';
  static const _kTheme = 'theme';
  static const _kVoiceEngine = 'voice_engine';
  static const _kDisclaimer = 'disclaimer_accepted';
  static const _kProactive = 'proactive_enabled';

  Future<SharedPreferences> get _prefs => SharedPreferences.getInstance();

  /// The app is English only; any previously saved language is ignored.
  Future<String> locale() async => 'en';
  Future<void> setLocale(String v) async => (await _prefs).setString(_kLocale, v);

  Future<String> theme() async => (await _prefs).getString(_kTheme) ?? 'system';
  Future<void> setTheme(String v) async => (await _prefs).setString(_kTheme, v);

  Future<String> voiceEngine() async => (await _prefs).getString(_kVoiceEngine) ?? 'phone';
  Future<void> setVoiceEngine(String v) async => (await _prefs).setString(_kVoiceEngine, v);

  Future<bool> disclaimerAccepted() async => (await _prefs).getBool(_kDisclaimer) ?? false;
  Future<void> setDisclaimerAccepted(bool v) async => (await _prefs).setBool(_kDisclaimer, v);

  Future<bool> proactiveEnabled() async => (await _prefs).getBool(_kProactive) ?? true;
  Future<void> setProactiveEnabled(bool v) async => (await _prefs).setBool(_kProactive, v);
}
