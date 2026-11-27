import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../features/actions/presentation/pages/actions_page.dart';
import '../features/auth/presentation/cubit/auth_cubit.dart';
import '../features/auth/presentation/cubit/auth_state.dart';
import '../features/auth/presentation/pages/login_page.dart';
import '../features/chat/presentation/pages/chat_page.dart';
import '../features/ongoing/presentation/pages/ongoing_page.dart';
import '../features/playground/presentation/pages/ui_playground_page.dart';
import '../features/profile/presentation/pages/profile_page.dart';
import 'navigation/main_shell.dart';

final GoRouter appRouter = GoRouter(
  initialLocation: '/',
  routes: [
    GoRoute(
      path: '/',
      name: 'login',
      builder: (context, state) => LoginPage(
        onDemoLogin: (username, password) async {
          final authCubit = context.read<AuthCubit>();

          await authCubit.loginDemo(username: username, password: password);

          final authState = authCubit.state;

          if (authState.status != AuthStatus.authenticated) {
            throw Exception(authState.errorMessage ?? 'Authentication failed.');
          }
        },
        onAccountLogin: (email, password) async {
          final authCubit = context.read<AuthCubit>();

          await authCubit.loginAccount(email: email, password: password);

          final authState = authCubit.state;

          if (authState.status != AuthStatus.authenticated) {
            throw Exception(authState.errorMessage ?? 'Authentication failed.');
          }
        },
      ),
    ),

    // Main application navigation
    StatefulShellRoute.indexedStack(
      builder: (context, state, navigationShell) =>
          MainShell(navigationShell: navigationShell),
      branches: [
        // 1. Chat
        StatefulShellBranch(
          routes: [
            GoRoute(
              path: '/chat',
              name: 'chat',
              builder: (context, state) => const ChatPage(),
            ),
          ],
        ),

        // 2. Ongoing
        StatefulShellBranch(
          routes: [
            GoRoute(
              path: '/ongoing',
              name: 'ongoing',
              builder: (context, state) => const OngoingPage(),
            ),
          ],
        ),

        // 3. Actions
        StatefulShellBranch(
          routes: [
            GoRoute(
              path: '/actions',
              name: 'actions',
              builder: (context, state) => const ActionsPage(),
            ),
          ],
        ),

        // 4. Profile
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

    // Development playground
    GoRoute(
      path: '/playground',
      name: 'playground',
      builder: (context, state) => const UiPlaygroundPage(),
    ),
  ],
);
