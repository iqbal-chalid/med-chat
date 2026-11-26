import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';

class ChatState {
  const ChatState({
    this.messages = const [],
    this.conversations = const [],
    this.activeConversationId,
    this.isLoading = false,
    this.errorMessage,
  });

  final List<ChatMessage> messages;
  final List<ConversationSummary> conversations;
  final String? activeConversationId;
  final bool isLoading;
  final String? errorMessage;

  ChatState copyWith({
    List<ChatMessage>? messages,
    List<ConversationSummary>? conversations,
    String? activeConversationId,
    bool? isLoading,
    String? errorMessage,
    bool clearError = false,
  }) {
    return ChatState(
      messages: messages ?? this.messages,
      conversations: conversations ?? this.conversations,
      activeConversationId: activeConversationId ?? this.activeConversationId,
      isLoading: isLoading ?? this.isLoading,
      errorMessage: clearError ? null : errorMessage ?? this.errorMessage,
    );
  }
}
