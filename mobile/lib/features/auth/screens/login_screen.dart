import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/layout/mh_auth_layout.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../models/auth_models.dart';
import '../providers/auth_provider.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key, required this.flow});

  final UserFlow flow;

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _phone = TextEditingController();
  late UserFlow _flow;

  @override
  void initState() {
    super.initState();
    _flow = widget.flow;
  }

  @override
  void dispose() {
    _phone.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    try {
      await ref.read(authProvider.notifier).login(
            flow: _flow,
            phone: _phone.text.trim(),
          );
      if (mounted) context.go('/verify');
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    final auth = ref.watch(authProvider);

    return MhAuthLayout(
      flow: _flow,
      heading: _flow == UserFlow.workshop ? 'ورود کسب‌وکار' : 'ورود مشتری',
      subtitle: 'شماره موبایل خود را وارد کنید تا کد تأیید ارسال شود.',
      features: featuresForFlow(_flow),
      onBack: () => context.go('/'),
      footer: Column(
        children: [
          const Divider(height: 28),
          MhFlowSwitch(
            current: _flow,
            onChanged: (flow) => setState(() => _flow = flow),
          ),
          const SizedBox(height: 14),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Text('حساب ندارید؟', style: TextStyle(color: MhColors.text)),
              TextButton(
                onPressed: () => context.push('/register', extra: _flow),
                child: const Text('ثبت‌نام کنید'),
              ),
            ],
          ),
        ],
      ),
      child: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (auth.error != null) ...[
              MhErrorBanner(message: auth.error!),
              const SizedBox(height: 16),
            ],
            MhTextField(
              controller: _phone,
              label: 'شماره موبایل *',
              hint: '09121234567',
              keyboardType: TextInputType.phone,
              textDirection: TextDirection.ltr,
              prefixIcon: Icons.phone_android,
              inputFormatters: [
                FilteringTextInputFormatter.digitsOnly,
                LengthLimitingTextInputFormatter(11),
              ],
              validator: (v) {
                if (v == null || !RegExp(r'^09\d{9}$').hasMatch(v)) {
                  return 'شماره موبایل معتبر نیست';
                }
                return null;
              },
            ),
            const SizedBox(height: 24),
            MhPrimaryButton(
              label: 'دریافت کد تأیید',
              icon: Icons.sms_outlined,
              loading: auth.isLoading,
              onPressed: _submit,
            ),
          ],
        ),
      ),
    );
  }
}
