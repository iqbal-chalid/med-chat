import 'package:shared_preferences/shared_preferences.dart';

class PreferencesService {
  PreferencesService(this._preferences);

  final SharedPreferences _preferences;

  // Theme preference
  String get themeMode => _preferences.getString('theme_mode') ?? 'system';

  Future<bool> setThemeMode(String value) {
    return _preferences.setString('theme_mode', value);
  }

  // Onboarding
  bool get onboardingCompleted =>
      _preferences.getBool('onboarding_completed') ?? false;

  Future<bool> setOnboardingCompleted(bool value) {
    return _preferences.setBool('onboarding_completed', value);
  }

  // Language preference
  static const defaultLanguageCode = 'id';

  String get languageCode =>
      _preferences.getString('language_code') ?? defaultLanguageCode;

  bool get hasLanguagePreference => _preferences.containsKey('language_code');

  Future<bool> setLanguageCode(String value) {
    return _preferences.setString('language_code', value);
  }

  // Clear all preferences
  Future<bool> clear() {
    return _preferences.clear();
  }
}
