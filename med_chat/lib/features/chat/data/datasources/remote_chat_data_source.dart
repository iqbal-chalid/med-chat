import 'package:dio/dio.dart';

class RemoteChatDataSource {
  RemoteChatDataSource(this._dio);

  final Dio _dio;

  // --------------------------------------------------
  // Conversations
  // --------------------------------------------------

  Future<List<Map<String, dynamic>>> getConversations() async {
    final response = await _dio.get('/api/conversations/');

    return _parseList(response.data, 'conversations');
  }

  Future<Map<String, dynamic>> createConversation({
    required String title,
  }) async {
    final response = await _dio.post(
      '/api/conversations/',
      data: {'title': title},
    );

    return _parseObject(response.data, 'conversation');
  }

  Future<void> deleteConversation(String conversationId) async {
    await _dio.delete('/api/conversations/$conversationId/');
  }

  // --------------------------------------------------
  // Messages
  // --------------------------------------------------

  Future<List<Map<String, dynamic>>> getMessages(String conversationId) async {
    final response = await _dio.get(
      '/api/conversations/$conversationId/messages/',
    );

    return _parseList(response.data, 'messages');
  }

  Future<Map<String, dynamic>> createMessage({
    required String conversationId,
    required String role,
    required String content,
    String? clientMessageId,
    String? replyTo,
    Map<String, dynamic>? payload,
  }) async {
    final response = await _dio.post(
      '/api/conversations/$conversationId/messages/',
      data: {
        'role': role,
        'content': content,
        'client_message_id': clientMessageId,
        'reply_to': ?replyTo,
        'payload': payload,
      },
    );

    return _parseObject(response.data, 'message');
  }

  // --------------------------------------------------
  // Response parsing
  // --------------------------------------------------

  List<Map<String, dynamic>> _parseList(dynamic data, String resource) {
    // Standard DRF response without pagination.
    if (data is List) {
      return data.map((item) => _parseObject(item, resource)).toList();
    }

    // Standard DRF paginated response.
    if (data is Map && data['results'] is List) {
      return (data['results'] as List)
          .map((item) => _parseObject(item, resource))
          .toList();
    }

    throw FormatException('Invalid $resource response from server.');
  }

  Map<String, dynamic> _parseObject(dynamic data, String resource) {
    if (data is Map) {
      return Map<String, dynamic>.from(data);
    }

    throw FormatException('Invalid $resource object from server.');
  }
}
