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

      // Repair default titles using the first user message.
      // This also fixes conversations created before this update.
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

  Future<String?> getRemoteConversationId(String conversationId) async {
    final localId = int.parse(conversationId);

    final query = _database.select(_database.conversations)
      ..where((table) => table.id.equals(localId));

    final conversation = await query.getSingleOrNull();

    return conversation?.remoteId;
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
        id: row.id.toString(),
        sender: row.role == 'user'
            ? MessageSender.user
            : MessageSender.assistant,
        content: row.content,
        createdAt: row.createdAt,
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
      await _database
          .into(_database.messages)
          .insert(
            MessagesCompanion.insert(
              conversationId: localId,
              role: message.sender == MessageSender.user ? 'user' : 'assistant',
              content: message.content,
              createdAt: Value(message.createdAt),
              syncStatus: const Value(_syncPending),
            ),
          );

      await (_database.update(_database.conversations)
            ..where((table) => table.id.equals(localId)))
          .write(ConversationsCompanion(updatedAt: Value(DateTime.now())));
    });
  }

  Future<void> markUserMessageSynced({
    required String conversationId,
    required String content,
    required DateTime createdAt,
    required String remoteMessageId,
  }) async {
    final localId = int.parse(conversationId);

    await (_database.update(_database.messages)..where(
          (table) =>
              table.conversationId.equals(localId) &
              table.role.equals('user') &
              table.content.equals(content) &
              table.createdAt.equals(createdAt) &
              table.syncStatus.equals(_syncPending),
        ))
        .write(
          MessagesCompanion(
            remoteId: Value(remoteMessageId),
            syncStatus: const Value(_syncSynced),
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
      ..where((table) => table.remoteId.equals(remoteMessageId));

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
