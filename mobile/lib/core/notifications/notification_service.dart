import 'package:flutter/foundation.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:shared_preferences/shared_preferences.dart';

class NotificationService {
  NotificationService({SharedPreferences? prefs}) : _prefs = prefs;

  SharedPreferences? _prefs;

  static const _promptShownKey = 'mh_notification_prompt_shown';
  static const _permissionGrantedKey = 'mh_notification_permission_granted';

  Future<SharedPreferences> get _store async {
    _prefs ??= await SharedPreferences.getInstance();
    return _prefs!;
  }

  Future<bool> wasPromptShown() async {
    return (await _store).getBool(_promptShownKey) ?? false;
  }

  Future<bool> isPermissionGranted() async {
    if (kIsWeb) return false;
    final cached = (await _store).getBool(_permissionGrantedKey);
    if (cached == true) {
      final status = await Permission.notification.status;
      return status.isGranted;
    }
    return _checkPermission();
  }

  Future<void> markPromptShown() async {
    await (await _store).setBool(_promptShownKey, true);
  }

  Future<bool> requestPermission() async {
    if (kIsWeb) {
      await markPromptShown();
      return false;
    }

    final status = await Permission.notification.request();
    final granted = status.isGranted;
    await (await _store).setBool(_permissionGrantedKey, granted);
    await markPromptShown();
    return granted;
  }

  Future<bool> _checkPermission() async {
    if (kIsWeb) return false;
    final status = await Permission.notification.status;
    final granted = status.isGranted;
    if (granted) {
      await (await _store).setBool(_permissionGrantedKey, true);
    }
    return granted;
  }

  Future<bool> shouldShowPrompt() async {
    if (kIsWeb) return false;
    if (await wasPromptShown()) return false;
    if (await _checkPermission()) {
      await markPromptShown();
      return false;
    }
    return true;
  }
}
