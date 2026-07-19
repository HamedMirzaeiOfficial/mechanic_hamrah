import 'dart:io';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../config/firebase_options.dart';
import '../network/api_client.dart';
import 'notification_navigation.dart';

@pragma('vm:entry-point')
Future<void> firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  if (DefaultFirebaseOptions.isConfigured) {
    await Firebase.initializeApp(options: DefaultFirebaseOptions.currentPlatform);
  }
}

class NotificationService {
  static const _promptKey = 'mh_notif_prompt_shown';
  static const _tokenKey = 'mh_fcm_token';
  static const _androidChannelId = 'mh_appointments';

  final FlutterLocalNotificationsPlugin _localNotifications = FlutterLocalNotificationsPlugin();
  bool _initialized = false;

  static Future<void> initializeFirebase() async {
    if (!DefaultFirebaseOptions.isConfigured) return;
    if (Firebase.apps.isNotEmpty) return;
    await Firebase.initializeApp(options: DefaultFirebaseOptions.currentPlatform);
    FirebaseMessaging.onBackgroundMessage(firebaseMessagingBackgroundHandler);
  }

  Future<void> initialize() async {
    if (_initialized) return;
    _initialized = true;

    if (!DefaultFirebaseOptions.isConfigured) return;

    const androidInit = AndroidInitializationSettings('@mipmap/ic_launcher');
    const iosInit = DarwinInitializationSettings();
    await _localNotifications.initialize(
      const InitializationSettings(android: androidInit, iOS: iosInit),
      onDidReceiveNotificationResponse: (response) {
        final payload = response.payload;
        if (payload != null && payload.isNotEmpty) {
          navigateFromNotificationData({'route': payload});
        }
      },
    );

    if (Platform.isAndroid) {
      await _localNotifications
          .resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>()
          ?.createNotificationChannel(
            const AndroidNotificationChannel(
              _androidChannelId,
              'نوبت‌ها و اعلان‌ها',
              description: 'اعلان نوبت، تأیید و پیام‌های کارگاه',
              importance: Importance.high,
            ),
          );
    }

    FirebaseMessaging.onMessage.listen(_onForegroundMessage);
    FirebaseMessaging.onMessageOpenedApp.listen(_onOpenedApp);

    final initial = await FirebaseMessaging.instance.getInitialMessage();
    if (initial != null) {
      _handleRemoteMessageNavigation(initial);
    }

    FirebaseMessaging.instance.onTokenRefresh.listen((token) async {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_tokenKey, token);
    });
  }

  Future<bool> shouldShowPrompt() async {
    final prefs = await SharedPreferences.getInstance();
    if (prefs.getBool(_promptKey) == true) return false;
    final status = await Permission.notification.status;
    return !status.isGranted;
  }

  Future<void> markPromptShown() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_promptKey, true);
  }

  Future<bool> requestPermission() async {
    await markPromptShown();

    if (Platform.isAndroid) {
      final status = await Permission.notification.request();
      if (!status.isGranted) return false;
    } else if (Platform.isIOS) {
      final settings = await FirebaseMessaging.instance.requestPermission(
        alert: true,
        badge: true,
        sound: true,
      );
      if (settings.authorizationStatus == AuthorizationStatus.denied) return false;
    }

    return true;
  }

  Future<String?> obtainToken() async {
    if (!DefaultFirebaseOptions.isConfigured) return null;
    await initialize();
    try {
      return FirebaseMessaging.instance.getToken();
    } catch (_) {
      return null;
    }
  }

  Future<void> syncToken(ApiClient apiClient) async {
    final granted = await Permission.notification.isGranted;
    if (!granted && !Platform.isIOS) {
      return;
    }

    final token = await obtainToken();
    if (token == null || token.isEmpty) return;

    final prefs = await SharedPreferences.getInstance();
    final previous = prefs.getString(_tokenKey);
    if (previous == token) {
      try {
        await apiClient.post('/notifications/register/', data: {
          'token': token,
          'platform': Platform.isIOS ? 'ios' : 'android',
        });
      } catch (_) {}
      return;
    }

    await apiClient.post('/notifications/register/', data: {
      'token': token,
      'platform': Platform.isIOS ? 'ios' : 'android',
    });
    await prefs.setString(_tokenKey, token);
  }

  Future<void> unregisterToken(ApiClient apiClient) async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString(_tokenKey);
    if (token == null || token.isEmpty) return;
    try {
      await apiClient.delete('/notifications/register/', data: {'token': token});
    } catch (_) {}
    await prefs.remove(_tokenKey);
  }

  void _onForegroundMessage(RemoteMessage message) {
    final notification = message.notification;
    final route = message.data['route'] as String? ?? '';
    if (notification == null) return;

    _localNotifications.show(
      message.hashCode,
      notification.title,
      notification.body,
      NotificationDetails(
        android: AndroidNotificationDetails(
          _androidChannelId,
          'نوبت‌ها و اعلان‌ها',
          importance: Importance.high,
          priority: Priority.high,
          icon: '@mipmap/ic_launcher',
        ),
        iOS: const DarwinNotificationDetails(),
      ),
      payload: route,
    );
  }

  void _onOpenedApp(RemoteMessage message) {
    _handleRemoteMessageNavigation(message);
  }

  void _handleRemoteMessageNavigation(RemoteMessage message) {
    navigateFromNotificationData(Map<String, dynamic>.from(message.data));
  }
}
