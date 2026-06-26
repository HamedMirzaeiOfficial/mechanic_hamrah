import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../models/auth_models.dart';
import '../providers/auth_provider.dart';

class WelcomeScreen extends ConsumerWidget {
  const WelcomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final auth = ref.watch(authProvider);
    final user = auth.user;
    final isAuthenticated = auth.isAuthenticated && user != null;

    return Scaffold(
      backgroundColor: MhColors.background,
      body: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const _WelcomeHero(),
            Transform.translate(
              offset: const Offset(0, -28),
              child: Container(
                decoration: const BoxDecoration(
                  color: MhColors.background,
                  borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
                ),
                padding: const EdgeInsets.fromLTRB(20, 28, 20, 32),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (isAuthenticated) ...[
                      Text('خوش آمدید، ${user.displayName}', style: MhText.h2),
                      const SizedBox(height: 6),
                      Text('همچنان وارد حساب خود هستید.', style: MhText.caption),
                      const SizedBox(height: 20),
                      MhPrimaryButton(
                        label: 'ورود به پنل',
                        icon: Icons.dashboard_customize_outlined,
                        onPressed: () => context.go('/home'),
                      ),
                      const SizedBox(height: 12),
                      MhSecondaryButton(
                        label: 'پروفایل من',
                        onPressed: () => context.go('/profile'),
                      ),
                    ] else ...[
                      Text('نقش خود را انتخاب کنید', style: MhText.h2),
                      const SizedBox(height: 6),
                      Text('برای ادامه، نوع حساب کاربری را مشخص کنید.', style: MhText.caption),
                      const SizedBox(height: 20),
                      _RoleCard(
                        title: 'مشتری خودرو',
                        subtitle: 'ابزارها، مقالات و خدمات نگهداری',
                        icon: Icons.directions_car_filled_outlined,
                        gradient: const [Color(0xFF10B981), Color(0xFF059669)],
                        onLogin: () => context.push('/login', extra: UserFlow.customer),
                        onRegister: () => context.push('/register', extra: UserFlow.customer),
                      ),
                      const SizedBox(height: 14),
                      _RoleCard(
                        title: 'صاحب کسب‌وکار',
                        subtitle: 'مدیریت مشتریان، فاکتور و یادآور',
                        icon: Icons.storefront_rounded,
                        gradient: const [Color(0xFFF59E0B), Color(0xFFD97706)],
                        onLogin: () => context.push('/login', extra: UserFlow.workshop),
                        onRegister: () => context.push('/register', extra: UserFlow.workshop),
                      ),
                      const SizedBox(height: 24),
                      Wrap(
                        alignment: WrapAlignment.center,
                        spacing: 8,
                        runSpacing: 8,
                        children: const [
                          _TrustChip(icon: Icons.verified_user_outlined, label: 'ورود امن OTP'),
                          _TrustChip(icon: Icons.speed_outlined, label: 'سریع و سبک'),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _WelcomeHero extends StatelessWidget {
  const _WelcomeHero();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      decoration: const BoxDecoration(gradient: MhDecorations.brandGradient),
      child: Stack(
        children: [
          Positioned.fill(
            child: CustomPaint(
              painter: MhGridPainter(lineColor: Colors.white.withValues(alpha: 0.05)),
            ),
          ),
          const Positioned(top: -60, left: -40, child: MhGlowOrb(color: MhColors.primaryLight, size: 220)),
          SafeArea(
            bottom: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(24, 16, 24, 40),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Row(
                    children: [
                      MhBrandMark(size: 46, onDark: true),
                      SizedBox(width: 12),
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'مکانیک همراه',
                            style: TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.w800),
                          ),
                          Text(
                            'همراه هوشمند خودرو و تعمیرگاه',
                            style: TextStyle(color: Colors.white70, fontSize: 13),
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 28),
                  RichText(
                    text: const TextSpan(
                      style: TextStyle(color: Colors.white, fontSize: 30, fontWeight: FontWeight.w800, height: 1.35),
                      children: [
                        TextSpan(text: 'مدیریت '),
                        TextSpan(text: 'تعمیرگاه', style: TextStyle(color: MhColors.accentLight)),
                        TextSpan(text: ' در جیب شما'),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    'ابزارهای مشتری، پنل کسب‌وکار و محاسبات تخصصی — همه در یک اپ.',
                    style: TextStyle(color: Colors.white.withValues(alpha: 0.88), height: 1.8, fontSize: 15),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _TrustChip extends StatelessWidget {
  const _TrustChip({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: MhColors.surface,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: MhColors.border),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: MhColors.primary),
          const SizedBox(width: 6),
          Text(label, style: MhText.caption.copyWith(color: MhColors.text, fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }
}

class _RoleCard extends StatelessWidget {
  const _RoleCard({
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.gradient,
    required this.onLogin,
    required this.onRegister,
  });

  final String title;
  final String subtitle;
  final IconData icon;
  final List<Color> gradient;
  final VoidCallback onLogin;
  final VoidCallback onRegister;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: MhDecorations.card(elevated: true),
      clipBehavior: Clip.antiAlias,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            height: 4,
            decoration: BoxDecoration(gradient: LinearGradient(colors: gradient)),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(18, 18, 18, 0),
            child: Row(
              children: [
                Container(
                  width: 52,
                  height: 52,
                  decoration: BoxDecoration(
                    gradient: LinearGradient(colors: gradient),
                    borderRadius: BorderRadius.circular(16),
                    boxShadow: [
                      BoxShadow(color: gradient.first.withValues(alpha: 0.35), blurRadius: 16, offset: const Offset(0, 8)),
                    ],
                  ),
                  child: Icon(icon, color: Colors.white, size: 26),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(title, style: MhText.h2),
                      const SizedBox(height: 4),
                      Text(subtitle, style: MhText.caption.copyWith(height: 1.5)),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Padding(
            padding: const EdgeInsets.fromLTRB(18, 0, 18, 18),
            child: Row(
              children: [
                Expanded(child: MhSecondaryButton(label: 'ورود', onPressed: onLogin, compact: true)),
                const SizedBox(width: 10),
                Expanded(child: MhPrimaryButton(label: 'ثبت‌نام', onPressed: onRegister, compact: true)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
