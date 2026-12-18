import '../../domain/models/app_user.dart';
import '../../domain/repositories/auth_repository.dart';
import '../datasources/auth_remote_data_source.dart';
import '../datasources/auth_session_storage.dart';
import '../datasources/auth_token_storage.dart';

class RemoteAuthRepository implements AuthRepository {
  RemoteAuthRepository(this._remoteDataSource, this._sessionStorage, this._tokenStorage);

  final AuthRemoteDataSource _remoteDataSource;
  final AuthSessionStorage _sessionStorage;
  final AuthTokenStorage _tokenStorage;

  AppUser _userFromProfile(Map<String, dynamic> profile) {
    final id = profile['id'];
    if (id is! String) throw const FormatException('Invalid account information.');
    return AppUser(
      id: id,
      username: profile['username'] as String? ?? '',
      fullName: profile['full_name'] as String? ?? '',
      email: profile['email'] as String? ?? '',
      authMode: AuthMode.account,
    );
  }

  @override
  Future<AppUser> signIn({required String identifier, required String password}) async {
    final response = await _remoteDataSource.login(email: identifier, password: password);
    final accessToken = response['access'];
    final refreshToken = response['refresh'];
    final account = response['account'];
    if (accessToken is! String || refreshToken is! String || account is! Map) {
      throw const FormatException('Invalid login response from server.');
    }

    final user = _userFromProfile(Map<String, dynamic>.from(account));
    await _tokenStorage.saveTokens(accessToken: accessToken, refreshToken: refreshToken);
    await _sessionStorage.saveSession(user);
    return user;
  }

  @override
  Future<AppUser?> restoreSession() async {
    final cachedUser = _sessionStorage.getSession();
    if (cachedUser == null || cachedUser.authMode != AuthMode.account) return null;

    final accessToken = await _tokenStorage.getAccessToken();
    final refreshToken = await _tokenStorage.getRefreshToken();
    if (accessToken == null || refreshToken == null) {
      await signOut();
      return null;
    }

    // Refresh profile details when the API is reachable, but keep startup
    // available offline and do not discard a valid cached session on failure.
    try {
      final refreshedUser = _userFromProfile(await _remoteDataSource.getProfile());
      await _sessionStorage.saveSession(refreshedUser);
      return refreshedUser;
    } catch (_) {
      return cachedUser;
    }
  }

  @override
  Future<AppUser> updateProfile({required String fullName}) async {
    final user = _userFromProfile(await _remoteDataSource.updateProfile(fullName: fullName));
    await _sessionStorage.saveSession(user);
    return user;
  }

  @override
  Future<void> signOut() async {
    await _tokenStorage.clearTokens();
    await _sessionStorage.clearSession();
  }
}
