import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../core/database/app_database.dart';
import '../core/network/api_client.dart';
import '../core/theme/app_theme.dart';

import '../features/auth/data/datasources/auth_remote_data_source.dart';
import '../features/auth/data/datasources/auth_session_storage.dart';
import '../features/auth/data/datasources/auth_token_storage.dart';

import '../features/auth/data/repositories/demo_auth_repository.dart';
import '../features/auth/data/repositories/remote_auth_repository.dart';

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
  late final ApiClient _apiClient;

  @override
  void initState() {
    super.initState();

    // --------------------------------------------------
    // Storage
    // --------------------------------------------------

    final sessionStorage = AuthSessionStorage(widget.sharedPreferences);

    final tokenStorage = AuthTokenStorage(const FlutterSecureStorage());

    // --------------------------------------------------
    // Shared network client
    // --------------------------------------------------

    _apiClient = ApiClient(accessTokenProvider: tokenStorage.getAccessToken);

    // --------------------------------------------------
    // Authentication data source
    // --------------------------------------------------

    final remoteDataSource = AuthRemoteDataSource(_apiClient.dio);

    // --------------------------------------------------
    // Authentication repositories
    // --------------------------------------------------

    final demoRepository = DemoAuthRepository(sessionStorage);

    final accountRepository = RemoteAuthRepository(
      remoteDataSource,
      sessionStorage,
      tokenStorage,
    );

    // --------------------------------------------------
    // Authentication Cubit
    // --------------------------------------------------

    _authCubit = AuthCubit(
      demoRepository: demoRepository,
      accountRepository: accountRepository,
    );

    // --------------------------------------------------
    // Restore previous session
    // --------------------------------------------------

    WidgetsBinding.instance.addPostFrameCallback((_) {
      _authCubit.restoreSession();
    });
  }

  @override
  void dispose() {
    _authCubit.close();
    _apiClient.dio.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return RepositoryProvider<AppDatabase>(
      create: (_) => AppDatabase(),
      dispose: (database) => database.close(),
      child: RepositoryProvider<ApiClient>.value(
        value: _apiClient,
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
      ),
    );
  }
}
