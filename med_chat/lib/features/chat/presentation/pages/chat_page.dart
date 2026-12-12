import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../core/database/app_database.dart';
import '../../../../core/network/api_client.dart';
import '../../../../core/storage/preferences_service.dart';
import '../../../auth/presentation/cubit/auth_cubit.dart';

import '../../data/datasources/remote_chat_data_source.dart';
import '../../data/repositories/chat_coordinator.dart';
import '../../data/repositories/chat_sync_service.dart';
import '../../data/repositories/connectivity_sync_monitor.dart';
import '../../data/repositories/drift_chat_repository.dart';
import '../../data/repositories/remote_chat_repository.dart';

import '../../../../core/config/remote_configuration_data_source.dart';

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

class _ChatPageState extends State<ChatPage> with WidgetsBindingObserver {
  final ScrollController _scrollController = ScrollController();

  ChatCubit? _chatCubit;
  ConnectivitySyncMonitor? _connectivitySyncMonitor;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _initializeChat();
  }

  Future<void> _initializeChat() async {
    final authState = context.read<AuthCubit>().state;
    final user = authState.user!;

    // Local database repository.
    final database = context.read<AppDatabase>();
    final localRepository = DriftChatRepository(database);

    // Remote API repository using the shared API client.
    final apiClient = context.read<ApiClient>();
    final remoteDataSource = RemoteChatDataSource(apiClient.dio);
    final remoteRepository = RemoteChatRepository(remoteDataSource);

    // Synchronize durable local work with Django.
    final syncService = ChatSyncService(
      localRepository: localRepository,
      remoteRepository: remoteRepository,
      userId: user.id,
    );

    // Coordinate local persistence and remote communication.
    final repository = ChatCoordinator(
      localRepository: localRepository,
      remoteRepository: remoteRepository,
      syncService: syncService,
      userId: user.id,
    );

    // Read the user's saved language preference.
    final preferencesService = context.read<PreferencesService>();
    final languageCode = preferencesService.languageCode;

    // Retrieve the localized welcome message.
    String? welcomeMessage;

    try {
      final configurationDataSource = RemoteConfigurationDataSource(
        apiClient.dio,
      );

      welcomeMessage = await configurationDataSource
          .getWelcomeMessage(languageCode: languageCode)
          .timeout(const Duration(seconds: 3));
    } catch (error) {
      debugPrint('Unable to load welcome message: $error');
    }

    if (!mounted) return;

    final chatCubit = ChatCubit(
      repository: repository,
      userId: user.id,
      welcomeMessage: welcomeMessage,
    );

    _chatCubit = chatCubit;

    chatCubit.initialize();

    // Network availability is only a trigger. ChatSyncService and the
    // remote API determine whether synchronization actually succeeds.
    final connectivity = Connectivity();
    final connectivitySyncMonitor = ConnectivitySyncMonitor(
      connectivityChanges: connectivity.onConnectivityChanged,
      checkConnectivity: connectivity.checkConnectivity,
      onReconnect: () async {
        await syncService.syncPendingWork();
        if (!chatCubit.isClosed) {
          await chatCubit.refreshActiveConversation();
        }
      },
      onError: (error, stackTrace) {
        debugPrint('Connectivity-triggered sync failed: $error');
      },
    );
    _connectivitySyncMonitor = connectivitySyncMonitor;
    unawaited(connectivitySyncMonitor.start());

    setState(() {});
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      final monitor = _connectivitySyncMonitor;
      if (monitor != null) {
        // Re-check on resume because Android may not emit connectivity
        // changes while the app is in the background.
        unawaited(monitor.refresh(forceSync: true));
      }
    }
  }

  void _showConversationHistory(ChatCubit chatCubit) {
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
          value: chatCubit,
          child: ConversationHistorySheet(
            onSelectConversation: (conversationId) {
              Navigator.pop(sheetContext);
              chatCubit.switchConversation(conversationId);
            },
            onNewChat: () {
              chatCubit.newChat();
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

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    final monitor = _connectivitySyncMonitor;
    if (monitor != null) unawaited(monitor.dispose());
    _scrollController.dispose();
    _chatCubit?.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final chatCubit = _chatCubit;

    // Show a loading indicator while configuration is being retrieved.
    if (chatCubit == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    return BlocProvider.value(
      value: chatCubit,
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
                IconButton(
                  onPressed: state.isLoading
                      ? null
                      : () => _showConversationHistory(chatCubit),
                  icon: const Icon(Icons.history),
                  tooltip: 'Chat history',
                ),
                IconButton(
                  onPressed: state.isLoading ? null : () => chatCubit.newChat(),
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
                    onRetry: chatCubit.retryMessage,
                  ),
                ),

                MessageInput(
                  onSend: chatCubit.addUserMessage,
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
