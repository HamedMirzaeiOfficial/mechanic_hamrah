import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../../auth/models/auth_models.dart';
import '../../auth/providers/auth_provider.dart';

class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(authProvider).user;

    if (user == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    final isWorkshop = user.userType == UserFlow.workshop;
    final displayName = user.displayName;
    final initial = displayName.isNotEmpty ? displayName[0] : '?';

    return MhPageScaffold(
      title: 'حساب من',
      subtitle: isWorkshop ? 'پروفایل کارگاه' : 'پروفایل مشتری',
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
        children: [
          Container(
            padding: const EdgeInsets.all(24),
            decoration: MhDecorations.card(elevated: true),
            child: Column(
              children: [
                Stack(
                  alignment: Alignment.center,
                  children: [
                    Container(
                      width: 96,
                      height: 96,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        gradient: MhDecorations.heroGradient,
                        boxShadow: MhShadows.elevated,
                      ),
                    ),
                    Container(
                      width: 88,
                      height: 88,
                      alignment: Alignment.center,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        border: Border.all(color: Colors.white.withValues(alpha: 0.35), width: 3),
                      ),
                      child: Text(
                        initial,
                        style: const TextStyle(
                          fontFamily: MhFonts.family,
                          fontSize: 34,
                          fontWeight: FontWeight.w800,
                          color: Colors.white,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                Text(displayName, style: MhText.h1.copyWith(fontSize: 22)),
                const SizedBox(height: 4),
                Text(user.phone, style: MhText.caption, textDirection: TextDirection.ltr),
                const SizedBox(height: 16),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  alignment: WrapAlignment.center,
                  children: [
                    MhBadge(
                      label: isWorkshop ? 'صاحب کارگاه' : 'مشتری',
                      icon: isWorkshop ? Icons.store : Icons.directions_car,
                      color: isWorkshop ? MhColors.accent : MhColors.success,
                    ),
                    if (user.isVerified)
                      const MhBadge(label: 'موبایل تأیید‌شده', icon: Icons.verified, color: MhColors.primary),
                  ],
                ),
                if (isWorkshop && user.businessName.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  Text(user.businessName, style: MhText.body),
                ],
              ],
            ),
          ),
          const SizedBox(height: 20),
          const MhSectionTitle(title: 'اطلاعات حساب', icon: Icons.badge_outlined),
          const SizedBox(height: 12),
          MhInfoTile(icon: Icons.badge_outlined, label: 'کد ملی', value: user.nationalId ?? '—'),
          const SizedBox(height: 10),
          MhInfoTile(icon: Icons.phone_android, label: 'موبایل', value: user.phone),
          const SizedBox(height: 22),
          const MhSectionTitle(title: 'تنظیمات و دسترسی', icon: Icons.tune_rounded),
          const SizedBox(height: 12),
          if (isWorkshop) ...[
            MhActionTile(
              icon: Icons.settings_outlined,
              title: 'تنظیمات کارگاه',
              subtitle: 'نام، آدرس و لیست ویژه',
              onTap: () => context.push('/workshop/settings'),
            ),
            const SizedBox(height: 10),
            MhActionTile(
              icon: Icons.grid_view_rounded,
              title: 'منوی مدیریت',
              subtitle: 'همه بخش‌های کارگاه',
              onTap: () => context.go('/manage'),
            ),
          ] else ...[
            MhActionTile(
              icon: Icons.garage_rounded,
              title: 'خودروی من',
              subtitle: 'خودرو، سرویس و نوبت',
              onTap: () => context.go('/garage'),
            ),
            const SizedBox(height: 10),
            MhActionTile(
              icon: Icons.storefront_rounded,
              title: 'کارگاه‌ها و مطالب',
              subtitle: 'جستجو، GPS و مقالات',
              onTap: () => context.go('/discover'),
            ),
          ],
          const SizedBox(height: 24),
          MhSecondaryButton(
            label: 'خروج از حساب',
            icon: Icons.logout_rounded,
            onPressed: () async {
              await ref.read(authProvider.notifier).logout();
              if (context.mounted) context.go('/');
            },
          ),
        ],
      ),
    );
  }
}
