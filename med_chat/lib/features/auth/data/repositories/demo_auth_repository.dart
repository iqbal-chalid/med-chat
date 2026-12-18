import '../../domain/models/app_user.dart';
import '../../domain/repositories/auth_repository.dart';
import '../datasources/auth_session_storage.dart';

class DemoAuthRepository implements AuthRepository {
  DemoAuthRepository(this._sessionStorage);

  final AuthSessionStorage _sessionStorage;

  @override
  Future<AppUser> signIn({required String identifier, required String password}) async {
    await Future.delayed(const Duration(milliseconds: 500));
    if (identifier != 'demo' || password != 'demo') {
      throw Exception('Invalid username or password.');
    }
    const user = AppUser(
      id: 'demo-user-001',
      username: 'demo',
      fullName: 'Demo User',
      email: 'demo@example.com',
      authMode: AuthMode.demo,
    );
    await _sessionStorage.saveSession(user);
    return user;
  }

  @override
  Future<AppUser?> restoreSession() async {
    final user = _sessionStorage.getSession();
    if (user == null || user.authMode != AuthMode.demo) return null;
    return user;
  }

  @override
  Future<AppUser> updateProfile({required String fullName}) async {
    final user = _sessionStorage.getSession();
    if (user == null) throw StateError('No active demo session.');
    final updated = user.copyWith(fullName: fullName.trim());
    await _sessionStorage.saveSession(updated);
    return updated;
  }

  @override
  Future<void> signOut() async => _sessionStorage.clearSession();
}
