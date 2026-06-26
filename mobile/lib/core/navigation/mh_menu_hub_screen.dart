import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../core/layout/mh_page_scaffold.dart';
import '../../../core/navigation/mh_nav_config.dart';
import '../../../core/theme/mh_decorations.dart';
import '../../../core/theme/mh_theme.dart';
import '../../../core/widgets/mh_widgets.dart';

class MhMenuHubScreen extends StatelessWidget {
  const MhMenuHubScreen({
    super.key,
    required this.title,
    required this.subtitle,
    required this.sections,
    this.heroTitle,
    this.heroSubtitle,
    this.heroIcon = Icons.apps_rounded,
    this.heroColor = MhColors.primary,
    this.onRefresh,
    this.showBrandLogo = false,
  });

  final String title;
  final String subtitle;
  final List<MhMenuSection> sections;
  final String? heroTitle;
  final String? heroSubtitle;
  final IconData heroIcon;
  final Color heroColor;
  final Future<void> Function()? onRefresh;
  final bool showBrandLogo;

  @override
  Widget build(BuildContext context) {
    return MhPageScaffold(
      title: title,
      subtitle: subtitle,
      onRefresh: onRefresh,
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 8, 20, 28),
        children: [
          if (heroTitle != null) ...[
            MhInternalHero(
              title: heroTitle!,
              subtitle: heroSubtitle ?? '',
              icon: heroIcon,
              accentColor: heroColor,
              showBrandLogo: showBrandLogo,
            ),
            const SizedBox(height: 22),
          ],
          ...sections.map((section) => _MenuSectionBlock(section: section)),
        ],
      ),
    );
  }
}

class _MenuSectionBlock extends StatelessWidget {
  const _MenuSectionBlock({required this.section});

  final MhMenuSection section;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 22),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          MhSectionTitle(title: section.title, icon: section.icon),
          const SizedBox(height: 12),
          ...section.items.map(
            (item) => Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: MhHubMenuTile(
                item: item,
                onTap: () {
                  if (item.route == '/blog') {
                    context.go(item.route);
                  } else {
                    context.push(item.route);
                  }
                },
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class MhHubMenuTile extends StatelessWidget {
  const MhHubMenuTile({
    super.key,
    required this.item,
    required this.onTap,
  });

  final MhMenuItem item;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(MhRadii.lg),
        child: Ink(
          decoration: MhDecorations.card(elevated: true),
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Container(
                width: 48,
                height: 48,
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topRight,
                    end: Alignment.bottomLeft,
                    colors: [
                      item.color.withValues(alpha: 0.22),
                      item.color.withValues(alpha: 0.06),
                    ],
                  ),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: item.color.withValues(alpha: 0.14)),
                ),
                child: Icon(item.icon, color: item.color, size: 24),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(item.title, style: MhText.h2.copyWith(fontSize: 15)),
                    const SizedBox(height: 3),
                    Text(item.subtitle, style: MhText.caption.copyWith(height: 1.4)),
                  ],
                ),
              ),
              if (item.badge != null) ...[
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: MhColors.danger,
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    item.badge!,
                    style: MhText.caption.copyWith(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 11),
                  ),
                ),
                const SizedBox(width: 6),
              ],
              Icon(Icons.chevron_left, color: MhColors.textLight.withValues(alpha: 0.8), size: 22),
            ],
          ),
        ),
      ),
    );
  }
}
