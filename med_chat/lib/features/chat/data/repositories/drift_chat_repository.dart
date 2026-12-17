import 'package:drift/drift.dart';

import '../../../../core/database/app_database.dart';
import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';

class DriftChatRepository implements ChatRepository {
  DriftChatRepository(this._database);

  final AppDatabase _database;

  static const String _syncPending = 'pending';
  static const String _syncSynced = 'synced';
  static const String _syncPendingDelete = 'pending_delete';
  static const String _defaultTitle = 'New conversation';
  static const int _maximumTitleLength = 255;

  // --------------------------------------------------
  // Conversations
  // --------------------------------------------------

  @override
  Future<List<ConversationSummary>> getConversations(String userId) async {
    final query = _database.select(_database.conversations)
      ..where((table) => table.userId.equals(userId))
      ..orderBy([(table) => OrderingTerm.desc(table.updatedAt)]);

    final rows = await query.get();

    final conversations = <ConversationSummary>[];

    for (final row in rows) {
      if (row.syncStatus == _syncPendingDelete) continue;

      var title = row.title;

      if (title == _defaultTitle) {
        final firstUserMessageQuery = _database.select(_database.messages)
          ..where(
            (table) =>
                table.conversationId.equals(row.id) & table.role.equals('user'),
          )
          ..orderBy([
            (table) => OrderingTerm.asc(table.createdAt),
            (table) => OrderingTerm.asc(table.id),
          ])
          ..limit(1);

        final firstUserMessage = await firstUserMessageQuery.getSingleOrNull();

        final generatedTitle = firstUserMessage?.content.trim();

        if (generatedTitle != null && generatedTitle.isNotEmpty) {
          title = generatedTitle.length > _maximumTitleLength
              ? generatedTitle.substring(0, _maximumTitleLength)
              : generatedTitle;

          await (_database.update(_database.conversations)
                ..where((table) => table.id.equals(row.id)))
              .write(ConversationsCompanion(title: Value(title)));
        }
      }

      conversations.add(
        ConversationSummary(
          id: row.id.toString(),
          sessionNumber: row.sessionNumber,
          title: title,
          createdAt: row.createdAt,
          updatedAt: row.updatedAt,
        ),
      );
    }

    return conversations;
  }

  @override
  Future<String> createConversation({
    required String userId,
    String title = _defaultTitle,
  }) async {
    return _database.transaction(() async {
      final sequenceQuery = _database.select(_database.conversationSequences)
        ..where((table) => table.userId.equals(userId));

      final existingSequence = await sequenceQuery.getSingleOrNull();

      late final int sessionNumber;

      if (existingSequence == null) {
        final latestConversationQuery =
            _database.select(_database.conversations)
              ..where((table) => table.userId.equals(userId))
              ..orderBy([(table) => OrderingTerm.desc(table.sessionNumber)])
              ..limit(1);

        final latestConversation = await latestConversationQuery
            .getSingleOrNull();

        sessionNumber = (latestConversation?.sessionNumber ?? 0) + 1;

        await _database
            .into(_database.conversationSequences)
            .insert(
              ConversationSequencesCompanion.insert(
                userId: userId,
                nextSessionNumber: sessionNumber + 1,
              ),
            );
      } else {
        sessionNumber = existingSequence.nextSessionNumber;

        await (_database.update(
          _database.conversationSequences,
        )..where((table) => table.userId.equals(userId))).write(
          ConversationSequencesCompanion(
            nextSessionNumber: Value(sessionNumber + 1),
          ),
        );
      }

      final id = await _database
          .into(_database.conversations)
          .insert(
            ConversationsCompanion.insert(
              userId: Value(userId),
              sessionNumber: Value(sessionNumber),
              title: Value(title),
              syncStatus: const Value(_syncPending),
            ),
          );

      return id.toString();
    });
  }

  // --------------------------------------------------
  // Conversation synchronization
  // --------------------------------------------------

  /// Returns locally persisted conversations awaiting remote deletion.
  Future<List<Conversation>> getPendingDeleteConversations({
    String? userId,
  }) async {
    final query = _database.select(_database.conversations)
      ..where((table) {
        final pendingDelete = table.syncStatus.equals(_syncPendingDelete);
        return userId == null
            ? pendingDelete
            : pendingDelete & table.userId.equals(userId);
      })
      ..orderBy([(table) => OrderingTerm.asc(table.createdAt)]);

    return query.get();
  }

  /// Permanently removes a conversation after Django confirms its deletion.
  /// Until then, its pending_delete tombstone remains durable in Drift.
  Future<void> completeConversationDeletion(String conversationId) async {
    final localId = int.parse(conversationId);
    await (_database.delete(
      _database.conversations,
    )..where((table) => table.id.equals(localId))).go();
  }

  Future<String?> getRemoteConversationId(String conversationId) async {
    final localId = int.parse(conversationId);

    final query = _database.select(_database.conversations)
      ..where((table) => table.id.equals(localId));

    final conversation = await query.getSingleOrNull();

    return conversation?.remoteId;
  }

  /// Imports a Django conversation into the local database.
  ///
  /// The local auto-increment ID is retained for UI navigation.
  /// The Django UUID is stored separately as remoteId.
  Future<String> upsertRemoteConversation({
    required String userId,
    required ConversationSummary remoteConversation,
  }) async {
    return _database.transaction(() async {
      final existingQuery = _database.select(_database.conversations)
        ..where(
          (table) =>
              table.userId.equals(userId) &
              table.remoteId.equals(remoteConversation.id),
        );

      final existing = await existingQuery.getSingleOrNull();

      if (existing != null) {
        // A remote refresh must never resurrect a conversation whose local
        // deletion tombstone is waiting to be synchronized.
        if (existing.syncStatus == _syncPendingDelete) {
          return existing.id.toString();
        }

        await (_database.update(
          _database.conversations,
        )..where((table) => table.id.equals(existing.id))).write(
          ConversationsCompanion(
            sessionNumber: Value(remoteConversation.sessionNumber),
            title: Value(remoteConversation.title),
            createdAt: Value(remoteConversation.createdAt),
            updatedAt: Value(remoteConversation.updatedAt),
            syncStatus: const Value(_syncSynced),
          ),
        );

        await _advanceConversationSequence(
          userId: userId,
          sessionNumber: remoteConversation.sessionNumber,
        );

        return existing.id.toString();
      }

      final localId = await _database
          .into(_database.conversations)
          .insert(
            ConversationsCompanion.insert(
              userId: Value(userId),
              remoteId: Value(remoteConversation.id),
              sessionNumber: Value(remoteConversation.sessionNumber),
              title: Value(remoteConversation.title),
              syncStatus: const Value(_syncSynced),
              createdAt: Value(remoteConversation.createdAt),
              updatedAt: Value(remoteConversation.updatedAt),
            ),
          );

      await _advanceConversationSequence(
        userId: userId,
        sessionNumber: remoteConversation.sessionNumber,
      );

      return localId.toString();
    });
  }

  Future<void> _advanceConversationSequence({
    required String userId,
    required int sessionNumber,
  }) async {
    final sequenceQuery = _database.select(_database.conversationSequences)
      ..where((table) => table.userId.equals(userId));

    final sequence = await sequenceQuery.getSingleOrNull();
    final requiredNextNumber = sessionNumber + 1;

    if (sequence == null) {
      await _database
          .into(_database.conversationSequences)
          .insert(
            ConversationSequencesCompanion.insert(
              userId: userId,
              nextSessionNumber: requiredNextNumber,
            ),
          );

      return;
    }

    if (sequence.nextSessionNumber < requiredNextNumber) {
      await (_database.update(
        _database.conversationSequences,
      )..where((table) => table.userId.equals(userId))).write(
        ConversationSequencesCompanion(
          nextSessionNumber: Value(requiredNextNumber),
        ),
      );
    }
  }

  // --------------------------------------------------
  // Message synchronization
  // --------------------------------------------------

  /// Imports remote messages without creating duplicates.
  ///
  /// The caller must synchronize any optimistic local user message
  /// before importing its remote counterpart.
  Future<void> upsertRemoteMessages({
    required String conversationId,
    required List<ChatMessage> remoteMessages,
  }) async {
    final localId = int.parse(conversationId);

    await _database.transaction(() async {
      // The current Django endpoint returns a chronological transcript but
      // does not yet expose reply_to. Until it does, derive the relationship
      // from the existing sequential request/response order and persist it.
      // An explicit API reply_to always takes precedence.
      String? unansweredUserMessageId;

      for (final message in remoteMessages) {
        Message? existing;

        if (message.clientMessageId != null) {
          final byClientId = _database.select(_database.messages)
            ..where(
              (table) =>
                  table.conversationId.equals(localId) &
                  table.clientMessageId.equals(message.clientMessageId!),
            );
          existing = await byClientId.getSingleOrNull();
        }

        if (existing == null) {
          final byRemoteId = _database.select(_database.messages)
            ..where(
              (table) =>
                  table.conversationId.equals(localId) &
                  table.remoteId.equals(message.id),
            );
          existing = await byRemoteId.getSingleOrNull();
        }

        if (message.sender == MessageSender.user) {
          final row = await _upsertRemoteMessageRow(
            conversationId: localId,
            message: message,
            existing: existing,
            replyTo: null,
          );
          unansweredUserMessageId =
              row.clientMessageId ?? row.remoteId ?? row.id.toString();
          continue;
        }

        final explicitReplyTo = message.replyTo;
        final resolvedReplyTo = explicitReplyTo == null
            ? unansweredUserMessageId
            : await _resolveLocalMessageReference(
                    conversationId: localId,
                    reference: explicitReplyTo,
                  ) ??
                  explicitReplyTo;

        await _upsertRemoteMessageRow(
          conversationId: localId,
          message: message,
          existing: existing,
          replyTo: resolvedReplyTo,
        );

        if (explicitReplyTo == null) {
          unansweredUserMessageId = null;
        }
      }
    });
  }

  Future<String?> _resolveLocalMessageReference({
    required int conversationId,
    required String reference,
  }) async {
    final query = _database.select(_database.messages)
      ..where(
        (table) =>
            table.conversationId.equals(conversationId) &
            (table.clientMessageId.equals(reference) |
                table.remoteId.equals(reference)),
      );
    final row = await query.getSingleOrNull();
    if (row == null) return null;
    return row.clientMessageId ?? row.remoteId ?? row.id.toString();
  }

  Future<Message> _upsertRemoteMessageRow({
    required int conversationId,
    required ChatMessage message,
    required Message? existing,
    required String? replyTo,
  }) async {
    final role = message.sender == MessageSender.user ? 'user' : 'assistant';

    if (existing != null) {
      await (_database.update(
        _database.messages,
      )..where((table) => table.id.equals(existing.id))).write(
        MessagesCompanion(
          role: Value(role),
          content: Value(message.content),
          createdAt: Value(message.createdAt),
          remoteId: Value(message.id),
          syncStatus: const Value(_syncSynced),
          clientMessageId: message.clientMessageId == null
              ? const Value.absent()
              : Value(message.clientMessageId),
          processingStatus: Value(message.processingStatus),
          replyTo: replyTo == null ? const Value.absent() : Value(replyTo),
          lastSyncError: const Value(null),
        ),
      );
      final refreshed = _database.select(_database.messages)
        ..where((table) => table.id.equals(existing.id));
      return refreshed.getSingle();
    }

    final insertedId = await _database
        .into(_database.messages)
        .insert(
          MessagesCompanion.insert(
            conversationId: conversationId,
            role: role,
            content: message.content,
            remoteId: Value(message.id),
            clientMessageId: Value(message.clientMessageId),
            syncStatus: const Value(_syncSynced),
            processingStatus: Value(message.processingStatus),
            createdAt: Value(message.createdAt),
            replyTo: Value(replyTo),
          ),
        );
    final inserted = _database.select(_database.messages)
      ..where((table) => table.id.equals(insertedId));
    return inserted.getSingle();
  }

  Future<void> setRemoteConversationId({
    required String conversationId,
    required String remoteId,
  }) async {
    final localId = int.parse(conversationId);

    await (_database.update(
      _database.conversations,
    )..where((table) => table.id.equals(localId))).write(
      ConversationsCompanion(
        remoteId: Value(remoteId),
        syncStatus: const Value(_syncSynced),
      ),
    );
  }

  // --------------------------------------------------
  // Messages
  // --------------------------------------------------

  @override
  Future<List<ChatMessage>> getMessages(String conversationId) async {
    final localId = int.parse(conversationId);

    final query = _database.select(_database.messages)
      ..where((table) => table.conversationId.equals(localId))
      ..orderBy([(table) => OrderingTerm.asc(table.createdAt)]);

    final rows = await query.get();

    return rows.map((row) {
      return ChatMessage(
        id: row.clientMessageId ?? row.remoteId ?? row.id.toString(),
        clientMessageId: row.clientMessageId,
        replyTo: row.replyTo,
        sender: row.role == 'user'
            ? MessageSender.user
            : MessageSender.assistant,
        content: row.content,
        createdAt: row.createdAt,
        processingStatus: row.processingStatus,
      );
    }).toList();
  }

  @override
  Future<void> addMessage({
    required String conversationId,
    required ChatMessage message,
  }) async {
    final localId = int.parse(conversationId);

    await _database.transaction(() async {
      Message? existing;
      if (message.clientMessageId != null) {
        final query = _database.select(_database.messages)
          ..where(
            (table) =>
                table.conversationId.equals(localId) &
                table.clientMessageId.equals(message.clientMessageId!),
          );
        existing = await query.getSingleOrNull();
      }

      if (existing == null) {
        await _database
            .into(_database.messages)
            .insert(
              MessagesCompanion.insert(
                conversationId: localId,
                role: message.sender == MessageSender.user
                    ? 'user'
                    : 'assistant',
                content: message.content,
                clientMessageId: Value(message.clientMessageId),
                createdAt: Value(message.createdAt),
                syncStatus: const Value(_syncPending),
                processingStatus: Value(message.processingStatus),
              ),
            );
      } else {
        await (_database.update(
          _database.messages,
        )..where((table) => table.id.equals(existing!.id))).write(
          MessagesCompanion(
            syncStatus: const Value(_syncPending),
            content: Value(message.content),
            processingStatus: Value(message.processingStatus),
            lastSyncError: const Value(null),
          ),
        );
      }

      await (_database.update(_database.conversations)
            ..where((table) => table.id.equals(localId)))
          .write(ConversationsCompanion(updatedAt: Value(DateTime.now())));
    });
  }

  /// Returns user messages still awaiting remote acknowledgement.
  /// Results are ordered so older messages are submitted first.
  Future<List<Message>> getPendingMessages({
    required String userId,
    int limit = 100,
  }) async {
    // Scope the queue to the active account and exclude conversations already
    // marked for deletion. This prevents deleted data from being uploaded.
    final conversationQuery = _database.select(_database.conversations)
      ..where(
        (table) =>
            table.userId.equals(userId) &
            table.syncStatus.isNotValue(_syncPendingDelete),
      );
    final activeConversationIds = (await conversationQuery.get())
        .map((conversation) => conversation.id)
        .toList();

    if (activeConversationIds.isEmpty) return const [];

    final query = _database.select(_database.messages)
      ..where(
        (table) =>
            table.role.equals('user') &
            table.syncStatus.equals(_syncPending) &
            table.conversationId.isIn(activeConversationIds),
      )
      ..orderBy([
        (table) => OrderingTerm.asc(table.createdAt),
        (table) => OrderingTerm.asc(table.id),
      ])
      ..limit(limit);

    return query.get();
  }

  /// Persists a client-generated idempotency key for legacy pending rows.
  Future<void> setClientMessageId({
    required int localMessageId,
    required String clientMessageId,
  }) async {
    await (_database.update(_database.messages)
          ..where((table) => table.id.equals(localMessageId)))
        .write(MessagesCompanion(clientMessageId: Value(clientMessageId)));
  }

  /// Records an attempt before making the corresponding network request.
  Future<void> recordMessageSyncAttempt(int localMessageId) async {
    final query = _database.select(_database.messages)
      ..where((table) => table.id.equals(localMessageId));
    final message = await query.getSingleOrNull();
    if (message == null) return;

    await (_database.update(
      _database.messages,
    )..where((table) => table.id.equals(localMessageId))).write(
      MessagesCompanion(
        syncAttempts: Value(message.syncAttempts + 1),
        lastSyncAttemptAt: Value(DateTime.now()),
        lastSyncError: const Value(null),
      ),
    );
  }

  /// Stores diagnostics without changing the pending state. A failed or
  /// interrupted request must remain eligible for a later retry.
  Future<void> recordMessageSyncFailure({
    required int localMessageId,
    required String error,
  }) async {
    await (_database.update(_database.messages)
          ..where((table) => table.id.equals(localMessageId)))
        .write(MessagesCompanion(lastSyncError: Value(error)));
  }

  Future<void> markUserMessageSynced({
    required String conversationId,
    required String clientMessageId,
    required String remoteMessageId,
    String processingStatus = 'PROCESSING',
  }) async {
    final localId = int.parse(conversationId);

    await (_database.update(_database.messages)..where(
          (table) =>
              table.conversationId.equals(localId) &
              table.clientMessageId.equals(clientMessageId) &
              table.role.equals('user'),
        ))
        .write(
          MessagesCompanion(
            remoteId: Value(remoteMessageId),
            syncStatus: const Value(_syncSynced),
            processingStatus: Value(processingStatus),
            lastSyncError: const Value(null),
          ),
        );
  }

  Future<void> addSyncedAssistantMessage({
    required String conversationId,
    required String remoteMessageId,
    required String content,
    required DateTime createdAt,
  }) async {
    final localId = int.parse(conversationId);

    final existingQuery = _database.select(_database.messages)
      ..where(
        (table) =>
            table.conversationId.equals(localId) &
            table.remoteId.equals(remoteMessageId),
      );

    final existingMessage = await existingQuery.getSingleOrNull();

    if (existingMessage != null) return;

    await _database
        .into(_database.messages)
        .insert(
          MessagesCompanion.insert(
            conversationId: localId,
            role: 'assistant',
            content: content,
            remoteId: Value(remoteMessageId),
            syncStatus: const Value(_syncSynced),
            createdAt: Value(createdAt),
          ),
        );
  }

  // --------------------------------------------------
  // Delete conversation
  // --------------------------------------------------

  @override
  Future<void> deleteConversation(String conversationId) async {
    final localId = int.parse(conversationId);

    await _database.transaction(() async {
      final query = _database.select(_database.conversations)
        ..where((table) => table.id.equals(localId));

      final conversation = await query.getSingleOrNull();

      if (conversation == null) return;

      if (conversation.remoteId != null) {
        await (_database.update(
          _database.conversations,
        )..where((table) => table.id.equals(localId))).write(
          const ConversationsCompanion(syncStatus: Value(_syncPendingDelete)),
        );
      } else {
        await (_database.delete(
          _database.conversations,
        )..where((table) => table.id.equals(localId))).go();
      }
    });
  }

  @override
  Future<void> deleteAllConversations(String userId) async {
    await _database.transaction(() async {
      final query = _database.select(_database.conversations)
        ..where((table) => table.userId.equals(userId));

      final conversations = await query.get();

      for (final conversation in conversations) {
        if (conversation.remoteId != null) {
          // Clear message content from this device immediately while retaining
          // the conversation tombstone needed to retry server-side deletion.
          await (_database.delete(
            _database.messages,
          )..where((table) => table.conversationId.equals(conversation.id))).go();

          await (_database.update(
            _database.conversations,
          )..where((table) => table.id.equals(conversation.id))).write(
            const ConversationsCompanion(syncStatus: Value(_syncPendingDelete)),
          );
        } else {
          await (_database.delete(
            _database.conversations,
          )..where((table) => table.id.equals(conversation.id))).go();
        }
      }
    });
  }
}
