import 'package:flutter_bloc/flutter_bloc.dart';

import '../../domain/models/app_user.dart';
import '../../domain/repositories/auth_repository.dart';
import 'auth_state.dart';

class AuthCubit extends Cubit<AuthState> {
  AuthCubit({required this.demoRepository, required this.accountRepository})
    : super(const AuthState());

  final AuthRepository demoRepository;
  final AuthRepository accountRepository;

  Future<void> restoreSession() async {
    emit(const AuthState(status: AuthStatus.loading));

    try {
      final demoUser = await demoRepository.restoreSession();

      if (demoUser != null) {
        emit(AuthState(status: AuthStatus.authenticated, user: demoUser));
        return;
      }

      final accountUser = await accountRepository.restoreSession();

      if (accountUser == null) {
        emit(const AuthState(status: AuthStatus.unauthenticated));
        return;
      }

      emit(AuthState(status: AuthStatus.authenticated, user: accountUser));
    } catch (e) {
      emit(
        AuthState(
          status: AuthStatus.unauthenticated,
          errorMessage: e.toString(),
        ),
      );
    }
  }

  Future<void> loginDemo({required String username, required String password}) {
    return _login(demoRepository, identifier: username, password: password);
  }

  Future<void> loginAccount({required String email, required String password}) {
    return _login(accountRepository, identifier: email, password: password);
  }

  Future<void> _login(
    AuthRepository repository, {
    required String identifier,
    required String password,
  }) async {
    emit(const AuthState(status: AuthStatus.loading));

    try {
      final user = await repository.signIn(
        identifier: identifier,
        password: password,
      );

      emit(AuthState(status: AuthStatus.authenticated, user: user));
    } catch (e) {
      emit(
        AuthState(
          status: AuthStatus.unauthenticated,
          errorMessage: e.toString().replaceFirst('Exception: ', ''),
        ),
      );
    }
  }

  Future<void> logout() async {
    final currentUser = state.user;

    emit(const AuthState(status: AuthStatus.loading));

    try {
      if (currentUser?.authMode == AuthMode.demo) {
        await demoRepository.signOut();
      } else {
        await accountRepository.signOut();
      }

      emit(const AuthState(status: AuthStatus.unauthenticated));
    } catch (e) {
      emit(
        AuthState(
          status: AuthStatus.authenticated,
          user: currentUser,
          errorMessage: e.toString(),
        ),
      );
    }
  }
}
