import 'package:flutter/foundation.dart' show defaultTargetPlatform, TargetPlatform;
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:permission_handler/permission_handler.dart';

import '../router/app_navigator.dart';
import '../theme/mh_decorations.dart';
import '../theme/mh_theme.dart';
import '../widgets/mh_widgets.dart';
import '../../features/auth/providers/auth_provider.dart';
import 'notification_service.dart';

final notificationServiceProvider = Provider<NotificationService>((ref) {
  return NotificationService();
});

class NotificationPermissionListener extends ConsumerStatefulWidget {
  const NotificationPermissionListener({super.key, required this.child});

  final Widget child;

  @override
  ConsumerState<NotificationPermissionListener> createState() => _NotificationPermissionListenerState();
}

class _NotificationPermissionListenerState extends ConsumerState<NotificationPermissionListener> {
  bool _checking = false;
  bool _bootstrapChecked = false;

  Future<void> _syncIfAuthenticated() async {
    final auth = ref.read(authProvider);
    if (!auth.isAuthenticated || auth.isLoading) return;
    final service = ref.read(notificationServiceProvider);
    await service.initialize();
    if (await Permission.notification.isGranted || defaultTargetPlatform == TargetPlatform.iOS) {
      await service.syncToken(ref.read(apiClientProvider));
    }
  }

  Future<void> _maybeShowPrompt() async {
    if (_checking || !mounted) return;

    final auth = ref.read(authProvider);
    if (!auth.isAuthenticated || auth.isLoading) return;

    _checking = true;
    try {
      final service = ref.read(notificationServiceProvider);
      await service.initialize();
      if (!await service.shouldShowPrompt()) {
        await _syncIfAuthenticated();
        return;
      }

      final context = rootNavigatorKey.currentContext;
      if (context == null || !mounted) return;

      await showModalBottomSheet<void>(
        context: context,
        isScrollControlled: true,
        isDismissible: false,
        enableDrag: false,
        backgroundColor: Colors.transparent,
        builder: (ctx) => _NotificationPromptSheet(
          onEnable: () async {
            Navigator.of(ctx).pop();
            final granted = await service.requestPermission();
            if (granted) {
              await service.syncToken(ref.read(apiClientProvider));
            }
          },
          onLater: () async {
            await service.markPromptShown();
            if (ctx.mounted) Navigator.of(ctx).pop();
          },
        ),
      );
    } finally {
      _checking = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    ref.listen<AuthState>(authProvider, (previous, next) {
      if (previous?.isAuthenticated != true && next.isAuthenticated && !next.isLoading) {
        WidgetsBinding.instance.addPostFrameCallback((_) async {
          await _maybeShowPrompt();
          await _syncIfAuthenticated();
        });
      }
      if (previous?.isAuthenticated == true && !next.isAuthenticated) {
        ref.read(notificationServiceProvider).unregisterToken(ref.read(apiClientProvider));
      }
    });

    final auth = ref.watch(authProvider);
    if (!_bootstrapChecked && auth.isAuthenticated && !auth.isLoading) {
      _bootstrapChecked = true;
      WidgetsBinding.instance.addPostFrameCallback((_) async {
        await _maybeShowPrompt();
        await _syncIfAuthenticated();
      });
    }

    return widget.child;
  }
}

class _NotificationPromptSheet extends StatelessWidget {
  const _NotificationPromptSheet({
    required this.onEnable,
    required this.onLater,
  });

  final Future<void> Function() onEnable;
  final Future<void> Function() onLater;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(16, 0, 16, MediaQuery.of(context).viewInsets.bottom + 16),
      child: Container(
        padding: const EdgeInsets.fromLTRB(24, 28, 24, 24),
        decoration: BoxDecoration(
          color: MhColors.surface,
          borderRadius: BorderRadius.circular(MhRadii.xl),
          boxShadow: MhShadows.card,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 72,
              height: 72,
              decoration: BoxDecoration(
                gradient: MhDecorations.heroGradient,
                borderRadius: BorderRadius.circular(22),
                boxShadow: [
                  BoxShadow(
                    color: MhColors.primary.withValues(alpha: 0.25),
                    blurRadius: 20,
                    offset: const Offset(0, 8),
                  ),
                ],
              ),
              child: const Icon(Icons.notifications_active_rounded, color: Colors.white, size: 36),
            ),
            const SizedBox(height: 20),
            Text('فعال‌سازی اعلان‌ها', style: MhText.h1.copyWith(fontSize: 22)),
            const SizedBox(height: 10),
            Text(
              'با فعال‌سازی اعلان، از تأیید نوبت، درخواست‌های جدید و وضعیت رزرو مطلع می‌شوید.',
              textAlign: TextAlign.center,
              style: MhText.body.copyWith(height: 1.8),
            ),
            const SizedBox(height: 12),
            const Wrap(
              alignment: WrapAlignment.center,
              spacing: 8,
              runSpacing: 8,
              children: [
                _FeatureChip(icon: Icons.event_available_outlined, label: 'نوبت جدید'),
                _FeatureChip(icon: Icons.check_circle_outline, label: 'تأیید نوبت'),
                _FeatureChip(icon: Icons.storefront_outlined, label: 'کارگاه'),
              ],
            ),
            const SizedBox(height: 24),
            MhPrimaryButton(
              label: 'فعال‌سازی اعلان‌ها',
              icon: Icons.notifications_outlined,
              onPressed: () => onEnable(),
            ),
            const SizedBox(height: 10),
            MhSecondaryButton(
              label: 'بعداً',
              onPressed: () => onLater(),
            ),
          ],
        ),
      ),
    );
  }
}

class _FeatureChip extends StatelessWidget {
  const _FeatureChip({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: MhColors.primary.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: MhColors.primary.withValues(alpha: 0.12)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: MhColors.primary),
          const SizedBox(width: 4),
          Text(label, style: MhText.caption.copyWith(color: MhColors.primary, fontWeight: FontWeight.w700)),
        ],
      ),
    );
  }
}
