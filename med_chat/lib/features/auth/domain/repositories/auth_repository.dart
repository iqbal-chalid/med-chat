import '../models/app_user.dart';

abstract class AuthRepository {
  Future<AppUser> signIn({required String username, required String password});

  Future<AppUser?> restoreSession();

  Future<void> signOut();
}
