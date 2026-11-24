import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:med_chat/core/storage/preferences_service.dart';

void main() {
  late PreferencesService service;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});

    final preferences = await SharedPreferences.getInstance();
    service = PreferencesService(preferences);
  });

  group('PreferencesService', () {
    test('should return default values when preferences are empty', () {
      expect(service.themeMode, 'system');
      expect(service.onboardingCompleted, false);
      expect(service.languageCode, 'en');
    });

    test('should save and retrieve theme mode', () async {
      await service.setThemeMode('dark');

      expect(service.themeMode, 'dark');
    });

    test('should save and retrieve onboarding status', () async {
      await service.setOnboardingCompleted(true);

      expect(service.onboardingCompleted, true);
    });

    test('should save and retrieve language code', () async {
      await service.setLanguageCode('id');

      expect(service.languageCode, 'id');
    });
  });
}
