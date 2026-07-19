import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/utils/jalali_date.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../../auth/providers/auth_provider.dart';
import '../data/maintenance_checklist_storage.dart';
import '../data/tools_repository.dart';
import '../providers/tools_providers.dart';

class MaintenanceChecklistScreen extends ConsumerStatefulWidget {
  const MaintenanceChecklistScreen({super.key});

  @override
  ConsumerState<MaintenanceChecklistScreen> createState() => _MaintenanceChecklistScreenState();
}

class _MaintenanceChecklistScreenState extends ConsumerState<MaintenanceChecklistScreen> {
  List<ChecklistItem> _items = [];
  ChecklistStoreData? _store;
  MaintenanceChecklistStorage? _storage;
  bool _loading = true;
  bool _loadFailed = false;
  bool _showNewPeriod = false;

  final _titleController = TextEditingController();
  final _kmController = TextEditingController();
  final _dateController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _titleController.dispose();
    _kmController.dispose();
    _dateController.dispose();
    super.dispose();
  }

  String get _userKey {
    final userId = ref.read(authProvider).user?.id;
    return userId?.toString() ?? 'guest';
  }

  List<String> get _itemIds => _items.map((e) => e.id).toList();

  ChecklistPeriod? get _activePeriod => _store?.activePeriod;

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _loadFailed = false;
    });

    try {
      final items = await ref.read(toolsRepositoryProvider).fetchChecklist();
      final storage = MaintenanceChecklistStorage(_userKey);
      final store = await storage.load(items.map((e) => e.id).toList());

      if (!mounted) return;
      setState(() {
        _items = items;
        _storage = storage;
        _store = store;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      final items = defaultMaintenanceChecklistItems;
      final storage = MaintenanceChecklistStorage(_userKey);
      final store = await storage.load(items.map((e) => e.id).toList());
      if (!mounted) return;
      setState(() {
        _items = items;
        _storage = storage;
        _store = store;
        _loading = false;
        _loadFailed = true;
      });
    }
  }

  Future<void> _persist(ChecklistStoreData store) async {
    await _storage?.save(store);
    if (mounted) setState(() => _store = store);
  }

  void _openNewPeriodPanel({bool prefillTitle = false}) {
    final nextIndex = (_store?.periods.length ?? 0) + 1;
    _titleController.text = prefillTitle ? 'دوره $nextIndex' : '';
    _kmController.clear();
    _dateController.text = jalaliToday();
    setState(() => _showNewPeriod = true);
  }

  Future<void> _createPeriod() async {
    final storage = _storage;
    final store = _store;
    if (storage == null || store == null) return;

    final km = int.tryParse(_kmController.text.replaceAll(',', '').trim());
    final updated = storage.addPeriod(
      store,
      _itemIds,
      title: _titleController.text,
      startedAt: _dateController.text,
      km: km,
    );
    await _persist(updated);
    if (mounted) setState(() => _showNewPeriod = false);
  }

  Future<void> _toggleItem(String itemId, bool checked) async {
    final storage = _storage;
    final store = _store;
    final period = _activePeriod;
    if (storage == null || store == null || period == null || period.isLocked) return;

    final updated = storage.updatePeriodChecks(store, period.id, itemId, checked, _itemIds);
    await _persist(updated);
  }

  Future<void> _switchPeriod(String periodId) async {
    final storage = _storage;
    final store = _store;
    if (storage == null || store == null) return;

    final updated = storage.switchPeriod(store, periodId);
    await _persist(updated);
    if (mounted) setState(() => _showNewPeriod = false);
  }

  String _formatKm(int? km) {
    if (km == null) return '';
    final raw = km.toString();
    final buffer = StringBuffer();
    for (var i = 0; i < raw.length; i++) {
      buffer.write(raw[i]);
      final remaining = raw.length - i - 1;
      if (remaining > 0 && remaining % 3 == 0) buffer.write(',');
    }
    return buffer.toString();
  }

  @override
  Widget build(BuildContext context) {
    final period = _activePeriod;
    final done = period == null ? 0 : period.checks.values.where((v) => v).length;
    final total = _items.length;
    final progress = total == 0 ? 0.0 : done / total;
    final locked = period?.isLocked ?? false;

    return MhPageScaffold(
      title: 'چک‌لیست سرویس',
      showBack: true,
      onRefresh: _load,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                const MhInternalHero(
                  title: 'چک‌لیست سرویس دوره‌ای',
                  subtitle: 'برای هر دوره سرویس، اقلام را جداگانه تیک بزنید و دوره بعدی را شروع کنید.',
                  icon: Icons.checklist_rtl,
                  accentColor: MhColors.purple,
                ),
                if (_loadFailed) ...[
                  const SizedBox(height: 14),
                  MhErrorBanner(
                    message: 'اتصال به سرور برقرار نشد؛ اقلام پیش‌فرض نمایش داده می‌شود.',
                  ),
                ],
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
                        child: LinearProgressIndicator(
                          value: progress,
                          minHeight: 8,
                          color: MhColors.primary,
                          backgroundColor: MhColors.border,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: MhDecorations.card(),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: DropdownButtonFormField<String>(
                              value: period?.id,
                              decoration: const InputDecoration(
                                labelText: 'دوره سرویس',
                                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                              ),
                              items: (_store?.periods ?? [])
                                  .map(
                                    (p) => DropdownMenuItem(
                                      value: p.id,
                                      child: Text(
                                        p.isLocked ? '${p.title} (تکمیل)' : p.title,
                                        overflow: TextOverflow.ellipsis,
                                      ),
                                    ),
                                  )
                                  .toList(),
                              onChanged: (id) {
                                if (id != null) _switchPeriod(id);
                              },
                            ),
                          ),
                          const SizedBox(width: 10),
                          MhPrimaryButton(
                            label: 'دوره جدید',
                            icon: Icons.add_rounded,
                            compact: true,
                            expand: false,
                            onPressed: () => _openNewPeriodPanel(),
                          ),
                        ],
                      ),
                      if (period != null) ...[
                        const SizedBox(height: 12),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            _MetaChip(icon: Icons.event_rounded, label: 'شروع: ${period.startedAt}'),
                            if (period.km != null)
                              _MetaChip(icon: Icons.speed_rounded, label: 'کیلومتر: ${_formatKm(period.km)}'),
                            if (period.completedAt != null && period.completedAt!.isNotEmpty)
                              _MetaChip(icon: Icons.check_circle_outline, label: 'تکمیل: ${period.completedAt}'),
                          ],
                        ),
                      ],
                    ],
                  ),
                ),
                if (_showNewPeriod) ...[
                  const SizedBox(height: 14),
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: MhDecorations.card(elevated: true),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text('شروع دوره سرویس جدید', style: MhText.h2.copyWith(fontSize: 16)),
                        const SizedBox(height: 14),
                        MhTextField(
                          controller: _titleController,
                          label: 'عنوان دوره',
                          hint: 'مثلاً دوره ۲',
                        ),
                        const SizedBox(height: 12),
                        MhTextField(
                          controller: _kmController,
                          label: 'کیلومتر شروع',
                          hint: 'مثلاً ۸۵۰۰۰',
                          keyboardType: TextInputType.number,
                          inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                        ),
                        const SizedBox(height: 12),
                        MhJalaliDateField(
                          controller: _dateController,
                          label: 'تاریخ شروع',
                          hint: jalaliToday(),
                        ),
                        const SizedBox(height: 16),
                        Row(
                          children: [
                            Expanded(
                              child: MhPrimaryButton(
                                label: 'شروع دوره',
                                icon: Icons.check_rounded,
                                compact: true,
                                onPressed: _createPeriod,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: MhSecondaryButton(
                                label: 'انصراف',
                                compact: true,
                                onPressed: () => setState(() => _showNewPeriod = false),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ],
                if (locked) ...[
                  const SizedBox(height: 14),
                  Container(
                    padding: const EdgeInsets.all(14),
                    decoration: BoxDecoration(
                      color: const Color(0xFFECFDF5),
                      borderRadius: BorderRadius.circular(MhRadii.lg),
                      border: Border.all(color: const Color(0xFFBBF7D0)),
                    ),
                    child: Row(
                      children: [
                        const Icon(Icons.verified_rounded, color: MhColors.success, size: 22),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            'این دوره کامل شده است.',
                            style: MhText.body.copyWith(color: MhColors.success, fontWeight: FontWeight.w700),
                          ),
                        ),
                        MhPrimaryButton(
                          label: 'دوره بعدی',
                          icon: Icons.add_rounded,
                          compact: true,
                          expand: false,
                          onPressed: () => _openNewPeriodPanel(prefillTitle: true),
                        ),
                      ],
                    ),
                  ),
                ],
                const SizedBox(height: 14),
                ..._items.map((item) {
                  final checked = period?.checks[item.id] ?? false;
                  return Container(
                    margin: const EdgeInsets.only(bottom: 10),
                    decoration: MhDecorations.card(),
                    child: CheckboxListTile(
                      value: checked,
                      onChanged: locked ? null : (v) => _toggleItem(item.id, v == true),
                      title: Text(item.label, style: MhText.h2.copyWith(fontSize: 15)),
                      subtitle: Text(item.interval, style: MhText.caption),
                      controlAffinity: ListTileControlAffinity.leading,
                    ),
                  );
                }),
              ],
            ),
    );
  }
}

class _MetaChip extends StatelessWidget {
  const _MetaChip({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: MhColors.background,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: MhColors.border),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: MhColors.textLight),
          const SizedBox(width: 6),
          Text(label, style: MhText.caption.copyWith(fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }
}
