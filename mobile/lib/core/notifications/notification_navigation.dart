import 'package:go_router/go_router.dart';

import '../router/app_navigator.dart';

void navigateFromNotificationData(Map<String, dynamic> data) {
  final route = data['route'] as String?;
  if (route == null || route.isEmpty) return;

  final context = rootNavigatorKey.currentContext;
  if (context == null) return;

  if (route == '/home' || route == '/tools' || route == '/garage' || route == '/discover' || route == '/profile' || route == '/manage' || route == '/blog') {
    context.go(route);
    return;
  }
  context.push(route);
}
