import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../core/utils/uuid.dart';

import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';
import 'chat_state.dart';

class ChatCubit extends Cubit<ChatState> {
  ChatCubit({
    required this.repository,
    required this.userId,
    this.welcomeMessage,
  }) : super(const ChatState());

  final ChatRepository repository;
  final String userId;
  final String? welcomeMessage;

  // Identifies the latest conversation selection operation.
  // Prevents older asynchronous operations from overriding newer selections.
  int _selectionRequestId = 0;

  List<ChatMessage> _withWelcomeMessage(List<ChatMessage> messages) {
    final content = welcomeMessage?.trim();

    if (messages.isNotEmpty || content == null || content.isEmpty) {
      return messages;
    }

    return [
      ChatMessage(
        id: 'welcome',
        sender: MessageSender.assistant,
        content: content,
        createdAt: DateTime.now(),
      ),
    ];
  }

  // --------------------------------------------------
  // Initialization
  // --------------------------------------------------

  Future<void> initialize() async {
    final requestId = ++_selectionRequestId;

    emit(state.copyWith(isLoading: true, clearError: true));

    try {
      final conversations = await repository.getConversations(userId);

      if (requestId != _selectionRequestId) return;

      // Create an empty conversation for a new account.
      if (conversations.isEmpty) {
        final id = await repository.createConversation(userId: userId);

        if (requestId != _selectionRequestId) return;

        final updatedConversations = await repository.getConversations(userId);

        final messages = await repository.getMessages(id);

        if (requestId != _selectionRequestId) return;

        emit(
          state.copyWith(
            conversations: updatedConversations,
            activeConversationId: id,
            messages: _withWelcomeMessage(messages),
            clearError: true,
          ),
        );

        return;
      }

      // Open the most recently updated conversation.
      final activeConversation = conversations.first;

      final messages = await repository.getMessages(activeConversation.id);

      if (requestId != _selectionRequestId) return;

      emit(
        state.copyWith(
          conversations: conversations,
          activeConversationId: activeConversation.id,
          messages: messages,
          clearError: true,
        ),
      );
    } catch (e) {
      if (requestId == _selectionRequestId) {
        emit(state.copyWith(errorMessage: e.toString()));
      }
    } finally {
      if (!isClosed && requestId == _selectionRequestId) {
        emit(state.copyWith(isLoading: false));
      }
    }
  }

  // --------------------------------------------------
  // Conversation selection
  // --------------------------------------------------

  Future<void> switchConversation(String conversationId) async {
    if (conversationId == state.activeConversationId) return;

    final conversationExists = state.conversations.any(
      (conversation) => conversation.id == conversationId,
    );

    if (!conversationExists) {
      emit(state.copyWith(errorMessage: 'Conversation not found.'));
      return;
    }

    final requestId = ++_selectionRequestId;

    emit(state.copyWith(isLoading: true, clearError: true));

    try {
      final messages = await repository.getMessages(conversationId);

      if (requestId != _selectionRequestId) return;

      emit(
        state.copyWith(
          activeConversationId: conversationId,
          messages: messages,
          clearError: true,
        ),
      );
    } catch (e) {
      if (requestId == _selectionRequestId) {
        emit(state.copyWith(errorMessage: e.toString()));
      }
    } finally {
      if (!isClosed && requestId == _selectionRequestId) {
        emit(state.copyWith(isLoading: false));
      }
    }
  }

  /// Reloads the active conversation from the repository after background
  /// synchronization has completed. Drift remains the source of truth for
  /// the displayed message list.
  Future<void> refreshActiveConversation() async {
    final conversationId = state.activeConversationId;
    if (conversationId == null || isClosed) return;

    try {
      final messages = await repository.getMessages(conversationId);

      // The user may have switched conversations while the refresh was in
      // flight. Never replace the newly selected conversation's messages.
      if (isClosed || state.activeConversationId != conversationId) return;

      emit(state.copyWith(messages: messages));
    } catch (error) {
      // Keep the current local messages visible if a remote refresh fails.
      // Repository implementations may already have returned cached Drift
      // data when the backend is unavailable.
    }
  }

  // --------------------------------------------------
  // Message handling
  // --------------------------------------------------

  Future<void> addUserMessage(String content) async {
    final trimmedContent = content.trim();

    if (trimmedContent.isEmpty || state.isSending) return;

    final conversationId = state.activeConversationId;

    if (conversationId == null) return;

    final clientMessageId = generateUuidV4();
    final message = ChatMessage(
      id: clientMessageId,
      clientMessageId: clientMessageId,
      sender: MessageSender.user,
      content: trimmedContent,
      createdAt: DateTime.now(),
      processingStatus: 'PROCESSING',
    );

    // Mark only this conversation as sending.
    final sendingIds = Set<String>.of(state.sendingConversationIds)
      ..add(conversationId);

    // Clear the previous transient error for this conversation.
    final updatedErrors = Map<String, ChatMessageError>.of(state.messageErrors)
      ..remove(conversationId);

    // Show the user's message immediately.
    emit(
      state.copyWith(
        messages: [...state.messages, message],
        sendingConversationIds: sendingIds,
        messageErrors: updatedErrors,
        clearError: true,
      ),
    );

    try {
      await repository.addMessage(
        conversationId: conversationId,
        message: message,
      );

      final messages = await repository.getMessages(conversationId);
      final conversations = await repository.getConversations(userId);

      if (isClosed) return;

      // Remove this conversation from the pending set.
      final updatedSendingIds = Set<String>.of(state.sendingConversationIds)
        ..remove(conversationId);

      // Always refresh the conversation list.
      // Only update messages if this conversation is still active.
      emit(
        state.copyWith(
          conversations: conversations,
          messages: state.activeConversationId == conversationId
              ? messages
              : null,
          sendingConversationIds: updatedSendingIds,
          clearError: state.activeConversationId == conversationId,
        ),
      );
    } catch (e) {
      if (isClosed) return;

      // The backend may have saved the user message before returning
      // an AI provider error. Reload messages to reconcile local state.
      List<ChatMessage>? reconciledMessages;
      List<ConversationSummary>? refreshedConversations;

      try {
        reconciledMessages = await repository.getMessages(conversationId);
      } catch (_) {
        // Keep the current local messages if reconciliation fails.
      }

      try {
        refreshedConversations = await repository.getConversations(userId);
      } catch (_) {
        // Keep the current conversation list if refresh fails.
      }

      if (isClosed) return;

      final updatedSendingIds = Set<String>.of(state.sendingConversationIds)
        ..remove(conversationId);

      final isActive = state.activeConversationId == conversationId;

      // The client UUID is stable across retries and remains the local
      // identity even when Django assigns a separate server UUID.
      final errorMessageId = message.id;

      // Keep the error associated with its original conversation.
      // This also works if the user has switched to another conversation.
      final updatedErrors = Map<String, ChatMessageError>.of(
        state.messageErrors,
      );

      updatedErrors[conversationId] = ChatMessageError(
        messageId: errorMessageId,
        message: "Couldn't get a response. Please try again.",
        details: e.toString(),
      );

      emit(
        state.copyWith(
          messages: isActive ? reconciledMessages : null,
          conversations: refreshedConversations,
          sendingConversationIds: updatedSendingIds,
          messageErrors: updatedErrors,
        ),
      );
    }
  }

  /// Retries the original user message with its original client UUID.
  Future<void> retryMessage(String messageId) async {
    final conversationId = state.activeConversationId;
    if (conversationId == null || state.isSending) return;

    ChatMessage? message;
    for (final candidate in state.messages) {
      if (candidate.id == messageId && candidate.isUser) {
        message = candidate;
        break;
      }
    }

    if (message == null || message.clientMessageId == null) return;

    final sendingIds = Set<String>.of(state.sendingConversationIds)
      ..add(conversationId);
    final errors = Map<String, ChatMessageError>.of(state.messageErrors)
      ..remove(conversationId);
    emit(
      state.copyWith(
        sendingConversationIds: sendingIds,
        messageErrors: errors,
        clearError: true,
      ),
    );

    try {
      await repository.addMessage(
        conversationId: conversationId,
        message: message,
      );
      final messages = await repository.getMessages(conversationId);
      final conversations = await repository.getConversations(userId);
      if (isClosed) return;
      final updatedSendingIds = Set<String>.of(state.sendingConversationIds)
        ..remove(conversationId);
      emit(
        state.copyWith(
          conversations: conversations,
          messages: state.activeConversationId == conversationId
              ? messages
              : null,
          sendingConversationIds: updatedSendingIds,
          clearError: state.activeConversationId == conversationId,
        ),
      );
    } catch (e) {
      if (isClosed) return;
      final updatedSendingIds = Set<String>.of(state.sendingConversationIds)
        ..remove(conversationId);
      final errors = Map<String, ChatMessageError>.of(state.messageErrors)
        ..[conversationId] = ChatMessageError(
          messageId: message.id,
          message: "Couldn't get a response. Please try again.",
          details: e.toString(),
        );
      emit(
        state.copyWith(
          sendingConversationIds: updatedSendingIds,
          messageErrors: errors,
        ),
      );
    }
  }

  // --------------------------------------------------
  // Create conversation
  // --------------------------------------------------

  Future<void> newChat() async {
    final requestId = ++_selectionRequestId;

    emit(state.copyWith(isLoading: true, clearError: true));

    try {
      final id = await repository.createConversation(userId: userId);

      if (requestId != _selectionRequestId) return;

      final conversations = await repository.getConversations(userId);

      if (requestId != _selectionRequestId) return;

      emit(
        state.copyWith(
          conversations: conversations,
          activeConversationId: id,
          messages: _withWelcomeMessage(const []),
          clearError: true,
        ),
      );
    } catch (e) {
      if (requestId == _selectionRequestId) {
        emit(state.copyWith(errorMessage: e.toString()));
      }
    } finally {
      if (!isClosed && requestId == _selectionRequestId) {
        emit(state.copyWith(isLoading: false));
      }
    }
  }

  // --------------------------------------------------
  // Delete conversation
  // --------------------------------------------------

  Future<void> deleteConversation(String conversationId) async {
    final wasActive = state.activeConversationId == conversationId;
    final requestId = ++_selectionRequestId;

    emit(state.copyWith(isLoading: true, clearError: true));

    try {
      await repository.deleteConversation(conversationId);

      if (requestId != _selectionRequestId) return;

      final conversations = await repository.getConversations(userId);

      if (requestId != _selectionRequestId) return;

      final updatedSendingIds = Set<String>.of(state.sendingConversationIds)
        ..remove(conversationId);

      final updatedErrors = Map<String, ChatMessageError>.of(
        state.messageErrors,
      )..remove(conversationId);

      // Deleting a non-active conversation should not change the
      // currently displayed messages.
      if (!wasActive) {
        emit(
          state.copyWith(
            conversations: conversations,
            sendingConversationIds: updatedSendingIds,
            messageErrors: updatedErrors,
            clearError: true,
          ),
        );
        return;
      }

      if (conversations.isEmpty) {
        // Create a new conversation if the last one was deleted.
        final id = await repository.createConversation(userId: userId);

        if (requestId != _selectionRequestId) return;

        final updatedConversations = await repository.getConversations(userId);

        if (requestId != _selectionRequestId) return;

        emit(
          state.copyWith(
            conversations: updatedConversations,
            activeConversationId: id,
            messages: _withWelcomeMessage(const []),
            sendingConversationIds: updatedSendingIds,
            messageErrors: updatedErrors,
            clearError: true,
          ),
        );
      } else {
        // Select the most recently updated remaining conversation.
        final nextConversation = conversations.first;

        final messages = await repository.getMessages(nextConversation.id);

        if (requestId != _selectionRequestId) return;

        emit(
          state.copyWith(
            conversations: conversations,
            activeConversationId: nextConversation.id,
            messages: messages,
            sendingConversationIds: updatedSendingIds,
            messageErrors: updatedErrors,
            clearError: true,
          ),
        );
      }
    } catch (e) {
      if (requestId == _selectionRequestId) {
        emit(state.copyWith(errorMessage: e.toString()));
      }
    } finally {
      if (!isClosed && requestId == _selectionRequestId) {
        emit(state.copyWith(isLoading: false));
      }
    }
  }
}
