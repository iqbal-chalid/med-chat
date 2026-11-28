import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/features/chat/domain/repositories/chat_repository.dart';
import 'package:med_chat/features/chat/models/chat_message.dart';
import 'package:med_chat/features/chat/presentation/cubit/chat_cubit.dart';

void main() {
  group('ChatCubit', () {
    late ChatCubit chatCubit;
    late FakeChatRepository repository;

    setUp(() {
      repository = FakeChatRepository();

      chatCubit = ChatCubit(
        repository: repository,
        userId: 'demo-user-001',
        isDemoUser: false,
      );
    });

    tearDown(() {
      chatCubit.close();
    });

    test('initial state has an empty message list', () {
      expect(chatCubit.state.messages, isEmpty);
      expect(chatCubit.state.activeConversationId, isNull);
    });

    test('initializes an empty conversation for a new user', () async {
      await chatCubit.initialize();

      expect(chatCubit.state.messages, isEmpty);
      expect(chatCubit.state.activeConversationId, isNotNull);
      expect(chatCubit.state.conversations, hasLength(1));
    });

    test('adds and persists a user message', () async {
      await chatCubit.initialize();

      await chatCubit.addUserMessage('Hello MedChat');

      expect(chatCubit.state.messages, hasLength(1));

      final message = chatCubit.state.messages.first;

      expect(message.sender, MessageSender.user);
      expect(message.content, 'Hello MedChat');
      expect(message.id, isNotEmpty);

      final conversationId = chatCubit.state.activeConversationId!;
      final savedMessages = await repository.getMessages(conversationId);

      expect(savedMessages, hasLength(1));
      expect(savedMessages.first.content, 'Hello MedChat');
    });

    test('ignores empty or whitespace-only messages', () async {
      await chatCubit.initialize();

      await chatCubit.addUserMessage('');
      await chatCubit.addUserMessage('   ');

      expect(chatCubit.state.messages, isEmpty);
    });

    test(
      'creates a new conversation without deleting the previous one',
      () async {
        await chatCubit.initialize();

        final previousConversationId = chatCubit.state.activeConversationId;

        await chatCubit.addUserMessage('Hello MedChat');
        await chatCubit.newChat();

        expect(chatCubit.state.messages, isEmpty);
        expect(
          chatCubit.state.activeConversationId,
          isNot(previousConversationId),
        );
        expect(chatCubit.state.conversations, hasLength(2));

        final previousMessages = await repository.getMessages(
          previousConversationId!,
        );

        expect(previousMessages, hasLength(1));
        expect(previousMessages.first.content, 'Hello MedChat');
      },
    );

    test('switches conversations and loads their messages', () async {
      await chatCubit.initialize();

      final firstConversationId = chatCubit.state.activeConversationId!;

      await chatCubit.addUserMessage('Message in session one');

      await chatCubit.newChat();

      final secondConversationId = chatCubit.state.activeConversationId!;

      await chatCubit.addUserMessage('Message in session two');

      await chatCubit.switchConversation(firstConversationId);

      expect(chatCubit.state.activeConversationId, firstConversationId);
      expect(chatCubit.state.messages, hasLength(1));
      expect(chatCubit.state.messages.first.content, 'Message in session one');

      await chatCubit.switchConversation(secondConversationId);

      expect(chatCubit.state.activeConversationId, secondConversationId);
      expect(chatCubit.state.messages, hasLength(1));
      expect(chatCubit.state.messages.first.content, 'Message in session two');
    });

    test(
      'switching conversations preserves previously saved messages',
      () async {
        await chatCubit.initialize();

        final firstConversationId = chatCubit.state.activeConversationId!;

        await chatCubit.addUserMessage('Saved message');

        await chatCubit.newChat();

        await chatCubit.switchConversation(firstConversationId);

        final savedMessages = await repository.getMessages(firstConversationId);

        expect(savedMessages, hasLength(1));
        expect(savedMessages.first.content, 'Saved message');
      },
    );

    test(
      'deleting an inactive conversation preserves the active one',
      () async {
        await chatCubit.initialize();

        final firstConversationId = chatCubit.state.activeConversationId!;

        await chatCubit.newChat();

        final activeConversationId = chatCubit.state.activeConversationId!;

        await chatCubit.addUserMessage('Active conversation message');

        await chatCubit.deleteConversation(firstConversationId);

        expect(chatCubit.state.activeConversationId, activeConversationId);
        expect(chatCubit.state.messages, hasLength(1));
        expect(
          chatCubit.state.messages.first.content,
          'Active conversation message',
        );
        expect(chatCubit.state.conversations, hasLength(1));
      },
    );

    test(
      'deleting the active conversation selects another conversation',
      () async {
        await chatCubit.initialize();

        final firstConversationId = chatCubit.state.activeConversationId!;

        await chatCubit.addUserMessage('First conversation message');

        await chatCubit.newChat();

        final secondConversationId = chatCubit.state.activeConversationId!;

        await chatCubit.addUserMessage('Second conversation message');

        await chatCubit.deleteConversation(secondConversationId);

        expect(chatCubit.state.activeConversationId, firstConversationId);
        expect(chatCubit.state.messages, hasLength(1));
        expect(
          chatCubit.state.messages.first.content,
          'First conversation message',
        );
        expect(chatCubit.state.conversations, hasLength(1));
      },
    );

    test('deleting the last conversation creates a replacement', () async {
      await chatCubit.initialize();

      final originalConversationId = chatCubit.state.activeConversationId!;

      await chatCubit.deleteConversation(originalConversationId);

      expect(chatCubit.state.activeConversationId, isNotNull);
      expect(
        chatCubit.state.activeConversationId,
        isNot(originalConversationId),
      );
      expect(chatCubit.state.messages, isEmpty);
      expect(chatCubit.state.conversations, hasLength(1));
    });

    test('delayed message response does not overwrite a newly selected conversation', () async {
      await chatCubit.initialize();

      final firstConversationId = chatCubit.state.activeConversationId!;

      final messageCompleter = Completer<void>();
      repository.addMessageCompleter = messageCompleter;

      final pendingSend = chatCubit.addUserMessage(
        'Delayed message in first conversation',
      );

      await Future<void>.delayed(Duration.zero);

      await chatCubit.newChat();

      final secondConversationId = chatCubit.state.activeConversationId!;

      expect(secondConversationId, isNot(firstConversationId));
      expect(chatCubit.state.messages, isEmpty);

      messageCompleter.complete();

      await pendingSend;

      expect(chatCubit.state.activeConversationId, secondConversationId);
      expect(chatCubit.state.messages, isEmpty);

      final firstMessages = await repository.getMessages(firstConversationId);

      expect(firstMessages, hasLength(1));
      expect(
        firstMessages.first.content,
        'Delayed message in first conversation',
      );
    });

    test(
      'deleting a conversation while its message request is pending is safe',
      () async {
        await chatCubit.initialize();

        final firstConversationId = chatCubit.state.activeConversationId!;

        final messageCompleter = Completer<void>();
        repository.addMessageCompleters[firstConversationId] = messageCompleter;

        final pendingSend = chatCubit.addUserMessage(
          'Message in conversation being deleted',
        );

        await Future<void>.delayed(Duration.zero);

        expect(
          chatCubit.state.sendingConversationIds,
          contains(firstConversationId),
        );

        await chatCubit.newChat();

        final secondConversationId = chatCubit.state.activeConversationId!;

        await chatCubit.addUserMessage('Message in the surviving conversation');

        await chatCubit.deleteConversation(firstConversationId);

        expect(chatCubit.state.activeConversationId, secondConversationId);
        expect(
          chatCubit.state.conversations.map((item) => item.id),
          isNot(contains(firstConversationId)),
        );
        expect(
          chatCubit.state.sendingConversationIds,
          isNot(contains(firstConversationId)),
        );
        expect(chatCubit.state.messages, hasLength(1));
        expect(
          chatCubit.state.messages.first.content,
          'Message in the surviving conversation',
        );

        messageCompleter.complete();
        await pendingSend;

        expect(chatCubit.state.activeConversationId, secondConversationId);
        expect(
          chatCubit.state.conversations.map((item) => item.id),
          isNot(contains(firstConversationId)),
        );
        expect(
          chatCubit.state.sendingConversationIds,
          isNot(contains(firstConversationId)),
        );
        expect(chatCubit.state.sendingConversationIds, isEmpty);
        expect(chatCubit.state.messages, hasLength(1));
        expect(
          chatCubit.state.messages.first.content,
          'Message in the surviving conversation',
        );
        expect(chatCubit.state.errorMessage, isNull);

        expect(
          await repository.getConversations('demo-user-001'),
          hasLength(1),
        );
        expect(
          await repository.getMessages(secondConversationId),
          hasLength(1),
        );
        expect(await repository.getMessages(firstConversationId), isEmpty);
      },
    );

    test(
      'deleting a conversation during AI generation does not restore it',
      () async {
        await chatCubit.initialize();

        final firstConversationId = chatCubit.state.activeConversationId!;

        final aiCompleter = Completer<void>();
        repository.aiResponseCompleters[firstConversationId] = aiCompleter;

        final pendingSend = chatCubit.addUserMessage(
          'Message while AI is generating',
        );

        // Allow the user message to be persisted and AI generation to start.
        await Future<void>.delayed(Duration.zero);

        // The user message must already exist before AI generation completes.
        final persistedMessages = await repository.getMessages(
          firstConversationId,
        );

        expect(persistedMessages, hasLength(1));
        expect(
          persistedMessages.first.content,
          'Message while AI is generating',
        );

        // Create another conversation and keep it active.
        await chatCubit.newChat();

        final secondConversationId = chatCubit.state.activeConversationId!;

        await chatCubit.addUserMessage('Message in surviving conversation');

        // Delete the first conversation while AI generation is pending.
        await chatCubit.deleteConversation(firstConversationId);

        expect(
          chatCubit.state.conversations.map((item) => item.id),
          isNot(contains(firstConversationId)),
        );

        // AI generation finishes after the conversation has been deleted.
        aiCompleter.complete();
        await pendingSend;

        // The deleted conversation must remain deleted.
        expect(
          chatCubit.state.conversations.map((item) => item.id),
          isNot(contains(firstConversationId)),
        );

        expect(chatCubit.state.activeConversationId, secondConversationId);
        expect(chatCubit.state.messages, hasLength(1));
        expect(
          chatCubit.state.messages.first.content,
          'Message in surviving conversation',
        );

        expect(chatCubit.state.sendingConversationIds, isEmpty);
        expect(chatCubit.state.errorMessage, isNull);

        expect(await repository.getMessages(firstConversationId), isEmpty);

        expect(
          await repository.getMessages(secondConversationId),
          hasLength(1),
        );
      },
    );

    test('switching conversations during AI generation preserves both conversations', () async {
      await chatCubit.initialize();

      final firstConversationId = chatCubit.state.activeConversationId!;

      final firstAiCompleter = Completer<void>();
      repository.aiResponseCompleters[firstConversationId] = firstAiCompleter;

      final firstSend = chatCubit.addUserMessage(
        'Message in first conversation',
      );

      // The user message is persisted before AI generation completes.
      await Future<void>.delayed(Duration.zero);

      final firstPersistedMessages = await repository.getMessages(
        firstConversationId,
      );

      expect(firstPersistedMessages, hasLength(1));
      expect(
        firstPersistedMessages.first.content,
        'Message in first conversation',
      );
      expect(
        chatCubit.state.sendingConversationIds,
        contains(firstConversationId),
      );

      // Switch to another conversation while the first AI response is pending.
      await chatCubit.newChat();

      final secondConversationId = chatCubit.state.activeConversationId!;

      expect(secondConversationId, isNot(firstConversationId));
      expect(chatCubit.state.messages, isEmpty);
      expect(chatCubit.state.isSending, isFalse);

      // Start an independent request in the second conversation.
      final secondAiCompleter = Completer<void>();
      repository.aiResponseCompleters[secondConversationId] = secondAiCompleter;

      final secondSend = chatCubit.addUserMessage(
        'Message in second conversation',
      );

      await Future<void>.delayed(Duration.zero);

      expect(
        chatCubit.state.sendingConversationIds,
        containsAll([firstConversationId, secondConversationId]),
      );
      expect(chatCubit.state.isSending, isTrue);
      expect(chatCubit.state.messages, hasLength(1));
      expect(
        chatCubit.state.messages.first.content,
        'Message in second conversation',
      );

      // Finish the first AI response while the second conversation is active
      // and still generating its own response.
      firstAiCompleter.complete();
      await firstSend;

      expect(chatCubit.state.activeConversationId, secondConversationId);
      expect(chatCubit.state.messages, hasLength(1));
      expect(
        chatCubit.state.messages.first.content,
        'Message in second conversation',
      );
      expect(
        chatCubit.state.sendingConversationIds,
        equals({secondConversationId}),
      );
      expect(chatCubit.state.isSending, isTrue);

      // Finish the second request.
      secondAiCompleter.complete();
      await secondSend;

      expect(chatCubit.state.activeConversationId, secondConversationId);
      expect(chatCubit.state.sendingConversationIds, isEmpty);
      expect(chatCubit.state.isSending, isFalse);

      // Switching back to the first conversation must load its saved message.
      await chatCubit.switchConversation(firstConversationId);

      expect(chatCubit.state.activeConversationId, firstConversationId);
      expect(chatCubit.state.messages, hasLength(1));
      expect(
        chatCubit.state.messages.first.content,
        'Message in first conversation',
      );
      expect(chatCubit.state.isSending, isFalse);
      expect(chatCubit.state.errorMessage, isNull);
    });

    test('allows sending in another conversation while the first request is pending', () async {
      await chatCubit.initialize();

      final firstConversationId = chatCubit.state.activeConversationId!;

      final firstCompleter = Completer<void>();
      repository.addMessageCompleters[firstConversationId] = firstCompleter;

      final firstSend = chatCubit.addUserMessage('Message in session one');

      await Future<void>.delayed(Duration.zero);

      expect(chatCubit.state.isSending, isTrue);
      expect(
        chatCubit.state.sendingConversationIds,
        contains(firstConversationId),
      );

      await chatCubit.newChat();

      final secondConversationId = chatCubit.state.activeConversationId!;

      expect(chatCubit.state.isSending, isFalse);

      final secondCompleter = Completer<void>();
      repository.addMessageCompleters[secondConversationId] = secondCompleter;

      final secondSend = chatCubit.addUserMessage('Message in session two');

      await Future<void>.delayed(Duration.zero);

      expect(chatCubit.state.isSending, isTrue);
      expect(
        chatCubit.state.sendingConversationIds,
        containsAll([firstConversationId, secondConversationId]),
      );

      secondCompleter.complete();
      await secondSend;

      expect(chatCubit.state.isSending, isFalse);
      expect(
        chatCubit.state.sendingConversationIds,
        contains(firstConversationId),
      );

      await chatCubit.switchConversation(firstConversationId);

      expect(chatCubit.state.isSending, isTrue);

      firstCompleter.complete();
      await firstSend;

      expect(chatCubit.state.isSending, isFalse);
      expect(chatCubit.state.sendingConversationIds, isEmpty);
    });

    test(
      'reconciles messages when the API fails after saving the user message',
      () async {
        await chatCubit.initialize();

        final conversationId = chatCubit.state.activeConversationId!;

        repository.addMessageError = StateError('AI provider unavailable');

        await chatCubit.addUserMessage('Message saved before API failure');

        final savedMessages = await repository.getMessages(conversationId);

        expect(savedMessages, hasLength(1));
        expect(savedMessages.first.content, 'Message saved before API failure');

        expect(chatCubit.state.messages, hasLength(1));
        expect(
          chatCubit.state.messages.first.content,
          'Message saved before API failure',
        );

        expect(chatCubit.state.isSending, isFalse);

        // The error is associated with this conversation, not global state.
        expect(
          chatCubit.state.messageErrors[conversationId]?.details,
          contains('AI provider unavailable'),
        );
      },
    );

    test(
      'clears sending status when message reconciliation also fails',
      () async {
        await chatCubit.initialize();

        final conversationId = chatCubit.state.activeConversationId!;

        repository.addMessageError = StateError('AI provider unavailable');
        repository.getMessagesError = StateError('Message reload failed');

        await chatCubit.addUserMessage('Message with failed reconciliation');

        expect(chatCubit.state.messages, hasLength(1));
        expect(
          chatCubit.state.messages.first.content,
          'Message with failed reconciliation',
        );

        expect(chatCubit.state.isSending, isFalse);
        expect(chatCubit.state.sendingConversationIds, isEmpty);

        // The original API error should still be available even if
        // reloading the messages also fails.
        expect(
          chatCubit.state.messageErrors[conversationId]?.details,
          contains('AI provider unavailable'),
        );
      },
    );
  });
}

class FakeChatRepository implements ChatRepository {
  final Map<String, List<ChatMessage>> _messages = {};
  final List<ConversationSummary> _conversations = [];

  int _nextConversationId = 1;
  int _nextSessionNumber = 1;

  // Delays the request before the user message is persisted.
  Completer<void>? addMessageCompleter;

  // Allows independent pre-persistence delays by conversation.
  final Map<String, Completer<void>> addMessageCompleters = {};

  // Delays the simulated AI response after the user message is persisted.
  final Map<String, Completer<void>> aiResponseCompleters = {};

  // Simulates an API failure after the message has been persisted.
  Object? addMessageError;

  // Simulates a one-time failure when reloading messages.
  Object? getMessagesError;

  @override
  Future<List<ConversationSummary>> getConversations(String userId) async {
    return _conversations.toList()
      ..sort((a, b) => b.updatedAt.compareTo(a.updatedAt));
  }

  @override
  Future<String> createConversation({
    required String userId,
    String title = 'New conversation',
  }) async {
    final id = (_nextConversationId++).toString();
    final sessionNumber = _nextSessionNumber++;
    final now = DateTime.now();

    _messages[id] = [];

    _conversations.add(
      ConversationSummary(
        id: id,
        sessionNumber: sessionNumber,
        title: title,
        createdAt: now,
        updatedAt: now,
      ),
    );

    return id;
  }

  @override
  Future<List<ChatMessage>> getMessages(String conversationId) async {
    final error = getMessagesError;

    if (error != null) {
      getMessagesError = null;
      throw error;
    }

    return List.unmodifiable(_messages[conversationId] ?? []);
  }

  @override
  Future<void> addMessage({
    required String conversationId,
    required ChatMessage message,
  }) async {
    // Stage 1: optionally delay before persisting the user message.
    final requestCompleter =
        addMessageCompleters.remove(conversationId) ?? addMessageCompleter;

    if (requestCompleter != null) {
      if (identical(requestCompleter, addMessageCompleter)) {
        addMessageCompleter = null;
      }

      await requestCompleter.future;
    }

    // Ensure the conversation still exists before persisting the message.
    final conversationMessages = _messages[conversationId];

    if (conversationMessages == null) {
      throw StateError('Conversation not found: $conversationId');
    }

    // Persist the user message.
    conversationMessages.add(message);

    final index = _conversations.indexWhere(
      (conversation) => conversation.id == conversationId,
    );

    if (index != -1) {
      final conversation = _conversations[index];

      _conversations[index] = ConversationSummary(
        id: conversation.id,
        sessionNumber: conversation.sessionNumber,
        title: conversation.title,
        createdAt: conversation.createdAt,
        updatedAt: DateTime.now(),
      );
    }

    // Stage 2: simulate waiting for AI generation after persistence.
    final aiCompleter = aiResponseCompleters.remove(conversationId);

    if (aiCompleter != null) {
      await aiCompleter.future;
    }

    // The conversation may have been deleted during AI generation.
    // Re-check existence rather than using the old message-list reference.
    if (!_messages.containsKey(conversationId)) {
      throw StateError('Conversation not found: $conversationId');
    }

    final error = addMessageError;

    if (error != null) {
      addMessageError = null;
      throw error;
    }
  }

  @override
  Future<void> deleteConversation(String conversationId) async {
    _conversations.removeWhere(
      (conversation) => conversation.id == conversationId,
    );

    _messages.remove(conversationId);
  }

  @override
  Future<void> deleteAllConversations(String userId) async {
    _conversations.clear();
    _messages.clear();
  }

  @override
  Future<void> resetDemoData(String userId) async {
    await deleteAllConversations(userId);

    await createConversation(userId: userId, title: 'Welcome to MedChat');
  }
}
