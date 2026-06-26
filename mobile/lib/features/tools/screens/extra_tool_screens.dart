import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../../auth/models/auth_models.dart';
import '../../auth/providers/auth_provider.dart';
import '../data/tools_repository.dart';
import '../providers/tools_providers.dart';

class MaintenanceChecklistScreen extends ConsumerStatefulWidget {
  const MaintenanceChecklistScreen({super.key});

  @override
  ConsumerState<MaintenanceChecklistScreen> createState() => _MaintenanceChecklistScreenState();
}

class _MaintenanceChecklistScreenState extends ConsumerState<MaintenanceChecklistScreen> {
  List<ChecklistItem> _items = [];
  final Set<String> _checked = {};
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final items = await ref.read(toolsRepositoryProvider).fetchChecklist();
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
    final done = _checked.length;
    final total = _items.length;
    final progress = total == 0 ? 0.0 : done / total;

    return MhPageScaffold(
      title: 'چک‌لیست سرویس',
      showBack: true,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                const MhInternalHero(
                  title: 'چک‌لیست سرویس دوره‌ای',
                  subtitle: 'برای هر دوره سرویس، اقلام را جداگانه تیک بزنید.',
                  icon: Icons.checklist_rtl,
                  accentColor: MhColors.purple,
                ),
                const SizedBox(height: 20),
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: MhDecorations.card(),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text('پیشرفت', style: MhText.h2.copyWith(fontSize: 15)),
                          Text('$done از $total', style: MhText.caption),
                        ],
                      ),
                      const SizedBox(height: 10),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(8),
                        child: LinearProgressIndicator(value: progress, minHeight: 8, color: MhColors.primary),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
                ..._items.map(
                  (item) => Container(
                    margin: const EdgeInsets.only(bottom: 10),
                    decoration: MhDecorations.card(),
                    child: CheckboxListTile(
                      value: _checked.contains(item.id),
                      onChanged: (v) {
                        setState(() {
                          if (v == true) {
                            _checked.add(item.id);
                          } else {
                            _checked.remove(item.id);
                          }
                        });
                      },
                      title: Text(item.label, style: MhText.h2.copyWith(fontSize: 15)),
                      subtitle: Text(item.interval, style: MhText.caption),
                      controlAffinity: ListTileControlAffinity.leading,
                    ),
                  ),
                ),
              ],
            ),
    );
  }
}

class ServiceReminderScreen extends StatefulWidget {
  const ServiceReminderScreen({super.key});

  @override
  State<ServiceReminderScreen> createState() => _ServiceReminderScreenState();
}

class _Reminder {
  _Reminder({required this.title, required this.date, required this.note});

  final String title;
  final String date;
  final String note;
}

class _ServiceReminderScreenState extends State<ServiceReminderScreen> {
  final _title = TextEditingController();
  final _date = TextEditingController();
  final _note = TextEditingController();
  final List<_Reminder> _items = [];

  @override
  void dispose() {
    _title.dispose();
    _date.dispose();
    _note.dispose();
    super.dispose();
  }

  void _add() {
    if (_title.text.trim().isEmpty) return;
    setState(() {
      _items.insert(
        0,
        _Reminder(title: _title.text.trim(), date: _date.text.trim(), note: _note.text.trim()),
      );
      _title.clear();
      _date.clear();
      _note.clear();
    });
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'یادآور سرویس',
      showBack: true,
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
        children: [
          const MhInternalHero(
            title: 'یادآور سرویس',
            subtitle: 'یادآورهای شخصی خود را ثبت و پیگیری کنید.',
            icon: Icons.notifications_active_rounded,
            accentColor: Color(0xFFF43F5E),
          ),
          const SizedBox(height: 20),
          Container(
            padding: const EdgeInsets.all(20),
            decoration: MhDecorations.card(elevated: true),
            child: Column(
              children: [
                MhTextField(controller: _title, label: 'عنوان سرویس *', hint: 'تعویض روغن'),
                const SizedBox(height: 14),
                MhTextField(controller: _date, label: 'تاریخ / کیلومتر', hint: '۱۴۰۴/۰۱/۱۵ یا ۸۵۰۰۰'),
                const SizedBox(height: 14),
                MhTextField(controller: _note, label: 'یادداشت', hint: 'اختیاری'),
                const SizedBox(height: 18),
                MhPrimaryButton(label: 'افزودن یادآور', icon: Icons.add_rounded, onPressed: _add),
              ],
            ),
          ),
          const SizedBox(height: 20),
          if (_items.isEmpty)
            const MhEmptyState(message: 'هنوز یادآوری ثبت نشده', icon: Icons.notifications_none_rounded)
          else
            ..._items.asMap().entries.map(
                  (entry) => Container(
                    margin: const EdgeInsets.only(bottom: 10),
                    decoration: MhDecorations.card(),
                    child: ListTile(
                      leading: Container(
                        width: 42,
                        height: 42,
                        decoration: BoxDecoration(
                          color: MhColors.accent.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: const Icon(Icons.notifications_active, color: MhColors.accent),
                      ),
                      title: Text(entry.value.title, style: MhText.h2.copyWith(fontSize: 15)),
                      subtitle: Text(
                        [entry.value.date, entry.value.note].where((s) => s.isNotEmpty).join(' — '),
                        style: MhText.caption,
                      ),
                      trailing: IconButton(
                        icon: const Icon(Icons.delete_outline, color: MhColors.danger),
                        onPressed: () => setState(() => _items.removeAt(entry.key)),
                      ),
                    ),
                  ),
                ),
        ],
      ),
    );
  }
}

class FindWorkshopScreen extends ConsumerStatefulWidget {
  const FindWorkshopScreen({super.key});

  @override
  ConsumerState<FindWorkshopScreen> createState() => _FindWorkshopScreenState();
}

class _FindWorkshopScreenState extends ConsumerState<FindWorkshopScreen> {
  final _query = TextEditingController();
  String _service = '';
  String _sort = 'rating';
  List<WorkshopResult> _results = [];
  bool _loading = false;

  @override
  void dispose() {
    _query.dispose();
    super.dispose();
  }

  Future<void> _search() async {
    setState(() => _loading = true);
    try {
      final results = await ref.read(toolsRepositoryProvider).findWorkshops(
            query: _query.text.trim(),
            service: _service,
            sort: _sort,
          );
      setState(() => _results = results);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _submitReview(WorkshopResult workshop) async {
    final user = ref.read(authProvider).user;
    if (user == null || user.userType != UserFlow.customer || !user.isVerified) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('فقط مشتریان تأییدشده می‌توانند امتیاز بدهند.')),
        );
      }
      return;
    }

    int? rating = workshop.myRating;
    final commentController = TextEditingController(text: workshop.myComment);

    final submitted = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) {
        return Padding(
          padding: EdgeInsets.only(
            left: 20,
            right: 20,
            top: 20,
            bottom: MediaQuery.of(ctx).viewInsets.bottom + 20,
          ),
          child: StatefulBuilder(
            builder: (context, setModalState) {
              return Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text('امتیاز به ${workshop.name}', style: MhText.h2),
                  const SizedBox(height: 16),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: List.generate(5, (index) {
                      final star = index + 1;
                      final selected = (rating ?? 0) >= star;
                      return IconButton(
                        onPressed: () => setModalState(() => rating = star),
                        icon: Icon(
                          selected ? Icons.star_rounded : Icons.star_outline_rounded,
                          color: const Color(0xFFF59E0B),
                          size: 32,
                        ),
                      );
                    }),
                  ),
                  MhTextField(
                    controller: commentController,
                    label: 'نظر (اختیاری)',
                    hint: 'تجربه شما از این کارگاه',
                  ),
                  const SizedBox(height: 16),
                  MhPrimaryButton(
                    label: workshop.myRating == null ? 'ثبت امتیاز' : 'به‌روزرسانی امتیاز',
                    icon: Icons.rate_review_outlined,
                    onPressed: rating == null
                        ? null
                        : () => Navigator.of(ctx).pop(true),
                  ),
                ],
              );
            },
          ),
        );
      },
    );

    if (submitted != true || rating == null) {
      commentController.dispose();
      return;
    }

    try {
      final updated = await ref.read(toolsRepositoryProvider).submitWorkshopReview(
            workshopId: workshop.id,
            rating: rating!,
            comment: commentController.text.trim(),
          );
      commentController.dispose();
      setState(() {
        _results = _results
            .map((w) => w.id == updated.id ? updated : w)
            .toList();
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('امتیاز شما ثبت شد.')),
        );
      }
    } catch (e) {
      commentController.dispose();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    }
  }

  Widget _buildRatingRow(WorkshopResult workshop) {
    final hasRating = workshop.reviewCount > 0;
    return Row(
      children: [
        Icon(
          hasRating ? Icons.star_rounded : Icons.star_outline_rounded,
          size: 18,
          color: hasRating ? const Color(0xFFF59E0B) : MhColors.textLight,
        ),
        const SizedBox(width: 4),
        Text(
          workshop.ratingLabel,
          style: MhText.caption.copyWith(
            color: hasRating ? const Color(0xFFB45309) : MhColors.textLight,
            fontWeight: FontWeight.w700,
          ),
        ),
        if (workshop.isFeatured) ...[
          const SizedBox(width: 8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
            decoration: BoxDecoration(
              color: const Color(0xFFFEF3C7),
              borderRadius: BorderRadius.circular(999),
            ),
            child: Text(
              'ویژه',
              style: MhText.caption.copyWith(
                color: const Color(0xFFB45309),
                fontWeight: FontWeight.w700,
                fontSize: 11,
            ),
            ),
          ),
        ],
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'جستجوی کارگاه',
      showBack: true,
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
        children: [
          const MhInternalHero(
            title: 'جستجوی کارگاه',
            subtitle: 'تعمیرگاه‌های تأییدشده را جستجو کنید.',
            icon: Icons.search_rounded,
            accentColor: Color(0xFF64748B),
          ),
          const SizedBox(height: 20),
          Container(
            padding: const EdgeInsets.all(20),
            decoration: MhDecorations.card(elevated: true),
            child: Column(
              children: [
                MhTextField(controller: _query, label: 'جستجو', hint: 'نام، آدرس یا تلفن', prefixIcon: Icons.search),
                const SizedBox(height: 14),
                DropdownButtonFormField<String>(
                  value: _service.isEmpty ? 'all' : _service,
                  decoration: const InputDecoration(labelText: 'نوع سرویس'),
                  items: const [
                    DropdownMenuItem(value: 'all', child: Text('همه')),
                    DropdownMenuItem(value: 'oil', child: Text('تعویض روغن')),
                    DropdownMenuItem(value: 'mechanic', child: Text('مکانیک')),
                    DropdownMenuItem(value: 'tire', child: Text('تایر')),
                    DropdownMenuItem(value: 'electric', child: Text('برق خودرو')),
                  ],
                  onChanged: (v) => setState(() => _service = v == 'all' ? '' : (v ?? '')),
                ),
                const SizedBox(height: 14),
                DropdownButtonFormField<String>(
                  value: _sort,
                  decoration: const InputDecoration(labelText: 'مرتب‌سازی'),
                  items: const [
                    DropdownMenuItem(value: 'rating', child: Text('بیشترین امتیاز')),
                    DropdownMenuItem(value: 'reviews', child: Text('بیشترین نظر')),
                    DropdownMenuItem(value: 'name', child: Text('نام (الفبا)')),
                  ],
                  onChanged: (v) => setState(() => _sort = v ?? 'rating'),
                ),
                const SizedBox(height: 18),
                MhPrimaryButton(label: 'جستجو', icon: Icons.search, loading: _loading, onPressed: _search),
              ],
            ),
          ),
          const SizedBox(height: 20),
          if (_results.isEmpty && !_loading)
            const MhEmptyState(message: 'نتیجه‌ای یافت نشد', icon: Icons.store_outlined)
          else
            ..._results.map(
              (w) => Container(
                margin: const EdgeInsets.only(bottom: 10),
                decoration: MhDecorations.card(),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      ListTile(
                        contentPadding: EdgeInsets.zero,
                        leading: Container(
                          width: 42,
                          height: 42,
                          decoration: BoxDecoration(
                            color: MhColors.primary.withValues(alpha: 0.1),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: const Icon(Icons.store, color: MhColors.primary),
                        ),
                        title: Text(w.name, style: MhText.h2.copyWith(fontSize: 15)),
                        subtitle: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const SizedBox(height: 4),
                            _buildRatingRow(w),
                            const SizedBox(height: 6),
                            Text(
                              [w.serviceLabel, w.address, w.phone].where((s) => s.isNotEmpty).join('\n'),
                              style: MhText.caption.copyWith(height: 1.6),
                            ),
                          ],
                        ),
                        isThreeLine: true,
                      ),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: Wrap(
                          spacing: 4,
                          children: [
                            TextButton.icon(
                              onPressed: () => context.push(
                                '/appointments/book',
                                extra: {'workshop_id': w.id, 'workshop_name': w.name},
                              ),
                              icon: const Icon(Icons.event_available_outlined, size: 18),
                              label: const Text('رزرو نوبت'),
                            ),
                            TextButton.icon(
                              onPressed: () => _submitReview(w),
                              icon: const Icon(Icons.rate_review_outlined, size: 18),
                              label: Text(w.myRating == null ? 'ثبت امتیاز' : 'ویرایش امتیاز من'),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}


class GpsScreen extends ConsumerStatefulWidget {
  const GpsScreen({super.key});

  @override
  ConsumerState<GpsScreen> createState() => _GpsScreenState();
}

class _GpsScreenState extends ConsumerState<GpsScreen> {
  List<Map<String, dynamic>> _products = [];
  List<Map<String, dynamic>> _orders = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final repo = ref.read(toolsRepositoryProvider);
      final products = await repo.fetchGpsProducts();
      final orders = await repo.fetchGpsOrders();
      setState(() {
        _products = products;
        _orders = orders;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _orderProduct(Map<String, dynamic> product) async {
    final name = TextEditingController();
    final phone = TextEditingController();
    final address = TextEditingController();
    final user = ref.read(authProvider).user;
    if (user != null) {
      name.text = user.displayName;
      phone.text = user.phone;
    }

    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.only(left: 20, right: 20, top: 20, bottom: MediaQuery.of(ctx).viewInsets.bottom + 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('سفارش ${product['name']}', style: MhText.h2),
            const SizedBox(height: 16),
            MhTextField(controller: name, label: 'نام', hint: 'نام گیرنده'),
            const SizedBox(height: 12),
            MhTextField(controller: phone, label: 'موبایل', keyboardType: TextInputType.phone),
            const SizedBox(height: 12),
            MhTextField(controller: address, label: 'آدرس', hint: 'آدرس تحویل', maxLines: 2),
            const SizedBox(height: 16),
            MhPrimaryButton(label: 'ثبت سفارش', onPressed: () => Navigator.pop(ctx, true)),
          ],
        ),
      ),
    );
    if (ok != true) {
      name.dispose();
      phone.dispose();
      address.dispose();
      return;
    }
    try {
      await ref.read(toolsRepositoryProvider).createGpsOrder({
        'product_id': product['id'],
        'contact_name': name.text.trim(),
        'contact_phone': phone.text.trim(),
        'delivery_address': address.text.trim(),
      });
      name.dispose();
      phone.dispose();
      address.dispose();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('سفارش ثبت شد.')));
        await _load();
      }
    } catch (e) {
      name.dispose();
      phone.dispose();
      address.dispose();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'ردیاب GPS',
      showBack: true,
      onRefresh: _load,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                const MhInternalHero(
                  title: 'ردیاب مکانیک همراه',
                  subtitle: 'خرید ردیاب و دریافت موقعیت و کیلومتر خودرو.',
                  icon: Icons.location_on_outlined,
                  accentColor: Color(0xFF6366F1),
                ),
                const SizedBox(height: 20),
                const MhSectionTitle(title: 'محصولات', icon: Icons.sensors_outlined),
                const SizedBox(height: 10),
                if (_products.isEmpty)
                  const MhEmptyState(message: 'محصولی موجود نیست', icon: Icons.location_off_outlined)
                else
                  ..._products.map((p) => Container(
                        margin: const EdgeInsets.only(bottom: 10),
                        padding: const EdgeInsets.all(16),
                        decoration: MhDecorations.card(elevated: true),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(p['name'] as String? ?? '', style: MhText.h2.copyWith(fontSize: 16)),
                            const SizedBox(height: 6),
                            Text(p['description'] as String? ?? '', style: MhText.body.copyWith(fontSize: 13)),
                            const SizedBox(height: 10),
                            Text(
                              '${formatPrice((p['price'] as num?)?.toInt() ?? 0)} — اشتراک ماهانه ${formatPrice((p['monthly_fee'] as num?)?.toInt() ?? 0)}',
                              style: MhText.caption,
                            ),
                            const SizedBox(height: 12),
                            MhPrimaryButton(label: 'ثبت سفارش', icon: Icons.shopping_cart_outlined, onPressed: () => _orderProduct(p)),
                          ],
                        ),
                      )),
                if (_orders.isNotEmpty) ...[
                  const SizedBox(height: 20),
                  const MhSectionTitle(title: 'سفارش‌های من', icon: Icons.inventory_2_outlined),
                  const SizedBox(height: 10),
                  ..._orders.map((o) {
                    final product = o['product'] as Map<String, dynamic>? ?? {};
                    return Container(
                      margin: const EdgeInsets.only(bottom: 8),
                      decoration: MhDecorations.card(),
                      child: ListTile(
                        title: Text(product['name'] as String? ?? 'سفارش', style: MhText.h2.copyWith(fontSize: 14)),
                        subtitle: Text(o['status_label'] as String? ?? o['status'] as String? ?? '', style: MhText.caption),
                      ),
                    );
                  }),
                ],
              ],
            ),
    );
  }
}
