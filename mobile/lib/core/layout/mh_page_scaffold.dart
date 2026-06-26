import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../theme/mh_decorations.dart';
import '../theme/mh_theme.dart';
import '../widgets/mh_widgets.dart';

class MhPageScaffold extends StatelessWidget {
  const MhPageScaffold({
    super.key,
    required this.title,
    required this.body,
    this.subtitle,
    this.actions,
    this.showBack = false,
    this.floating = false,
    this.onRefresh,
    this.showBrand = true,
  });

  final String title;
  final String? subtitle;
  final Widget body;
  final List<Widget>? actions;
  final bool showBack;
  final bool floating;
  final Future<void> Function()? onRefresh;
  final bool showBrand;

  @override
  Widget build(BuildContext context) {
    final content = body;

    return Scaffold(
      backgroundColor: MhColors.background,
      extendBodyBehindAppBar: floating,
      appBar: MhAppHeader(
        title: title,
        subtitle: subtitle,
        actions: actions,
        showBack: showBack,
        showBrand: showBrand,
        transparent: floating,
      ),
      body: onRefresh == null
          ? content
          : RefreshIndicator(
              color: MhColors.primary,
              onRefresh: onRefresh!,
              child: content,
            ),
    );
  }
}

class MhAppHeader extends StatelessWidget implements PreferredSizeWidget {
  const MhAppHeader({
    super.key,
    required this.title,
    this.subtitle,
    this.actions,
    this.showBack = false,
    this.showBrand = true,
    this.transparent = false,
    this.centerTitle = false,
  });

  final String title;
  final String? subtitle;
  final List<Widget>? actions;
  final bool showBack;
  final bool showBrand;
  final bool transparent;
  final bool centerTitle;

  @override
  Size get preferredSize => Size.fromHeight(subtitle != null ? 72 : 62);

  @override
  Widget build(BuildContext context) {
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: transparent ? SystemUiOverlayStyle.light : SystemUiOverlayStyle.dark,
      child: Container(
        decoration: BoxDecoration(
          color: transparent ? Colors.transparent : MhColors.surface,
          boxShadow: transparent
              ? null
              : [
                  BoxShadow(
                    color: MhColors.dark.withValues(alpha: 0.04),
                    blurRadius: 16,
                    offset: const Offset(0, 4),
                  ),
                ],
        ),
        child: SafeArea(
          bottom: false,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (!transparent)
                Container(
                  height: 3,
                  decoration: const BoxDecoration(gradient: MhDecorations.heroGradient),
                ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 10),
                child: Row(
                  children: [
                    if (showBack) ...[
                      _HeaderIconButton(
                        icon: Icons.arrow_forward_ios_rounded,
                        onPressed: () => Navigator.of(context).maybePop(),
                      ),
                      const SizedBox(width: 10),
                    ],
                    if (showBrand && !showBack) ...[
                      const MhBrandMark(size: 40),
                      const SizedBox(width: 12),
                    ],
                    Expanded(
                      child: centerTitle
                          ? Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Text(title, style: MhText.h2.copyWith(fontSize: 16), textAlign: TextAlign.center),
                                if (subtitle != null) ...[
                                  const SizedBox(height: 2),
                                  Text(
                                    subtitle!,
                                    style: MhText.caption.copyWith(fontSize: 11),
                                    textAlign: TextAlign.center,
                                  ),
                                ],
                              ],
                            )
                          : Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  title,
                                  style: MhText.h2.copyWith(fontSize: 17, letterSpacing: -0.2),
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                ),
                                if (subtitle != null) ...[
                                  const SizedBox(height: 2),
                                  Text(
                                    subtitle!,
                                    style: MhText.caption.copyWith(fontSize: 12),
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ],
                              ],
                            ),
                    ),
                    if (actions != null) ...actions!,
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _HeaderIconButton extends StatelessWidget {
  const _HeaderIconButton({required this.icon, required this.onPressed});

  final IconData icon;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: MhColors.background,
      borderRadius: BorderRadius.circular(12),
      child: InkWell(
        onTap: onPressed,
        borderRadius: BorderRadius.circular(12),
        child: Container(
          width: 40,
          height: 40,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: MhColors.border),
          ),
          child: Icon(icon, size: 18, color: MhColors.dark),
        ),
      ),
    );
  }
}

class MhToolPageScaffold extends StatelessWidget {
  const MhToolPageScaffold({
    super.key,
    required this.title,
    required this.subtitle,
    required this.child,
    this.accentColor = MhColors.primary,
    this.icon = Icons.build_circle_outlined,
  });

  final String title;
  final String subtitle;
  final Widget child;
  final Color accentColor;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: MhColors.background,
      appBar: MhAppHeader(
        title: title,
        subtitle: subtitle,
        showBack: true,
        showBrand: false,
        centerTitle: true,
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
        children: [
          MhInternalHero(
            title: title,
            subtitle: subtitle,
            icon: icon,
            accentColor: accentColor,
          ),
          const SizedBox(height: 18),
          Container(
            padding: const EdgeInsets.all(20),
            decoration: MhDecorations.card(elevated: true),
            child: child,
          ),
        ],
      ),
    );
  }
}
