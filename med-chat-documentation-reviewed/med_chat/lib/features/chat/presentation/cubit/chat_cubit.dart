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

  // Keep the rest of your methods unchanged.

  Future<void> initialize() async {
    emit(state.copyWith(isLoading: true, clearError: true));

    try {
      var conversations = await _repository.getConversations(_userId);

      // Initialize sample data for a new demo user.
      if (conversations.isEmpty && _isDemoUser) {
        await _repository.resetDemoData(_userId);
        conversations = await _repository.getConversations(_userId);
      }

      // Create an empty conversation for a new account user.
      if (conversations.isEmpty) {
        final id = await _repository.createConversation(userId: _userId);

        conversations = await _repository.getConversations(_userId);

        final messages = await _repository.getMessages(id);

        emit(
          ChatState(
            conversations: conversations,
            activeConversationId: id,
            messages: messages,
          ),
        );

        return;
      }

      // Open the most recently updated conversation.
      final activeConversation = conversations.first;
      final messages = await _repository.getMessages(activeConversation.id);

      emit(
        ChatState(
          conversations: conversations,
          activeConversationId: activeConversation.id,
          messages: messages,
        ),
      );
    } catch (e) {
      emit(state.copyWith(errorMessage: e.toString()));
    } finally {
      if (!isClosed) {
        emit(state.copyWith(isLoading: false));
      }
    }
  }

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

    // Show the user's message immediately.
    emit(
      state.copyWith(
        messages: [...state.messages, message],
        isSending: true,
        clearError: true,
      ),
    );

    try {
      // Send message to the repository (Django or Drift).
      await _repository.addMessage(
        conversationId: conversationId,
        message: message,
      );

      // Refresh messages to retrieve the persisted USER and ASSISTANT messages.
      final messages = await _repository.getMessages(conversationId);
      final conversations = await _repository.getConversations(_userId);

      emit(
        state.copyWith(
          messages: messages,
          conversations: conversations,
          isSending: false,
          clearError: true,
        ),
      );
    } catch (e) {
      emit(state.copyWith(isSending: false, errorMessage: e.toString()));
    }
  }

  Future<void> newChat() async {
    try {
      final id = await _repository.createConversation(userId: _userId);

      final conversations = await _repository.getConversations(_userId);

      emit(
        state.copyWith(
          conversations: conversations,
          activeConversationId: id,
          messages: const [],
          clearError: true,
        ),
      );
    } catch (e) {
      emit(state.copyWith(errorMessage: e.toString()));
    }
  }

  Future<void> resetDemoData() async {
    if (!_isDemoUser) {
      emit(
        state.copyWith(
          errorMessage: 'Reset demo data is only available for demo users.',
        ),
      );
      return;
    }

    emit(state.copyWith(isLoading: true, clearError: true));

    try {
      await _repository.resetDemoData(_userId);

      final conversations = await _repository.getConversations(_userId);

      if (conversations.isEmpty) {
        throw Exception('Failed to restore demo conversations.');
      }

      final activeConversation = conversations.first;

      final messages = await _repository.getMessages(activeConversation.id);

      emit(
        state.copyWith(
          conversations: conversations,
          activeConversationId: activeConversation.id,
          messages: messages,
          clearError: true,
        ),
      );
    } catch (e) {
      emit(state.copyWith(errorMessage: e.toString()));
    } finally {
      if (!isClosed) {
        emit(state.copyWith(isLoading: false));
      }
    }
  }
}
