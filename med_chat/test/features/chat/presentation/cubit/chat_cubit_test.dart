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

      // Verify that the message was saved in the repository.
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

        // The previous conversation and its message remain stored.
        final previousMessages = await repository.getMessages(
          previousConversationId!,
        );

        expect(previousMessages, hasLength(1));
        expect(previousMessages.first.content, 'Hello MedChat');
      },
    );
  });
}

class FakeChatRepository implements ChatRepository {
  final Map<int, List<ChatMessage>> _messages = {};
  final List<ConversationSummary> _conversations = [];

  int _nextConversationId = 1;

  @override
  Future<List<ConversationSummary>> getConversations(String userId) async {
    return _conversations.where((conversation) => true).toList()
      ..sort((a, b) => b.updatedAt.compareTo(a.updatedAt));
  }

  @override
  Future<int> createConversation({
    required String userId,
    String title = 'New conversation',
  }) async {
    final id = _nextConversationId++;
    final now = DateTime.now();

    _messages[id] = [];

    _conversations.add(
      ConversationSummary(id: id, title: title, createdAt: now, updatedAt: now),
    );

    return id;
  }

  @override
  Future<List<ChatMessage>> getMessages(int conversationId) async {
    return List.unmodifiable(_messages[conversationId] ?? []);
  }

  @override
  Future<void> addMessage({
    required int conversationId,
    required ChatMessage message,
  }) async {
    _messages[conversationId]!.add(message);

    final index = _conversations.indexWhere(
      (conversation) => conversation.id == conversationId,
    );

    if (index != -1) {
      final conversation = _conversations[index];

      _conversations[index] = ConversationSummary(
        id: conversation.id,
        title: conversation.title,
        createdAt: conversation.createdAt,
        updatedAt: DateTime.now(),
      );
    }
  }

  @override
  Future<void> deleteConversation(int conversationId) async {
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
