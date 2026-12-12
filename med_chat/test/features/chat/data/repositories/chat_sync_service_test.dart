import 'package:dio/dio.dart';
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/core/database/app_database.dart';
import 'package:med_chat/features/chat/data/datasources/remote_chat_data_source.dart';
import 'package:med_chat/features/chat/data/repositories/chat_sync_service.dart';
import 'package:med_chat/features/chat/data/repositories/drift_chat_repository.dart';
import 'package:med_chat/features/chat/data/repositories/remote_chat_repository.dart';
import 'package:med_chat/features/chat/models/chat_message.dart';

class FakeRemoteChatRepository extends RemoteChatRepository {
  FakeRemoteChatRepository() : super(RemoteChatDataSource(Dio()));

  final submittedMessages = <ChatMessage>[];
  final remoteTranscript = <ChatMessage>[];
  final assistantResponses = <String, String>{};
  final deletedConversationIds = <String>[];
  bool failMessageSubmission = false;
  bool failDeletion = false;

  @override
  Future<String> createConversation({
    required String userId,
    String title = 'New conversation',
  }) async => 'remote-conversation-1';

  @override
  Future<void> addMessage({
    required String conversationId,
    required ChatMessage message,
  }) async {
    submittedMessages.add(message);
    if (failMessageSubmission) throw StateError('Network unavailable');

    remoteTranscript.add(
      ChatMessage(
        id: 'remote-${message.clientMessageId}',
        clientMessageId: message.clientMessageId,
        sender: MessageSender.user,
        content: message.content,
        createdAt: message.createdAt,
        processingStatus: 'COMPLETED',
      ),
    );

    final answer = assistantResponses[message.content];
    if (answer != null) {
      remoteTranscript.add(
        ChatMessage(
          id: 'remote-assistant-${message.clientMessageId}',
          sender: MessageSender.assistant,
          content: answer,
          createdAt: message.createdAt.add(const Duration(milliseconds: 500)),
          processingStatus: 'COMPLETED',
        ),
      );
    }
  }

  @override
  Future<List<ChatMessage>> getMessages(String conversationId) async {
    return List<ChatMessage>.unmodifiable(remoteTranscript);
  }

  @override
  Future<void> deleteConversation(String conversationId) async {
    if (failDeletion) throw StateError('Network unavailable');
    deletedConversationIds.add(conversationId);
  }
}

void main() {
  late AppDatabase database;
  late DriftChatRepository localRepository;
  late FakeRemoteChatRepository remoteRepository;
  late ChatSyncService syncService;

  const userId = 'sync-test-user';

  setUp(() {
    database = AppDatabase(NativeDatabase.memory());
    localRepository = DriftChatRepository(database);
    remoteRepository = FakeRemoteChatRepository();
    syncService = ChatSyncService(
      localRepository: localRepository,
      remoteRepository: remoteRepository,
      userId: userId,
    );
  });

  tearDown(() async {
    await database.close();
  });

  Future<String> addPendingMessage({
    String clientId = 'client-message-1',
    String? conversationId,
    String content = 'Please help me find a doctor.',
    DateTime? createdAt,
  }) async {
    conversationId ??= await localRepository.createConversation(userId: userId);
    await localRepository.addMessage(
      conversationId: conversationId,
      message: ChatMessage(
        id: clientId,
        clientMessageId: clientId,
        sender: MessageSender.user,
        content: content,
        createdAt: createdAt ?? DateTime.utc(2026, 12, 12, 10),
        processingStatus: 'PROCESSING',
      ),
    );
    return conversationId;
  }

  group('ChatSyncService', () {
    test(
      'synchronizes pending messages and records the remote identity',
      () async {
        final conversationId = await addPendingMessage();

        await syncService.syncPendingWork();

        final pending = await localRepository.getPendingMessages(
          userId: userId,
        );
        final localMessages = await localRepository.getMessages(conversationId);
        final stored = await database.select(database.messages).getSingle();

        expect(pending, isEmpty);
        expect(remoteRepository.submittedMessages, hasLength(1));
        expect(
          remoteRepository.submittedMessages.single.clientMessageId,
          'client-message-1',
        );
        expect(
          await localRepository.getRemoteConversationId(conversationId),
          'remote-conversation-1',
        );
        expect(stored.syncStatus, 'synced');
        expect(stored.remoteId, 'remote-client-message-1');
        expect(stored.syncAttempts, 1);
        expect(localMessages, hasLength(1));
        expect(localMessages.single.id, 'client-message-1');
      },
    );

    test(
      'keeps failed work pending and retries with the same client UUID',
      () async {
        await addPendingMessage();
        remoteRepository.failMessageSubmission = true;

        await syncService.syncPendingWork();

        var pending = await localRepository.getPendingMessages(userId: userId);
        var stored = await database.select(database.messages).getSingle();
        expect(pending, hasLength(1));
        expect(stored.syncStatus, 'pending');
        expect(stored.syncAttempts, 1);
        expect(stored.lastSyncError, contains('Network unavailable'));

        remoteRepository.failMessageSubmission = false;
        await syncService.syncPendingWork();

        pending = await localRepository.getPendingMessages(userId: userId);
        stored = await database.select(database.messages).getSingle();
        expect(pending, isEmpty);
        expect(stored.syncAttempts, 2);
        expect(
          remoteRepository.submittedMessages.map(
            (message) => message.clientMessageId,
          ),
          ['client-message-1', 'client-message-1'],
        );
      },
    );

    test('reconciles two pending questions with their distinct assistant replies', () async {
      final conversationId = await localRepository.createConversation(
        userId: userId,
      );
      const firstQuestion = 'besok ada dokter apa nggak??';
      const firstAnswer =
          'Anda mencari dokter spesialis apa? Contohnya dokter umum, jantung, anak, atau kulit.';
      const secondQuestion = 'minggu depan ada dokter umum nggak?';
      const secondAnswer =
          'Maaf, tidak ditemukan dokter General Practice yang tersedia pada 2026-12-13.';

      remoteRepository.assistantResponses[firstQuestion] = firstAnswer;
      remoteRepository.assistantResponses[secondQuestion] = secondAnswer;

      await addPendingMessage(
        clientId: 'client-question-1',
        conversationId: conversationId,
        content: firstQuestion,
        createdAt: DateTime.utc(2026, 12, 12, 10),
      );
      await addPendingMessage(
        clientId: 'client-question-2',
        conversationId: conversationId,
        content: secondQuestion,
        createdAt: DateTime.utc(2026, 12, 12, 10, 1),
      );

      await syncService.syncPendingWork();

      var messages = await localRepository.getMessages(conversationId);
      expect(messages, hasLength(4));
      expect(messages.map((message) => message.content).toList(), [
        firstQuestion,
        firstAnswer,
        secondQuestion,
        secondAnswer,
      ]);
      expect(messages.map((message) => message.sender).toList(), [
        MessageSender.user,
        MessageSender.assistant,
        MessageSender.user,
        MessageSender.assistant,
      ]);

      // Replaying the full server transcript must update existing rows,
      // not insert another copy of either assistant response.
      await localRepository.upsertRemoteMessages(
        conversationId: conversationId,
        remoteMessages: remoteRepository.remoteTranscript,
      );

      messages = await localRepository.getMessages(conversationId);
      expect(messages, hasLength(4));
      expect(
        messages.where((message) => message.content == firstAnswer),
        hasLength(1),
      );
      expect(
        messages.where((message) => message.content == secondAnswer),
        hasLength(1),
      );
    });

    test('retries pending conversation deletions', () async {
      final conversationId = await localRepository.createConversation(
        userId: userId,
      );
      await localRepository.setRemoteConversationId(
        conversationId: conversationId,
        remoteId: 'remote-conversation-delete',
      );
      await localRepository.deleteConversation(conversationId);

      remoteRepository.failDeletion = true;
      await syncService.syncPendingWork();
      expect(
        await localRepository.getPendingDeleteConversations(userId: userId),
        hasLength(1),
      );

      remoteRepository.failDeletion = false;
      await syncService.syncPendingWork();
      expect(
        await localRepository.getPendingDeleteConversations(userId: userId),
        isEmpty,
      );
      expect(remoteRepository.deletedConversationIds, [
        'remote-conversation-delete',
      ]);
    });

    test('concurrent sync requests share one in-flight pass', () async {
      await addPendingMessage();

      await Future.wait([
        syncService.syncPendingWork(),
        syncService.syncPendingWork(),
        syncService.syncPendingWork(),
      ]);

      expect(remoteRepository.submittedMessages, hasLength(1));
    });
  });
}
