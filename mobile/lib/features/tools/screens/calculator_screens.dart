import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';
import '../data/tools_repository.dart';
import '../providers/tools_providers.dart';

class PriceEstimateScreen extends ConsumerStatefulWidget {
  const PriceEstimateScreen({super.key});

  @override
  ConsumerState<PriceEstimateScreen> createState() => _PriceEstimateScreenState();
}

class _PriceEstimateScreenState extends ConsumerState<PriceEstimateScreen> {
  String _vehicle = 'sedan';
  String _service = 'oil';
  Map<String, dynamic>? _result;
  List<Map<String, dynamic>> _onlinePrices = [];
  bool _loading = false;
  bool _loadingPrices = true;

  @override
  void initState() {
    super.initState();
    _loadOnlinePrices();
  }

  Future<void> _loadOnlinePrices() async {
    setState(() => _loadingPrices = true);
    try {
      final prices = await ref.read(toolsRepositoryProvider).fetchOnlineServicePrices(
            vehicleType: _vehicle,
          );
      if (mounted) setState(() => _onlinePrices = prices);
    } catch (_) {
      if (mounted) setState(() => _onlinePrices = []);
    } finally {
      if (mounted) setState(() => _loadingPrices = false);
    }
  }

  Future<void> _calculate() async {
    setState(() {
      _loading = true;
      _result = null;
    });
    try {
      final result = await ref.read(toolsRepositoryProvider).priceEstimate(
            vehicleType: _vehicle,
            serviceType: _service,
          );
      setState(() => _result = result);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhToolPageScaffold(
      title: 'تخمین قیمت سرویس',
      subtitle: 'برآورد هزینه تعویض روغن، لنت، فیلتر و شمع',
      icon: Icons.calculate_rounded,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _DropdownField(
            label: 'نوع خودرو',
            value: _vehicle,
            items: const {
              'sedan': 'سدان',
              'suv': 'شاسی‌بلند',
              'pickup': 'وانت',
              'hatchback': 'هاچ‌بک',
            },
            onChanged: (v) {
              setState(() => _vehicle = v!);
              _loadOnlinePrices();
            },
          ),
          const SizedBox(height: 16),
          _DropdownField(
            label: 'نوع سرویس',
            value: _service,
            items: const {
              'oil': 'تعویض روغن',
              'brake': 'لنت و ترمز',
              'filter': 'فیلتر',
              'spark': 'شمع',
            },
            onChanged: (v) => setState(() => _service = v!),
          ),
          const SizedBox(height: 24),
          MhPrimaryButton(label: 'محاسبه', loading: _loading, onPressed: _calculate),
          const SizedBox(height: 20),
          Text('قیمت‌های آنلاین سرویس‌های ثابت', style: MhText.h2),
          const SizedBox(height: 10),
          if (_loadingPrices)
            const Center(child: Padding(padding: EdgeInsets.all(16), child: CircularProgressIndicator()))
          else if (_onlinePrices.isEmpty)
            Text('قیمت آنلاین در دسترس نیست.', style: MhText.caption)
          else
            ..._onlinePrices.map((row) => _OnlinePriceTile(row: row)),
          if (_result != null) ...[
            const SizedBox(height: 20),
            MhResultCard(
              title: 'برآورد هزینه',
              rows: [
                MapEntry('قطعه آنلاین', formatPrice(_result!['parts_avg'] as int)),
                MapEntry('دستمزد', formatPrice(_result!['labor_avg'] as int)),
                MapEntry('جمع کل', formatPrice(_result!['avg'] as int)),
                MapEntry('بازه کل', '${formatPrice(_result!['low'] as int)} – ${formatPrice(_result!['high'] as int)}'),
              ],
            ),
            if (_result!['source_name'] != null)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  'منبع: ${_result!['source_name']}',
                  style: MhText.caption,
                ),
              ),
          ],
        ],
      ),
    );
  }
}

class _OnlinePriceTile extends StatelessWidget {
  const _OnlinePriceTile({required this.row});

  final Map<String, dynamic> row;

  @override
  Widget build(BuildContext context) {
    String range(int low, int high) => '${formatPrice(low)} – ${formatPrice(high)}';
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: MhColors.surface,
        borderRadius: BorderRadius.circular(MhRadii.md),
        border: Border.all(color: MhColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(row['service_label'] as String? ?? '', style: MhText.h2.copyWith(fontSize: 15)),
          const SizedBox(height: 8),
          Text('قطعه آنلاین: ${range(row['parts_low'] as int, row['parts_high'] as int)}', style: MhText.body.copyWith(fontSize: 13)),
          Text('دستمزد: ${range(row['labor_low'] as int, row['labor_high'] as int)}', style: MhText.body.copyWith(fontSize: 13)),
          Text('جمع: ${range(row['low'] as int, row['high'] as int)}', style: MhText.label.copyWith(fontSize: 14)),
          if (row['source_name'] != null)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text('منبع: ${row['source_name']}', style: MhText.caption),
            ),
        ],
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

class OilIntervalScreen extends ConsumerStatefulWidget {
  const OilIntervalScreen({super.key});

  @override
  ConsumerState<OilIntervalScreen> createState() => _OilIntervalScreenState();
}

class _OilIntervalScreenState extends ConsumerState<OilIntervalScreen> {
  final _current = TextEditingController();
  final _last = TextEditingController();
  final _interval = TextEditingController(text: '5000');
  Map<String, dynamic>? _result;
  bool _loading = false;

  @override
  void dispose() {
    _current.dispose();
    _last.dispose();
    _interval.dispose();
    super.dispose();
  }

  Future<void> _calculate() async {
    setState(() {
      _loading = true;
      _result = null;
    });
    try {
      final result = await ref.read(toolsRepositoryProvider).oilInterval(
            currentKm: int.parse(_current.text),
            lastOilKm: int.parse(_last.text),
            intervalKm: int.parse(_interval.text),
          );
      setState(() => _result = result);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhToolPageScaffold(
      title: 'محاسبه تعویض روغن',
      subtitle: 'زمان بعدی تعویض روغن بر اساس کیلومتر فعلی',
      icon: Icons.oil_barrel_rounded,
      accentColor: MhColors.accent,
      child: Column(
        children: [
          MhTextField(
            controller: _current,
            label: 'کیلومتر فعلی',
            keyboardType: TextInputType.number,
            inputFormatters: [FilteringTextInputFormatter.digitsOnly],
          ),
          const SizedBox(height: 16),
          MhTextField(
            controller: _last,
            label: 'کیلومتر آخرین تعویض روغن',
            keyboardType: TextInputType.number,
            inputFormatters: [FilteringTextInputFormatter.digitsOnly],
          ),
          const SizedBox(height: 16),
          MhTextField(
            controller: _interval,
            label: 'فاصله تعویض (کیلومتر)',
            keyboardType: TextInputType.number,
            inputFormatters: [FilteringTextInputFormatter.digitsOnly],
          ),
          const SizedBox(height: 24),
          MhPrimaryButton(label: 'محاسبه', loading: _loading, onPressed: _calculate),
          if (_result != null) ...[
            const SizedBox(height: 20),
            MhResultCard(
              title: _result!['overdue'] == true ? 'موعد گذشته' : 'نتیجه',
              rows: [
                MapEntry('کیلومتر بعدی', '${_result!['next_km']}'),
                MapEntry('باقی‌مانده', '${_result!['remaining_km']} کیلومتر'),
                MapEntry('وضعیت', _statusLabel(_result!['status'] as String? ?? '')),
              ],
            ),
          ],
        ],
      ),
    );
  }

  String _statusLabel(String status) {
    switch (status) {
      case 'overdue':
        return 'گذشته از موعد';
      case 'soon':
        return 'نزدیک به موعد';
      default:
        return 'مناسب';
    }
  }
}

class TirePressureScreen extends ConsumerStatefulWidget {
  const TirePressureScreen({super.key});

  @override
  ConsumerState<TirePressureScreen> createState() => _TirePressureScreenState();
}

class _TirePressureScreenState extends ConsumerState<TirePressureScreen> {
  String _vehicle = 'sedan';
  bool _loadHeavy = false;
  Map<String, dynamic>? _result;
  bool _loading = false;

  Future<void> _calculate() async {
    setState(() {
      _loading = true;
      _result = null;
    });
    try {
      final result = await ref.read(toolsRepositoryProvider).tirePressure(
            vehicleType: _vehicle,
            loadHeavy: _loadHeavy,
          );
      setState(() => _result = result);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhToolPageScaffold(
      title: 'فشار باد تایر',
      subtitle: 'فشار استاندارد PSI و bar برای جلو و عقب',
      icon: Icons.speed_rounded,
      accentColor: MhColors.teal,
      child: Column(
        children: [
          _DropdownField(
            label: 'نوع خودرو',
            value: _vehicle,
            items: const {
              'sedan': 'سدان',
              'suv': 'شاسی‌بلند',
              'pickup': 'وانت',
              'hatchback': 'هاچ‌بک',
            },
            onChanged: (v) => setState(() => _vehicle = v!),
          ),
          const SizedBox(height: 8),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text('بار سنگین'),
            value: _loadHeavy,
            onChanged: (v) => setState(() => _loadHeavy = v),
          ),
          const SizedBox(height: 16),
          MhPrimaryButton(label: 'نمایش فشار', loading: _loading, onPressed: _calculate),
          if (_result != null) ...[
            const SizedBox(height: 20),
            MhResultCard(
              title: 'فشار پیشنهادی',
              rows: [
                MapEntry('جلو (PSI)', '${_result!['front_psi']}'),
                MapEntry('عقب (PSI)', '${_result!['rear_psi']}'),
                MapEntry('جلو (bar)', '${_result!['front_bar']}'),
                MapEntry('عقب (bar)', '${_result!['rear_bar']}'),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class FuelConsumptionScreen extends ConsumerStatefulWidget {
  const FuelConsumptionScreen({super.key});

  @override
  ConsumerState<FuelConsumptionScreen> createState() => _FuelConsumptionScreenState();
}

class _FuelConsumptionScreenState extends ConsumerState<FuelConsumptionScreen> {
  final _distance = TextEditingController();
  final _liters = TextEditingController();
  final _price = TextEditingController();
  Map<String, dynamic>? _result;
  bool _loading = false;

  @override
  void dispose() {
    _distance.dispose();
    _liters.dispose();
    _price.dispose();
    super.dispose();
  }

  Future<void> _calculate() async {
    setState(() {
      _loading = true;
      _result = null;
    });
    try {
      final result = await ref.read(toolsRepositoryProvider).fuelConsumption(
            distanceKm: double.parse(_distance.text),
            fuelLiters: double.parse(_liters.text),
            fuelPrice: double.parse(_price.text),
          );
      setState(() => _result = result);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mapApiError(e))));
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MhToolPageScaffold(
      title: 'مصرف سوخت',
      subtitle: 'لیتر در ۱۰۰ کیلومتر و هزینه هر کیلومتر',
      icon: Icons.local_gas_station_rounded,
      accentColor: MhColors.success,
      child: Column(
        children: [
          MhTextField(
            controller: _distance,
            label: 'مسافت (کیلومتر)',
            keyboardType: TextInputType.number,
            inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[\d.]'))],
          ),
          const SizedBox(height: 16),
          MhTextField(
            controller: _liters,
            label: 'مصرف سوخت (لیتر)',
            keyboardType: TextInputType.number,
            inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[\d.]'))],
          ),
          const SizedBox(height: 16),
          MhTextField(
            controller: _price,
            label: 'قیمت هر لیتر (تومان)',
            keyboardType: TextInputType.number,
            inputFormatters: [FilteringTextInputFormatter.digitsOnly],
          ),
          const SizedBox(height: 24),
          MhPrimaryButton(label: 'محاسبه', loading: _loading, onPressed: _calculate),
          if (_result != null) ...[
            const SizedBox(height: 20),
            MhResultCard(
              title: 'نتیجه مصرف',
              rows: [
                MapEntry('مصرف ۱۰۰ کیلومتر', '${_result!['per_100km']} لیتر'),
                MapEntry('هزینه کل', formatPrice(_result!['total_cost'] as int)),
                MapEntry('هزینه هر کیلومتر', formatPrice(_result!['cost_per_km'] as int)),
              ],
            ),
          ],
        ],
      ),
    );
  }
}
