import 'package:shared_preferences/shared_preferences.dart';

import '../../domain/models/app_user.dart';

class AuthSessionStorage {
  AuthSessionStorage(this._preferences);

  final SharedPreferences _preferences;

  static const _userIdKey = 'auth_user_id';
  static const _usernameKey = 'auth_username';
  static const _fullNameKey = 'auth_full_name';
  static const _emailKey = 'auth_email';
  static const _authModeKey = 'auth_mode';

  Future<void> saveSession(AppUser user) async {
    await _preferences.setString(_userIdKey, user.id);
    await _preferences.setString(_usernameKey, user.username);
    await _preferences.setString(_fullNameKey, user.fullName);
    await _preferences.setString(_emailKey, user.email);
    await _preferences.setString(_authModeKey, user.authMode.name);
  }

  AppUser? getSession() {
    final id = _preferences.getString(_userIdKey);
    final username = _preferences.getString(_usernameKey);
    final modeName = _preferences.getString(_authModeKey);
    if (id == null || username == null || modeName == null) return null;

    final mode = AuthMode.values.where((value) => value.name == modeName);
    if (mode.isEmpty) return null;

    return AppUser(
      id: id,
      username: username,
      fullName: _preferences.getString(_fullNameKey) ?? '',
      email: _preferences.getString(_emailKey) ?? '',
      authMode: mode.first,
    );
  }

  Future<void> clearSession() async {
    await _preferences.remove(_userIdKey);
    await _preferences.remove(_usernameKey);
    await _preferences.remove(_fullNameKey);
    await _preferences.remove(_emailKey);
    await _preferences.remove(_authModeKey);
  }
}
