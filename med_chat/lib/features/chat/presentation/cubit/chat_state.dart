import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';

class ChatMessageError {
  const ChatMessageError({
    required this.messageId,
    required this.message,
    required this.details,
  });

  final String messageId;
  final String message;
  final String details;
}

class ChatState {
  const ChatState({
    this.messages = const [],
    this.conversations = const [],
    this.activeConversationId,
    this.isLoading = false,
    this.sendingConversationIds = const {},
    this.messageErrors = const {},
    this.errorMessage,
  });

  final List<ChatMessage> messages;
  final List<ConversationSummary> conversations;
  final String? activeConversationId;
  final bool isLoading;

  /// Conversation IDs that currently have pending message requests.
  final Set<String> sendingConversationIds;

  /// Transient message errors, indexed by conversation ID.
  /// These errors are never persisted.
  final Map<String, ChatMessageError> messageErrors;

  /// Errors unrelated to individual messages.
  final String? errorMessage;

  /// Error belonging to the currently active conversation.
  ChatMessageError? get activeMessageError {
    final conversationId = activeConversationId;

    if (conversationId == null) return null;

    return messageErrors[conversationId];
  }

  /// Whether the currently active conversation is sending a message.
  bool get isSending {
    final conversationId = activeConversationId;

    return conversationId != null &&
        sendingConversationIds.contains(conversationId);
  }

  ChatState copyWith({
    List<ChatMessage>? messages,
    List<ConversationSummary>? conversations,
    String? activeConversationId,
    bool clearActiveConversation = false,
    bool? isLoading,
    Set<String>? sendingConversationIds,
    Map<String, ChatMessageError>? messageErrors,
    bool clearMessageErrors = false,
    String? errorMessage,
    bool clearError = false,
  }) {
    final nextActiveConversationId = clearActiveConversation
        ? null
        : activeConversationId ?? this.activeConversationId;

    return ChatState(
      messages: messages ?? this.messages,
      conversations: conversations ?? this.conversations,
      activeConversationId: nextActiveConversationId,
      isLoading: isLoading ?? this.isLoading,
      sendingConversationIds: Set.unmodifiable(
        sendingConversationIds ?? this.sendingConversationIds,
      ),
      messageErrors: Map.unmodifiable(
        clearMessageErrors ? {} : messageErrors ?? this.messageErrors,
      ),
      errorMessage: clearError ? null : errorMessage ?? this.errorMessage,
    );
  }
}
