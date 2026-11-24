import '../../models/chat_message.dart';

class ChatState {
  const ChatState({this.messages = const []});

  final List<ChatMessage> messages;
}
