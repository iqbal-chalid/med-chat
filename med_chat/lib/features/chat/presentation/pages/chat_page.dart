import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../models/chat_message.dart';
import '../cubit/chat_cubit.dart';
import '../cubit/chat_state.dart';
import '../widgets/chat_app_bar.dart';
import '../widgets/message_input.dart';
import '../widgets/message_list.dart';

class ChatPage extends StatefulWidget {
  const ChatPage({super.key});

  @override
  State<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends State<ChatPage> {
  final ScrollController _scrollController = ScrollController();

  late final ChatCubit _chatCubit;

  @override
  void initState() {
    super.initState();

    _chatCubit = ChatCubit(initialMessages: _initialMessages());
  }

  List<ChatMessage> _initialMessages() {
    final now = DateTime.now();

    return [
      ChatMessage(
        id: '1',
        sender: MessageSender.assistant,
        content: "Hello! I'm your MedChat assistant. How can I help you today?",
        createdAt: now.subtract(const Duration(minutes: 3)),
      ),
      ChatMessage(
        id: '2',
        sender: MessageSender.user,
        content: "I've been having a headache since yesterday.",
        createdAt: now.subtract(const Duration(minutes: 2)),
      ),
      ChatMessage(
        id: '3',
        sender: MessageSender.assistant,
        content:
            "I'm sorry to hear that. Could you tell me where the headache "
            "is located and how severe it feels?",
        createdAt: now.subtract(const Duration(minutes: 1)),
      ),
    ];
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scrollController.hasClients) return;

      _scrollController.animateTo(
        _scrollController.position.maxScrollExtent,
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeOut,
      );
    });
  }

  @override
  void dispose() {
    _scrollController.dispose();
    _chatCubit.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return BlocProvider.value(
      value: _chatCubit,
      child: BlocConsumer<ChatCubit, ChatState>(
        listener: (context, state) {
          _scrollToBottom();
        },
        builder: (context, state) {
          return Scaffold(
            appBar: ChatAppBar(onNewChat: () => _chatCubit.newChat()),
            body: Column(
              children: [
                Expanded(
                  child: MessageList(
                    messages: state.messages,
                    scrollController: _scrollController,
                  ),
                ),
                MessageInput(onSend: _chatCubit.addUserMessage),
              ],
            ),
          );
        },
      ),
    );
  }
}
