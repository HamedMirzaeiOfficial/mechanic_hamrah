enum UserFlow {
  customer,
  workshop;

  String get value => name;

  String get label => this == UserFlow.customer ? 'مشتری' : 'کسب‌وکار';

  static UserFlow fromString(String? value) {
    if (value == 'workshop') return UserFlow.workshop;
    return UserFlow.customer;
  }
}

class OtpSession {
  const OtpSession({
    required this.sessionToken,
    required this.phone,
    this.otpExpiresIn = 180,
  });

  factory OtpSession.fromJson(Map<String, dynamic> json) {
    return OtpSession(
      sessionToken: json['session_token'] as String,
      phone: json['phone'] as String? ?? '',
      otpExpiresIn: json['otp_expires_in'] as int? ?? 180,
    );
  }

  final String sessionToken;
  final String phone;
  final int otpExpiresIn;
}

class AuthUser {
  const AuthUser({
    required this.id,
    required this.phone,
    required this.userType,
    this.nationalId,
    this.firstName = '',
    this.businessName = '',
    this.isVerified = false,
  });

  factory AuthUser.fromJson(Map<String, dynamic> json) {
    return AuthUser(
      id: json['id'] as int,
      phone: json['phone'] as String? ?? '',
      userType: UserFlow.fromString(json['user_type'] as String?),
      nationalId: json['national_id'] as String?,
      firstName: json['first_name'] as String? ?? '',
      businessName: json['business_name'] as String? ?? '',
      isVerified: json['is_verified'] as bool? ?? false,
    );
  }

  final int id;
  final String phone;
  final UserFlow userType;
  final String? nationalId;
  final String firstName;
  final String businessName;
  final bool isVerified;

  String get displayName {
    if (userType == UserFlow.workshop && businessName.isNotEmpty) {
      return businessName;
    }
    if (firstName.isNotEmpty) return firstName;
    return phone;
  }
}

class AuthTokens {
  const AuthTokens({required this.access, required this.refresh});

  factory AuthTokens.fromJson(Map<String, dynamic> json) {
    return AuthTokens(
      access: json['access'] as String,
      refresh: json['refresh'] as String,
    );
  }

  final String access;
  final String refresh;
}
