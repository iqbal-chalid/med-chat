import 'package:drift/drift.dart';
import 'package:drift_flutter/drift_flutter.dart';

import 'tables/conversations.dart';
import 'tables/conversation_sequences.dart';
import 'tables/messages.dart';

part 'app_database.g.dart';

@DriftDatabase(tables: [Conversations, ConversationSequences, Messages])
class AppDatabase extends _$AppDatabase {
  AppDatabase([QueryExecutor? executor])
    : super(
        executor ??
            driftDatabase(
              name: 'med_chat',
              web: DriftWebOptions(
                sqlite3Wasm: Uri.parse('sqlite3.wasm'),
                driftWorker: Uri.parse('drift_worker.js'),
              ),
            ),
      );

  @override
  int get schemaVersion => 3;

  @override
  MigrationStrategy get migration => MigrationStrategy(
    onUpgrade: (m, from, to) async {
      if (from < 2) {
        await m.addColumn(conversations, conversations.userId);
      }

      if (from < 3) {
        await m.addColumn(conversations, conversations.sessionNumber);

        await m.createTable(conversationSequences);

        // Assign sequential session numbers to existing conversations.
        final existingConversations = await customSelect('''
          SELECT id, user_id
          FROM conversations
          ORDER BY user_id, created_at, id
          ''').get();

        final nextNumbers = <String, int>{};

        for (final row in existingConversations) {
          final id = row.read<int>('id');
          final userId = row.read<String>('user_id');

          final sessionNumber = nextNumbers[userId] ?? 1;

          await customUpdate(
            '''
            UPDATE conversations
            SET session_number = ?
            WHERE id = ?
            ''',
            variables: [Variable.withInt(sessionNumber), Variable.withInt(id)],
          );

          nextNumbers[userId] = sessionNumber + 1;
        }

        // Initialize one sequence record for each existing user.
        for (final entry in nextNumbers.entries) {
          await customUpdate(
            '''
            INSERT INTO conversation_sequences
              (user_id, next_session_number)
            VALUES (?, ?)
            ''',
            variables: [
              Variable.withString(entry.key),
              Variable.withInt(entry.value),
            ],
          );
        }
      }
    },
    beforeOpen: (details) async {
      await customStatement('PRAGMA foreign_keys = ON');
    },
  );
}
