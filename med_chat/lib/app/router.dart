import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../core/storage/preferences_service.dart';
import '../core/config/app_config.dart';

import '../features/actions/presentation/pages/actions_page.dart';
import '../features/appointments/data/appointment_repository.dart';
import '../features/appointments/presentation/pages/appointment_booking_page.dart';
import '../features/auth/presentation/cubit/auth_cubit.dart';
import 'startup_page.dart';
import 'post_login_transition_page.dart';
import '../features/chat/presentation/pages/chat_page.dart';
import '../features/ongoing/presentation/pages/ongoing_page.dart';
import '../features/playground/presentation/pages/ui_playground_page.dart';
import '../features/profile/presentation/pages/profile_page.dart';
import '../features/profile/presentation/pages/developer_settings_page.dart';
import '../features/notifications/presentation/pages/notifications_page.dart';
import 'navigation/main_shell.dart';

GoRouter createAppRouter({
  required PreferencesService preferencesService,
  required Future<void> Function(String value) onApiBaseUrlChanged,
}) {
  return GoRouter(
    initialLocation: '/',
    routes: [
      GoRoute(path: '/', name: 'login', builder: (context, state) => StartupPage(
        preferencesService: preferencesService,
        onApiBaseUrlChanged: onApiBaseUrlChanged,
      )),
      GoRoute(path: '/post-login', name: 'post-login', builder: (context, state) => const PostLoginTransitionPage()),
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) {
          return MainShell(navigationShell: navigationShell);
        },
        branches: [
          StatefulShellBranch(routes: [
            GoRoute(path: '/chat', name: 'chat', builder: (context, state) => const ChatPage()),
          ]),
          StatefulShellBranch(routes: [
            GoRoute(path: '/services', name: 'services', builder: (context, state) => const ActionsPage()),
          ]),
          StatefulShellBranch(routes: [
            GoRoute(path: '/status', name: 'status', builder: (context, state) => const OngoingPage()),
          ]),
          StatefulShellBranch(routes: [
            GoRoute(path: '/notifications', name: 'notifications', builder: (context, state) => const NotificationsPage()),
          ]),
        ],
      ),
      GoRoute(path: '/profile', name: 'profile', builder: (context, state) => const ProfilePage()),
      GoRoute(path: '/settings', name: 'settings', builder: (context, state) => AppConfig.isDevelopment ? const DeveloperSettingsPage() : Scaffold(appBar: AppBar(title: const Text('Settings')), body: const Center(child: Text('Settings coming soon')))),
      GoRoute(
        path: '/appointments/book',
        name: 'appointment-booking',
        builder: (context, state) {
          final authState = context.read<AuthCubit>().state;
          final user = authState.user;
          if (user == null) {
            return const Scaffold(
              body: Center(child: Text('Please sign in to book an appointment.')),
            );
          }
          return AppointmentBookingPage(
            repository: context.read<AppointmentRepository>(),
            userId: user.id,
          );
        },
      ),
      GoRoute(
        path: '/playground',
        name: 'playground',
        builder: (context, state) => const UiPlaygroundPage(),
      ),
    ],
  );
}
