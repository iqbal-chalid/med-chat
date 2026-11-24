import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/features/chat/models/chat_message.dart';
import 'package:med_chat/features/chat/presentation/cubit/chat_cubit.dart';

void main() {
  group('ChatCubit', () {
    late ChatCubit chatCubit;

    setUp(() {
      chatCubit = ChatCubit();
    });

    tearDown(() {
      chatCubit.close();
    });

    test('initial state has an empty message list', () {
      expect(chatCubit.state.messages, isEmpty);
    });

    test('adds a user message', () {
      chatCubit.addUserMessage('Hello MedChat');

      expect(chatCubit.state.messages, hasLength(1));

      final message = chatCubit.state.messages.first;

      expect(message.sender, MessageSender.user);
      expect(message.content, 'Hello MedChat');
      expect(message.id, isNotEmpty);
    });

    test('ignores empty or whitespace-only messages', () {
      chatCubit.addUserMessage('');
      chatCubit.addUserMessage('   ');

      expect(chatCubit.state.messages, isEmpty);
    });

    test('clears messages when starting a new chat', () {
      chatCubit.addUserMessage('Hello MedChat');

      chatCubit.newChat();

      expect(chatCubit.state.messages, isEmpty);
    });
  });
}
