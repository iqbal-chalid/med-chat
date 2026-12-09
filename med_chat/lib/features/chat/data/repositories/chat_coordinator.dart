import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';
import 'drift_chat_repository.dart';
import 'remote_chat_repository.dart';

class ChatCoordinator implements ChatRepository {
  ChatCoordinator({
    required this.localRepository,
    required this.remoteRepository,
    required this.userId,
  });

  final DriftChatRepository localRepository;
  final RemoteChatRepository remoteRepository;
  final String userId;

  @override
  Future<List<ConversationSummary>> getConversations(
    String requestedUserId,
  ) async {
    // Django is the source of truth for account conversations.
    // Import its records into Drift so the UI continues to use stable local IDs.
    try {
      final remoteConversations = await remoteRepository.getConversations(
        requestedUserId,
      );

      for (final remoteConversation in remoteConversations) {
        await localRepository.upsertRemoteConversation(
          userId: requestedUserId,
          remoteConversation: remoteConversation,
        );
      }
    } catch (_) {
      // Offline-first fallback: use the cache when it contains data.
      // If there is no cache, rethrow so the caller does not mistake
      // a network failure for a genuinely new account.
      final cachedConversations = await localRepository.getConversations(
        requestedUserId,
      );

      if (cachedConversations.isEmpty) rethrow;

      return cachedConversations;
    }

    // Include locally-created conversations that have not reached Django yet.
    return await localRepository.getConversations(requestedUserId);
  }

  @override
  Future<String> createConversation({
    required String userId,
    String title = 'New conversation',
  }) {
    // Create locally first.
    // The remote conversation is created when the first message is submitted.
    return localRepository.createConversation(userId: userId, title: title);
  }

  @override
  Future<void> deleteConversation(String conversationId) async {
    final remoteId = await localRepository.getRemoteConversationId(
      conversationId,
    );

    if (remoteId != null) {
      await remoteRepository.deleteConversation(remoteId);
    }

    await localRepository.deleteConversation(conversationId);
  }

  @override
  Future<void> deleteAllConversations(String userId) async {
    final conversations = await localRepository.getConversations(userId);

    for (final conversation in conversations) {
      await deleteConversation(conversation.id);
    }
  }

  @override
  Future<List<ChatMessage>> getMessages(String conversationId) async {
    final cachedMessages = await localRepository.getMessages(conversationId);

    final remoteConversationId = await localRepository.getRemoteConversationId(
      conversationId,
    );

    // A conversation created offline has no remote counterpart yet.
    if (remoteConversationId == null) return cachedMessages;

    try {
      final remoteMessages = await remoteRepository.getMessages(
        remoteConversationId,
      );

      await localRepository.upsertRemoteMessages(
        conversationId: conversationId,
        remoteMessages: remoteMessages,
      );

      return await localRepository.getMessages(conversationId);
    } catch (_) {
      // Keep the cached conversation usable when Django is unavailable.
      if (cachedMessages.isNotEmpty) return cachedMessages;

      rethrow;
    }
  }

  @override
  Future<void> addMessage({
    required String conversationId,
    required ChatMessage message,
  }) async {
    // Persist locally before attempting network communication.
    await localRepository.addMessage(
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
    // Django creates the assistant reply as part of the same request.
    await remoteRepository.addMessage(
      conversationId: remoteConversationId,
      message: message,
    );

    final remoteMessages = await remoteRepository.getMessages(
      remoteConversationId,
    );

    // Locate the latest remote user message with matching content.
    // This is temporary until client-generated message IDs/idempotency
    // are supported.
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

    await localRepository.markUserMessageSynced(
      conversationId: conversationId,
      content: message.content,
      createdAt: message.createdAt,
      remoteMessageId: remoteUserMessage.id,
    );

    // Import the full remote transcript.
    // The submitted local user message now carries its remote ID.
    await localRepository.upsertRemoteMessages(
      conversationId: conversationId,
      remoteMessages: remoteMessages,
    );
  }

  Future<String> _getOrCreateRemoteConversation(
    String localConversationId,
  ) async {
    final existingRemoteId = await localRepository.getRemoteConversationId(
      localConversationId,
    );

    if (existingRemoteId != null) return existingRemoteId;

    final conversations = await localRepository.getConversations(userId);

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

    final remoteId = await remoteRepository.createConversation(
      userId: userId,
      title: localConversation.title,
    );

    await localRepository.setRemoteConversationId(
      conversationId: localConversationId,
      remoteId: remoteId,
    );

    return remoteId;
  }
}
