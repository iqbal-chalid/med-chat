import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../core/database/app_database.dart';
import '../../../../core/network/api_client.dart';

import '../../../auth/domain/models/app_user.dart';
import '../../../auth/presentation/cubit/auth_cubit.dart';

import '../../data/datasources/remote_chat_data_source.dart';
import '../../data/repositories/drift_chat_repository.dart';
import '../../data/repositories/remote_chat_repository.dart';
import '../../domain/repositories/chat_repository.dart';

import '../cubit/chat_cubit.dart';
import '../cubit/chat_state.dart';

import '../widgets/message_input.dart';
import '../widgets/message_list.dart';
import '../widgets/conversation_history_sheet.dart';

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

    final authState = context.read<AuthCubit>().state;
    final user = authState.user!;

    // Select repository based on authentication mode.
    final ChatRepository repository;

    if (user.authMode == AuthMode.demo) {
      final database = context.read<AppDatabase>();

      repository = DriftChatRepository(database);
    } else {
      final apiClient = context.read<ApiClient>();

      final remoteDataSource = RemoteChatDataSource(apiClient.dio);

      repository = RemoteChatRepository(remoteDataSource);
    }

    _chatCubit = ChatCubit(
      repository: repository,
      userId: user.id,
      isDemoUser: user.authMode == AuthMode.demo,
    );

    _chatCubit.initialize();
  }

  void _showConversationHistory() {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Theme.of(context).colorScheme.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (sheetContext) {
        return BlocProvider.value(
          value: _chatCubit,
          child: ConversationHistorySheet(
            onSelectConversation: (conversationId) {
              Navigator.pop(sheetContext);
              _chatCubit.switchConversation(conversationId);
            },
            onNewChat: () {
              _chatCubit.newChat();
            },
          ),
        );
      },
    );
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

  Future<void> _confirmResetDemoData() async {
    final shouldReset = await showDialog<bool>(
      context: context,
      builder: (dialogContext) {
        return AlertDialog(
          title: const Text('Reset Demo Data'),
          content: const Text(
            'This will delete all demo conversations and messages '
            'and restore the original sample conversation. '
            'Your login session will remain active.\n\n'
            'Do you want to continue?',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(dialogContext, true),
              child: const Text('Reset'),
            ),
          ],
        );
      },
    );

    if (!mounted || shouldReset != true) return;

    await _chatCubit.resetDemoData();
  }

  @override
  void dispose() {
    _scrollController.dispose();
    _chatCubit.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isDemoUser =
        context.read<AuthCubit>().state.user?.authMode == AuthMode.demo;

    return BlocProvider.value(
      value: _chatCubit,
      child: BlocConsumer<ChatCubit, ChatState>(
        listener: (context, state) {
          _scrollToBottom();
        },
        builder: (context, state) {
          return Scaffold(
            appBar: AppBar(
              titleSpacing: 16,
              title: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'MedChat',
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  Text(
                    'Your AI health assistant',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
              actions: [
                if (isDemoUser)
                  IconButton(
                    onPressed: state.isLoading ? null : _confirmResetDemoData,
                    icon: const Icon(Icons.restart_alt),
                    tooltip: 'Reset demo data',
                  ),
                IconButton(
                  onPressed: state.isLoading ? null : _showConversationHistory,
                  icon: const Icon(Icons.history),
                  tooltip: 'Chat history',
                ),
                IconButton(
                  onPressed: state.isLoading
                      ? null
                      : () => _chatCubit.newChat(),
                  icon: const Icon(Icons.add_comment_outlined),
                  tooltip: 'New chat',
                ),
                const SizedBox(width: 8),
              ],
            ),
            body: Column(
              children: [
                if (state.isLoading) const LinearProgressIndicator(),

                if (state.errorMessage != null)
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(16),
                    color: Colors.red.shade50,
                    child: Text(
                      state.errorMessage!,
                      style: TextStyle(
                        color: Colors.red.shade900,
                        fontSize: 13,
                      ),
                    ),
                  ),

                Expanded(
                  child: MessageList(
                    messages: state.messages,
                    scrollController: _scrollController,
                    isSending: state.isSending,
                    messageError: state.activeMessageError,
                  ),
                ),

                MessageInput(
                  onSend: _chatCubit.addUserMessage,
                  isSending: state.isSending,
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}
