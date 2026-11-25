import '../../models/chat_message.dart';

abstract class ChatRepository {
  /// Returns all conversations belonging to a user.
  Future<List<ConversationSummary>> getConversations(String userId);

  /// Creates a new conversation and returns its ID.
  Future<int> createConversation({
    required String userId,
    String title = 'New conversation',
  });

  /// Returns all messages belonging to a conversation.
  Future<List<ChatMessage>> getMessages(int conversationId);

  /// Saves a message to a conversation.
  Future<void> addMessage({
    required int conversationId,
    required ChatMessage message,
  });

  /// Deletes a conversation and its associated messages.
  Future<void> deleteConversation(int conversationId);

  /// Deletes all conversations belonging to a user.
  ///
  /// Messages are deleted automatically through the foreign-key cascade.
  Future<void> deleteAllConversations(String userId);

  /// Resets demo data to its initial sample state.
  Future<void> resetDemoData(String userId);
}

class ConversationSummary {
  const ConversationSummary({
    required this.id,
    required this.title,
    required this.createdAt,
    required this.updatedAt,
  });

  final int id;
  final String title;
  final DateTime createdAt;
  final DateTime updatedAt;
}
