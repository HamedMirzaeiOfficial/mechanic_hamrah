import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../data/tools_repository.dart';
import '../providers/tools_providers.dart';

class UnitConverterScreen extends ConsumerStatefulWidget {
  const UnitConverterScreen({super.key});

  @override
  ConsumerState<UnitConverterScreen> createState() => _UnitConverterScreenState();
}

class _UnitConverterScreenState extends ConsumerState<UnitConverterScreen> {
  String _conversion = 'psi_to_bar';
  final _valueCtrl = TextEditingController();
  Map<String, dynamic>? _result;
  bool _loading = false;

  @override
  void dispose() {
    _valueCtrl.dispose();
    super.dispose();
  }

  Future<void> _calc() async {
    final value = double.tryParse(_valueCtrl.text.trim());
    if (value == null) return;
    setState(() { _loading = true; _result = null; });
    try {
      final result = await ref.read(toolsRepositoryProvider).unitConvert(conversion: _conversion, value: value);
      setState(() => _result = result);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhToolPageScaffold(
      title: 'مبدل واحدها',
      subtitle: 'PSI، کیلومتر، لیتر و دما',
      icon: Icons.swap_horiz_rounded,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _DropdownField(
            label: 'نوع تبدیل',
            value: _conversion,
            items: const {
              'psi_to_bar': 'PSI به bar',
              'bar_to_psi': 'bar به PSI',
              'km_to_mile': 'km به mile',
              'mile_to_km': 'mile به km',
              'liter_to_gallon': 'لیتر به گالن',
              'gallon_to_liter': 'گالن به لیتر',
              'c_to_f': '°C به °F',
              'f_to_c': '°F به °C',
            },
            onChanged: (v) => setState(() => _conversion = v!),
          ),
          const SizedBox(height: 16),
          MhTextField(label: 'مقدار', controller: _valueCtrl, keyboardType: TextInputType.number, textDirection: TextDirection.ltr),
          const SizedBox(height: 24),
          MhPrimaryButton(label: 'تبدیل', loading: _loading, onPressed: _calc),
          if (_result != null) ...[
            const SizedBox(height: 20),
            MhResultCard(
              title: 'نتیجه',
              rows: [
                MapEntry('ورودی', '${_result!['input']} ${_result!['from_label']}'),
                MapEntry('خروجی', '${_result!['output']} ${_result!['to_label']}'),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class PartsMarkupScreen extends ConsumerStatefulWidget {
  const PartsMarkupScreen({super.key});

  @override
  ConsumerState<PartsMarkupScreen> createState() => _PartsMarkupScreenState();
}

class _PartsMarkupScreenState extends ConsumerState<PartsMarkupScreen> {
  final _costCtrl = TextEditingController();
  final _markupCtrl = TextEditingController(text: '25');
  final _discountCtrl = TextEditingController(text: '0');
  Map<String, dynamic>? _result;
  bool _loading = false;

  @override
  void dispose() {
    _costCtrl.dispose();
    _markupCtrl.dispose();
    _discountCtrl.dispose();
    super.dispose();
  }

  Future<void> _calc() async {
    setState(() { _loading = true; _result = null; });
    try {
      final result = await ref.read(toolsRepositoryProvider).partsMarkup(
            cost: int.tryParse(_costCtrl.text.trim()) ?? 0,
            markupPercent: double.tryParse(_markupCtrl.text.trim()) ?? 0,
            discountPercent: double.tryParse(_discountCtrl.text.trim()) ?? 0,
          );
      setState(() => _result = result);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhToolPageScaffold(
      title: 'قیمت‌گذاری قطعه',
      subtitle: 'محاسبه سود و قیمت فروش',
      icon: Icons.sell_outlined,
      child: Column(
        children: [
          MhTextField(label: 'قیمت خرید (تومان)', controller: _costCtrl, keyboardType: TextInputType.number),
          const SizedBox(height: 16),
          MhTextField(label: 'درصد سود', controller: _markupCtrl, keyboardType: TextInputType.number),
          const SizedBox(height: 16),
          MhTextField(label: 'تخفیف (%)', controller: _discountCtrl, keyboardType: TextInputType.number),
          const SizedBox(height: 24),
          MhPrimaryButton(label: 'محاسبه', loading: _loading, onPressed: _calc),
          if (_result != null) ...[
            const SizedBox(height: 20),
            MhResultCard(
              title: 'قیمت فروش',
              rows: [
                MapEntry('قیمت فروش', formatPrice(_result!['sell_price'] as int)),
                MapEntry('سود', formatPrice(_result!['profit'] as int)),
                MapEntry('حاشیه', '${_result!['margin_percent']}%'),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class LaborCostScreen extends ConsumerStatefulWidget {
  const LaborCostScreen({super.key});

  @override
  ConsumerState<LaborCostScreen> createState() => _LaborCostScreenState();
}

class _LaborCostScreenState extends ConsumerState<LaborCostScreen> {
  final _hoursCtrl = TextEditingController(text: '1');
  final _rateCtrl = TextEditingController(text: '350000');
  final _partsCtrl = TextEditingController(text: '0');
  final _taxCtrl = TextEditingController(text: '0');
  Map<String, dynamic>? _result;
  bool _loading = false;

  @override
  void dispose() {
    _hoursCtrl.dispose();
    _rateCtrl.dispose();
    _partsCtrl.dispose();
    _taxCtrl.dispose();
    super.dispose();
  }

  Future<void> _calc() async {
    setState(() { _loading = true; _result = null; });
    try {
      final result = await ref.read(toolsRepositoryProvider).laborCost(
            laborHours: double.tryParse(_hoursCtrl.text.trim()) ?? 0,
            hourlyRate: int.tryParse(_rateCtrl.text.trim()) ?? 0,
            partsTotal: int.tryParse(_partsCtrl.text.trim()) ?? 0,
            taxPercent: double.tryParse(_taxCtrl.text.trim()) ?? 0,
          );
      setState(() => _result = result);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhToolPageScaffold(
      title: 'اجرت و فاکتور',
      subtitle: 'جمع دستمزد، قطعات و مالیات',
      icon: Icons.receipt_long_outlined,
      child: Column(
        children: [
          MhTextField(label: 'ساعت کار', controller: _hoursCtrl, keyboardType: const TextInputType.numberWithOptions(decimal: true)),
          const SizedBox(height: 16),
          MhTextField(label: 'نرخ ساعتی', controller: _rateCtrl, keyboardType: TextInputType.number),
          const SizedBox(height: 16),
          MhTextField(label: 'جمع قطعات', controller: _partsCtrl, keyboardType: TextInputType.number),
          const SizedBox(height: 16),
          MhTextField(label: 'مالیات (%)', controller: _taxCtrl, keyboardType: TextInputType.number),
          const SizedBox(height: 24),
          MhPrimaryButton(label: 'محاسبه فاکتور', loading: _loading, onPressed: _calc),
          if (_result != null) ...[
            const SizedBox(height: 20),
            MhResultCard(
              title: 'جمع نهایی',
              rows: [
                MapEntry('اجرت', formatPrice(_result!['labor_total'] as int)),
                MapEntry('قطعات', formatPrice(_result!['parts_total'] as int)),
                MapEntry('مالیات', formatPrice(_result!['tax_amount'] as int)),
                MapEntry('مبلغ نهایی', formatPrice(_result!['grand_total'] as int)),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class OilViscosityScreen extends ConsumerStatefulWidget {
  const OilViscosityScreen({super.key});

  @override
  ConsumerState<OilViscosityScreen> createState() => _OilViscosityScreenState();
}

class _OilViscosityScreenState extends ConsumerState<OilViscosityScreen> {
  String _climate = 'mild';
  String _engine = 'petrol';
  Map<String, dynamic>? _result;
  bool _loading = false;

  Future<void> _calc() async {
    setState(() { _loading = true; _result = null; });
    try {
      final result = await ref.read(toolsRepositoryProvider).oilViscosity(climate: _climate, engineType: _engine);
      setState(() => _result = result);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhToolPageScaffold(
      title: 'راهنمای روغن',
      subtitle: 'انتخاب گرید مناسب',
      icon: Icons.oil_barrel_outlined,
      child: Column(
        children: [
          _DropdownField(label: 'آب‌وهوا', value: _climate, items: const {'cold': 'سرد', 'mild': 'معتدل', 'hot': 'گرم'}, onChanged: (v) => setState(() => _climate = v!)),
          const SizedBox(height: 16),
          _DropdownField(label: 'موتور', value: _engine, items: const {'petrol': 'بنزینی', 'diesel': 'دیزل'}, onChanged: (v) => setState(() => _engine = v!)),
          const SizedBox(height: 24),
          MhPrimaryButton(label: 'پیشنهاد گرید', loading: _loading, onPressed: _calc),
          if (_result != null) ...[
            const SizedBox(height: 20),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(18),
              decoration: MhDecorations.card(),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('گرید پیشنهادی', style: MhText.caption),
                  const SizedBox(height: 6),
                  Text(_result!['grade'] as String, style: MhText.h1.copyWith(color: MhColors.primary)),
                  const SizedBox(height: 10),
                  Text(_result!['note'] as String, style: MhText.body),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class ObdCodesScreen extends ConsumerStatefulWidget {
  const ObdCodesScreen({super.key});

  @override
  ConsumerState<ObdCodesScreen> createState() => _ObdCodesScreenState();
}

class _ObdCodesScreenState extends ConsumerState<ObdCodesScreen> {
  List<Map<String, dynamic>> _codes = [];
  bool _loading = true;
  String _search = '';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final codes = await ref.read(toolsRepositoryProvider).fetchObdCodes();
      setState(() { _codes = codes; _loading = false; });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final filtered = _search.isEmpty
        ? _codes
        : _codes.where((c) => '${c['code']} ${c['title']} ${c['action']}'.contains(_search)).toList();

    return MhPageScaffold(
      title: 'کدهای OBD',
      showBack: true,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                MhSearchField(hint: 'جستجوی کد...', onChanged: (v) => setState(() => _search = v)),
                const SizedBox(height: 16),
                ...filtered.map((c) => Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: Container(
                        padding: const EdgeInsets.all(16),
                        decoration: MhDecorations.card(),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(c['code'] as String, style: MhText.h2.copyWith(color: MhColors.primary)),
                            const SizedBox(height: 4),
                            Text(c['title'] as String, style: MhText.h2.copyWith(fontSize: 15)),
                            const SizedBox(height: 6),
                            Text(c['action'] as String, style: MhText.body),
                          ],
                        ),
                      ),
                    )),
              ],
            ),
    );
  }
}

class TorqueGuideScreen extends ConsumerStatefulWidget {
  const TorqueGuideScreen({super.key});

  @override
  ConsumerState<TorqueGuideScreen> createState() => _TorqueGuideScreenState();
}

class _TorqueGuideScreenState extends ConsumerState<TorqueGuideScreen> {
  List<Map<String, dynamic>> _items = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final items = await ref.read(toolsRepositoryProvider).fetchTorqueGuide();
      setState(() { _items = items; _loading = false; });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'گشتاور پیچ‌ها',
      showBack: true,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView.separated(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              itemCount: _items.length,
              separatorBuilder: (_, __) => const SizedBox(height: 10),
              itemBuilder: (context, i) {
                final item = _items[i];
                return Container(
                  padding: const EdgeInsets.all(16),
                  decoration: MhDecorations.card(),
                  child: Row(
                    children: [
                      Expanded(child: Text(item['part'] as String, style: MhText.h2.copyWith(fontSize: 15))),
                      Text('${item['torque']} ${item['unit']}', style: MhText.body.copyWith(fontWeight: FontWeight.w700)),
                    ],
                  ),
                );
              },
            ),
    );
  }
}

class BatteryGuideScreen extends ConsumerStatefulWidget {
  const BatteryGuideScreen({super.key});

  @override
  ConsumerState<BatteryGuideScreen> createState() => _BatteryGuideScreenState();
}

class _BatteryGuideScreenState extends ConsumerState<BatteryGuideScreen> {
  Map<String, dynamic>? _guide;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final guide = await ref.read(toolsRepositoryProvider).fetchBatteryGuide();
      setState(() { _guide = guide; _loading = false; });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final voltages = (_guide?['voltages'] as List<dynamic>? ?? []);
    final tips = (_guide?['tips'] as List<dynamic>? ?? []);
    return MhPageScaffold(
      title: 'راهنمای باتری',
      showBack: true,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              children: [
                ...voltages.map((v) {
                  final row = v as Map<String, dynamic>;
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: Container(
                      padding: const EdgeInsets.all(16),
                      decoration: MhDecorations.card(),
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(row['state'] as String, style: MhText.h2.copyWith(fontSize: 15)),
                          Text(row['range'] as String, style: MhText.body.copyWith(fontWeight: FontWeight.w700)),
                        ],
                      ),
                    ),
                  );
                }),
                const SizedBox(height: 8),
                const MhSectionTitle(title: 'نکات تست', icon: Icons.tips_and_updates_outlined),
                const SizedBox(height: 10),
                ...tips.map((t) => Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Icon(Icons.check_circle, color: MhColors.success, size: 18),
                          const SizedBox(width: 8),
                          Expanded(child: Text(t as String, style: MhText.body)),
                        ],
                      ),
                    )),
              ],
            ),
    );
  }
}

class WarningLightsScreen extends ConsumerStatefulWidget {
  const WarningLightsScreen({super.key});

  @override
  ConsumerState<WarningLightsScreen> createState() => _WarningLightsScreenState();
}

class _WarningLightsScreenState extends ConsumerState<WarningLightsScreen> {
  List<Map<String, dynamic>> _lights = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final lights = await ref.read(toolsRepositoryProvider).fetchWarningLights();
      setState(() { _lights = lights; _loading = false; });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: 'چراغ‌های هشدار',
      showBack: true,
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView.separated(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
              itemCount: _lights.length,
              separatorBuilder: (_, __) => const SizedBox(height: 10),
              itemBuilder: (context, i) {
                final light = _lights[i];
                return Container(
                  padding: const EdgeInsets.all(16),
                  decoration: MhDecorations.card(),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(light['title'] as String, style: MhText.h2.copyWith(fontSize: 15)),
                      const SizedBox(height: 6),
                      Text(light['action'] as String, style: MhText.body),
                    ],
                  ),
                );
              },
            ),
    );
  }
}

class _DropdownField extends StatelessWidget {
  const _DropdownField({
    required this.label,
    required this.value,
    required this.items,
    required this.onChanged,
  });

  final String label;
  final String value;
  final Map<String, String> items;
  final ValueChanged<String?> onChanged;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: MhText.label),
        const SizedBox(height: 8),
        DropdownButtonFormField<String>(
          value: value,
          items: items.entries.map((e) => DropdownMenuItem(value: e.key, child: Text(e.value))).toList(),
          onChanged: onChanged,
        ),
      ],
    );
  }
}
