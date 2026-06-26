import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/navigation/mh_menu_hub_screen.dart';
import '../../../core/navigation/mh_nav_config.dart';
import '../../../core/theme/mh_theme.dart';
import '../../auth/providers/auth_provider.dart';

class CustomerGarageScreen extends ConsumerWidget {
  const CustomerGarageScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(authProvider).user;
    final firstName = user?.firstName.isNotEmpty == true ? user!.firstName : 'دوست';

    return MhMenuHubScreen(
      title: 'خودروی من',
      subtitle: 'مدیریت خودرو و سرویس‌ها',
      heroTitle: 'سلام $firstName',
      heroSubtitle: 'خودرو، دفترچه سرویس و نوبت‌ها را از یکجا مدیریت کنید.',
      heroIcon: Icons.garage_rounded,
      heroColor: MhColors.primary,
      sections: customerGarageSections(),
    );
  }
}

class CustomerDiscoverScreen extends StatelessWidget {
  const CustomerDiscoverScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return MhMenuHubScreen(
      title: 'کارگاه‌ها',
      subtitle: 'جستجو، ردیاب و مطالب',
      heroTitle: 'دسترسی به کارگاه',
      heroSubtitle: 'تعمیرگاه مناسب پیدا کنید یا ردیاب GPS سفارش دهید.',
      heroIcon: Icons.storefront_rounded,
      heroColor: const Color(0xFF64748B),
      sections: customerDiscoverSections(),
    );
  }
}
