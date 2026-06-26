import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/utils/jalali_date.dart';
import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../data/customer_repository.dart';

String mapApiError(Object error) {
  if (error is ApiException) return error.message;
  return error.toString();
}

class MyVehiclesScreen extends ConsumerStatefulWidget {
  const MyVehiclesScreen({super.key});

  @override
  ConsumerState<MyVehiclesScreen> createState() => _MyVehiclesScreenState();
}

class _MyVehiclesScreenState extends ConsumerState<MyVehiclesScreen> {
  List<Map<String, dynamic>> _vehicles = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final vehicles = await ref.read(customerRepositoryProvider).fetchVehicles();
      setState(() {
        _vehicles = vehicles;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _showAddVehicle() async {
    final plate = TextEditingController();
    final brand = TextEditingController();
    final model = TextEditingController();
    final year = TextEditingController(text: '1402');
    final km = TextEditingController(text: '0');

    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.only(
          left: 20, right: 20, top: 20,
          bottom: MediaQuery.of(ctx).viewInsets.bottom + 20,
        ),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text('ثبت خودرو', style: MhText.h2),
              const SizedBox(height: 16),
              MhTextField(controller: plate, label: 'پلاک', hint: '12ب345-67'),
              const SizedBox(height: 12),
              MhTextField(controller: brand, label: 'برند', hint: 'پژو'),
              const SizedBox(height: 12),
              MhTextField(controller: model, label: 'مدل', hint: '206'),
              const SizedBox(height: 12),
              MhTextField(controller: year, label: 'سال ساخت', keyboardType: TextInputType.number),
              const SizedBox(height: 12),
              MhTextField(controller: km, label: 'کیلومتر فعلی', keyboardType: TextInputType.number),
              const SizedBox(height: 16),
              MhPrimaryButton(label: 'ذخیره', icon: Icons.save_outlined, onPressed: () => Navigator.pop(ctx, true)),
            ],
          ),
        ),
      ),
    );

    if (ok != true) {
      plate.dispose(); brand.dispose(); model.dispose(); year.dispose(); km.dispose();
      return;
    }

    try {
      await ref.read(customerRepositoryProvider).createVehicle({
        'plate': plate.text.trim(),
        'brand': brand.text.trim(),
        'model': model.text.trim(),
        'year': int.tryParse(year.text) ?? 1400,
        'current_km': int.tryParse(km.text) ?? 0,
      });
      plate.dispose(); brand.dispose(); model.dispose(); year.dispose(); km.dispose();
      await _load();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('خودرو ثبت شد.')));
      }
    } catch (e) {
      plate.dispose(); brand.dispose(); model.dispose(); year.dispose(); km.dispose();
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'خودروهای من',
      subtitle: 'مدیریت خودرو و کیلومتر',
      onRefresh: _load,
      actions: [
        IconButton(onPressed: _showAddVehicle, icon: const Icon(Icons.add_rounded)),
      ],
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                const MhInternalHero(
                  title: 'خودروهای من',
                  subtitle: 'خودروها را ثبت کنید تا دفترچه سرویس و نوبت‌دهی فعال شود.',
                  icon: Icons.directions_car_rounded,
                  accentColor: MhColors.success,
                ),
                const SizedBox(height: 20),
                if (_vehicles.isEmpty)
                  const MhEmptyState(message: 'هنوز خودرویی ثبت نشده', icon: Icons.directions_car_outlined)
                else
                  ..._vehicles.map((v) => Container(
                        margin: const EdgeInsets.only(bottom: 10),
                        decoration: MhDecorations.card(),
                        child: ListTile(
                          leading: Container(
                            width: 44,
                            height: 44,
                            decoration: BoxDecoration(
                              color: MhColors.primary.withValues(alpha: 0.1),
                              borderRadius: BorderRadius.circular(12),
                            ),
                            child: const Icon(Icons.directions_car, color: MhColors.primary),
                          ),
                          title: Text('${v['brand']} ${v['model']}', style: MhText.h2.copyWith(fontSize: 15)),
                          subtitle: Text(
                            '${v['plate']} — ${v['current_km']} کیلومتر',
                            style: MhText.caption,
                          ),
                          trailing: v['is_primary'] == true
                              ? const MhBadge(label: 'اصلی', icon: Icons.star, color: MhColors.accent)
                              : null,
                        ),
                      )),
                const SizedBox(height: 12),
                MhActionTile(
                  icon: Icons.menu_book_outlined,
                  title: 'دفترچه سرویس',
                  subtitle: 'سوابق فاکتور و سرویس کارگاه‌ها',
                  onTap: () => context.push('/service-book'),
                ),
                const SizedBox(height: 10),
                MhActionTile(
                  icon: Icons.event_available_outlined,
                  title: 'نوبت‌های من',
                  subtitle: 'درخواست و پیگیری نوبت کارگاه',
                  onTap: () => context.push('/appointments'),
                ),
              ],
            ),
    );
  }
}


class ServiceBookScreen extends ConsumerStatefulWidget {
  const ServiceBookScreen({super.key});

  @override
  ConsumerState<ServiceBookScreen> createState() => _ServiceBookScreenState();
}

class _ServiceBookScreenState extends ConsumerState<ServiceBookScreen> {
  List<Map<String, dynamic>> _entries = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final entries = await ref.read(customerRepositoryProvider).fetchServiceBook();
      setState(() {
        _entries = entries;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'دفترچه سرویس',
      showBack: true,
      onRefresh: _load,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                const MhInternalHero(
                  title: 'دفترچه سرویس دیجیتال',
                  subtitle: 'فاکتورها و برنامه سرویس کارگاه‌هایی که به شما خدمت داده‌اند.',
                  icon: Icons.menu_book_rounded,
                  accentColor: MhColors.primary,
                ),
                const SizedBox(height: 20),
                if (_entries.every((e) => e['has_records'] != true))
                  const MhEmptyState(
                    message: 'هنوز سابقه‌ای از کارگاه ثبت نشده. پس از سرویس در کارگاه متصل، اینجا نمایش داده می‌شود.',
                    icon: Icons.receipt_long_outlined,
                  )
                else
                  ..._entries.where((e) => e['has_records'] == true).expand((entry) {
                    final vehicle = entry['vehicle'] as Map<String, dynamic>;
                    final workshops = entry['workshops'] as List<dynamic>? ?? [];
                    return [
                      Text('${vehicle['brand']} ${vehicle['model']} — ${vehicle['plate']}', style: MhText.h2),
                      const SizedBox(height: 10),
                      ...workshops.map((ws) {
                        final workshop = Map<String, dynamic>.from(ws as Map);
                        final invoices = workshop['invoices'] as List<dynamic>? ?? [];
                        final plans = workshop['service_plans'] as List<dynamic>? ?? [];
                        return Container(
                          margin: const EdgeInsets.only(bottom: 12),
                          padding: const EdgeInsets.all(16),
                          decoration: MhDecorations.card(elevated: true),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  const Icon(Icons.store, color: MhColors.accent, size: 20),
                                  const SizedBox(width: 8),
                                  Expanded(child: Text(workshop['workshop_name'] as String? ?? '', style: MhText.h2.copyWith(fontSize: 15))),
                                ],
                              ),
                              if (plans.isNotEmpty) ...[
                                const SizedBox(height: 12),
                                const MhSectionTitle(title: 'برنامه سرویس', icon: Icons.build_outlined),
                                ...plans.map((p) {
                                  final plan = Map<String, dynamic>.from(p as Map);
                                  final dueDate = plan['next_due_date'];
                                  final dueKm = plan['next_due_km'];
                                  final dueLabel = dueDate != null
                                      ? formatJalaliDate(dueDate)
                                      : (dueKm != null ? '$dueKm km' : '—');
                                  return Padding(
                                    padding: const EdgeInsets.only(top: 6),
                                    child: Text(
                                      '${plan['title']} — سررسید: $dueLabel',
                                      style: MhText.caption,
                                    ),
                                  );
                                }),
                              ],
                              if (invoices.isNotEmpty) ...[
                                const SizedBox(height: 12),
                                const MhSectionTitle(title: 'فاکتورها', icon: Icons.receipt_outlined),
                                ...invoices.take(5).map((inv) {
                                  final invoice = Map<String, dynamic>.from(inv as Map);
                                  return ListTile(
                                    contentPadding: EdgeInsets.zero,
                                    dense: true,
                                    title: Text(invoice['invoice_number'] as String? ?? '', style: MhText.body),
                                    subtitle: Text(invoice['status_label'] as String? ?? '', style: MhText.caption),
                                    trailing: Text(
                                      formatPrice((invoice['total_amount'] as num?)?.toInt() ?? 0),
                                      style: MhText.h2.copyWith(fontSize: 13, color: MhColors.primary),
                                    ),
                                  );
                                }),
                              ],
                              const SizedBox(height: 8),
                              MhSecondaryButton(
                                label: 'رزرو نوبت',
                                icon: Icons.event_available_outlined,
                                onPressed: () => context.push(
                                  '/appointments/book',
                                  extra: {
                                    'workshop_id': workshop['workshop_id'],
                                    'workshop_name': workshop['workshop_name'],
                                  },
                                ),
                              ),
                            ],
                          ),
                        );
                      }),
                      const SizedBox(height: 16),
                    ];
                  }),
              ],
            ),
    );
  }
}


class AppointmentsScreen extends ConsumerStatefulWidget {
  const AppointmentsScreen({super.key});

  @override
  ConsumerState<AppointmentsScreen> createState() => _AppointmentsScreenState();
}

class _AppointmentsScreenState extends ConsumerState<AppointmentsScreen> {
  List<Map<String, dynamic>> _items = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final items = await ref.read(customerRepositoryProvider).fetchAppointments();
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Color _statusColor(String status) {
    switch (status) {
      case 'confirmed':
        return MhColors.success;
      case 'rejected':
      case 'cancelled':
        return MhColors.danger;
      case 'completed':
        return MhColors.primary;
      default:
        return MhColors.accent;
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'نوبت‌های من',
      showBack: true,
      onRefresh: _load,
      actions: [
        IconButton(
          onPressed: () => context.push('/tools/find-workshop'),
          icon: const Icon(Icons.add_rounded),
        ),
      ],
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                if (_items.isEmpty)
                  const MhEmptyState(message: 'نوبتی ثبت نشده', icon: Icons.event_busy_outlined)
                else
                  ..._items.map((item) {
                    final status = item['status'] as String? ?? '';
                    return Container(
                      margin: const EdgeInsets.only(bottom: 10),
                      decoration: MhDecorations.card(),
                      child: ListTile(
                        title: Text(item['workshop_name'] as String? ?? '', style: MhText.h2.copyWith(fontSize: 15)),
                        subtitle: Text(
                          '${item['service_label']} — ${formatJalaliDate(item['preferred_date'])}${item['preferred_time'] != null && (item['preferred_time'] as String).isNotEmpty ? ' ${item['preferred_time']}' : ''}',
                          style: MhText.caption,
                        ),
                        trailing: MhBadge(
                          label: item['status_label'] as String? ?? '',
                          icon: Icons.circle,
                          color: _statusColor(status),
                        ),
                        onTap: status == 'pending' || status == 'confirmed'
                            ? () async {
                                final ok = await showDialog<bool>(
                                  context: context,
                                  builder: (ctx) => AlertDialog(
                                    title: const Text('لغو نوبت'),
                                    content: const Text('آیا از لغو این نوبت مطمئن هستید؟'),
                                    actions: [
                                      TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('خیر')),
                                      TextButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('بله')),
                                    ],
                                  ),
                                );
                                if (ok == true) {
                                  try {
                                    await ref.read(customerRepositoryProvider).cancelAppointment(item['id'] as int);
                                    await _load();
                                  } catch (e) {
                                    if (mounted) {
                                      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
                                    }
                                  }
                                }
                              }
                            : null,
                      ),
                    );
                  }),
              ],
            ),
    );
  }
}


class BookAppointmentScreen extends ConsumerStatefulWidget {
  const BookAppointmentScreen({super.key, required this.workshopId, required this.workshopName});

  final int workshopId;
  final String workshopName;

  @override
  ConsumerState<BookAppointmentScreen> createState() => _BookAppointmentScreenState();
}

class _BookAppointmentScreenState extends ConsumerState<BookAppointmentScreen> {
  final _date = TextEditingController();
  final _time = TextEditingController();
  final _notes = TextEditingController();
  String _service = 'general';
  int? _vehicleId;
  List<Map<String, dynamic>> _vehicles = [];
  bool _loading = false;
  bool _init = true;

  @override
  void initState() {
    super.initState();
    _loadVehicles();
  }

  Future<void> _loadVehicles() async {
    try {
      final vehicles = await ref.read(customerRepositoryProvider).fetchVehicles();
      setState(() {
        _vehicles = vehicles;
        if (vehicles.isNotEmpty) _vehicleId = vehicles.first['id'] as int?;
        _init = false;
      });
    } catch (_) {
      setState(() => _init = false);
    }
  }

  @override
  void dispose() {
    _date.dispose();
    _time.dispose();
    _notes.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_date.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('تاریخ را وارد کنید (مثال: 1404/04/10)')));
      return;
    }
    setState(() => _loading = true);
    try {
      await ref.read(customerRepositoryProvider).bookAppointment({
        'workshop_id': widget.workshopId,
        'preferred_date': _date.text.trim(),
        'preferred_time': _time.text.trim(),
        'service_type': _service,
        'notes': _notes.text.trim(),
        if (_vehicleId != null) 'customer_vehicle_id': _vehicleId,
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('درخواست نوبت ثبت شد.')));
        context.go('/appointments');
      }
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'رزرو نوبت',
      subtitle: widget.workshopName,
      showBack: true,
      body: _init
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                MhJalaliDateField(controller: _date, label: 'تاریخ (شمسی)', hint: '1404/04/10'),
                const SizedBox(height: 14),
                MhTextField(controller: _time, label: 'ساعت (اختیاری)', hint: '10:30'),
                const SizedBox(height: 14),
                DropdownButtonFormField<String>(
                  value: _service,
                  decoration: const InputDecoration(labelText: 'نوع خدمت'),
                  items: const [
                    DropdownMenuItem(value: 'oil', child: Text('تعویض روغن')),
                    DropdownMenuItem(value: 'brake', child: Text('ترمز و لنت')),
                    DropdownMenuItem(value: 'diag', child: Text('دیاگ و عیب‌یابی')),
                    DropdownMenuItem(value: 'general', child: Text('تعمیرات عمومی')),
                    DropdownMenuItem(value: 'other', child: Text('سایر')),
                  ],
                  onChanged: (v) => setState(() => _service = v ?? 'general'),
                ),
                const SizedBox(height: 14),
                if (_vehicles.isNotEmpty)
                  DropdownButtonFormField<int>(
                    value: _vehicleId,
                    decoration: const InputDecoration(labelText: 'خودرو'),
                    items: _vehicles
                        .map((v) => DropdownMenuItem(
                              value: v['id'] as int,
                              child: Text('${v['brand']} ${v['model']} — ${v['plate']}'),
                            ))
                        .toList(),
                    onChanged: (v) => setState(() => _vehicleId = v),
                  ),
                const SizedBox(height: 14),
                MhTextField(controller: _notes, label: 'توضیحات', hint: 'شرح مشکل یا درخواست'),
                const SizedBox(height: 20),
                MhPrimaryButton(label: 'ثبت درخواست', icon: Icons.send_outlined, loading: _loading, onPressed: _submit),
              ],
            ),
    );
  }
}
