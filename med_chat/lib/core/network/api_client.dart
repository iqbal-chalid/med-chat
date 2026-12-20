import 'package:dio/dio.dart';

import '../config/app_config.dart';

class ApiClient {
  ApiClient({Future<String?> Function()? accessTokenProvider}) {
    dio = Dio(
      BaseOptions(
        baseUrl: AppConfig.defaultApiBaseUrl,
        connectTimeout: const Duration(seconds: 15),
        receiveTimeout: const Duration(seconds: 120),
        sendTimeout: const Duration(seconds: 30),
        headers: {
          'Accept': 'application/json',
          'Content-Type': 'application/json',
        },
      ),
    );

    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final path = options.uri.path;

          // These endpoints do not require an access token.
          final isPublicEndpoint =
              path == '/api/auth/login/' || path == '/api/auth/refresh/';

          if (!isPublicEndpoint && accessTokenProvider != null) {
            final accessToken = await accessTokenProvider();

            if (accessToken != null && accessToken.isNotEmpty) {
              options.headers['Authorization'] = 'Bearer $accessToken';
            }
          }

          handler.next(options);
        },
      ),
    );
  }

  late final Dio dio;
}
