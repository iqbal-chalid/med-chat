import 'package:dio/dio.dart';

class RemoteConfigurationDataSource {
  RemoteConfigurationDataSource(this._dio);

  final Dio _dio;

  Future<String?> getWelcomeMessage({required String languageCode}) async {
    final response = await _dio.get(
      '/api/configuration/',
      queryParameters: {'language': languageCode},
    );

    final data = response.data;

    if (data is! Map) {
      throw const FormatException(
        'Invalid application configuration response.',
      );
    }

    final contents = data['content'];

    if (contents is! List) {
      throw const FormatException(
        'Invalid localized content in configuration response.',
      );
    }

    for (final item in contents) {
      if (item is Map &&
          item['key'] == 'welcome_message' &&
          item['language_code'] == languageCode) {
        final content = item['content'];

        if (content is String && content.trim().isNotEmpty) {
          return content;
        }
      }
    }

    return null;
  }
}
