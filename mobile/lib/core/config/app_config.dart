class AppConfig {
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000/api/v1',
  );

  static String get webBaseUrl {
    if (apiBaseUrl.endsWith('/api/v1')) {
      return apiBaseUrl.substring(0, apiBaseUrl.length - 7);
    }
    if (apiBaseUrl.endsWith('/api/v1/')) {
      return apiBaseUrl.substring(0, apiBaseUrl.length - 8);
    }
    return 'http://127.0.0.1:8000';
  }

  static const Duration connectTimeout = Duration(seconds: 20);
  static const Duration receiveTimeout = Duration(seconds: 20);
}
