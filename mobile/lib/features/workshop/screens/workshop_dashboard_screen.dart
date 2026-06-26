import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../../../core/utils/jalali_date.dart';
import '../../auth/providers/auth_provider.dart';

class WorkshopDashboardScreen extends ConsumerStatefulWidget {
  const WorkshopDashboardScreen({super.key});

  @override
  ConsumerState<WorkshopDashboardScreen> createState() => _WorkshopDashboardScreenState();
}

class _WorkshopDashboardScreenState extends ConsumerState<WorkshopDashboardScreen> {
  Map<String, dynamic>? _data;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final data = await ref.read(apiClientProvider).get('/workshop/dashboard/');
      setState(() {
        _data = data;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final stats = _data?['stats'] as Map<String, dynamic>? ?? {};
    final businessName = _data?['business_name'] as String? ?? '';
    final pendingCount = (stats['appointments_pending'] as num?)?.toInt() ?? 0;
    final pendingAppointments = _data?['pending_appointments'] as List<dynamic>? ?? [];

    return MhPageScaffold(
      title: 'پنل کسب‌وکار',
      subtitle: businessName.isNotEmpty ? businessName : 'داشبورد کارگاه',
      onRefresh: _load,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                if (pendingCount > 0) ...[
                  _PendingAppointmentsBanner(
                    count: pendingCount,
                    items: pendingAppointments,
                    onOpen: () => context.push('/workshop/appointments'),
                  ),
                  const SizedBox(height: 16),
                ],
                MhInternalHero(
                  title: 'داشبورد کارگاه',
                  subtitle: businessName.isNotEmpty
                      ? businessName
                      : 'مدیریت مشتریان، فاکتورها و یادآورهای سرویس در یکجا.',
                  showBrandLogo: true,
                ),
                const SizedBox(height: 20),
                MhStatGrid(
                  items: [
                    (label: 'مشتریان فعال', value: '${stats['customers_count'] ?? 0}', icon: Icons.people_outline, color: MhColors.primary),
                    (label: 'فاکتور امروز', value: '${stats['invoices_today'] ?? 0}', icon: Icons.receipt_long_outlined, color: MhColors.success),
                    (label: 'یادآور فعال', value: '${stats['reminders_active'] ?? 0}', icon: Icons.notifications_outlined, color: MhColors.accent),
                    (label: 'نوبت در انتظار', value: '${stats['appointments_pending'] ?? 0}', icon: Icons.event_available_outlined, color: MhColors.primary),
                    (label: 'درآمد امروز', value: formatPrice((stats['revenue_today'] as num?)?.toInt() ?? 0), icon: Icons.payments_outlined, color: MhColors.purple),
                  ],
                ),
                const SizedBox(height: 24),
                const MhSectionTitle(title: 'میانبرهای مهم', icon: Icons.touch_app_outlined),
                const SizedBox(height: 14),
                GridView.count(
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  crossAxisCount: 2,
                  mainAxisSpacing: 10,
                  crossAxisSpacing: 10,
                  childAspectRatio: 1.35,
                  children: [
                    MhQuickLinkCard(
                      icon: Icons.event_available_outlined,
                      title: 'نوبت‌ها',
                      onTap: () => context.push('/workshop/appointments'),
                    ),
                    MhQuickLinkCard(
                      icon: Icons.add_card_outlined,
                      title: 'فاکتور جدید',
                      onTap: () => context.push('/workshop/invoices/new'),
                    ),
                    MhQuickLinkCard(
                      icon: Icons.people_outline,
                      title: 'مشتریان',
                      onTap: () => context.push('/workshop/customers'),
                    ),
                    MhQuickLinkCard(
                      icon: Icons.grid_view_rounded,
                      title: 'همه بخش‌ها',
                      onTap: () => context.go('/manage'),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                MhSecondaryButton(
                  label: 'منوی کامل مدیریت',
                  icon: Icons.apps_rounded,
                  onPressed: () => context.go('/manage'),
                ),
                const SizedBox(height: 16),
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: MhColors.primary.withValues(alpha: 0.06),
                    borderRadius: BorderRadius.circular(MhRadii.lg),
                    border: Border.all(color: MhColors.primary.withValues(alpha: 0.12)),
                  ),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(Icons.check_circle_outline, color: MhColors.primary),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'مدیریت مشتریان، فاکتورها، یادآورها و نوبت‌ها از همین اپ در دسترس است.',
                          style: MhText.body.copyWith(fontSize: 14),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
    );
  }
}

class _PendingAppointmentsBanner extends StatelessWidget {
  const _PendingAppointmentsBanner({
    required this.count,
    required this.items,
    required this.onOpen,
  });

  final int count;
  final List<dynamic> items;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFFFEF3C7),
        borderRadius: BorderRadius.circular(MhRadii.lg),
        border: Border.all(color: const Color(0xFFFDE68A)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.event_available_outlined, color: Color(0xFF92400E)),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '$count نوبت در انتظار تأیید',
                      style: MhText.h2.copyWith(fontSize: 15, color: const Color(0xFF92400E)),
                    ),
                    if (items.isNotEmpty) ...[
                      const SizedBox(height: 6),
                      ...items.take(3).map((raw) {
                        final item = Map<String, dynamic>.from(raw as Map);
                        return Padding(
                          padding: const EdgeInsets.only(bottom: 2),
                          child: Text(
                            '${item['customer_name']} — ${item['service_label']} (${formatJalaliDate(item['preferred_date'])})',
                            style: MhText.caption.copyWith(color: const Color(0xFF92400E)),
                          ),
                        );
                      }),
                    ],
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          MhPrimaryButton(label: 'مشاهده و تأیید نوبت‌ها', icon: Icons.calendar_month_outlined, onPressed: onOpen),
        ],
      ),
    );
  }
}
