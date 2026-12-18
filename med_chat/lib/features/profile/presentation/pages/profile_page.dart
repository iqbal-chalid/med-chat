import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/database/app_database.dart';
import '../../../../core/network/api_client.dart';
import '../../../../core/state/chat_history_refresh_controller.dart';
import '../../../../core/storage/storage_usage_service.dart';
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

  Future<void> _editName(String currentName) async {
    final controller = TextEditingController(text: currentName);
    final name = await showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Edit your name'),
        content: TextField(
          controller: controller,
          autofocus: true,
          maxLength: 150,
          textCapitalization: TextCapitalization.words,
          decoration: const InputDecoration(labelText: 'Full name'),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, controller.text.trim()),
            child: const Text('Save'),
          ),
        ],
      ),
    );
    controller.dispose();
    if (name == null || name.trim().isEmpty || !mounted) return;

    final success = await context.read<AuthCubit>().updateProfile(fullName: name);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(success ? 'Name updated.' : 'Unable to update name.'),
      ),
    );
  }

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
                            user.greetingName,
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
                            leading: const Icon(Icons.person_outline),
                            title: const Text('Full name'),
                            subtitle: Text(user.fullName.isEmpty ? user.username : user.fullName),
                            trailing: const Icon(Icons.edit_outlined),
                            onTap: () => _editName(user.fullName.isEmpty ? user.username : user.fullName),
                          ),
                          const Divider(height: 1),
                          ListTile(
                            leading: const Icon(Icons.email_outlined),
                            title: const Text('Email'),
                            subtitle: Text(user.email.isEmpty ? 'Not available' : user.email),
                          ),
                          const Divider(height: 1),
                          ListTile(
                            leading: const Icon(Icons.alternate_email),
                            title: const Text('Username'),
                            subtitle: Text(user.username),
                          ),
                          const Divider(height: 1),
                          ListTile(
                            leading: const Icon(Icons.badge_outlined),
                            title: const Text('User ID'),
                            subtitle: Text(user.id),
                          ),
                          const Divider(height: 1),
                          ListTile(
                            leading: const Icon(Icons.login_outlined),
                            title: const Text('Login Method'),
                            subtitle: Text(user.authMode.name == 'demo' ? 'Demo' : 'Account'),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 32),
                    Text(
                      'Storage',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: 12),
                    FutureBuilder<StorageUsageSummary>(
                      future: const StorageUsageService().load(
                        database: context.read<AppDatabase>(),
                        userId: user.id,
                      ),
                      builder: (context, snapshot) {
                        if (snapshot.connectionState == ConnectionState.waiting) {
                          return const Card(
                            child: Padding(
                              padding: EdgeInsets.all(20),
                              child: Center(child: CircularProgressIndicator()),
                            ),
                          );
                        }
                        if (snapshot.hasError || !snapshot.hasData) {
                          return const Card(
                            child: ListTile(
                              leading: Icon(Icons.storage_outlined),
                              title: Text('Storage usage unavailable'),
                              subtitle: Text('Local storage details could not be read.'),
                            ),
                          );
                        }
                        final usage = snapshot.data!;
                        return Card(
                          elevation: 0,
                          color: AppColors.surfaceSecondary,
                          child: Padding(
                            padding: const EdgeInsets.all(16),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  formatStorageBytes(usage.userDataBytes),
                                  style: Theme.of(context).textTheme.headlineSmall
                                      ?.copyWith(fontWeight: FontWeight.bold),
                                ),
                                Text(
                                  'Estimated data stored for this account',
                                  style: Theme.of(context).textTheme.bodySmall,
                                ),
                                const SizedBox(height: 14),
                                _StorageUsageRow(
                                  label: 'Chat history',
                                  bytes: usage.chatBytes,
                                ),
                                const SizedBox(height: 8),
                                _StorageUsageRow(
                                  label: 'Appointments',
                                  bytes: usage.appointmentBytes,
                                ),
                                if (usage.databaseBytes != null) ...[
                                  const Divider(height: 20),
                                  _StorageUsageRow(
                                    label: 'Local database (all accounts)',
                                    bytes: usage.databaseBytes!,
                                  ),
                                ],
                                const SizedBox(height: 8),
                                Text(
                                  'Account usage is an estimate based on stored text and appointment details. The database figure includes SQLite overhead and local data from all accounts on this device.',
                                  style: Theme.of(context).textTheme.bodySmall,
                                ),
                              ],
                            ),
                          ),
                        );
                      },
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


class _StorageUsageRow extends StatelessWidget {
  const _StorageUsageRow({required this.label, required this.bytes});

  final String label;
  final int bytes;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Expanded(child: Text(label, style: Theme.of(context).textTheme.bodyMedium)),
        Text(
          formatStorageBytes(bytes),
          style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                fontWeight: FontWeight.w600,
              ),
        ),
      ],
    );
  }
}
