import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';
import 'drift_chat_repository.dart';
import 'remote_chat_repository.dart';

class ChatCoordinator implements ChatRepository {
  ChatCoordinator({
    required this._localRepository,
    required this._remoteRepository,
    required this._userId,
  });

  final DriftChatRepository _localRepository;
  final RemoteChatRepository _remoteRepository;
  final String _userId;

  @override
  Future<List<ConversationSummary>> getConversations(String userId) {
    return _localRepository.getConversations(userId);
  }

  @override
  Future<String> createConversation({
    required String userId,
    String title = 'New conversation',
  }) {
    return _localRepository.createConversation(userId: userId, title: title);
  }

  @override
  Future<void> deleteConversation(String conversationId) {
    return _localRepository.deleteConversation(conversationId);
  }

  @override
  Future<void> deleteAllConversations(String userId) {
    return _localRepository.deleteAllConversations(userId);
  }

  @override
  Future<List<ChatMessage>> getMessages(String conversationId) {
    return _localRepository.getMessages(conversationId);
  }

  @override
  Future<void> addMessage({
    required String conversationId,
    required ChatMessage message,
  }) async {
    // Persist locally before attempting network communication.
    await _localRepository.addMessage(
      conversationId: conversationId,
      message: message,
    );

    // Only user messages are submitted to Django.
    if (message.sender != MessageSender.user) return;

    await _synchronizeUserMessage(
      conversationId: conversationId,
      message: message,
    );
  }

  Future<void> _synchronizeUserMessage({
    required String conversationId,
    required ChatMessage message,
  }) async {
    final remoteConversationId = await _getOrCreateRemoteConversation(
      conversationId,
    );

    // Submit the user message to Django.
    await _remoteRepository.addMessage(
      conversationId: remoteConversationId,
      message: message,
    );

    // Fetch the messages again to retrieve the assistant response.
    final remoteMessages = await _remoteRepository.getMessages(
      remoteConversationId,
    );

    // Locate the latest remote user message with matching content.
    // This is temporary until client-generated IDs and backend
    // idempotency support are implemented.
    var matchingUserIndex = -1;

    for (var i = remoteMessages.length - 1; i >= 0; i--) {
      final remoteMessage = remoteMessages[i];

      if (remoteMessage.sender == MessageSender.user &&
          remoteMessage.content == message.content) {
        matchingUserIndex = i;
        break;
      }
    }

    if (matchingUserIndex == -1) {
      throw StateError(
        'Submitted user message was not found in the remote conversation.',
      );
    }

    final remoteUserMessage = remoteMessages[matchingUserIndex];

    await _localRepository.markUserMessageSynced(
      conversationId: conversationId,
      content: message.content,
      createdAt: message.createdAt,
      remoteMessageId: remoteUserMessage.id,
    );

    // Save assistant responses following this user message.
    // Stop when the next user message is encountered.
    for (var i = matchingUserIndex + 1; i < remoteMessages.length; i++) {
      final remoteMessage = remoteMessages[i];

      if (remoteMessage.sender == MessageSender.user) {
        break;
      }

      if (remoteMessage.sender == MessageSender.assistant) {
        await _localRepository.addSyncedAssistantMessage(
          conversationId: conversationId,
          remoteMessageId: remoteMessage.id,
          content: remoteMessage.content,
          createdAt: remoteMessage.createdAt,
        );
      }
    }
  }

  Future<String> _getOrCreateRemoteConversation(
    String localConversationId,
  ) async {
    final existingRemoteId = await _localRepository.getRemoteConversationId(
      localConversationId,
    );

    if (existingRemoteId != null) {
      return existingRemoteId;
    }

    final conversations = await _localRepository.getConversations(_userId);

    ConversationSummary? localConversation;

    for (final conversation in conversations) {
      if (conversation.id == localConversationId) {
        localConversation = conversation;
        break;
      }
    }

    if (localConversation == null) {
      throw StateError(
        'Local conversation $localConversationId was not found.',
      );
    }

    final remoteId = await _remoteRepository.createConversation(
      userId: _userId,
      title: localConversation.title,
    );

    await _localRepository.setRemoteConversationId(
      conversationId: localConversationId,
      remoteId: remoteId,
    );

    return remoteId;
  }
}
