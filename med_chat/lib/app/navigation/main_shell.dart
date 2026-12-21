import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme/app_colors.dart';
import '../../core/storage/app_strings.dart';
import '../../features/appointments/data/appointment_repository.dart';
import '../../features/auth/presentation/cubit/auth_cubit.dart';
import '../../features/auth/presentation/cubit/auth_state.dart';

class MainShell extends StatelessWidget {
  const MainShell({required this.navigationShell, super.key});
  final StatefulNavigationShell navigationShell;

  static const _titleKeys = ['chat', 'services', 'status', 'notifications'];

  Future<void> _logout(BuildContext context) async {
    final confirmed = await showDialog<bool>(context: context, builder: (dialogContext) => AlertDialog(
      title: Text(context.tr('logout')), content: Text(context.tr('logout') == 'Keluar' ? 'Apakah Anda yakin ingin keluar?' : 'Are you sure you want to logout?'),
      actions: [TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: Text(context.tr('cancel'))), FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: Text(context.tr('logout')))],
    ));
    if (confirmed != true || !context.mounted) return;
    final auth = context.read<AuthCubit>();
    await auth.logout();
    if (!context.mounted) return;
    if (auth.state.status == AuthStatus.unauthenticated) {
      context.go('/');
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(auth.state.errorMessage ?? 'Unable to logout.')),
      );
    }
  }

  Widget _countBadge(Widget child, int count) => Stack(clipBehavior: Clip.none, children: [child, if (count > 0) Positioned(right: -12, top: -7, child: Container(padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2), constraints: const BoxConstraints(minWidth: 18), decoration: BoxDecoration(color: AppColors.error, borderRadius: BorderRadius.circular(20)), child: Text('$count', textAlign: TextAlign.center, style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold))))]);

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthCubit>().state.user;
    final userId = user?.id;
    final repository = context.read<AppointmentRepository>();
    return Scaffold(
      appBar: PreferredSize(
        preferredSize: Size.fromHeight(navigationShell.currentIndex == 0 ? 58 : 106),
        child: SafeArea(
          bottom: false,
          child: Material(
            color: Theme.of(context).colorScheme.surface,
            child: Column(
              children: [
                SizedBox(
                  height: 58,
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: Row(
                      children: [
                        PopupMenuButton<String>(
                          tooltip: context.tr('account'),
                          onSelected: (value) {
                            if (value == 'profile') context.push('/profile');
                            if (value == 'logout') _logout(context);
                          },
                          itemBuilder: (_) => [
                            PopupMenuItem(value: 'profile', child: ListTile(dense: true, leading: Icon(Icons.person_outline), title: Text(context.tr('profile')))),
                            PopupMenuItem(value: 'logout', child: ListTile(dense: true, leading: Icon(Icons.logout), title: Text(context.tr('logout')))),
                          ],
                          child: Row(
                            children: [
                              CircleAvatar(radius: 17, child: Text((user?.greetingName.isNotEmpty == true ? user!.greetingName[0] : 'U').toUpperCase())),
                              const SizedBox(width: 9),
                              ConstrainedBox(constraints: const BoxConstraints(maxWidth: 180), child: Text(user?.greetingName ?? 'MedChat', overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600))),
                            ],
                          ),
                        ),
                        const Spacer(),
                        IconButton(tooltip: context.tr('settings'), onPressed: () => context.push('/settings'), icon: const Icon(Icons.settings_outlined)),
                      ],
                    ),
                  ),
                ),
                if (navigationShell.currentIndex != 0)
                  SizedBox(
                    height: 48,
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(16, 4, 16, 10),
                      child: Align(
                        alignment: Alignment.centerLeft,
                        child: Text(context.tr(_titleKeys[navigationShell.currentIndex]), style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700)),
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
      body: navigationShell,
      bottomNavigationBar: StreamBuilder<List<Map<String, dynamic>>>(
        stream: userId == null ? const Stream.empty() : repository.watchLocal(userId),
        builder: (context, snapshot) {
          final now = DateTime.now();
          final activeCount = (snapshot.data ?? const []).where((row) {
            if (row['status'] != 'CONFIRMED') return false;
            final end = row['scheduled_end_at'] as String?;
            try { final endAt = end != null && end.isNotEmpty ? DateTime.parse(end) : DateTime.parse('${row['appointment_date']} ${row['end_time']}'); return endAt.isAfter(now); } catch (_) { return false; }
          }).length;
          return NavigationBar(selectedIndex: navigationShell.currentIndex, onDestinationSelected: (index) => navigationShell.goBranch(index, initialLocation: index == navigationShell.currentIndex), backgroundColor: AppColors.surface, indicatorColor: AppColors.primaryLight, destinations: [
            NavigationDestination(icon: const Icon(Icons.chat_bubble_outline), selectedIcon: const Icon(Icons.chat_bubble), label: context.tr('chat')),
            NavigationDestination(icon: const Icon(Icons.medical_services_outlined), selectedIcon: const Icon(Icons.medical_services), label: context.tr('services')),
            NavigationDestination(icon: _countBadge(const Icon(Icons.assignment_outlined), activeCount), selectedIcon: _countBadge(const Icon(Icons.assignment), activeCount), label: context.tr('status')),
            NavigationDestination(icon: const Icon(Icons.notifications_none), selectedIcon: const Icon(Icons.notifications), label: context.tr('notifications')),
          ]);
        },
      ),
    );
  }
}
