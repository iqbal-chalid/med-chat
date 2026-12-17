import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../core/storage/preferences_service.dart';

import '../features/actions/presentation/pages/actions_page.dart';
import '../features/appointments/data/appointment_repository.dart';
import '../features/appointments/presentation/pages/appointment_booking_page.dart';
import '../features/auth/presentation/cubit/auth_cubit.dart';
import '../features/auth/presentation/cubit/auth_state.dart';
import '../features/auth/presentation/pages/login_page.dart';
import '../features/chat/presentation/pages/chat_page.dart';
import '../features/ongoing/presentation/pages/ongoing_page.dart';
import '../features/playground/presentation/pages/ui_playground_page.dart';
import '../features/profile/presentation/pages/profile_page.dart';
import 'navigation/main_shell.dart';

GoRouter createAppRouter({required PreferencesService preferencesService}) {
  return GoRouter(
    initialLocation: '/',
    routes: [
      GoRoute(
        path: '/',
        name: 'login',
        builder: (context, state) => LoginPage(
          preferencesService: preferencesService,
          onAccountLogin: (email, password) async {
            final authCubit = context.read<AuthCubit>();

            await authCubit.loginAccount(email: email, password: password);

            final authState = authCubit.state;

            if (authState.status != AuthStatus.authenticated) {
              throw Exception(
                authState.errorMessage ?? 'Authentication failed.',
              );
            }
          },
        ),
      ),
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) {
          return MainShell(navigationShell: navigationShell);
        },
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/chat',
                name: 'chat',
                builder: (context, state) => const ChatPage(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/ongoing',
                name: 'ongoing',
                builder: (context, state) => const OngoingPage(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/actions',
                name: 'actions',
                builder: (context, state) => const ActionsPage(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/profile',
                name: 'profile',
                builder: (context, state) => const ProfilePage(),
              ),
            ],
          ),
        ],
      ),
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
