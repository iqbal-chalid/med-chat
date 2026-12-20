import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../core/storage/preferences_service.dart';
import '../core/theme/app_colors.dart';
import '../features/auth/presentation/cubit/auth_cubit.dart';
import '../features/auth/presentation/cubit/auth_state.dart';
import '../features/auth/presentation/pages/login_page.dart';

class StartupPage extends StatelessWidget {
  const StartupPage({required this.preferencesService, super.key});

  final PreferencesService preferencesService;

  @override
  Widget build(BuildContext context) {
    return BlocBuilder<AuthCubit, AuthState>(
      builder: (context, state) {
        if (state.status == AuthStatus.initial || state.status == AuthStatus.loading || state.status == AuthStatus.authenticated) {
          return const _MedChatSplashScreen();
        }

        return LoginPage(
          preferencesService: preferencesService,
          onAccountLogin: (email, password) async {
            final auth = context.read<AuthCubit>();
            await auth.loginAccount(email: email, password: password);
            if (auth.state.status != AuthStatus.authenticated) {
              throw Exception(auth.state.errorMessage ?? 'Authentication failed.');
            }
          },
        );
      },
    );
  }
}

class _MedChatSplashScreen extends StatelessWidget {
  const _MedChatSplashScreen();

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Scaffold(
      backgroundColor: colors.surface,
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(32),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 92,
                height: 92,
                decoration: BoxDecoration(
                  color: AppColors.primaryLight,
                  borderRadius: BorderRadius.circular(28),
                ),
                child: const Icon(Icons.favorite_rounded, size: 50, color: AppColors.primary),
              ),
              const SizedBox(height: 22),
              Text('MedChat', style: Theme.of(context).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.bold, color: AppColors.textPrimary)),
              const SizedBox(height: 8),
              const Text('Your healthcare conversation companion', textAlign: TextAlign.center, style: TextStyle(color: AppColors.textSecondary)),
              const SizedBox(height: 28),
              const SizedBox(width: 24, height: 24, child: CircularProgressIndicator(strokeWidth: 2)),
            ],
          ),
        ),
      ),
    );
  }
}
