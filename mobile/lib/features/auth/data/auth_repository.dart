import '../../../core/network/api_client.dart';
import '../models/auth_models.dart';

class AuthRepository {
  AuthRepository({ApiClient? apiClient}) : _api = apiClient ?? ApiClient();

  final ApiClient _api;

  String _flowPrefix(UserFlow flow) => flow.value;

  Future<OtpSession> register({
    required UserFlow flow,
    required String phone,
    required String nationalId,
    String? businessName,
  }) async {
    final data = <String, dynamic>{
      'phone': phone,
      'national_id': nationalId,
    };
    if (flow == UserFlow.workshop) {
      data['business_name'] = businessName ?? '';
    }

    final json = await _api.post('/auth/${_flowPrefix(flow)}/register/', data: data);
    if (json['success'] != true) {
      throw Exception(json['error'] ?? 'خطا در ثبت‌نام');
    }
    return OtpSession.fromJson(json);
  }

  Future<OtpSession> login({
    required UserFlow flow,
    required String phone,
  }) async {
    final json = await _api.post(
      '/auth/${_flowPrefix(flow)}/login/',
      data: {'phone': phone},
    );
    if (json['success'] != true) {
      throw Exception(json['error'] ?? 'خطا در ورود');
    }
    return OtpSession.fromJson(json);
  }

  Future<({AuthUser user, AuthTokens tokens})> verifyOtp({
    required UserFlow flow,
    required String sessionToken,
    required String otp,
  }) async {
    final json = await _api.post(
      '/auth/${_flowPrefix(flow)}/verify/',
      data: {'session_token': sessionToken, 'otp': otp},
    );
    if (json['success'] != true) {
      throw Exception(json['error'] ?? 'کد تأیید نامعتبر است');
    }
    return (
      user: AuthUser.fromJson(json['user'] as Map<String, dynamic>),
      tokens: AuthTokens.fromJson(json['tokens'] as Map<String, dynamic>),
    );
  }

  Future<void> resendOtp({
    required UserFlow flow,
    required String sessionToken,
  }) async {
    final json = await _api.post(
      '/auth/${_flowPrefix(flow)}/resend-otp/',
      data: {'session_token': sessionToken},
    );
    if (json['success'] != true) {
      throw Exception(json['error'] ?? 'خطا در ارسال مجدد');
    }
  }

  Future<AuthUser> fetchMe() async {
    final json = await _api.get('/auth/me/');
    return AuthUser.fromJson(json);
  }

  Future<bool> refreshSession() => _api.refreshAccessToken();
}
