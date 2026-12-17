import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/core/database/app_database.dart';
import 'package:med_chat/features/chat/data/repositories/drift_chat_repository.dart';
import 'package:med_chat/features/chat/models/chat_message.dart';

void main() {
  late AppDatabase database;
  late DriftChatRepository repository;

  setUp(() {
    database = AppDatabase(NativeDatabase.memory());
    repository = DriftChatRepository(database);
  });

  tearDown(() async {
    await database.close();
  });

  group('DriftChatRepository synchronization persistence', () {
    test('pending user messages are returned in chronological order', () async {
      final conversationId = await repository.createConversation(
        userId: 'test-user',
      );
      final firstTime = DateTime.utc(2026, 12, 12, 9);
      final secondTime = DateTime.utc(2026, 12, 12, 10);

      await repository.addMessage(
        conversationId: conversationId,
        message: ChatMessage(
          id: 'client-message-2',
          clientMessageId: 'client-message-2',
          sender: MessageSender.user,
          content: 'Second message',
          createdAt: secondTime,
        ),
      );
      await repository.addMessage(
        conversationId: conversationId,
        message: ChatMessage(
          id: 'client-message-1',
          clientMessageId: 'client-message-1',
          sender: MessageSender.user,
          content: 'First message',
          createdAt: firstTime,
        ),
      );

      final pending = await repository.getPendingMessages(userId: 'test-user');

      expect(pending, hasLength(2));
      expect(pending.map((message) => message.clientMessageId), [
        'client-message-1',
        'client-message-2',
      ]);
    });

    test('sync attempt and failure diagnostics persist without clearing pending state', () async {
      final conversationId = await repository.createConversation(
        userId: 'test-user',
      );
      await repository.addMessage(
        conversationId: conversationId,
        message: ChatMessage(
          id: 'client-message-1',
          clientMessageId: 'client-message-1',
          sender: MessageSender.user,
          content: 'Retry me',
          createdAt: DateTime.utc(2026, 12, 12),
        ),
      );
      final inserted = await (database.select(database.messages)).getSingle();

      await repository.recordMessageSyncAttempt(inserted.id);
      await repository.recordMessageSyncFailure(
        localMessageId: inserted.id,
        error: 'Network unavailable',
      );

      final updated = await (database.select(
        database.messages,
      )..where((table) => table.id.equals(inserted.id))).getSingle();
      final pending = await repository.getPendingMessages(userId: 'test-user');

      expect(updated.syncAttempts, 1);
      expect(updated.lastSyncAttemptAt, isNotNull);
      expect(updated.lastSyncError, 'Network unavailable');
      expect(updated.syncStatus, 'pending');
      expect(pending, hasLength(1));
    });

    test(
      'remote transcript without client UUID preserves the local UUID',
      () async {
        final conversationId = await repository.createConversation(
          userId: 'test-user',
        );
        await repository.addMessage(
          conversationId: conversationId,
          message: ChatMessage(
            id: 'client-message-1',
            clientMessageId: 'client-message-1',
            sender: MessageSender.user,
            content: 'Hello',
            createdAt: DateTime.utc(2026, 12, 12),
          ),
        );

        await repository.markUserMessageSynced(
          conversationId: conversationId,
          clientMessageId: 'client-message-1',
          remoteMessageId: 'remote-message-1',
        );
        await repository.upsertRemoteMessages(
          conversationId: conversationId,
          remoteMessages: [
            ChatMessage(
              id: 'remote-message-1',
              sender: MessageSender.user,
              content: 'Hello',
              createdAt: DateTime.utc(2026, 12, 12),
            ),
          ],
        );

        final messages = await repository.getMessages(conversationId);

        expect(messages, hasLength(1));
        expect(messages.single.id, 'client-message-1');
        expect(messages.single.clientMessageId, 'client-message-1');
      },
    );

    test('failed remote deletion leaves a durable tombstone', () async {
      final conversationId = await repository.createConversation(
        userId: 'test-user',
      );
      await repository.setRemoteConversationId(
        conversationId: conversationId,
        remoteId: 'remote-conversation-1',
      );
      await repository.addMessage(
        conversationId: conversationId,
        message: ChatMessage(
          id: 'client-message-1',
          clientMessageId: 'client-message-1',
          sender: MessageSender.user,
          content: 'Keep until remote deletion is confirmed',
          createdAt: DateTime.utc(2026, 12, 12),
        ),
      );

      await repository.deleteConversation(conversationId);

      final pendingDeletes = await repository.getPendingDeleteConversations(
        userId: 'test-user',
      );
      final visibleConversations = await repository.getConversations(
        'test-user',
      );
      final pendingMessages = await repository.getPendingMessages(
        userId: 'test-user',
      );
      final retainedMessages = await repository.getMessages(conversationId);

      expect(pendingDeletes, hasLength(1));
      expect(pendingDeletes.single.remoteId, 'remote-conversation-1');
      expect(visibleConversations, isEmpty);
      expect(pendingMessages, isEmpty);
      expect(retainedMessages, hasLength(1));
    });

    test(
      'delete all clears local message content and retains remote tombstones',
      () async {
        final remoteConversationId = await repository.createConversation(
          userId: 'test-user',
        );
        await repository.setRemoteConversationId(
          conversationId: remoteConversationId,
          remoteId: 'remote-conversation-1',
        );
        await repository.addMessage(
          conversationId: remoteConversationId,
          message: ChatMessage(
            id: 'remote-client-message',
            clientMessageId: 'remote-client-message',
            sender: MessageSender.user,
            content: 'Sensitive conversation content',
            createdAt: DateTime.utc(2026, 12, 12),
          ),
        );

        final localConversationId = await repository.createConversation(
          userId: 'test-user',
        );
        await repository.addMessage(
          conversationId: localConversationId,
          message: ChatMessage(
            id: 'local-client-message',
            clientMessageId: 'local-client-message',
            sender: MessageSender.user,
            content: 'Local-only conversation content',
            createdAt: DateTime.utc(2026, 12, 12),
          ),
        );

        await repository.deleteAllConversations('test-user');

        expect(await repository.getConversations('test-user'), isEmpty);
        expect(
          await repository.getPendingDeleteConversations(userId: 'test-user'),
          hasLength(1),
        );
        expect(await repository.getMessages(remoteConversationId), isEmpty);
        expect(await repository.getMessages(localConversationId), isEmpty);
        expect(
          await repository.getPendingMessages(userId: 'test-user'),
          isEmpty,
        );
      },
    );

    test(
      'confirmed deletion removes the tombstone and cascades messages',
      () async {
        final conversationId = await repository.createConversation(
          userId: 'test-user',
        );
        await repository.setRemoteConversationId(
          conversationId: conversationId,
          remoteId: 'remote-conversation-1',
        );
        await repository.addMessage(
          conversationId: conversationId,
          message: ChatMessage(
            id: 'client-message-1',
            clientMessageId: 'client-message-1',
            sender: MessageSender.user,
            content: 'Delete after server confirms',
            createdAt: DateTime.utc(2026, 12, 12),
          ),
        );

        await repository.deleteConversation(conversationId);
        await repository.completeConversationDeletion(conversationId);

        expect(
          await repository.getPendingDeleteConversations(userId: 'test-user'),
          isEmpty,
        );
        expect(await repository.getMessages(conversationId), isEmpty);
      },
    );

    test(
      'persists assistant replyTo association from remote transcript',
      () async {
        final conversationId = await repository.createConversation(
          userId: 'test-user',
        );
        await repository.addMessage(
          conversationId: conversationId,
          message: ChatMessage(
            id: 'client-user-1',
            clientMessageId: 'client-user-1',
            sender: MessageSender.user,
            content: 'Question one',
            createdAt: DateTime.utc(2026, 12, 12, 9),
          ),
        );
        await repository.addMessage(
          conversationId: conversationId,
          message: ChatMessage(
            id: 'client-user-2',
            clientMessageId: 'client-user-2',
            sender: MessageSender.user,
            content: 'Question two',
            createdAt: DateTime.utc(2026, 12, 12, 9, 1),
          ),
        );

        await repository.upsertRemoteMessages(
          conversationId: conversationId,
          remoteMessages: [
            ChatMessage(
              id: 'remote-user-1',
              clientMessageId: 'client-user-1',
              sender: MessageSender.user,
              content: 'Question one',
              createdAt: DateTime.utc(2026, 12, 12, 9),
            ),
            ChatMessage(
              id: 'remote-assistant-1',
              sender: MessageSender.assistant,
              content: 'Answer one',
              createdAt: DateTime.utc(2026, 12, 12, 9, 0, 1),
            ),
            ChatMessage(
              id: 'remote-user-2',
              clientMessageId: 'client-user-2',
              sender: MessageSender.user,
              content: 'Question two',
              createdAt: DateTime.utc(2026, 12, 12, 9, 1),
            ),
            ChatMessage(
              id: 'remote-assistant-2',
              sender: MessageSender.assistant,
              content: 'Answer two',
              createdAt: DateTime.utc(2026, 12, 12, 9, 1, 1),
            ),
          ],
        );

        final messages = await repository.getMessages(conversationId);
        final firstAnswer = messages.singleWhere(
          (message) => message.id == 'remote-assistant-1',
        );
        final secondAnswer = messages.singleWhere(
          (message) => message.id == 'remote-assistant-2',
        );

        expect(firstAnswer.replyTo, 'client-user-1');
        expect(secondAnswer.replyTo, 'client-user-2');
      },
    );
  });
}
