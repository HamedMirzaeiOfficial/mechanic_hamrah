import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';
import 'package:shamsi_date/shamsi_date.dart';

import 'tools_repository.dart';

class ChecklistPeriod {
  ChecklistPeriod({
    required this.id,
    required this.title,
    required this.startedAt,
    required this.checks,
    this.km,
    this.completedAt,
  });

  factory ChecklistPeriod.fromJson(Map<String, dynamic> json, List<String> itemIds) {
    final rawChecks = Map<String, dynamic>.from(json['checks'] as Map? ?? {});
    final checks = <String, bool>{};
    for (final id in itemIds) {
      checks[id] = rawChecks[id] == true;
    }
    return ChecklistPeriod(
      id: json['id'] as String? ?? '',
      title: json['title'] as String? ?? 'دوره ۱',
      startedAt: json['startedAt'] as String? ?? '',
      km: json['km'] as int?,
      completedAt: json['completedAt'] as String?,
      checks: checks,
    );
  }

  final String id;
  final String title;
  final String startedAt;
  final int? km;
  final Map<String, bool> checks;
  final String? completedAt;

  bool get isComplete => checks.values.every((v) => v);
  bool get isLocked => completedAt != null && completedAt!.isNotEmpty;

  Map<String, dynamic> toJson() => {
        'id': id,
        'title': title,
        'startedAt': startedAt,
        'km': km,
        'checks': checks,
        'completedAt': completedAt,
      };

  ChecklistPeriod copyWith({
    Map<String, bool>? checks,
    String? completedAt,
  }) {
    return ChecklistPeriod(
      id: id,
      title: title,
      startedAt: startedAt,
      km: km,
      checks: checks ?? this.checks,
      completedAt: completedAt ?? this.completedAt,
    );
  }
}

class ChecklistStoreData {
  ChecklistStoreData({required this.activePeriodId, required this.periods});

  final String activePeriodId;
  final List<ChecklistPeriod> periods;

  ChecklistPeriod? get activePeriod {
    for (final period in periods) {
      if (period.id == activePeriodId) return period;
    }
    return periods.isNotEmpty ? periods.last : null;
  }

  Map<String, dynamic> toJson() => {
        'activePeriodId': activePeriodId,
        'periods': periods.map((p) => p.toJson()).toList(),
      };
}

class MaintenanceChecklistStorage {
  MaintenanceChecklistStorage(this._userId);

  final String _userId;

  String get _storageKey => 'mh_checklist_periods_$_userId';

  static String todayJalali() {
    final now = Jalali.now();
    final m = now.month.toString().padLeft(2, '0');
    final d = now.day.toString().padLeft(2, '0');
    return '${now.year}/$m/$d';
  }

  Map<String, bool> _emptyChecks(List<String> itemIds) {
    return {for (final id in itemIds) id: false};
  }

  String _newPeriodId() => 'p_${DateTime.now().millisecondsSinceEpoch}';

  Future<ChecklistStoreData> load(List<String> itemIds) async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_storageKey);
    if (raw != null && raw.isNotEmpty) {
      try {
        final decoded = jsonDecode(raw) as Map<String, dynamic>;
        final periods = (decoded['periods'] as List<dynamic>? ?? [])
            .map((e) => ChecklistPeriod.fromJson(Map<String, dynamic>.from(e as Map), itemIds))
            .toList();
        var activeId = decoded['activePeriodId'] as String? ?? '';
        if (periods.isEmpty) {
          return _createDefault(itemIds);
        }
        if (!periods.any((p) => p.id == activeId)) {
          activeId = periods.last.id;
        }
        return ChecklistStoreData(activePeriodId: activeId, periods: periods);
      } catch (_) {}
    }
    return _createDefault(itemIds);
  }

  ChecklistStoreData _createDefault(List<String> itemIds) {
    final id = _newPeriodId();
    final period = ChecklistPeriod(
      id: id,
      title: 'دوره ۱',
      startedAt: todayJalali(),
      checks: _emptyChecks(itemIds),
    );
    return ChecklistStoreData(activePeriodId: id, periods: [period]);
  }

  Future<void> save(ChecklistStoreData data) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_storageKey, jsonEncode(data.toJson()));
  }

  ChecklistStoreData addPeriod(
    ChecklistStoreData data,
    List<String> itemIds, {
    required String title,
    required String startedAt,
    int? km,
  }) {
    final id = _newPeriodId();
    final period = ChecklistPeriod(
      id: id,
      title: title.trim().isEmpty ? 'دوره ${data.periods.length + 1}' : title.trim(),
      startedAt: startedAt.trim().isEmpty ? todayJalali() : startedAt.trim(),
      km: km,
      checks: _emptyChecks(itemIds),
    );
    return ChecklistStoreData(
      activePeriodId: id,
      periods: [...data.periods, period],
    );
  }

  ChecklistStoreData updatePeriodChecks(
    ChecklistStoreData data,
    String periodId,
    String itemId,
    bool checked,
    List<String> itemIds,
  ) {
    final periods = data.periods.map((period) {
      if (period.id != periodId || period.isLocked) return period;
      final checks = Map<String, bool>.from(period.checks);
      checks[itemId] = checked;
      final complete = itemIds.every((id) => checks[id] == true);
      return period.copyWith(
        checks: checks,
        completedAt: complete ? (period.completedAt ?? todayJalali()) : null,
      );
    }).toList();
    return ChecklistStoreData(activePeriodId: data.activePeriodId, periods: periods);
  }

  ChecklistStoreData switchPeriod(ChecklistStoreData data, String periodId) {
    return ChecklistStoreData(activePeriodId: periodId, periods: data.periods);
  }
}
