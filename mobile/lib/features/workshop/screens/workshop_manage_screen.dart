import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/navigation/mh_menu_hub_screen.dart';
import '../../../core/navigation/mh_nav_config.dart';
import '../../../core/theme/mh_theme.dart';
import '../../auth/providers/auth_provider.dart';

class WorkshopManageScreen extends ConsumerStatefulWidget {
  const WorkshopManageScreen({super.key});

  @override
  ConsumerState<WorkshopManageScreen> createState() => _WorkshopManageScreenState();
}

class _WorkshopManageScreenState extends ConsumerState<WorkshopManageScreen> {
  int _pendingAppointments = 0;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await ref.read(apiClientProvider).get('/workshop/dashboard/');
      final stats = data['stats'] as Map<String, dynamic>? ?? {};
      setState(() {
        _pendingAppointments = (stats['appointments_pending'] as num?)?.toInt() ?? 0;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final businessName = ref.watch(authProvider).user?.businessName ?? '';

    if (_loading) {
      return const MhPageScaffold(
        title: 'مدیریت کارگاه',
        subtitle: 'دسترسی به بخش‌ها',
        body: Center(child: CircularProgressIndicator()),
      );
    }

    return MhMenuHubScreen(
      title: 'مدیریت',
      subtitle: businessName.isNotEmpty ? businessName : 'کارگاه شما',
      onRefresh: _load,
      heroTitle: 'منوی کارگاه',
      heroSubtitle: 'بخش‌ها بر اساس کار روزانه مرتب شده‌اند.',
      heroIcon: Icons.grid_view_rounded,
      heroColor: MhColors.primary,
      sections: workshopManageSections(pendingAppointments: _pendingAppointments),
    );
  }
}
