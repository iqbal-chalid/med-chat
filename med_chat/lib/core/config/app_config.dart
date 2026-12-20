import 'package:flutter/foundation.dart';

enum AuthMode { demo, remote }

class AppConfig {
  static const authMode = AuthMode.demo;
  static const environment = String.fromEnvironment('APP_ENV', defaultValue: 'development');
  static const configuredApiBaseUrl = String.fromEnvironment('API_BASE_URL');
  static const isDevelopment = kDebugMode && environment == 'development';

  static String get defaultApiBaseUrl {
    if (configuredApiBaseUrl.isNotEmpty) return configuredApiBaseUrl;
    if (kIsWeb) return 'http://127.0.0.1:8000';
    if (defaultTargetPlatform == TargetPlatform.android) return 'http://192.168.56.1:8000';
    return 'http://127.0.0.1:8000';
  }
}
