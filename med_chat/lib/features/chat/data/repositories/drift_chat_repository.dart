import 'package:drift/drift.dart';

import '../../../../core/database/app_database.dart';
import '../../domain/repositories/chat_repository.dart';
import '../../models/chat_message.dart';

class DriftChatRepository implements ChatRepository {
  DriftChatRepository(this._database);

  final AppDatabase _database;

  @override
  Future<List<ConversationSummary>> getConversations(String userId) async {
    final query = _database.select(_database.conversations)
      ..where((table) => table.userId.equals(userId))
      ..orderBy([(table) => OrderingTerm.desc(table.updatedAt)]);

    final rows = await query.get();

    return rows
        .map(
          (row) => ConversationSummary(
            id: row.id.toString(),
            sessionNumber: row.sessionNumber,
            title: row.title,
            createdAt: row.createdAt,
            updatedAt: row.updatedAt,
          ),
        )
        .toList();
  }

  @override
  Future<String> createConversation({
    required String userId,
    String title = 'New conversation',
  }) async {
    return _database.transaction(() async {
      final sequenceQuery = _database.select(_database.conversationSequences)
        ..where((table) => table.userId.equals(userId));

      final existingSequence = await sequenceQuery.getSingleOrNull();

      late final int sessionNumber;

      if (existingSequence == null) {
        // Initialize the sequence using the highest existing session number.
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
            ),
          );

      return id.toString();
    });
  }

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

    await _database
        .into(_database.messages)
        .insert(
          MessagesCompanion.insert(
            conversationId: localId,
            role: message.sender == MessageSender.user ? 'user' : 'assistant',
            content: message.content,
            createdAt: Value(message.createdAt),
          ),
        );

    await (_database.update(_database.conversations)
          ..where((table) => table.id.equals(localId)))
        .write(ConversationsCompanion(updatedAt: Value(DateTime.now())));
  }

  @override
  Future<void> deleteConversation(String conversationId) async {
    final localId = int.parse(conversationId);

    await (_database.delete(
      _database.conversations,
    )..where((table) => table.id.equals(localId))).go();
  }

  @override
  Future<void> deleteAllConversations(String userId) async {
    await (_database.delete(
      _database.conversations,
    )..where((table) => table.userId.equals(userId))).go();
  }

  @override
  Future<void> resetDemoData(String userId) async {
    await _database.transaction(() async {
      await deleteAllConversations(userId);

      final conversationId = await createConversation(
        userId: userId,
        title: 'Welcome to MedChat',
      );

      final now = DateTime.now();

      final sampleMessages = [
        ChatMessage(
          id: '1',
          sender: MessageSender.assistant,
          content:
              "Hello! I'm your MedChat assistant. How can I help you today?",
          createdAt: now.subtract(const Duration(minutes: 3)),
        ),
        ChatMessage(
          id: '2',
          sender: MessageSender.user,
          content: "I've been having a headache since yesterday.",
          createdAt: now.subtract(const Duration(minutes: 2)),
        ),
        ChatMessage(
          id: '3',
          sender: MessageSender.assistant,
          content:
              'I\'m sorry to hear that. Could you tell me where the headache '
              'is located and how severe it feels?',
          createdAt: now.subtract(const Duration(minutes: 1)),
        ),
      ];

      for (final message in sampleMessages) {
        await addMessage(conversationId: conversationId, message: message);
      }
    });
  }
}
