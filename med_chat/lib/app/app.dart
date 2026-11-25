import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../core/database/app_database.dart';
import '../core/theme/app_theme.dart';
import '../features/auth/data/datasources/auth_session_storage.dart';
import '../features/auth/data/repositories/demo_auth_repository.dart';
import '../features/auth/presentation/cubit/auth_cubit.dart';
import '../features/auth/presentation/cubit/auth_state.dart';
import 'router.dart';

class MedChatApp extends StatefulWidget {
  const MedChatApp({required this.sharedPreferences, super.key});

  final SharedPreferences sharedPreferences;

  @override
  State<MedChatApp> createState() => _MedChatAppState();
}

class _MedChatAppState extends State<MedChatApp> {
  late final AuthCubit _authCubit;

  @override
  void initState() {
    super.initState();

    final sessionStorage = AuthSessionStorage(widget.sharedPreferences);

    final repository = DemoAuthRepository(sessionStorage);

    _authCubit = AuthCubit(repository);

    // Wait until BlocListener is mounted before restoring the session.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _authCubit.restoreSession();
    });
  }

  @override
  void dispose() {
    _authCubit.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return RepositoryProvider<AppDatabase>(
      create: (_) => AppDatabase(),
      dispose: (database) => database.close(),
      child: BlocProvider.value(
        value: _authCubit,
        child: BlocListener<AuthCubit, AuthState>(
          listener: (context, state) {
            if (state.status == AuthStatus.authenticated) {
              appRouter.goNamed('chat');
            } else if (state.status == AuthStatus.unauthenticated) {
              appRouter.goNamed('login');
            }
          },
          child: MaterialApp.router(
            title: 'MedChat',
            debugShowCheckedModeBanner: false,
            theme: AppTheme.light,
            routerConfig: appRouter,
          ),
        ),
      ),
    );
  }
}
