import 'package:flutter_bloc/flutter_bloc.dart';

import '../../models/chat_message.dart';
import 'chat_state.dart';

class ChatCubit extends Cubit<ChatState> {
  ChatCubit({List<ChatMessage> initialMessages = const []})
    : super(ChatState(messages: List.unmodifiable(initialMessages)));

  void addUserMessage(String content) {
    final trimmedContent = content.trim();

    if (trimmedContent.isEmpty) return;

    final message = ChatMessage(
      id: DateTime.now().microsecondsSinceEpoch.toString(),
      sender: MessageSender.user,
      content: trimmedContent,
      createdAt: DateTime.now(),
    );

    emit(ChatState(messages: List.unmodifiable([...state.messages, message])));
  }

  void newChat() {
    emit(const ChatState());
  }
}
