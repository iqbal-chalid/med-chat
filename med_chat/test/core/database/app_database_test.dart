import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/core/database/app_database.dart';

void main() {
  late AppDatabase database;

  setUp(() {
    database = AppDatabase(NativeDatabase.memory());
  });

  tearDown(() async {
    await database.close();
  });

  group('AppDatabase', () {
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
}
