import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/database/app_database.dart';
import '../../../../core/network/api_client.dart';
import '../../../../core/state/chat_history_refresh_controller.dart';
import '../../../../core/theme/app_colors.dart';
import '../../../auth/presentation/cubit/auth_cubit.dart';
import '../../../auth/presentation/cubit/auth_state.dart';
import '../../../chat/data/datasources/remote_chat_data_source.dart';
import '../../../chat/data/repositories/chat_coordinator.dart';
import '../../../chat/data/repositories/chat_sync_service.dart';
import '../../../chat/data/repositories/drift_chat_repository.dart';
import '../../../chat/data/repositories/remote_chat_repository.dart';

class ProfilePage extends StatefulWidget {
  const ProfilePage({super.key});

  @override
  State<ProfilePage> createState() => _ProfilePageState();
}

class _ProfilePageState extends State<ProfilePage> {
  bool _isClearingChatHistory = false;

  Future<void> _logout(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Logout'),
        content: const Text('Are you sure you want to logout?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Logout'),
          ),
        ],
      ),
    );

    if (confirmed != true || !context.mounted) return;

    final authCubit = context.read<AuthCubit>();
    await authCubit.logout();

    if (!context.mounted) return;

    final authState = authCubit.state;
    if (authState.status == AuthStatus.unauthenticated) {
      context.go('/');
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            authState.errorMessage ?? 'Unable to logout. Please try again.',
          ),
        ),
      );
    }
  }

  Future<void> _clearAllChatHistory(String userId) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Clear all chat history?'),
        content: const Text(
          'This will permanently delete all your conversations and messages. '
          'This action cannot be undone. Your account and healthcare records '
          'will not be affected.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: AppColors.error,
              foregroundColor: Colors.white,
            ),
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Clear All'),
          ),
        ],
      ),
    );

    if (confirmed != true || !mounted) return;

    setState(() => _isClearingChatHistory = true);

    try {
      final database = context.read<AppDatabase>();
      final apiClient = context.read<ApiClient>();
      final localRepository = DriftChatRepository(database);
      final remoteRepository = RemoteChatRepository(
        RemoteChatDataSource(apiClient.dio),
      );
      final syncService = ChatSyncService(
        localRepository: localRepository,
        remoteRepository: remoteRepository,
        userId: userId,
      );
      final repository = ChatCoordinator(
        localRepository: localRepository,
        remoteRepository: remoteRepository,
        syncService: syncService,
        userId: userId,
      );

      // Delete locally first. ChatCoordinator retains durable deletion
      // tombstones and retries remote deletion when connectivity returns.
      await repository.deleteAllConversations(userId);

      if (!mounted) return;

      context.read<ChatHistoryRefreshController>().notifyHistoryChanged();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Chat history cleared. Pending server deletions will sync when online.',
          ),
        ),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Unable to clear chat history: $error')),
      );
    } finally {
      if (mounted) setState(() => _isClearingChatHistory = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return BlocBuilder<AuthCubit, AuthState>(
      builder: (context, state) {
        final user = state.user;

        return Scaffold(
          appBar: AppBar(title: const Text('Profile')),
          body: user == null
              ? const Center(child: Text('User information is unavailable.'))
              : ListView(
                  padding: const EdgeInsets.all(20),
                  children: [
                    const SizedBox(height: 24),
                    Center(
                      child: Column(
                        children: [
                          CircleAvatar(
                            radius: 42,
                            backgroundColor: AppColors.primaryLight,
                            child: const Icon(
                              Icons.person,
                              size: 42,
                              color: AppColors.primary,
                            ),
                          ),
                          const SizedBox(height: 16),
                          Text(
                            user.username,
                            style: Theme.of(context).textTheme.titleLarge
                                ?.copyWith(fontWeight: FontWeight.bold),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            'Account',
                            style: Theme.of(context).textTheme.bodyMedium
                                ?.copyWith(color: AppColors.textSecondary),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 36),
                    Text(
                      'Account Information',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: 12),
                    Card(
                      elevation: 0,
                      color: AppColors.surfaceSecondary,
                      child: Column(
                        children: [
                          ListTile(
                            leading: const Icon(Icons.badge_outlined),
                            title: const Text('User ID'),
                            subtitle: Text(user.id),
                          ),
                          const Divider(height: 1),
                          ListTile(
                            leading: const Icon(Icons.person_outline),
                            title: const Text('Username'),
                            subtitle: Text(user.username),
                          ),
                          const Divider(height: 1),
                          ListTile(
                            leading: const Icon(Icons.login_outlined),
                            title: const Text('Login Method'),
                            subtitle: const Text('Account'),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 32),
                    Text(
                      'Data & Privacy',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: 12),
                    Card(
                      elevation: 0,
                      color: AppColors.surfaceSecondary,
                      child: ListTile(
                        leading: Icon(
                          Icons.delete_outline,
                          color: AppColors.error,
                        ),
                        title: Text(
                          'Clear All Chat History',
                          style: TextStyle(color: AppColors.error),
                        ),
                        subtitle: const Text(
                          'Delete all conversations and messages',
                        ),
                        trailing: _isClearingChatHistory
                            ? const SizedBox(
                                width: 20,
                                height: 20,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(Icons.chevron_right),
                        enabled: !_isClearingChatHistory,
                        onTap: _isClearingChatHistory
                            ? null
                            : () => _clearAllChatHistory(user.id),
                      ),
                    ),
                    const SizedBox(height: 36),
                    OutlinedButton.icon(
                      onPressed: state.status == AuthStatus.loading
                          ? null
                          : () => _logout(context),
                      icon: state.status == AuthStatus.loading
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.logout),
                      label: const Text('Logout'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: AppColors.error,
                        side: const BorderSide(color: AppColors.error),
                        padding: const EdgeInsets.symmetric(vertical: 14),
                      ),
                    ),
                  ],
                ),
        );
      },
    );
  }
}
