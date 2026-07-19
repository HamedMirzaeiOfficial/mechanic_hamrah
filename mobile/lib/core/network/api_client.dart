import 'package:dio/dio.dart';

import '../config/app_config.dart';
import '../storage/token_storage.dart';
import 'api_exception.dart';

class ApiClient {
  ApiClient({TokenStorage? tokenStorage})
      : _tokenStorage = tokenStorage ?? TokenStorage() {
    _dio = Dio(
      BaseOptions(
        baseUrl: AppConfig.apiBaseUrl,
        connectTimeout: AppConfig.connectTimeout,
        receiveTimeout: AppConfig.receiveTimeout,
        headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
      ),
    );

    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await _tokenStorage.getAccessToken();
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          if (error.response?.statusCode == 401) {
            final refreshed = await _tryRefreshToken();
            if (refreshed) {
              final opts = error.requestOptions;
              opts.headers['Authorization'] =
                  'Bearer ${await _tokenStorage.getAccessToken()}';
              try {
                final response = await _dio.fetch(opts);
                return handler.resolve(response);
              } catch (e) {
                return handler.next(error);
              }
            }
          }
          handler.next(error);
        },
      ),
    );
  }

  late final Dio _dio;
  final TokenStorage _tokenStorage;

  Dio get dio => _dio;

  Future<bool> _tryRefreshToken() async {
    final refresh = await _tokenStorage.getRefreshToken();
    if (refresh == null || refresh.isEmpty) return false;

    try {
      final response = await Dio(BaseOptions(baseUrl: AppConfig.apiBaseUrl)).post(
        '/auth/token/refresh/',
        data: {'refresh': refresh},
      );
      final access = response.data['access'] as String?;
      final newRefresh = response.data['refresh'] as String? ?? refresh;
      if (access == null) return false;
      await _tokenStorage.saveTokens(access: access, refresh: newRefresh);
      return true;
    } catch (e) {
      final statusCode = e is DioException ? e.response?.statusCode : null;
      if (statusCode == 401 || statusCode == 400) {
        await _tokenStorage.clear();
      }
      return false;
    }
  }

  Future<bool> refreshAccessToken() => _tryRefreshToken();

  Future<Map<String, dynamic>> post(String path, {Map<String, dynamic>? data}) async {
    try {
      final response = await _dio.post(path, data: data);
      return Map<String, dynamic>.from(response.data as Map);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<Map<String, dynamic>> get(String path) async {
    try {
      final response = await _dio.get(path);
      return Map<String, dynamic>.from(response.data as Map);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<Map<String, dynamic>> patch(String path, {Map<String, dynamic>? data}) async {
    try {
      final response = await _dio.patch(path, data: data);
      return Map<String, dynamic>.from(response.data as Map);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<Map<String, dynamic>> delete(String path, {Map<String, dynamic>? data}) async {
    try {
      final response = await _dio.delete(path, data: data);
      if (response.data is Map) {
        return Map<String, dynamic>.from(response.data as Map);
      }
      return {'ok': true};
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<List<Map<String, dynamic>>> getList(String path) async {
    try {
      final response = await _dio.get(path);
      final data = response.data;
      if (data is List) {
        return data.map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
      if (data is Map && data['results'] is List) {
        return (data['results'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
      return [];
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  ApiException _mapError(DioException e) {
    final data = e.response?.data;
    if (data is Map) {
      final error = data['error'] ?? data['detail'] ?? data['message'];
      if (error != null) {
        final message = error is List ? error.join(' ') : error.toString();
        return ApiException(message, statusCode: e.response?.statusCode);
      }
    }
    if (e.response?.statusCode == 403) {
      return ApiException('دسترسی به این بخش مجاز نیست', statusCode: 403);
    }
    if (e.response?.statusCode == 401) {
      return ApiException('لطفاً دوباره وارد شوید', statusCode: 401);
    }
    return ApiException(
      'خطا در اتصال به سرور',
      statusCode: e.response?.statusCode,
    );
  }
}
