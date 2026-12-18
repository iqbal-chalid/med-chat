import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/database/app_database.dart';
import '../../../../core/network/api_client.dart';
import '../../../../core/storage/preferences_service.dart';
import '../../../../core/state/chat_history_refresh_controller.dart';
import '../../../auth/presentation/cubit/auth_cubit.dart';
import '../../../appointments/data/appointment_repository.dart';

import '../../data/datasources/remote_chat_data_source.dart';
import '../../data/repositories/chat_coordinator.dart';
import '../../data/repositories/chat_sync_service.dart';
import '../../data/repositories/connectivity_sync_monitor.dart';
import '../../data/repositories/drift_chat_repository.dart';
import '../../data/repositories/remote_chat_repository.dart';

import 'package:med_chat/features/chat/models/chat_message.dart';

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
  DriftChatRepository? _localChatRepository;
  ConnectivitySyncMonitor? _connectivitySyncMonitor;
  ChatHistoryRefreshController? _historyRefreshController;

  void _handleChatHistoryChanged() {
    final chatCubit = _chatCubit;
    if (chatCubit != null && !chatCubit.isClosed) {
      unawaited(chatCubit.initialize());
    }
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _historyRefreshController = context.read<ChatHistoryRefreshController>()
      ..addListener(_handleChatHistoryChanged);
    _initializeChat();
  }

  Future<void> _initializeChat() async {
    final authState = context.read<AuthCubit>().state;
    final user = authState.user!;

    final database = context.read<AppDatabase>();
    final localRepository = DriftChatRepository(database);
    _localChatRepository = localRepository;

    final apiClient = context.read<ApiClient>();
    final remoteDataSource = RemoteChatDataSource(apiClient.dio);
    final remoteRepository = RemoteChatRepository(remoteDataSource);

    final syncService = ChatSyncService(
      localRepository: localRepository,
      remoteRepository: remoteRepository,
      userId: user.id,
    );

    final repository = ChatCoordinator(
      localRepository: localRepository,
      remoteRepository: remoteRepository,
      syncService: syncService,
      userId: user.id,
    );

    final preferencesService = context.read<PreferencesService>();
    final languageCode = preferencesService.languageCode;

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

  Future<void> _copyConversation(List<ChatMessage> messages) async {
    final conversationText = messages
        .where(
          (message) =>
              message.sender == MessageSender.user ||
              message.sender == MessageSender.assistant,
        )
        .map((message) {
          final speaker = message.sender == MessageSender.user
              ? 'User'
              : 'Assistant';

          return '$speaker: ${message.content}';
        })
        .join('\n\n');

    if (conversationText.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('There is no conversation to copy.')),
      );
      return;
    }

    await Clipboard.setData(ClipboardData(text: conversationText));

    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Conversation copied to clipboard!'),
        duration: Duration(seconds: 2),
      ),
    );
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      final monitor = _connectivitySyncMonitor;
      if (monitor != null) {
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

  Future<void> _openAppointmentBooking() async {
    if (!mounted) return;
    final appointment = await context.push<Map<String, dynamic>>('/appointments/book');
    if (!mounted || appointment == null) return;
    await _recordAppointmentEvent(appointment, 'BOOKED');
  }

  Future<void> _recordAppointmentEvent(
    Map<String, dynamic> appointment,
    String eventType,
  ) async {
    final chatCubit = _chatCubit;
    final localRepository = _localChatRepository;
    final localConversationId = chatCubit?.state.activeConversationId;
    if (chatCubit == null || localRepository == null || localConversationId == null) return;

    try {
      final remoteConversationId = await localRepository.getRemoteConversationId(localConversationId);
      if (!mounted || remoteConversationId == null) return;
      await context.read<AppointmentRepository>().recordConversationEvent(
        conversationId: remoteConversationId,
        eventType: eventType,
        appointmentId: appointment['id'].toString(),
      );
      await chatCubit.refreshActiveConversation();
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Appointment saved, but its chat card could not be added: $error')),
      );
    }
  }

  Future<void> _cancelAppointmentFromChat(Map<String, dynamic> appointment) async {
    final appointmentRepository = context.read<AppointmentRepository>();
    final userId = context.read<AuthCubit>().state.user!.id;

    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Cancel appointment?'),
        content: Text('Cancel the appointment with ${appointment['doctor_name']}?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Keep appointment')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Confirm cancellation')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      final appointmentId = appointment['id'].toString();
      await appointmentRepository.cancel(userId, appointmentId);
      await appointmentRepository.refresh(userId);
      await _recordAppointmentEvent(
        {...appointment, 'id': appointmentId},
        'CANCELLED',
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Unable to cancel appointment: $error')),
      );
    }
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
    _historyRefreshController?.removeListener(_handleChatHistoryChanged);

    final monitor = _connectivitySyncMonitor;
    if (monitor != null) unawaited(monitor.dispose());

    _scrollController.dispose();
    _chatCubit?.close();

    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final chatCubit = _chatCubit;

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
                      : _openAppointmentBooking,
                  icon: const Icon(Icons.calendar_month_outlined),
                  tooltip: 'Book appointment',
                ),
                IconButton(
                  onPressed: state.isLoading
                      ? null
                      : () => _copyConversation(state.messages),
                  icon: const Icon(Icons.copy_outlined),
                  tooltip: 'Copy conversation',
                ),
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
                    onBookingTap: _openAppointmentBooking,
                    onCancelAppointment: _cancelAppointmentFromChat,
                  ),
                ),

                MessageInput(
                  onSend: chatCubit.addUserMessage,
                  preferencesService: context.read<PreferencesService>(),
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
