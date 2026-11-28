import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';
import '../datasources/remote_chat_data_source.dart';

class RemoteChatRepository implements ChatRepository {
  RemoteChatRepository(this._remoteDataSource);

  final RemoteChatDataSource _remoteDataSource;

  // --------------------------------------------------
  // Conversations
  // --------------------------------------------------

  @override
  Future<List<ConversationSummary>> getConversations(String userId) async {
    // Django identifies the account using the JWT token.
    // userId is therefore not sent to the API.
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
  Future<void> resetDemoData(String userId) async {
    throw UnsupportedError(
      'Reset demo data is only available in the local repository.',
    );
  }

  // --------------------------------------------------
  // Messages
  // --------------------------------------------------

  @override
  Future<List<ChatMessage>> getMessages(String conversationId) async {
    final response = await _remoteDataSource.getMessages(conversationId);

    // Only display USER and ASSISTANT messages.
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

    await _remoteDataSource.createMessage(
      conversationId: conversationId,
      role: role,
      content: message.content,
    );
  }

  // --------------------------------------------------
  // JSON mapping
  // --------------------------------------------------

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

    return ChatMessage(
      id: _readString(data, 'id'),
      sender: sender,
      content: _readString(data, 'content'),
      createdAt: _readDateTime(data, 'created_at'),
    );
  }

  String _readString(Map<String, dynamic> data, String field) {
    final value = data[field];

    if (value is String) {
      return value;
    }

    throw FormatException('Invalid or missing "$field" in API response.');
  }

  int _readInt(Map<String, dynamic> data, String field) {
    final value = data[field];

    if (value is int) {
      return value;
    }

    throw FormatException('Invalid or missing "$field" in API response.');
  }

  DateTime _readDateTime(Map<String, dynamic> data, String field) {
    final value = data[field];

    if (value is String) {
      return DateTime.parse(value);
    }

    throw FormatException('Invalid or missing "$field" in API response.');
  }
}
