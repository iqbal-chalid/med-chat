import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../core/database/app_database.dart';
import '../core/config/app_config.dart';
import '../core/network/api_client.dart';
import '../core/storage/preferences_service.dart';
import '../core/storage/app_locale_controller.dart';
import '../core/storage/app_strings.dart';
import '../core/state/chat_history_refresh_controller.dart';
import '../core/theme/app_theme.dart';

import '../features/appointments/data/appointment_repository.dart';
import '../features/auth/data/datasources/auth_remote_data_source.dart';
import '../features/auth/data/datasources/auth_session_storage.dart';
import '../features/auth/data/datasources/auth_token_storage.dart';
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
  late final PreferencesService _preferencesService;
  late final AppLocaleController _localeController;
  late final ChatHistoryRefreshController _chatHistoryRefreshController;
  late final GoRouter _appRouter;

  @override
  void initState() {
    super.initState();

    // --------------------------------------------------
    // Preferences
    // --------------------------------------------------

    _preferencesService = PreferencesService(widget.sharedPreferences);
    _localeController = AppLocaleController(_preferencesService);
    _chatHistoryRefreshController = ChatHistoryRefreshController();

    // --------------------------------------------------
    // Authentication storage
    // --------------------------------------------------

    final sessionStorage = AuthSessionStorage(widget.sharedPreferences);

    final tokenStorage = AuthTokenStorage(const FlutterSecureStorage());

    // --------------------------------------------------
    // Shared network client
    // --------------------------------------------------

    _apiClient = ApiClient(accessTokenProvider: tokenStorage.getAccessToken);
    if (AppConfig.isDevelopment && _preferencesService.developerApiBaseUrl?.isNotEmpty == true) {
      _apiClient.dio.options.baseUrl = _preferencesService.developerApiBaseUrl!;
    }

    // --------------------------------------------------
    // Authentication data source
    // --------------------------------------------------

    final remoteDataSource = AuthRemoteDataSource(_apiClient.dio);

    // --------------------------------------------------
    // Authentication repository
    // --------------------------------------------------

    final accountRepository = RemoteAuthRepository(
      remoteDataSource,
      sessionStorage,
      tokenStorage,
    );

    // --------------------------------------------------
    // Authentication Cubit
    // --------------------------------------------------

    _authCubit = AuthCubit(accountRepository: accountRepository);

    // --------------------------------------------------
    // Application router
    // --------------------------------------------------

    _appRouter = createAppRouter(
      preferencesService: _preferencesService,
      onApiBaseUrlChanged: (value) async {
        _apiClient.dio.options.baseUrl = value;
        await _preferencesService.setDeveloperApiBaseUrl(value);
      },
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
    _appRouter.dispose();
    _chatHistoryRefreshController.dispose();

    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return RepositoryProvider<AppDatabase>(
      create: (_) => AppDatabase(),
      dispose: (database) => database.close(),
      child: RepositoryProvider<AppointmentRepository>(
        create: (context) => AppointmentRepository(
          context.read<AppDatabase>(),
          _apiClient.dio,
        ),
        dispose: (repository) => repository.dispose(),
        child: ChangeNotifierProvider<ChatHistoryRefreshController>.value(
          value: _chatHistoryRefreshController,
          child: ChangeNotifierProvider<AppLocaleController>.value(
            value: _localeController,
            child: RepositoryProvider<PreferencesService>.value(
              value: _preferencesService,
              child: RepositoryProvider<ApiClient>.value(
                value: _apiClient,
                child: BlocProvider<AuthCubit>.value(
                  value: _authCubit,
                  child: BlocListener<AuthCubit, AuthState>(
                    listenWhen: (previous, current) =>
                        previous.status != current.status,
                    listener: (context, state) {
                      if (state.status == AuthStatus.authenticated) {
                        if (_authCubit.consumePostLoginTransition()) {
                          _appRouter.goNamed('post-login');
                        } else {
                          _appRouter.goNamed('chat');
                        }
                      } else if (state.status == AuthStatus.unauthenticated) {
                        _appRouter.goNamed('login');
                      }
                    },
                    child: AppLocaleScope(
                      controller: _localeController,
                      child: MaterialApp.router(
                        title: 'MedChat',
                        debugShowCheckedModeBanner: false,
                        theme: AppTheme.light,
                        // MedChat text uses AppStrings. Keep Flutter's own
                        // Material/Cupertino localization on its default locale.
                        routerConfig: _appRouter,
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
