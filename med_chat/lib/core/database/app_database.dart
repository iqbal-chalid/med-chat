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
  int get schemaVersion => 9;

  @override
  MigrationStrategy get migration => MigrationStrategy(
    onCreate: (m) async {
      await m.createAll();
      await _createAppointmentsTable();
      await customStatement(
        "ALTER TABLE appointments ADD COLUMN scheduled_end_at TEXT NOT NULL DEFAULT ''",
      );
    },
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

      if (from < 4) {
        // Add synchronization fields to conversations.
        await m.addColumn(conversations, conversations.remoteId);
        await m.addColumn(conversations, conversations.syncStatus);

        // Add synchronization fields to messages.
        await m.addColumn(messages, messages.remoteId);
        await m.addColumn(messages, messages.syncStatus);

        // Existing records belong to the previous local Demo Account.
        // Keep them local instead of uploading them to a real account.
        await customStatement('''
              UPDATE conversations
              SET sync_status = 'local'
            ''');

        await customStatement('''
              UPDATE messages
              SET sync_status = 'local'
            ''');
      }

      if (from < 5) {
        await m.addColumn(messages, messages.clientMessageId);
      }

      if (from < 6) {
        // Persist server processing state and local synchronization diagnostics
        // so pending work can be recovered after application termination.
        await m.addColumn(messages, messages.processingStatus);
        await m.addColumn(messages, messages.syncAttempts);
        await m.addColumn(messages, messages.lastSyncAttemptAt);
        await m.addColumn(messages, messages.lastSyncError);

        // Existing unsynchronized user messages are still awaiting server
        // processing, so don't mark them completed during the upgrade.
        await customStatement('''
          UPDATE messages
          SET processing_status = 'PROCESSING'
          WHERE role = 'user' AND sync_status = 'pending'
        ''');
      }

      if (from < 7) {
        // Add the durable assistant-response -> user-message relationship.
        // Existing messages remain valid with a null reply_to.
        await m.addColumn(messages, messages.replyTo);
      }

      if (from < 8) {
        await _createAppointmentsTable();
      }

      if (from < 9) {
        await customStatement(
          "ALTER TABLE appointments ADD COLUMN scheduled_end_at TEXT NOT NULL DEFAULT ''",
        );
      }
    },
    beforeOpen: (details) async {
      await customStatement('PRAGMA foreign_keys = ON');
    },
  );

  Future<void> _createAppointmentsTable() async {
    await customStatement("""
      CREATE TABLE IF NOT EXISTS appointments (
        local_id INTEGER PRIMARY KEY AUTOINCREMENT,
        remote_id TEXT NOT NULL UNIQUE,
        booking_key TEXT NOT NULL UNIQUE,
        user_id TEXT NOT NULL,
        assignment_id INTEGER NOT NULL,
        doctor_name TEXT NOT NULL,
        facility_name TEXT NOT NULL,
        facility_address TEXT NOT NULL DEFAULT '',
        specialty_name TEXT NOT NULL DEFAULT '',
        appointment_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        consultation_fee TEXT NOT NULL DEFAULT '0',
        status TEXT NOT NULL,
        sync_status TEXT NOT NULL DEFAULT 'synced',
        reason TEXT NOT NULL DEFAULT '',
        patient_notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    """);
    await customStatement("""
      CREATE INDEX IF NOT EXISTS idx_appointments_user_date
      ON appointments(user_id, appointment_date, start_time)
    """);
  }

  Future<List<QueryRow>> getAppointments(String userId) {
    return customSelect(
      "SELECT * FROM appointments WHERE user_id = ? ORDER BY appointment_date ASC, start_time ASC",
      variables: [Variable.withString(userId)],
    ).get();
  }

  Future<void> upsertAppointment(Map<String, Object?> values) async {
    await customStatement(
      """
      INSERT INTO appointments (
        remote_id, booking_key, user_id, assignment_id, doctor_name,
        facility_name, facility_address, specialty_name, appointment_date,
        scheduled_end_at, start_time, end_time, consultation_fee, status, sync_status,
        reason, patient_notes, created_at, updated_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'synced', ?, ?, ?, ?)
      ON CONFLICT(remote_id) DO UPDATE SET
        doctor_name=excluded.doctor_name,
        facility_name=excluded.facility_name,
        facility_address=excluded.facility_address,
        specialty_name=excluded.specialty_name,
        appointment_date=excluded.appointment_date,
        scheduled_end_at=excluded.scheduled_end_at,
        start_time=excluded.start_time,
        end_time=excluded.end_time,
        consultation_fee=excluded.consultation_fee,
        status=excluded.status,
        reason=excluded.reason,
        patient_notes=excluded.patient_notes,
        updated_at=excluded.updated_at
      """,
      [
        values['remote_id'], values['booking_key'], values['user_id'],
        values['assignment_id'], values['doctor_name'], values['facility_name'],
        values['facility_address'] ?? '', values['specialty_name'] ?? '',
        values['appointment_date'], values['scheduled_end_at'] ?? '',
        values['start_time'], values['end_time'], values['consultation_fee'] ?? '0',
        values['status'], values['reason'] ?? '', values['patient_notes'] ?? '',
        values['created_at'], values['updated_at'],
      ],
    );
  }
}
