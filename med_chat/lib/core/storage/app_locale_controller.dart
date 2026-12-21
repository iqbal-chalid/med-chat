import 'package:flutter/foundation.dart';
import 'preferences_service.dart';

class AppLocaleController extends ChangeNotifier {
  AppLocaleController(this.preferences) : _languageCode = preferences.languageCode;
  final PreferencesService preferences;
  String _languageCode;
  String get languageCode => _languageCode;
  bool get isIndonesian => _languageCode == 'id';

  Future<void> setLanguage(String code) async {
    if (!{'en', 'id'}.contains(code) || code == _languageCode) return;
    await preferences.setLanguageCode(code);
    _languageCode = code;
    notifyListeners();
  }
}
