import 'package:shamsi_date/shamsi_date.dart';

String formatJalaliDate(dynamic value, {String fallback = '—'}) {
  if (value == null) return fallback;
  final raw = value.toString().trim();
  if (raw.isEmpty) return fallback;

  final parts = raw.replaceAll('-', '/').split('/');
  if (parts.length >= 3) {
    final year = int.tryParse(parts[0]);
    if (year != null && year >= 1300) {
      return raw.replaceAll('-', '/');
    }
  }

  try {
    final iso = raw.length >= 10 ? raw.substring(0, 10) : raw;
    final dt = DateTime.parse(iso);
    final jalali = Jalali.fromDateTime(dt);
    return _formatJalali(jalali);
  } catch (_) {
    return raw;
  }
}

String formatJalaliDateTime(dynamic value, {String fallback = '—'}) {
  if (value == null) return fallback;
  final raw = value.toString().trim();
  if (raw.isEmpty) return fallback;

  if (raw.contains(' - ')) return raw;

  try {
    final dt = DateTime.parse(raw);
    final jalali = Jalali.fromDateTime(dt);
    final hour = dt.hour.toString().padLeft(2, '0');
    final minute = dt.minute.toString().padLeft(2, '0');
    return '$hour:$minute - ${_formatJalali(jalali)}';
  } catch (_) {
    return formatJalaliDate(raw, fallback: fallback);
  }
}

String pickJalaliField(Map<String, dynamic> item, String key, {String? jalaliKey}) {
  final localizedKey = jalaliKey ?? '${key}_jalali';
  final localized = item[localizedKey];
  if (localized != null && localized.toString().trim().isNotEmpty) {
    return localized.toString();
  }
  return formatJalaliDate(item[key]);
}

String _formatJalali(Jalali jalali) {
  final month = jalali.month.toString().padLeft(2, '0');
  final day = jalali.day.toString().padLeft(2, '0');
  return '${jalali.year}/$month/$day';
}

String jalaliToday() => _formatJalali(Jalali.now());
