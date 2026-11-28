import '../../models/chat_message.dart';

abstract class ChatRepository {
  Future<List<ConversationSummary>> getConversations(String userId);

  Future<String> createConversation({
    required String userId,
    String title = 'New conversation',
  });

  Future<List<ChatMessage>> getMessages(String conversationId);

  Future<void> addMessage({
    required String conversationId,
    required ChatMessage message,
  });

  Future<void> deleteConversation(String conversationId);

  Future<void> deleteAllConversations(String userId);

  Future<void> resetDemoData(String userId);
}

class ConversationSummary {
  const ConversationSummary({
    required this.id,
    required this.sessionNumber,
    required this.title,
    required this.createdAt,
    required this.updatedAt,
  });

  final String id;

  /// Sequential session number, unique within its owning account.
  ///
  /// Numbers are permanent and must not be reused after deletion.
  final int sessionNumber;

  final String title;
  final DateTime createdAt;
  final DateTime updatedAt;
}
