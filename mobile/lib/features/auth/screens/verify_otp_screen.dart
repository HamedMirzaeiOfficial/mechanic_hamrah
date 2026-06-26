import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/layout/mh_auth_layout.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../models/auth_models.dart';
import '../providers/auth_provider.dart';
import '../widgets/otp_input.dart';

class VerifyOtpScreen extends ConsumerStatefulWidget {
  const VerifyOtpScreen({super.key});

  @override
  ConsumerState<VerifyOtpScreen> createState() => _VerifyOtpScreenState();
}

class _VerifyOtpScreenState extends ConsumerState<VerifyOtpScreen> {
  final _otpKey = GlobalKey<OtpInputState>();
  Timer? _timer;
  int _countdown = 180;

  @override
  void initState() {
    super.initState();
    _startTimer();
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  void _startTimer() {
    _timer?.cancel();
    setState(() => _countdown = 180);
    _timer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (_countdown <= 0) {
        t.cancel();
      } else {
        setState(() => _countdown--);
      }
    });
  }

  String get _formattedCountdown {
    final m = _countdown ~/ 60;
    final s = _countdown % 60;
    return '${m.toString().padLeft(2, '0')}:${s.toString().padLeft(2, '0')}';
  }

  Future<void> _submit(String otp) async {
    if (otp.length < 5 || _countdown <= 0) return;
    try {
      await ref.read(authProvider.notifier).verifyOtp(otp);
      if (mounted) context.go('/home');
    } catch (_) {}
  }

  Future<void> _resend() async {
    if (_countdown > 0) return;
    try {
      await ref.read(authProvider.notifier).resendOtp();
      _otpKey.currentState?.clear();
      _startTimer();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('کد جدید ارسال شد')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.toString())),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = ref.watch(authProvider);
    final phone = auth.pendingOtp?.phone ?? '';
    final flow = auth.pendingFlow ?? UserFlow.customer;

    if (auth.pendingOtp == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('تأیید کد')),
        body: const MhEmptyState(message: 'جلسه تأیید یافت نشد'),
      );
    }

    return MhAuthLayout(
      flow: flow,
      heading: 'تأیید شماره موبایل',
      subtitle: 'کد ۵ رقمی ارسال‌شده به شماره $phone را وارد کنید.',
      onBack: () {
        ref.read(authProvider.notifier).clearPending();
        context.go('/');
      },
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (auth.error != null) ...[
            MhErrorBanner(message: auth.error!),
            const SizedBox(height: 16),
          ],
          Center(
            child: SizedBox(
              width: 132,
              height: 132,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  SizedBox(
                    width: 132,
                    height: 132,
                    child: CircularProgressIndicator(
                      value: _countdown / 180,
                      strokeWidth: 7,
                      strokeCap: StrokeCap.round,
                      color: _countdown > 0 ? MhColors.primary : MhColors.danger,
                      backgroundColor: MhColors.border,
                    ),
                  ),
                  Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        _formattedCountdown,
                        style: TextStyle(
                          fontSize: 26,
                          fontWeight: FontWeight.w800,
                          color: _countdown > 0 ? MhColors.primary : MhColors.danger,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        _countdown > 0 ? 'اعتبار کد' : 'منقضی شده',
                        style: MhText.caption,
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 28),
          OtpInput(
            key: _otpKey,
            hasError: auth.error != null,
            enabled: !auth.isLoading && _countdown > 0,
            onCompleted: _submit,
          ),
          const SizedBox(height: 22),
          MhSecondaryButton(
            label: _countdown > 0 ? 'ارسال مجدد ($_formattedCountdown)' : 'ارسال مجدد کد',
            icon: Icons.refresh_rounded,
            onPressed: _countdown > 0 || auth.isLoading ? null : _resend,
          ),
          if (auth.isLoading) ...[
            const SizedBox(height: 18),
            const Center(child: CircularProgressIndicator()),
          ],
        ],
      ),
    );
  }
}
