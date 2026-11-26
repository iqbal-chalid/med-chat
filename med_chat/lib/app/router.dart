import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../features/auth/presentation/cubit/auth_cubit.dart';
import '../features/auth/presentation/cubit/auth_state.dart';
import '../features/auth/presentation/pages/login_page.dart';
import '../features/chat/presentation/pages/chat_page.dart';
import '../features/playground/presentation/pages/ui_playground_page.dart';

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
    GoRoute(
      path: '/chat',
      name: 'chat',
      builder: (context, state) => const ChatPage(),
    ),
    GoRoute(
      path: '/playground',
      name: 'playground',
      builder: (context, state) => const UiPlaygroundPage(),
    ),
  ],
);
