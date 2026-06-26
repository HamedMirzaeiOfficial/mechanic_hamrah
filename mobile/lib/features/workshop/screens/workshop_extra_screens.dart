import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../../customer/screens/customer_screens.dart';
import '../data/workshop_repository.dart';

class WorkshopAccountingScreen extends ConsumerStatefulWidget {
  const WorkshopAccountingScreen({super.key});

  @override
  ConsumerState<WorkshopAccountingScreen> createState() => _WorkshopAccountingScreenState();
}

class _WorkshopAccountingScreenState extends ConsumerState<WorkshopAccountingScreen> {
  Map<String, dynamic>? _data;
  bool _loading = true;
  String _period = 'month';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await ref.read(workshopRepositoryProvider).fetchAccounting(period: _period);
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
    return MhPageScaffold(
      title: 'حسابداری',
      showBack: true,
      onRefresh: _load,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                const MhInternalHero(
                  title: 'گزارش مالی',
                  subtitle: 'درآمد، هزینه و سود کارگاه در یک نگاه.',
                  icon: Icons.pie_chart_outline,
                  accentColor: MhColors.purple,
                ),
                const SizedBox(height: 16),
                DropdownButtonFormField<String>(
                  value: _period,
                  decoration: const InputDecoration(labelText: 'بازه زمانی'),
                  items: const [
                    DropdownMenuItem(value: 'today', child: Text('امروز')),
                    DropdownMenuItem(value: 'week', child: Text('۷ روز اخیر')),
                    DropdownMenuItem(value: 'month', child: Text('این ماه')),
                    DropdownMenuItem(value: 'year', child: Text('امسال')),
                  ],
                  onChanged: (v) {
                    if (v == null) return;
                    setState(() => _period = v);
                    _load();
                  },
                ),
                const SizedBox(height: 16),
                if (_data != null) ...[
                  MhStatGrid(
                    items: [
                      (
                        label: 'درآمد پرداخت‌شده',
                        value: formatPrice((_data!['revenue_paid'] as num?)?.toInt() ?? 0),
                        icon: Icons.trending_up,
                        color: MhColors.success,
                      ),
                      (
                        label: 'هزینه‌ها',
                        value: formatPrice((_data!['expenses_total'] as num?)?.toInt() ?? 0),
                        icon: Icons.trending_down,
                        color: MhColors.danger,
                      ),
                      (
                        label: 'سود خالص',
                        value: formatPrice((_data!['profit'] as num?)?.toInt() ?? 0),
                        icon: Icons.balance,
                        color: MhColors.primary,
                      ),
                      (
                        label: 'در انتظار وصول',
                        value: formatPrice((_data!['revenue_pending'] as num?)?.toInt() ?? 0),
                        icon: Icons.schedule,
                        color: MhColors.accent,
                      ),
                    ],
                  ),
                  const SizedBox(height: 20),
                  Text(
                    'بازه: ${_data!['period_label'] ?? ''} (${_data!['date_from'] ?? ''} تا ${_data!['date_to'] ?? ''})',
                    style: MhText.caption,
                  ),
                  const SizedBox(height: 16),
                  const MhSectionTitle(title: 'آخرین فاکتورها', icon: Icons.receipt_long_outlined),
                  const SizedBox(height: 10),
                  ...((_data!['recent_invoices'] as List<dynamic>? ?? []).map((raw) {
                    final inv = Map<String, dynamic>.from(raw as Map);
                    return Container(
                      margin: const EdgeInsets.only(bottom: 8),
                      decoration: MhDecorations.card(),
                      child: ListTile(
                        title: Text(inv['invoice_number'] as String? ?? '', style: MhText.h2.copyWith(fontSize: 14)),
                        subtitle: Text(inv['customer_name'] as String? ?? '', style: MhText.caption),
                        trailing: Text(formatPrice((inv['total_amount'] as num?)?.toInt() ?? 0), style: MhText.caption),
                      ),
                    );
                  })),
                ],
              ],
            ),
    );
  }
}


class WorkshopSmsScreen extends ConsumerStatefulWidget {
  const WorkshopSmsScreen({super.key});

  @override
  ConsumerState<WorkshopSmsScreen> createState() => _WorkshopSmsScreenState();
}

class _WorkshopSmsScreenState extends ConsumerState<WorkshopSmsScreen> {
  Map<String, dynamic>? _data;
  bool _loading = true;
  bool _sending = false;
  String _template = 'app_promo';
  final _customMessage = TextEditingController();
  bool _sendToAll = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _customMessage.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await ref.read(workshopRepositoryProvider).fetchSmsQuota();
      setState(() {
        _data = data;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _send() async {
    setState(() => _sending = true);
    try {
      final result = await ref.read(workshopRepositoryProvider).sendSms({
        'template': _template,
        'send_to_all': _sendToAll,
        if (_template == 'custom') 'custom_message': _customMessage.text.trim(),
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(result['message'] as String? ?? 'پیامک ارسال شد.')),
        );
        await _load();
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final quota = _data?['quota'] as Map<String, dynamic>? ?? {};
    final templates = (_data?['templates'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();

    return MhPageScaffold(
      title: 'پیامک مشتریان',
      showBack: true,
      onRefresh: _load,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                const MhInternalHero(
                  title: 'ارسال پیامک',
                  subtitle: 'اطلاع‌رسانی به مشتریان فعال کارگاه.',
                  icon: Icons.sms_outlined,
                  accentColor: MhColors.teal,
                ),
                const SizedBox(height: 16),
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: MhDecorations.card(elevated: true),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('سهمیه باقی‌مانده: ${quota['remaining'] ?? 0} از ${quota['monthly_limit'] ?? 0}', style: MhText.h2.copyWith(fontSize: 15)),
                      const SizedBox(height: 4),
                      Text('مشتریان فعال: ${_data?['active_customers_count'] ?? 0}', style: MhText.caption),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                DropdownButtonFormField<String>(
                  value: _template,
                  decoration: const InputDecoration(labelText: 'قالب پیام'),
                  items: [
                    ...templates.map(
                      (t) => DropdownMenuItem(
                        value: t['key'] as String? ?? '',
                        child: Text(t['title'] as String? ?? ''),
                      ),
                    ),
                    const DropdownMenuItem(value: 'custom', child: Text('متن دلخواه')),
                  ],
                  onChanged: (v) => setState(() => _template = v ?? 'app_promo'),
                ),
                if (_template == 'custom') ...[
                  const SizedBox(height: 12),
                  MhTextField(controller: _customMessage, label: 'متن پیام', hint: 'پیام شما...', maxLines: 3),
                ],
                const SizedBox(height: 12),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('ارسال به همه مشتریان فعال'),
                  value: _sendToAll,
                  onChanged: (v) => setState(() => _sendToAll = v),
                ),
                const SizedBox(height: 16),
                MhPrimaryButton(label: 'ارسال پیامک', loading: _sending, icon: Icons.send_outlined, onPressed: _send),
              ],
            ),
    );
  }
}


class WorkshopSettingsScreen extends ConsumerStatefulWidget {
  const WorkshopSettingsScreen({super.key});

  @override
  ConsumerState<WorkshopSettingsScreen> createState() => _WorkshopSettingsScreenState();
}

class _WorkshopSettingsScreenState extends ConsumerState<WorkshopSettingsScreen> {
  Map<String, dynamic>? _data;
  bool _loading = true;
  bool _saving = false;
  final _name = TextEditingController();
  final _phone = TextEditingController();
  final _address = TextEditingController();
  final _hours = TextEditingController();
  final Set<int> _categoryIds = {};

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _name.dispose();
    _phone.dispose();
    _address.dispose();
    _hours.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await ref.read(workshopRepositoryProvider).fetchSettings();
      final workshop = data['workshop'] as Map<String, dynamic>?;
      setState(() {
        _data = data;
        _loading = false;
      });
      if (workshop != null) {
        _name.text = workshop['name'] as String? ?? '';
        _phone.text = workshop['phone'] as String? ?? '';
        _address.text = workshop['address'] as String? ?? '';
        _hours.text = workshop['working_hours'] as String? ?? '';
        _categoryIds
          ..clear()
          ..addAll(
            (workshop['category_ids'] as List<dynamic>? ?? []).map((e) => (e as num).toInt()),
          );
      }
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    try {
      final data = await ref.read(workshopRepositoryProvider).updateSettings({
        'name': _name.text.trim(),
        'phone': _phone.text.trim(),
        'address': _address.text.trim(),
        'working_hours': _hours.text.trim(),
        'category_ids': _categoryIds.toList(),
      });
      setState(() => _data = data);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('تنظیمات ذخیره شد.')));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _upgradeFeatured() async {
    try {
      await ref.read(workshopRepositoryProvider).featuredUpgrade();
      await _load();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('لیست ویژه فعال شد.')));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final listing = _data?['listing_status'] as Map<String, dynamic>?;
    final categories = (_data?['categories'] as List<dynamic>? ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();

    return MhPageScaffold(
      title: 'تنظیمات کارگاه',
      showBack: true,
      onRefresh: _load,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                MhTextField(controller: _name, label: 'نام کارگاه', hint: 'نام تعمیرگاه'),
                const SizedBox(height: 12),
                MhTextField(controller: _phone, label: 'تلفن', hint: '09xxxxxxxxx', keyboardType: TextInputType.phone),
                const SizedBox(height: 12),
                MhTextField(controller: _address, label: 'آدرس', hint: 'آدرس کارگاه', maxLines: 2),
                const SizedBox(height: 12),
                MhTextField(controller: _hours, label: 'ساعات کاری', hint: 'شنبه تا پنجشنبه ۸ تا ۱۸'),
                const SizedBox(height: 16),
                const MhSectionTitle(title: 'دسته کسب‌وکار', icon: Icons.category_outlined),
                const SizedBox(height: 8),
                ...categories.map((cat) {
                  final id = cat['id'] as int;
                  return CheckboxListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(cat['title'] as String? ?? '', style: MhText.body),
                    value: _categoryIds.contains(id),
                    onChanged: (v) {
                      setState(() {
                        if (v == true) {
                          _categoryIds.add(id);
                        } else {
                          _categoryIds.remove(id);
                        }
                      });
                    },
                  );
                }),
                const SizedBox(height: 16),
                MhPrimaryButton(label: 'ذخیره تنظیمات', loading: _saving, icon: Icons.save_outlined, onPressed: _save),
                if (listing != null) ...[
                  const SizedBox(height: 24),
                  const MhSectionTitle(title: 'لیست ویژه', icon: Icons.star_outline),
                  const SizedBox(height: 10),
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: MhDecorations.card(),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('امتیاز: ${listing['average_rating']} — ${listing['review_count']} نظر', style: MhText.body),
                        const SizedBox(height: 10),
                        if (listing['is_featured'] == true)
                          const MhBadge(label: 'لیست ویژه فعال', icon: Icons.star, color: MhColors.accent)
                        else if (listing['eligible_for_featured'] == true)
                          MhPrimaryButton(label: 'ارتقا به لیست ویژه', icon: Icons.arrow_upward, onPressed: _upgradeFeatured)
                        else
                          Text(
                            'برای ارتقا حداقل ${listing['min_reviews']} نظر با میانگین ${listing['min_rating']} لازم است.',
                            style: MhText.caption,
                          ),
                      ],
                    ),
                  ),
                ],
              ],
            ),
    );
  }
}
