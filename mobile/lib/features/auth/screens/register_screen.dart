import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/layout/mh_auth_layout.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../models/auth_models.dart';
import '../providers/auth_provider.dart';

class RegisterScreen extends ConsumerStatefulWidget {
  const RegisterScreen({super.key, required this.flow});

  final UserFlow flow;

  @override
  ConsumerState<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends ConsumerState<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _phone = TextEditingController();
  final _nationalId = TextEditingController();
  final _businessName = TextEditingController();
  late UserFlow _flow;

  @override
  void initState() {
    super.initState();
    _flow = widget.flow;
  }

  @override
  void dispose() {
    _phone.dispose();
    _nationalId.dispose();
    _businessName.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    try {
      await ref.read(authProvider.notifier).register(
            flow: _flow,
            phone: _phone.text.trim(),
            nationalId: _nationalId.text.trim(),
            businessName: _flow == UserFlow.workshop ? _businessName.text.trim() : null,
          );
      if (mounted) context.go('/verify');
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    final auth = ref.watch(authProvider);
    final isWorkshop = _flow == UserFlow.workshop;

    return MhAuthLayout(
      flow: _flow,
      heading: isWorkshop ? 'ثبت‌نام کسب‌وکار' : 'ثبت‌نام مشتری',
      subtitle: 'اطلاعات خود را وارد کنید. کد تأیید به موبایل ارسال می‌شود.',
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
              const Text('قبلاً ثبت‌نام کرده‌اید؟', style: TextStyle(color: MhColors.text)),
              TextButton(
                onPressed: () => context.push('/login', extra: _flow),
                child: const Text('ورود'),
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
                if (v == null || v.isEmpty) return 'شماره موبایل الزامی است';
                if (!RegExp(r'^09\d{9}$').hasMatch(v)) {
                  return 'شماره باید ۱۱ رقم و با ۰۹ شروع شود';
                }
                return null;
              },
            ),
            const SizedBox(height: 16),
            MhTextField(
              controller: _nationalId,
              label: 'کد ملی *',
              hint: '0012345678',
              keyboardType: TextInputType.number,
              textDirection: TextDirection.ltr,
              prefixIcon: Icons.badge_outlined,
              inputFormatters: [
                FilteringTextInputFormatter.digitsOnly,
                LengthLimitingTextInputFormatter(10),
              ],
              validator: (v) {
                if (v == null || v.length != 10) return 'کد ملی باید ۱۰ رقم باشد';
                return null;
              },
            ),
            if (isWorkshop) ...[
              const SizedBox(height: 16),
              MhTextField(
                controller: _businessName,
                label: 'نام کسب‌وکار *',
                hint: 'تعویض‌روغنی رضایی',
                prefixIcon: Icons.store_outlined,
                validator: (v) {
                  if (v == null || v.trim().isEmpty) return 'نام کسب‌وکار الزامی است';
                  return null;
                },
              ),
            ],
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
