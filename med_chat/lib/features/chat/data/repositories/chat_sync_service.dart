import '../../../../core/utils/uuid.dart';
import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';
import 'drift_chat_repository.dart';
import 'remote_chat_repository.dart';

/// Coordinates durable local work with the remote Django API.
///
/// Drift remains the local source of truth for the UI. This service processes
/// pending work sequentially and keeps failed work eligible for a later run.
class ChatSyncService {
  ChatSyncService({
    required this.localRepository,
    required this.remoteRepository,
    required this.userId,
  });

  final DriftChatRepository localRepository;
  final RemoteChatRepository remoteRepository;
  final String userId;

  Future<void>? _activeSync;

  /// Runs at most one synchronization pass at a time.
  /// Concurrent callers share the same in-flight operation.
  Future<void> syncPendingWork() {
    final activeSync = _activeSync;
    if (activeSync != null) return activeSync;

    late final Future<void> sync;
    sync = _runSync().whenComplete(() {
      if (identical(_activeSync, sync)) _activeSync = null;
    });
    _activeSync = sync;
    return sync;
  }

  Future<void> _runSync() async {
    await _syncPendingDeletions();
    await _syncPendingMessages();
  }

  Future<void> _syncPendingDeletions() async {
    final pending = await localRepository.getPendingDeleteConversations(
      userId: userId,
    );

    for (final conversation in pending) {
      final remoteId = conversation.remoteId;
      if (remoteId == null) {
        await localRepository.completeConversationDeletion(
          conversation.id.toString(),
        );
        continue;
      }

      try {
        await remoteRepository.deleteConversation(remoteId);
        await localRepository.completeConversationDeletion(
          conversation.id.toString(),
        );
      } catch (_) {
        // Keep the tombstone. A later startup, message submission, or
        // connectivity-triggered run can retry this deletion.
      }
    }
  }

  Future<void> _syncPendingMessages() async {
    final pendingMessages = await localRepository.getPendingMessages(
      userId: userId,
    );

    for (final pendingMessage in pendingMessages) {
      // Older locally-persisted messages may predate client UUID support.
      // Assign and persist a UUID before the first request so every retry
      // uses the same idempotency key.
      final clientMessageId =
          pendingMessage.clientMessageId ?? generateUuidV4();
      if (pendingMessage.clientMessageId == null) {
        await localRepository.setClientMessageId(
          localMessageId: pendingMessage.id,
          clientMessageId: clientMessageId,
        );
      }

      await localRepository.recordMessageSyncAttempt(pendingMessage.id);

      try {
        await _syncMessage(
          localMessageId: pendingMessage.id,
          localConversationId: pendingMessage.conversationId.toString(),
          clientMessageId: clientMessageId,
          content: pendingMessage.content,
          createdAt: pendingMessage.createdAt,
        );
      } catch (error) {
        await localRepository.recordMessageSyncFailure(
          localMessageId: pendingMessage.id,
          error: error.toString(),
        );

        // Preserve message ordering. Do not submit later messages while an
        // earlier message in the queue remains unacknowledged.
        break;
      }
    }
  }

  Future<void> _syncMessage({
    required int localMessageId,
    required String localConversationId,
    required String clientMessageId,
    required String content,
    required DateTime createdAt,
  }) async {
    final remoteConversationId = await _getOrCreateRemoteConversation(
      localConversationId,
    );

    final message = ChatMessage(
      id: clientMessageId,
      clientMessageId: clientMessageId,
      sender: MessageSender.user,
      content: content,
      createdAt: createdAt,
      processingStatus: 'PROCESSING',
    );

    // RemoteChatRepository preserves the Django idempotency contract and
    // waits for an already-processing duplicate rather than resubmitting it.
    await remoteRepository.addMessage(
      conversationId: remoteConversationId,
      message: message,
    );

    final remoteMessages = await remoteRepository.getMessages(
      remoteConversationId,
    );

    ChatMessage? remoteUserMessage;
    for (final remoteMessage in remoteMessages) {
      if (remoteMessage.sender == MessageSender.user &&
          remoteMessage.clientMessageId == clientMessageId) {
        remoteUserMessage = remoteMessage;
        break;
      }
    }

    if (remoteUserMessage == null) {
      throw StateError(
        'Submitted user message was not found by client_message_id in the remote conversation.',
      );
    }

    await localRepository.markUserMessageSynced(
      conversationId: localConversationId,
      clientMessageId: clientMessageId,
      remoteMessageId: remoteUserMessage.id,
      processingStatus: remoteUserMessage.processingStatus,
    );

    await localRepository.upsertRemoteMessages(
      conversationId: localConversationId,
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
