import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';
import '../datasources/remote_chat_data_source.dart';

class RemoteChatRepository implements ChatRepository {
  RemoteChatRepository(this._remoteDataSource);

  final RemoteChatDataSource _remoteDataSource;

  @override
  Future<List<ConversationSummary>> getConversations(String userId) async {
    final response = await _remoteDataSource.getConversations();

    return response.map(_mapConversation).toList();
  }

  @override
  Future<String> createConversation({
    required String userId,
    String title = 'New conversation',
  }) async {
    final response = await _remoteDataSource.createConversation(title: title);

    return _readString(response, 'id');
  }

  @override
  Future<void> deleteConversation(String conversationId) async {
    await _remoteDataSource.deleteConversation(conversationId);
  }

  @override
  Future<void> deleteAllConversations(String userId) async {
    final conversations = await getConversations(userId);

    for (final conversation in conversations) {
      await deleteConversation(conversation.id);
    }
  }

  @override
  Future<List<ChatMessage>> getMessages(String conversationId) async {
    final response = await _remoteDataSource.getMessages(conversationId);

    return response
        .where((data) {
          final role = _readString(data, 'role').toUpperCase();
          return role == 'USER' || role == 'ASSISTANT';
        })
        .map(_mapMessage)
        .toList();
  }

  @override
  Future<void> addMessage({
    required String conversationId,
    required ChatMessage message,
  }) async {
    final role = message.sender == MessageSender.user ? 'USER' : 'ASSISTANT';

    final clientMessageId = message.clientMessageId ?? message.id;
    final accepted = await _remoteDataSource.createMessage(
      conversationId: conversationId,
      role: role,
      content: message.content,
      clientMessageId: clientMessageId,
    );

    // A duplicate request may find the original request still processing.
    // Poll the transcript; never submit a new UUID or trigger new inference.
    if (_readOptionalString(accepted, 'processing_status') == 'PROCESSING') {
      for (var attempt = 0; attempt < 150; attempt++) {
        await Future<void>.delayed(const Duration(seconds: 1));
        final messages = await _remoteDataSource.getMessages(conversationId);
        final matching = messages.where(
          (item) =>
              _readOptionalString(item, 'client_message_id') == clientMessageId,
        );
        if (matching.isEmpty) continue;
        final status = _readOptionalString(matching.first, 'processing_status');
        if (status == 'COMPLETED') return;
        if (status == 'FAILED') {
          throw StateError('The server could not process this message.');
        }
      }
      throw StateError(
        'Timed out while waiting for the original message response.',
      );
    }
  }

  ConversationSummary _mapConversation(Map<String, dynamic> data) {
    return ConversationSummary(
      id: _readString(data, 'id'),
      sessionNumber: _readInt(data, 'session_number'),
      title: _readString(data, 'title'),
      createdAt: _readDateTime(data, 'created_at'),
      updatedAt: _readDateTime(data, 'updated_at'),
    );
  }

  ChatMessage _mapMessage(Map<String, dynamic> data) {
    final role = _readString(data, 'role').toUpperCase();

    final sender = switch (role) {
      'USER' => MessageSender.user,
      'ASSISTANT' => MessageSender.assistant,
      _ => throw FormatException('Unsupported message role: $role'),
    };

    final clientMessageId = _readOptionalString(data, 'client_message_id');
    return ChatMessage(
      id: _readString(data, 'id'),
      clientMessageId: clientMessageId,
      replyTo: _readOptionalString(data, 'reply_to'),
      sender: sender,
      content: _readString(data, 'content'),
      createdAt: _readDateTime(data, 'created_at'),
      processingStatus:
          _readOptionalString(data, 'processing_status') ?? 'COMPLETED',
    );
  }

  String? _readOptionalString(Map<String, dynamic> data, String field) {
    final value = data[field];
    return value is String ? value : null;
  }

  String _readString(Map<String, dynamic> data, String field) {
    final value = data[field];

    if (value is String) return value;

    throw FormatException('Invalid or missing "$field" in API response.');
  }

  int _readInt(Map<String, dynamic> data, String field) {
    final value = data[field];

    if (value is int) return value;

    throw FormatException('Invalid or missing "$field" in API response.');
  }

  DateTime _readDateTime(Map<String, dynamic> data, String field) {
    final value = data[field];

    if (value is String) return DateTime.parse(value);

    throw FormatException('Invalid or missing "$field" in API response.');
  }
}
