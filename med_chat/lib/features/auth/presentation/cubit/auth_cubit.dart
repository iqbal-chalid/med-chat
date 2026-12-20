import 'package:flutter_bloc/flutter_bloc.dart';

import '../../domain/repositories/auth_repository.dart';
import 'auth_state.dart';

class AuthCubit extends Cubit<AuthState> {
  AuthCubit({required this.accountRepository}) : super(const AuthState());

  final AuthRepository accountRepository;

  bool _showPostLoginTransition = false;

  bool consumePostLoginTransition() {
    final shouldShow = _showPostLoginTransition;
    _showPostLoginTransition = false;
    return shouldShow;
  }

  Future<void> restoreSession() async {
    emit(const AuthState(status: AuthStatus.loading));
    try {
      final user = await accountRepository.restoreSession();
      if (user == null) {
        emit(const AuthState(status: AuthStatus.unauthenticated));
        return;
      }
      emit(AuthState(status: AuthStatus.authenticated, user: user));
    } catch (e) {
      emit(AuthState(status: AuthStatus.unauthenticated, errorMessage: e.toString()));
    }
  }

  Future<void> loginAccount({required String email, required String password}) async {
    emit(const AuthState(status: AuthStatus.loading));
    try {
      final user = await accountRepository.signIn(identifier: email, password: password);
      _showPostLoginTransition = true;
      emit(AuthState(status: AuthStatus.authenticated, user: user));
    } catch (e) {
      emit(AuthState(status: AuthStatus.unauthenticated, errorMessage: e.toString().replaceFirst('Exception: ', '')));
    }
  }

  Future<bool> updateProfile({required String fullName}) async {
    final currentUser = state.user;
    if (currentUser == null) return false;
    try {
      final updatedUser = await accountRepository.updateProfile(fullName: fullName);
      emit(AuthState(status: AuthStatus.authenticated, user: updatedUser));
      return true;
    } catch (e) {
      emit(AuthState(status: AuthStatus.authenticated, user: currentUser, errorMessage: e.toString()));
      return false;
    }
  }

  Future<void> logout() async {
    final currentUser = state.user;
    emit(const AuthState(status: AuthStatus.loading));
    try {
      await accountRepository.signOut();
      emit(const AuthState(status: AuthStatus.unauthenticated));
    } catch (e) {
      emit(AuthState(status: AuthStatus.authenticated, user: currentUser, errorMessage: e.toString()));
    }
  }
}
