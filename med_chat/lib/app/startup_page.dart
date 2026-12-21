import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../core/storage/preferences_service.dart';
import '../core/theme/app_colors.dart';
import '../core/widgets/medchat_brand.dart';
import '../features/auth/presentation/cubit/auth_cubit.dart';
import '../features/auth/presentation/cubit/auth_state.dart';
import '../features/auth/presentation/pages/login_page.dart';

class StartupPage extends StatelessWidget {
  const StartupPage({
    required this.preferencesService,
    required this.onApiBaseUrlChanged,
    super.key,
  });

  final PreferencesService preferencesService;
  final Future<void> Function(String value) onApiBaseUrlChanged;

  @override
  Widget build(BuildContext context) {
    return BlocListener<AuthCubit, AuthState>(
      listenWhen: (previous, current) =>
          current.status == AuthStatus.unauthenticated &&
          current.errorMessage != null &&
          current.errorMessage != previous.errorMessage,
      listener: (context, state) {
        showDialog<void>(
          context: context,
          builder: (dialogContext) => AlertDialog(
            title: Text(state.errorMessage?.toLowerCase().contains('password') == true || state.errorMessage?.toLowerCase().contains('credential') == true
                ? (preferencesService.languageCode == 'id' ? 'Login gagal' : 'Login failed')
                : (preferencesService.languageCode == 'id' ? 'Tidak dapat login' : 'Unable to sign in')),
            content: Text(preferencesService.languageCode == 'id'
                ? 'Periksa nama pengguna dan kata sandi Anda, lalu coba lagi.'
                : 'Please check your username and password, then try again.'),
            actions: [TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('OK'))],
          ),
        );
      },

      child: BlocBuilder<AuthCubit, AuthState>(
        builder: (context, state) {
          if (state.status == AuthStatus.initial ||
              state.status == AuthStatus.loading ||
              state.status == AuthStatus.authenticated) {
            return const _MedChatSplashScreen();
          }

          return LoginPage(
            preferencesService: preferencesService,
            onApiBaseUrlChanged: onApiBaseUrlChanged,
            onAccountLogin: (email, password) async {
              final auth = context.read<AuthCubit>();
              await auth.loginAccount(email: email, password: password);
              if (auth.state.status == AuthStatus.authenticated) {
                await preferencesService.setLastSuccessfulUsername(email);
              }
            },
          );
        },
      ),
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
              const MedChatBrand(
                markSize: 92,
                wordmarkFontSize: 30,
                spacing: 16,
                tagline: 'Your healthcare conversation companion',
              ),
              const SizedBox(height: 28),
              const SizedBox(width: 24, height: 24, child: CircularProgressIndicator(strokeWidth: 2)),
            ],
          ),
        ),
      ),
    );
  }
}
