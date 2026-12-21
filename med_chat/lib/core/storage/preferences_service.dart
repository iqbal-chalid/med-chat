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

  // Last successfully authenticated username (never store passwords).
  String? get lastSuccessfulUsername => _preferences.getString('last_successful_username');
  Future<bool> setLastSuccessfulUsername(String value) => _preferences.setString('last_successful_username', value.trim());

  // Language preference
  static const defaultLanguageCode = 'id';

  String get languageCode =>
      _preferences.getString('language_code') ?? defaultLanguageCode;

  bool get hasLanguagePreference => _preferences.containsKey('language_code');

  Future<bool> setLanguageCode(String value) {
    return _preferences.setString('language_code', value);
  }

  // Speech recognition language is independent from the application language.
  // Until the user chooses one explicitly, it follows the login language.
  String get voiceLanguageCode =>
      _preferences.getString('voice_language_code') ?? languageCode;

  bool get hasVoiceLanguagePreference =>
      _preferences.containsKey('voice_language_code');

  Future<bool> setVoiceLanguageCode(String value) {
    return _preferences.setString('voice_language_code', value);
  }

  String? get developerApiBaseUrl => _preferences.getString('developer_api_base_url');
  Future<bool> setDeveloperApiBaseUrl(String value) => _preferences.setString('developer_api_base_url', value);
  Future<bool> clearDeveloperApiBaseUrl() => _preferences.remove('developer_api_base_url');

  // Clear all preferences
  Future<bool> clear() {
    return _preferences.clear();
  }
}
