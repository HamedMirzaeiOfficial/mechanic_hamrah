import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/utils/jalali_date.dart';
import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../../customer/screens/customer_screens.dart';
import '../data/workshop_repository.dart';

class WorkshopCustomersScreen extends ConsumerStatefulWidget {
  const WorkshopCustomersScreen({super.key});

  @override
  ConsumerState<WorkshopCustomersScreen> createState() => _WorkshopCustomersScreenState();
}

class _WorkshopCustomersScreenState extends ConsumerState<WorkshopCustomersScreen> {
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
      final items = await ref.read(workshopRepositoryProvider).fetchCustomers();
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _addCustomer() async {
    final name = TextEditingController();
    final phone = TextEditingController();
    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.only(left: 20, right: 20, top: 20, bottom: MediaQuery.of(ctx).viewInsets.bottom + 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('مشتری جدید', style: MhText.h2),
            const SizedBox(height: 16),
            MhTextField(controller: name, label: 'نام', hint: 'نام مشتری'),
            const SizedBox(height: 12),
            MhTextField(controller: phone, label: 'موبایل', hint: '09xxxxxxxxx', keyboardType: TextInputType.phone),
            const SizedBox(height: 16),
            MhPrimaryButton(label: 'ذخیره', onPressed: () => Navigator.pop(ctx, true)),
          ],
        ),
      ),
    );
    if (ok != true) {
      name.dispose();
      phone.dispose();
      return;
    }
    try {
      await ref.read(workshopRepositoryProvider).createCustomer({
        'full_name': name.text.trim(),
        'phone': phone.text.trim(),
      });
      name.dispose();
      phone.dispose();
      await _load();
    } catch (e) {
      name.dispose();
      phone.dispose();
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'مشتریان',
      showBack: true,
      onRefresh: _load,
      actions: [IconButton(onPressed: _addCustomer, icon: const Icon(Icons.person_add_outlined))],
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                if (_items.isEmpty)
                  const MhEmptyState(message: 'مشتری ثبت نشده', icon: Icons.people_outline)
                else
                  ..._items.map((c) => Container(
                        margin: const EdgeInsets.only(bottom: 10),
                        decoration: MhDecorations.card(),
                        child: ListTile(
                          leading: const CircleAvatar(child: Icon(Icons.person)),
                          title: Text(c['full_name'] as String? ?? '', style: MhText.h2.copyWith(fontSize: 15)),
                          subtitle: Text('${c['phone']} — ${c['vehicles_count']} خودرو', style: MhText.caption),
                        ),
                      )),
              ],
            ),
    );
  }
}


class WorkshopInvoicesScreen extends ConsumerStatefulWidget {
  const WorkshopInvoicesScreen({super.key});

  @override
  ConsumerState<WorkshopInvoicesScreen> createState() => _WorkshopInvoicesScreenState();
}

class _WorkshopInvoicesScreenState extends ConsumerState<WorkshopInvoicesScreen> {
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
      final items = await ref.read(workshopRepositoryProvider).fetchInvoices();
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'فاکتورها',
      showBack: true,
      onRefresh: _load,
      actions: [IconButton(onPressed: () => context.push('/workshop/invoices/new'), icon: const Icon(Icons.add))],
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                if (_items.isEmpty)
                  const MhEmptyState(message: 'فاکتوری ثبت نشده', icon: Icons.receipt_long_outlined)
                else
                  ..._items.map((inv) => Container(
                        margin: const EdgeInsets.only(bottom: 10),
                        decoration: MhDecorations.card(),
                        child: ListTile(
                          title: Text(inv['invoice_number'] as String? ?? '', style: MhText.h2.copyWith(fontSize: 15)),
                          subtitle: Text('${inv['customer_name']} — ${inv['vehicle_plate']}', style: MhText.caption),
                          trailing: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            crossAxisAlignment: CrossAxisAlignment.end,
                            children: [
                              Text(formatPrice((inv['total_amount'] as num?)?.toInt() ?? 0), style: MhText.h2.copyWith(fontSize: 13)),
                              Text(inv['status_label'] as String? ?? '', style: MhText.caption),
                            ],
                          ),
                        ),
                      )),
              ],
            ),
    );
  }
}


class WorkshopInvoiceFormScreen extends ConsumerStatefulWidget {
  const WorkshopInvoiceFormScreen({super.key});

  @override
  ConsumerState<WorkshopInvoiceFormScreen> createState() => _WorkshopInvoiceFormScreenState();
}

class _WorkshopInvoiceFormScreenState extends ConsumerState<WorkshopInvoiceFormScreen> {
  List<Map<String, dynamic>> _customers = [];
  int? _customerId;
  final _notes = TextEditingController();
  String _status = 'paid';
  bool _loading = false;
  bool _init = true;
  final List<({TextEditingController title, TextEditingController qty, TextEditingController price})> _lines = [];

  void _addLine() {
    setState(() {
      _lines.add((
        title: TextEditingController(),
        qty: TextEditingController(text: '1'),
        price: TextEditingController(),
      ));
    });
  }

  void _removeLine(int index) {
    setState(() {
      _lines[index].title.dispose();
      _lines[index].qty.dispose();
      _lines[index].price.dispose();
      _lines.removeAt(index);
    });
  }

  @override
  void initState() {
    super.initState();
    _addLine();
    _load();
  }

  Future<void> _load() async {
    try {
      final customers = await ref.read(workshopRepositoryProvider).fetchCustomers();
      setState(() {
        _customers = customers;
        if (customers.isNotEmpty) _customerId = customers.first['id'] as int?;
        _init = false;
      });
    } catch (_) {
      setState(() => _init = false);
    }
  }

  @override
  void dispose() {
    _notes.dispose();
    for (final line in _lines) {
      line.title.dispose();
      line.qty.dispose();
      line.price.dispose();
    }
    super.dispose();
  }

  Future<void> _submit() async {
    if (_customerId == null) return;
    final items = <Map<String, dynamic>>[];
    for (final line in _lines) {
      final title = line.title.text.trim();
      if (title.isEmpty) continue;
      items.add({
        'title': title,
        'quantity': int.tryParse(line.qty.text) ?? 1,
        'unit_price': int.tryParse(line.price.text) ?? 0,
      });
    }
    if (items.isEmpty) return;
    setState(() => _loading = true);
    try {
      await ref.read(workshopRepositoryProvider).createInvoice({
        'customer_id': _customerId,
        'status': _status,
        'notes': _notes.text.trim(),
        'items': items,
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('فاکتور ثبت شد.')));
        context.pop();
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
      title: 'فاکتور جدید',
      showBack: true,
      body: _init
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                if (_customers.isEmpty)
                  const MhEmptyState(message: 'ابتدا مشتری ثبت کنید', icon: Icons.people_outline)
                else ...[
                  DropdownButtonFormField<int>(
                    value: _customerId,
                    decoration: const InputDecoration(labelText: 'مشتری'),
                    items: _customers
                        .map((c) => DropdownMenuItem(value: c['id'] as int, child: Text(c['full_name'] as String? ?? '')))
                        .toList(),
                    onChanged: (v) => setState(() => _customerId = v),
                  ),
                  const SizedBox(height: 14),
                  const MhSectionTitle(title: 'اقلام فاکتور', icon: Icons.list_alt_outlined),
                  const SizedBox(height: 10),
                  ...List.generate(_lines.length, (index) {
                    final line = _lines[index];
                    return Container(
                      margin: const EdgeInsets.only(bottom: 10),
                      padding: const EdgeInsets.all(12),
                      decoration: MhDecorations.card(),
                      child: Column(
                        children: [
                          MhTextField(controller: line.title, label: 'شرح خدمت', hint: 'تعویض روغن'),
                          const SizedBox(height: 10),
                          Row(
                            children: [
                              Expanded(
                                child: MhTextField(
                                  controller: line.qty,
                                  label: 'تعداد',
                                  keyboardType: TextInputType.number,
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: MhTextField(
                                  controller: line.price,
                                  label: 'قیمت واحد',
                                  keyboardType: TextInputType.number,
                                ),
                              ),
                              if (_lines.length > 1)
                                IconButton(
                                  onPressed: () => _removeLine(index),
                                  icon: const Icon(Icons.remove_circle_outline, color: MhColors.danger),
                                ),
                            ],
                          ),
                        ],
                      ),
                    );
                  }),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: TextButton.icon(
                      onPressed: _addLine,
                      icon: const Icon(Icons.add),
                      label: const Text('افزودن قلم'),
                    ),
                  ),
                  const SizedBox(height: 14),
                  MhTextField(controller: _notes, label: 'توضیحات (اختیاری)', hint: 'یادداشت فاکتور', maxLines: 2),
                  const SizedBox(height: 14),
                  DropdownButtonFormField<String>(
                    value: _status,
                    decoration: const InputDecoration(labelText: 'وضعیت پرداخت'),
                    items: const [
                      DropdownMenuItem(value: 'paid', child: Text('پرداخت‌شده')),
                      DropdownMenuItem(value: 'pending', child: Text('در انتظار وصول')),
                    ],
                    onChanged: (v) => setState(() => _status = v ?? 'paid'),
                  ),
                  const SizedBox(height: 20),
                  MhPrimaryButton(label: 'ثبت فاکتور', loading: _loading, onPressed: _submit),
                ],
              ],
            ),
    );
  }
}


class WorkshopRemindersScreen extends ConsumerStatefulWidget {
  const WorkshopRemindersScreen({super.key});

  @override
  ConsumerState<WorkshopRemindersScreen> createState() => _WorkshopRemindersScreenState();
}

class _WorkshopRemindersScreenState extends ConsumerState<WorkshopRemindersScreen> {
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
      final items = await ref.read(workshopRepositoryProvider).fetchReminders();
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _createReminder() async {
    final title = TextEditingController();
    final dueDate = TextEditingController();
    final dueKm = TextEditingController();
    List<Map<String, dynamic>> customers = [];
    int? customerId;
    try {
      customers = await ref.read(workshopRepositoryProvider).fetchCustomers();
      if (customers.isNotEmpty) customerId = customers.first['id'] as int?;
    } catch (_) {}

    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.only(left: 20, right: 20, top: 20, bottom: MediaQuery.of(ctx).viewInsets.bottom + 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('یادآور جدید', style: MhText.h2),
            const SizedBox(height: 16),
            MhTextField(controller: title, label: 'عنوان', hint: 'تعویض روغن'),
            const SizedBox(height: 12),
            if (customers.isNotEmpty)
              DropdownButtonFormField<int>(
                value: customerId,
                decoration: const InputDecoration(labelText: 'مشتری (اختیاری)'),
                items: customers
                    .map((c) => DropdownMenuItem(value: c['id'] as int, child: Text(c['full_name'] as String? ?? '')))
                    .toList(),
                onChanged: (v) => customerId = v,
              ),
            const SizedBox(height: 12),
            MhJalaliDateField(controller: dueDate, label: 'تاریخ سررسید (اختیاری)', hint: '۱۴۰۴/۰۱/۰۱'),
            const SizedBox(height: 12),
            MhTextField(controller: dueKm, label: 'کیلومتر (اختیاری)', keyboardType: TextInputType.number),
            const SizedBox(height: 16),
            MhPrimaryButton(label: 'ذخیره', onPressed: () => Navigator.pop(ctx, true)),
          ],
        ),
      ),
    );
    if (ok != true) {
      title.dispose();
      dueDate.dispose();
      dueKm.dispose();
      return;
    }
    try {
      await ref.read(workshopRepositoryProvider).createReminder({
        'title': title.text.trim(),
        if (customerId != null) 'customer_id': customerId,
        if (dueDate.text.trim().isNotEmpty) 'due_date': dueDate.text.trim(),
        if (dueKm.text.trim().isNotEmpty) 'due_km': int.tryParse(dueKm.text.trim()),
      });
      title.dispose();
      dueDate.dispose();
      dueKm.dispose();
      await _load();
    } catch (e) {
      title.dispose();
      dueDate.dispose();
      dueKm.dispose();
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    }
  }

  Future<void> _toggleComplete(Map<String, dynamic> item) async {
    try {
      await ref.read(workshopRepositoryProvider).updateReminder(item['id'] as int, {
        'is_completed': !(item['is_completed'] as bool? ?? false),
      });
      await _load();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'یادآورها',
      showBack: true,
      onRefresh: _load,
      actions: [IconButton(onPressed: _createReminder, icon: const Icon(Icons.add_alert_outlined))],
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                if (_items.isEmpty)
                  const MhEmptyState(message: 'یادآوری ثبت نشده', icon: Icons.notifications_none_outlined)
                else
                  ..._items.map((item) => Container(
                        margin: const EdgeInsets.only(bottom: 10),
                        decoration: MhDecorations.card(),
                        child: CheckboxListTile(
                          value: item['is_completed'] as bool? ?? false,
                          onChanged: (_) => _toggleComplete(item),
                          title: Text(item['title'] as String? ?? '', style: MhText.h2.copyWith(fontSize: 15)),
                          subtitle: Text(
                            [
                              if (item['customer_name'] != null && (item['customer_name'] as String).isNotEmpty) item['customer_name'],
                              if (item['due_date'] != null) 'تاریخ: ${formatJalaliDate(item['due_date'])}',
                              if (item['due_km'] != null) 'کیلومتر: ${item['due_km']}',
                            ].join(' — '),
                            style: MhText.caption,
                          ),
                        ),
                      )),
              ],
            ),
    );
  }
}


class WorkshopAppointmentsScreen extends ConsumerStatefulWidget {
  const WorkshopAppointmentsScreen({super.key});

  @override
  ConsumerState<WorkshopAppointmentsScreen> createState() => _WorkshopAppointmentsScreenState();
}

class _WorkshopAppointmentsScreenState extends ConsumerState<WorkshopAppointmentsScreen> {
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
      final items = await ref.read(workshopRepositoryProvider).fetchAppointments();
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _updateStatus(int id, String status) async {
    try {
      await ref.read(workshopRepositoryProvider).updateAppointmentStatus(id, status);
      await _load();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'نوبت‌ها',
      showBack: true,
      onRefresh: _load,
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
                      padding: const EdgeInsets.all(14),
                      decoration: MhDecorations.card(),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(item['customer_name'] as String? ?? '', style: MhText.h2.copyWith(fontSize: 15)),
                          const SizedBox(height: 4),
                          Text(
                            '${item['service_label']} — ${formatJalaliDate(item['preferred_date'])}',
                            style: MhText.caption,
                          ),
                          if (item['notes'] != null && (item['notes'] as String).isNotEmpty) ...[
                            const SizedBox(height: 4),
                            Text(item['notes'] as String, style: MhText.body.copyWith(fontSize: 13)),
                          ],
                          if (status == 'pending') ...[
                            const SizedBox(height: 10),
                            Row(
                              children: [
                                Expanded(
                                  child: MhSecondaryButton(
                                    label: 'تأیید',
                                    onPressed: () => _updateStatus(item['id'] as int, 'confirmed'),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: MhSecondaryButton(
                                    label: 'رد',
                                    onPressed: () => _updateStatus(item['id'] as int, 'rejected'),
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ],
                      ),
                    );
                  }),
              ],
            ),
    );
  }
}


class WorkshopVehiclesScreen extends ConsumerStatefulWidget {
  const WorkshopVehiclesScreen({super.key});

  @override
  ConsumerState<WorkshopVehiclesScreen> createState() => _WorkshopVehiclesScreenState();
}

class _WorkshopVehiclesScreenState extends ConsumerState<WorkshopVehiclesScreen> {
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
      final items = await ref.read(workshopRepositoryProvider).fetchVehicles();
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _addVehicle() async {
    final plate = TextEditingController();
    final brand = TextEditingController();
    final model = TextEditingController();
    final km = TextEditingController(text: '0');
    List<Map<String, dynamic>> customers = [];
    int? customerId;
    try {
      customers = await ref.read(workshopRepositoryProvider).fetchCustomers();
      if (customers.isEmpty) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('ابتدا مشتری ثبت کنید.')));
        }
        return;
      }
      customerId = customers.first['id'] as int?;
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      return;
    }

    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.only(left: 20, right: 20, top: 20, bottom: MediaQuery.of(ctx).viewInsets.bottom + 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('خودرو جدید', style: MhText.h2),
            const SizedBox(height: 16),
            DropdownButtonFormField<int>(
              value: customerId,
              decoration: const InputDecoration(labelText: 'مشتری'),
              items: customers
                  .map((c) => DropdownMenuItem(value: c['id'] as int, child: Text(c['full_name'] as String? ?? '')))
                  .toList(),
              onChanged: (v) => customerId = v,
            ),
            const SizedBox(height: 12),
            MhTextField(controller: plate, label: 'پلاک', hint: '12ب345-67'),
            const SizedBox(height: 12),
            MhTextField(controller: brand, label: 'برند', hint: 'پژو'),
            const SizedBox(height: 12),
            MhTextField(controller: model, label: 'مدل', hint: '206'),
            const SizedBox(height: 12),
            MhTextField(controller: km, label: 'کیلومتر فعلی', keyboardType: TextInputType.number),
            const SizedBox(height: 16),
            MhPrimaryButton(label: 'ذخیره', onPressed: () => Navigator.pop(ctx, true)),
          ],
        ),
      ),
    );
    if (ok != true) {
      plate.dispose();
      brand.dispose();
      model.dispose();
      km.dispose();
      return;
    }
    try {
      await ref.read(workshopRepositoryProvider).createVehicle({
        'customer_id': customerId,
        'plate': plate.text.trim(),
        'brand': brand.text.trim(),
        'model': model.text.trim(),
        'current_km': int.tryParse(km.text) ?? 0,
      });
      plate.dispose();
      brand.dispose();
      model.dispose();
      km.dispose();
      await _load();
    } catch (e) {
      plate.dispose();
      brand.dispose();
      model.dispose();
      km.dispose();
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'خودروها',
      showBack: true,
      onRefresh: _load,
      actions: [IconButton(onPressed: _addVehicle, icon: const Icon(Icons.add))],
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                if (_items.isEmpty)
                  const MhEmptyState(message: 'خودرویی ثبت نشده', icon: Icons.directions_car_outlined)
                else
                  ..._items.map((v) => Container(
                        margin: const EdgeInsets.only(bottom: 10),
                        decoration: MhDecorations.card(),
                        child: ListTile(
                          title: Text('${v['brand']} ${v['model']}', style: MhText.h2.copyWith(fontSize: 15)),
                          subtitle: Text('${v['plate']} — ${v['customer_name']}', style: MhText.caption),
                          trailing: Text('${v['current_km']} km', style: MhText.caption),
                        ),
                      )),
              ],
            ),
    );
  }
}
