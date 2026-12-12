import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';
import 'chat_sync_service.dart';
import 'drift_chat_repository.dart';
import 'remote_chat_repository.dart';

class ChatCoordinator implements ChatRepository {
  ChatCoordinator({
    required this.localRepository,
    required this.remoteRepository,
    required this.syncService,
    required this.userId,
  });

  final DriftChatRepository localRepository;
  final RemoteChatRepository remoteRepository;
  final ChatSyncService syncService;
  final String userId;

  bool _startupSyncStarted = false;

  Future<void> _syncOnStartupOnce() async {
    if (_startupSyncStarted) return;
    _startupSyncStarted = true;
    await syncService.syncPendingWork();
  }

  @override
  Future<List<ConversationSummary>> getConversations(
    String requestedUserId,
  ) async {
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

      // App initialization reaches this method, so pending work left by a
      // previous process is resumed when the chat is opened.
      await _syncOnStartupOnce();
      return await localRepository.getConversations(requestedUserId);
    } catch (_) {
      final cachedConversations = await localRepository.getConversations(
        requestedUserId,
      );

      if (cachedConversations.isNotEmpty) {
        await _syncOnStartupOnce();
        return cachedConversations;
      }

      final pendingDeletions = await localRepository
          .getPendingDeleteConversations(userId: requestedUserId);
      if (pendingDeletions.isNotEmpty) {
        await _syncOnStartupOnce();
        return const [];
      }

      rethrow;
    }
  }

  @override
  Future<String> createConversation({
    required String userId,
    String title = 'New conversation',
  }) {
    return localRepository.createConversation(userId: userId, title: title);
  }

  @override
  Future<void> deleteConversation(String conversationId) async {
    await localRepository.deleteConversation(conversationId);
    await syncService.syncPendingWork();
  }

  @override
  Future<void> deleteAllConversations(String userId) async {
    await localRepository.deleteAllConversations(userId);
    await syncService.syncPendingWork();
  }

  @override
  Future<List<ChatMessage>> getMessages(String conversationId) async {
    final cachedMessages = await localRepository.getMessages(conversationId);
    final remoteConversationId = await localRepository.getRemoteConversationId(
      conversationId,
    );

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
      if (cachedMessages.isNotEmpty) return cachedMessages;
      rethrow;
    }
  }

  @override
  Future<void> addMessage({
    required String conversationId,
    required ChatMessage message,
  }) async {
    // Local persistence completes first. Network errors are captured by the
    // sync service and do not turn a successful local send into a UI failure.
    await localRepository.addMessage(
      conversationId: conversationId,
      message: message,
    );

    if (message.sender == MessageSender.user) {
      await syncService.syncPendingWork();
    }
  }
}
