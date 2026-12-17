import 'dart:io';

import 'package:drift/drift.dart' hide isNull;
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/core/database/app_database.dart';

void main() {
  group('AppDatabase', () {
    late AppDatabase database;

    setUp(() {
      database = AppDatabase(NativeDatabase.memory());
    });

    tearDown(() async {
      await database.close();
    });

    test('should create a conversation', () async {
      final conversationId = await database
          .into(database.conversations)
          .insert(ConversationsCompanion.insert());

      final conversation = await (database.select(
        database.conversations,
      )..where((table) => table.id.equals(conversationId))).getSingle();

      expect(conversation.id, conversationId);
      expect(conversation.title, 'New conversation');
    });

    test('should insert messages into a conversation', () async {
      final conversationId = await database
          .into(database.conversations)
          .insert(ConversationsCompanion.insert());

      await database
          .into(database.messages)
          .insert(
            MessagesCompanion.insert(
              conversationId: conversationId,
              role: 'user',
              content: 'Hello MedChat!',
            ),
          );

      final messages = await (database.select(
        database.messages,
      )..where((table) => table.conversationId.equals(conversationId))).get();

      expect(messages, hasLength(1));
      expect(messages.first.content, 'Hello MedChat!');
      expect(messages.first.role, 'user');
    });

    test(
      'should cascade delete messages when conversation is deleted',
      () async {
        final conversationId = await database
            .into(database.conversations)
            .insert(ConversationsCompanion.insert());

        await database
            .into(database.messages)
            .insert(
              MessagesCompanion.insert(
                conversationId: conversationId,
                role: 'user',
                content: 'Test message',
              ),
            );

        await (database.delete(
          database.conversations,
        )..where((table) => table.id.equals(conversationId))).go();

        final remainingMessages = await database
            .select(database.messages)
            .get();

        expect(remainingMessages, isEmpty);
      },
    );
  });

  group('AppDatabase migrations', () {
    test('upgrades a version 5 database and preserves pending work', () async {
      final legacyExecutor = NativeDatabase.memory(
        setup: (sqlite) {
          sqlite.execute('''
            CREATE TABLE conversations (
              id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
              user_id TEXT NOT NULL DEFAULT 'demo-user-001',
              remote_id TEXT,
              session_number INTEGER NOT NULL DEFAULT 0,
              title TEXT NOT NULL DEFAULT 'New conversation',
              sync_status TEXT NOT NULL DEFAULT 'pending',
              created_at INTEGER NOT NULL,
              updated_at INTEGER NOT NULL
            )
          ''');
          sqlite.execute('''
            CREATE TABLE conversation_sequences (
              user_id TEXT NOT NULL PRIMARY KEY,
              next_session_number INTEGER NOT NULL
            )
          ''');
          sqlite.execute('''
            CREATE TABLE messages (
              id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
              conversation_id INTEGER NOT NULL
                REFERENCES conversations (id) ON DELETE CASCADE,
              role TEXT NOT NULL,
              content TEXT NOT NULL,
              remote_id TEXT,
              client_message_id TEXT,
              sync_status TEXT NOT NULL DEFAULT 'pending',
              created_at INTEGER NOT NULL,
              status TEXT NOT NULL DEFAULT 'sent'
            )
          ''');
          sqlite.execute('''
            INSERT INTO conversations (
              id, user_id, session_number, title, sync_status,
              created_at, updated_at
            ) VALUES (1, 'legacy-user', 1, 'Legacy chat', 'pending', 0, 0)
          ''');
          sqlite.execute('''
            INSERT INTO messages (
              id, conversation_id, role, content, sync_status, created_at
            ) VALUES (1, 1, 'user', 'Pending before upgrade', 'pending', 0)
          ''');
          sqlite.execute('PRAGMA user_version = 5');
        },
      );
      final upgradedDatabase = AppDatabase(legacyExecutor);

      try {
        final upgradedMessage = await upgradedDatabase
            .select(upgradedDatabase.messages)
            .getSingle();

        expect(upgradedDatabase.schemaVersion, 9);
        expect(upgradedMessage.content, 'Pending before upgrade');
        expect(upgradedMessage.syncStatus, 'pending');
        expect(upgradedMessage.processingStatus, 'PROCESSING');
        expect(upgradedMessage.syncAttempts, 0);
        expect(upgradedMessage.lastSyncAttemptAt, isNull);
        expect(upgradedMessage.lastSyncError, isNull);
        expect(upgradedMessage.replyTo, isNull);
      } finally {
        await upgradedDatabase.close();
      }
    });


    test('creates and reads locally persisted appointments', () async {
      final database = AppDatabase(NativeDatabase.memory());
      try {
        await database.upsertAppointment({
        'remote_id': 'appointment-1',
        'booking_key': 'booking-key-1',
        'user_id': 'account-1',
        'assignment_id': 12,
        'doctor_name': 'Dr. Test',
        'facility_name': 'Test Clinic',
        'facility_address': 'Jakarta',
        'specialty_name': 'General Practice',
        'appointment_date': '2026-12-22',
        'scheduled_end_at': '2026-12-22T08:30:00+07:00',
        'start_time': '08:00',
        'end_time': '08:30',
        'consultation_fee': '150000.00',
        'status': 'CONFIRMED',
        'reason': 'Checkup',
        'patient_notes': '',
        'created_at': '2026-12-17T08:00:00',
        'updated_at': '2026-12-17T08:00:00',
        });

        final appointments = await database.getAppointments('account-1');
        expect(appointments, hasLength(1));
        expect(appointments.single.read<String>('doctor_name'), 'Dr. Test');
        expect(appointments.single.read<String>('status'), 'CONFIRMED');

        final otherAccountAppointments = await database.getAppointments('account-2');
        expect(otherAccountAppointments, isEmpty);
      } finally {
        await database.close();
      }
    });

    test('persists replyTo after closing and reopening the database', () async {
      final directory = await Directory.systemTemp.createTemp(
        'medchat-reply-to-',
      );
      final file = File('${directory.path}/med_chat.sqlite');

      final firstDatabase = AppDatabase(NativeDatabase(file));
      try {
        final conversationId = await firstDatabase
            .into(firstDatabase.conversations)
            .insert(ConversationsCompanion.insert());

        final userId = await firstDatabase
            .into(firstDatabase.messages)
            .insert(
              MessagesCompanion.insert(
                conversationId: conversationId,
                role: 'user',
                content: 'Question',
                clientMessageId: const Value('client-user-1'),
              ),
            );

        await firstDatabase
            .into(firstDatabase.messages)
            .insert(
              MessagesCompanion.insert(
                conversationId: conversationId,
                role: 'assistant',
                content: 'Answer',
                remoteId: const Value('remote-assistant-1'),
                replyTo: const Value('client-user-1'),
              ),
            );
        expect(userId, greaterThan(0));
      } finally {
        await firstDatabase.close();
      }

      final reopenedDatabase = AppDatabase(NativeDatabase(file));
      try {
        final assistant = await (reopenedDatabase.select(
          reopenedDatabase.messages,
        )..where((table) => table.role.equals('assistant'))).getSingle();

        expect(assistant.replyTo, 'client-user-1');
        expect(assistant.content, 'Answer');
      } finally {
        await reopenedDatabase.close();
        await directory.delete(recursive: true);
      }
    });
  });
}
