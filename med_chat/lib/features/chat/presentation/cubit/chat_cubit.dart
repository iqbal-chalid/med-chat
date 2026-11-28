import 'package:flutter_bloc/flutter_bloc.dart';

import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';
import 'chat_state.dart';

class ChatCubit extends Cubit<ChatState> {
  factory ChatCubit({
    required ChatRepository repository,
    required String userId,
    required bool isDemoUser,
  }) {
    return ChatCubit._(repository, userId, isDemoUser);
  }

  ChatCubit._(this._repository, this._userId, this._isDemoUser)
    : super(const ChatState());

  final ChatRepository _repository;
  final String _userId;
  final bool _isDemoUser;

  // Identifies the latest conversation selection operation.
  // Prevents older asynchronous operations from overriding newer selections.
  int _selectionRequestId = 0;

  // --------------------------------------------------
  // Initialization
  // --------------------------------------------------

  Future<void> initialize() async {
    final requestId = ++_selectionRequestId;

    emit(state.copyWith(isLoading: true, clearError: true));

    try {
      var conversations = await _repository.getConversations(_userId);

      if (requestId != _selectionRequestId) return;

      // Initialize sample data for a new demo user.
      if (conversations.isEmpty && _isDemoUser) {
        await _repository.resetDemoData(_userId);
        conversations = await _repository.getConversations(_userId);
      }

      if (requestId != _selectionRequestId) return;

      // Create an empty conversation for a new account user.
      if (conversations.isEmpty) {
        final id = await _repository.createConversation(userId: _userId);

        if (requestId != _selectionRequestId) return;

        conversations = await _repository.getConversations(_userId);

        final messages = await _repository.getMessages(id);

        if (requestId != _selectionRequestId) return;

        emit(
          state.copyWith(
            conversations: conversations,
            activeConversationId: id,
            messages: messages,
            clearError: true,
          ),
        );

        return;
      }

      // Open the most recently updated conversation.
      final activeConversation = conversations.first;

      final messages = await _repository.getMessages(activeConversation.id);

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
      final messages = await _repository.getMessages(conversationId);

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

  // --------------------------------------------------
  // Message handling
  // --------------------------------------------------

  Future<void> addUserMessage(String content) async {
    final trimmedContent = content.trim();

    if (trimmedContent.isEmpty || state.isSending) return;

    final conversationId = state.activeConversationId;

    if (conversationId == null) return;

    final message = ChatMessage(
      id: DateTime.now().microsecondsSinceEpoch.toString(),
      sender: MessageSender.user,
      content: trimmedContent,
      createdAt: DateTime.now(),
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
      await _repository.addMessage(
        conversationId: conversationId,
        message: message,
      );

      final messages = await _repository.getMessages(conversationId);
      final conversations = await _repository.getConversations(_userId);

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
        reconciledMessages = await _repository.getMessages(conversationId);
      } catch (_) {
        // Keep the current local messages if reconciliation fails.
      }

      try {
        refreshedConversations = await _repository.getConversations(_userId);
      } catch (_) {
        // Keep the current conversation list if refresh fails.
      }

      if (isClosed) return;

      final updatedSendingIds = Set<String>.of(state.sendingConversationIds)
        ..remove(conversationId);

      final isActive = state.activeConversationId == conversationId;

      // Find the persisted user message ID.
      // Django generates its own ID, which may differ from the local ID.
      String errorMessageId = message.id;

      if (reconciledMessages != null) {
        for (final reconciledMessage in reconciledMessages.reversed) {
          if (reconciledMessage.isUser &&
              reconciledMessage.content == message.content) {
            errorMessageId = reconciledMessage.id;
            break;
          }
        }
      }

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

  // --------------------------------------------------
  // Create conversation
  // --------------------------------------------------

  Future<void> newChat() async {
    final requestId = ++_selectionRequestId;

    emit(state.copyWith(isLoading: true, clearError: true));

    try {
      final id = await _repository.createConversation(userId: _userId);

      if (requestId != _selectionRequestId) return;

      final conversations = await _repository.getConversations(_userId);

      if (requestId != _selectionRequestId) return;

      emit(
        state.copyWith(
          conversations: conversations,
          activeConversationId: id,
          messages: const [],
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
      await _repository.deleteConversation(conversationId);

      if (requestId != _selectionRequestId) return;

      final conversations = await _repository.getConversations(_userId);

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
        final id = await _repository.createConversation(userId: _userId);

        if (requestId != _selectionRequestId) return;

        final updatedConversations = await _repository.getConversations(
          _userId,
        );

        if (requestId != _selectionRequestId) return;

        emit(
          state.copyWith(
            conversations: updatedConversations,
            activeConversationId: id,
            messages: const [],
            sendingConversationIds: updatedSendingIds,
            messageErrors: updatedErrors,
            clearError: true,
          ),
        );
      } else {
        // Select the most recently updated remaining conversation.
        final nextConversation = conversations.first;

        final messages = await _repository.getMessages(nextConversation.id);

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

  // --------------------------------------------------
  // Reset Demo data
  // --------------------------------------------------

  Future<void> resetDemoData() async {
    if (!_isDemoUser) {
      emit(
        state.copyWith(
          errorMessage: 'Reset demo data is only available for demo users.',
        ),
      );
      return;
    }

    final requestId = ++_selectionRequestId;

    emit(state.copyWith(isLoading: true, clearError: true));

    try {
      await _repository.resetDemoData(_userId);

      if (requestId != _selectionRequestId) return;

      final conversations = await _repository.getConversations(_userId);

      if (requestId != _selectionRequestId) return;

      if (conversations.isEmpty) {
        throw Exception('Failed to restore demo conversations.');
      }

      final activeConversation = conversations.first;

      final messages = await _repository.getMessages(activeConversation.id);

      if (requestId != _selectionRequestId) return;

      emit(
        state.copyWith(
          conversations: conversations,
          activeConversationId: activeConversation.id,
          messages: messages,
          sendingConversationIds: const {},
          clearMessageErrors: true,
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
}
