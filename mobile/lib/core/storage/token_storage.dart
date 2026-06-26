import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../features/auth/models/auth_models.dart';

class TokenStorage {
  TokenStorage({FlutterSecureStorage? secureStorage, SharedPreferences? prefs})
      : _secure = secureStorage ??
            const FlutterSecureStorage(
              webOptions: WebOptions(
                dbName: 'mh_secure_storage',
                publicKey: 'mh_secure_public',
              ),
            ),
        _prefs = prefs;

  final FlutterSecureStorage _secure;
  SharedPreferences? _prefs;

  static const _accessKey = 'mh_access_token';
  static const _refreshKey = 'mh_refresh_token';
  static const _userTypeKey = 'mh_user_type';
  static const _userCacheKey = 'mh_user_cache';

  Future<SharedPreferences> get _prefStore async {
    _prefs ??= await SharedPreferences.getInstance();
    return _prefs!;
  }

  bool get _usePrefs => kIsWeb;

  Future<void> saveTokens({
    required String access,
    required String refresh,
    String? userType,
  }) async {
    if (_usePrefs) {
      final prefs = await _prefStore;
      await prefs.setString(_accessKey, access);
      await prefs.setString(_refreshKey, refresh);
      if (userType != null) {
        await prefs.setString(_userTypeKey, userType);
      }
      return;
    }

    await _secure.write(key: _accessKey, value: access);
    await _secure.write(key: _refreshKey, value: refresh);
    if (userType != null) {
      await _secure.write(key: _userTypeKey, value: userType);
    }
  }

  Future<String?> getAccessToken() async {
    if (_usePrefs) {
      return (await _prefStore).getString(_accessKey);
    }
    return _secure.read(key: _accessKey);
  }

  Future<String?> getRefreshToken() async {
    if (_usePrefs) {
      return (await _prefStore).getString(_refreshKey);
    }
    return _secure.read(key: _refreshKey);
  }

  Future<String?> getUserType() async {
    if (_usePrefs) {
      return (await _prefStore).getString(_userTypeKey);
    }
    return _secure.read(key: _userTypeKey);
  }

  Future<bool> hasSession() async {
    final access = await getAccessToken();
    final refresh = await getRefreshToken();
    return (access != null && access.isNotEmpty) || (refresh != null && refresh.isNotEmpty);
  }

  Future<void> cacheUser(AuthUser user) async {
    final payload = jsonEncode({
      'id': user.id,
      'phone': user.phone,
      'user_type': user.userType.value,
      'national_id': user.nationalId,
      'first_name': user.firstName,
      'business_name': user.businessName,
      'is_verified': user.isVerified,
    });

    if (_usePrefs) {
      await (await _prefStore).setString(_userCacheKey, payload);
      return;
    }
    await _secure.write(key: _userCacheKey, value: payload);
  }

  Future<AuthUser?> getCachedUser() async {
    final raw = _usePrefs
        ? (await _prefStore).getString(_userCacheKey)
        : await _secure.read(key: _userCacheKey);
    if (raw == null || raw.isEmpty) return null;

    try {
      return AuthUser.fromJson(jsonDecode(raw) as Map<String, dynamic>);
    } catch (_) {
      return null;
    }
  }

  Future<void> clear() async {
    if (_usePrefs) {
      final prefs = await _prefStore;
      await prefs.remove(_accessKey);
      await prefs.remove(_refreshKey);
      await prefs.remove(_userTypeKey);
      await prefs.remove(_userCacheKey);
      return;
    }

    await _secure.delete(key: _accessKey);
    await _secure.delete(key: _refreshKey);
    await _secure.delete(key: _userTypeKey);
    await _secure.delete(key: _userCacheKey);
  }
}
