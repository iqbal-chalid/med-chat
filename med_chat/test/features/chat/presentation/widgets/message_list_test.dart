import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:med_chat/features/chat/models/chat_message.dart';
import 'package:med_chat/features/chat/presentation/widgets/message_list.dart';

void main() {
  testWidgets(
    'pairs each assistant response immediately after its user message '
    'when offline messages were created first',
    (tester) async {
      final scrollController = ScrollController();
      addTearDown(scrollController.dispose);

      final base = DateTime(2026, 12, 12, 11, 45);
      final messages = [
        ChatMessage(
          id: 'user-1',
          clientMessageId: 'user-1',
          sender: MessageSender.user,
          content: 'besok ada dokter umum nggak?',
          createdAt: base,
        ),
        ChatMessage(
          id: 'user-2',
          clientMessageId: 'user-2',
          sender: MessageSender.user,
          content: 'minggu depan ada dokter umum nggak?',
          createdAt: base.add(const Duration(seconds: 1)),
        ),
        ChatMessage(
          id: 'assistant-1',
          sender: MessageSender.assistant,
          replyTo: 'user-1',
          content: 'Response for tomorrow.',
          createdAt: base.add(const Duration(minutes: 1)),
        ),
        ChatMessage(
          id: 'assistant-2',
          sender: MessageSender.assistant,
          replyTo: 'user-2',
          content: 'Please specify a day next week.',
          createdAt: base.add(const Duration(minutes: 2)),
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: MessageList(
              messages: messages,
              scrollController: scrollController,
            ),
          ),
        ),
      );

      final question1 = find.text('besok ada dokter umum nggak?');
      final answer1 = find.text('Response for tomorrow.');
      final question2 = find.text('minggu depan ada dokter umum nggak?');
      final answer2 = find.text('Please specify a day next week.');

      expect(question1, findsOneWidget);
      expect(answer1, findsOneWidget);
      expect(question2, findsOneWidget);
      expect(answer2, findsOneWidget);

      expect(
        tester.getTopLeft(question1).dy,
        lessThan(tester.getTopLeft(answer1).dy),
      );
      expect(
        tester.getTopLeft(answer1).dy,
        lessThan(tester.getTopLeft(question2).dy),
      );
      expect(
        tester.getTopLeft(question2).dy,
        lessThan(tester.getTopLeft(answer2).dy),
      );
    },
  );
}
