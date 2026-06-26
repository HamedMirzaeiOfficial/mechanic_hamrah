import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/storage/token_storage.dart';
import '../data/auth_repository.dart';
import '../models/auth_models.dart';

final tokenStorageProvider = Provider<TokenStorage>((ref) => TokenStorage());

final apiClientProvider = Provider<ApiClient>((ref) {
  return ApiClient(tokenStorage: ref.watch(tokenStorageProvider));
});

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  return AuthRepository(apiClient: ref.watch(apiClientProvider));
});

class AuthState {
  const AuthState({
    this.isLoading = true,
    this.isAuthenticated = false,
    this.user,
    this.pendingOtp,
    this.pendingFlow,
    this.isRegister = false,
    this.error,
  });

  final bool isLoading;
  final bool isAuthenticated;
  final AuthUser? user;
  final OtpSession? pendingOtp;
  final UserFlow? pendingFlow;
  final bool isRegister;
  final String? error;

  AuthState copyWith({
    bool? isLoading,
    bool? isAuthenticated,
    AuthUser? user,
    OtpSession? pendingOtp,
    UserFlow? pendingFlow,
    bool? isRegister,
    String? error,
    bool clearError = false,
    bool clearPending = false,
  }) {
    return AuthState(
      isLoading: isLoading ?? this.isLoading,
      isAuthenticated: isAuthenticated ?? this.isAuthenticated,
      user: user ?? this.user,
      pendingOtp: clearPending ? null : (pendingOtp ?? this.pendingOtp),
      pendingFlow: clearPending ? null : (pendingFlow ?? this.pendingFlow),
      isRegister: isRegister ?? this.isRegister,
      error: clearError ? null : (error ?? this.error),
    );
  }
}

class AuthNotifier extends StateNotifier<AuthState> {
  AuthNotifier(this._repo, this._storage) : super(const AuthState()) {
    _bootstrap();
  }

  final AuthRepository _repo;
  final TokenStorage _storage;

  Future<void> _bootstrap() async {
    final hasSession = await _storage.hasSession();
    if (!hasSession) {
      state = state.copyWith(isLoading: false, isAuthenticated: false);
      return;
    }

    try {
      final user = await _loadUserWithRefresh();
      await _storage.cacheUser(user);
      state = state.copyWith(
        isLoading: false,
        isAuthenticated: true,
        user: user,
        clearError: true,
      );
    } catch (_) {
      final cachedUser = await _storage.getCachedUser();
      if (cachedUser != null && await _storage.hasSession()) {
        state = state.copyWith(
          isLoading: false,
          isAuthenticated: true,
          user: cachedUser,
          clearError: true,
        );
        return;
      }

      await _storage.clear();
      state = state.copyWith(isLoading: false, isAuthenticated: false);
    }
  }

  Future<AuthUser> _loadUserWithRefresh() async {
    try {
      return await _repo.fetchMe();
    } catch (_) {
      final refreshed = await _repo.refreshSession();
      if (!refreshed) rethrow;
      return _repo.fetchMe();
    }
  }

  Future<void> register({
    required UserFlow flow,
    required String phone,
    required String nationalId,
    String? businessName,
  }) async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final session = await _repo.register(
        flow: flow,
        phone: phone,
        nationalId: nationalId,
        businessName: businessName,
      );
      state = state.copyWith(
        isLoading: false,
        pendingOtp: session,
        pendingFlow: flow,
        isRegister: true,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }

  Future<void> login({
    required UserFlow flow,
    required String phone,
  }) async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final session = await _repo.login(flow: flow, phone: phone);
      state = state.copyWith(
        isLoading: false,
        pendingOtp: session,
        pendingFlow: flow,
        isRegister: false,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }

  Future<void> verifyOtp(String otp) async {
    final session = state.pendingOtp;
    final flow = state.pendingFlow;
    if (session == null || flow == null) {
      throw Exception('جلسه تأیید یافت نشد');
    }

    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final result = await _repo.verifyOtp(
        flow: flow,
        sessionToken: session.sessionToken,
        otp: otp,
      );
      await _storage.saveTokens(
        access: result.tokens.access,
        refresh: result.tokens.refresh,
        userType: result.user.userType.value,
      );
      await _storage.cacheUser(result.user);
      state = state.copyWith(
        isLoading: false,
        isAuthenticated: true,
        user: result.user,
        clearPending: true,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }

  Future<void> resendOtp() async {
    final session = state.pendingOtp;
    final flow = state.pendingFlow;
    if (session == null || flow == null) return;

    await _repo.resendOtp(flow: flow, sessionToken: session.sessionToken);
  }

  Future<void> logout() async {
    await _storage.clear();
    state = const AuthState(isLoading: false);
  }

  void clearPending() {
    state = state.copyWith(clearPending: true);
  }
}

final authProvider = StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  return AuthNotifier(
    ref.watch(authRepositoryProvider),
    ref.watch(tokenStorageProvider),
  );
});
