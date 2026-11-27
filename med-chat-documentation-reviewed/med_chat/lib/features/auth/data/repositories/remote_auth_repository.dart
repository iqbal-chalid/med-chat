import '../../domain/models/app_user.dart';
import '../../domain/repositories/auth_repository.dart';
import '../datasources/auth_remote_data_source.dart';
import '../datasources/auth_session_storage.dart';
import '../datasources/auth_token_storage.dart';

class RemoteAuthRepository implements AuthRepository {
  RemoteAuthRepository(
    this._remoteDataSource,
    this._sessionStorage,
    this._tokenStorage,
  );

  final AuthRemoteDataSource _remoteDataSource;
  final AuthSessionStorage _sessionStorage;
  final AuthTokenStorage _tokenStorage;

  @override
  Future<AppUser> signIn({
    required String identifier,
    required String password,
  }) async {
    final response = await _remoteDataSource.login(
      email: identifier,
      password: password,
    );

    final accessToken = response['access'];
    final refreshToken = response['refresh'];
    final account = response['account'];

    if (accessToken is! String || refreshToken is! String || account is! Map) {
      throw const FormatException('Invalid login response from server.');
    }

    final accountId = account['id'];

    if (accountId is! String) {
      throw const FormatException('Invalid account information.');
    }

    final user = AppUser(
      id: accountId,
      username: identifier,
      authMode: AuthMode.account,
    );

    await _tokenStorage.saveTokens(
      accessToken: accessToken,
      refreshToken: refreshToken,
    );

    await _sessionStorage.saveSession(user);

    return user;
  }

  @override
  Future<AppUser?> restoreSession() async {
    final user = _sessionStorage.getSession();

    if (user == null || user.authMode != AuthMode.account) {
      return null;
    }

    final accessToken = await _tokenStorage.getAccessToken();
    final refreshToken = await _tokenStorage.getRefreshToken();

    if (accessToken == null || refreshToken == null) {
      await signOut();
      return null;
    }

    return user;
  }

  @override
  Future<void> signOut() async {
    await _tokenStorage.clearTokens();
    await _sessionStorage.clearSession();
  }
}
