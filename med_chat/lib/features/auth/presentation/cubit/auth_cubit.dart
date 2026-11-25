import 'package:flutter_bloc/flutter_bloc.dart';

import '../../domain/repositories/auth_repository.dart';
import 'auth_state.dart';

class AuthCubit extends Cubit<AuthState> {
  AuthCubit(this._repository) : super(const AuthState());

  final AuthRepository _repository;

  Future<void> restoreSession() async {
    emit(const AuthState(status: AuthStatus.loading));

    try {
      final user = await _repository.restoreSession();

      if (user == null) {
        emit(const AuthState(status: AuthStatus.unauthenticated));
        return;
      }

      emit(AuthState(status: AuthStatus.authenticated, user: user));
    } catch (e) {
      emit(
        AuthState(
          status: AuthStatus.unauthenticated,
          errorMessage: e.toString(),
        ),
      );
    }
  }

  Future<void> loginDemo({
    required String username,
    required String password,
  }) async {
    emit(const AuthState(status: AuthStatus.loading));

    try {
      final user = await _repository.signIn(
        username: username,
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
      await _repository.signOut();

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
