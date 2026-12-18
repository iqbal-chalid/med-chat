import 'package:dio/dio.dart';

class AuthRemoteDataSource {
  AuthRemoteDataSource(this._dio);

  final Dio _dio;

  Future<Map<String, dynamic>> login({
    required String email,
    required String password,
  }) async {
    final response = await _dio.post(
      '/api/auth/login/',
      data: {'email': email, 'password': password},
    );
    return Map<String, dynamic>.from(response.data);
  }

  Future<Map<String, dynamic>> getProfile() async {
    final response = await _dio.get('/api/auth/profile/');
    return Map<String, dynamic>.from(response.data);
  }

  Future<Map<String, dynamic>> updateProfile({required String fullName}) async {
    final response = await _dio.patch(
      '/api/auth/profile/',
      data: {'full_name': fullName},
    );
    return Map<String, dynamic>.from(response.data);
  }

  Future<Map<String, dynamic>> refreshToken({
    required String refreshToken,
  }) async {
    final response = await _dio.post(
      '/api/auth/refresh/',
      data: {'refresh': refreshToken},
    );
    return Map<String, dynamic>.from(response.data);
  }
}
