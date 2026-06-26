import 'package:flutter/material.dart';

import '../theme/mh_decorations.dart';
import '../theme/mh_theme.dart';
import '../widgets/mh_widgets.dart';
import '../../features/auth/models/auth_models.dart';

class MhAuthFeature {
  const MhAuthFeature({required this.icon, required this.label});

  final IconData icon;
  final String label;
}

class MhAuthLayout extends StatelessWidget {
  const MhAuthLayout({
    super.key,
    required this.heading,
    required this.subtitle,
    required this.child,
    this.flow,
    this.features = const [],
    this.onBack,
    this.footer,
    this.panelTitle,
    this.panelDescription,
  });

  final String heading;
  final String subtitle;
  final Widget child;
  final UserFlow? flow;
  final List<MhAuthFeature> features;
  final VoidCallback? onBack;
  final Widget? footer;
  final String? panelTitle;
  final String? panelDescription;

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;
    final showPanel = width >= 900;

    if (showPanel) {
      return Scaffold(
        body: Row(
          children: [
            Expanded(
              child: MhBrandPanel(
                flow: flow,
                title: panelTitle,
                description: panelDescription,
                features: features,
              ),
            ),
            Expanded(child: _buildFormArea(context, compactHeader: false)),
          ],
        ),
      );
    }

    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(gradient: MhDecorations.authBackdrop),
        child: SafeArea(
          child: _buildFormArea(context, compactHeader: true),
        ),
      ),
    );
  }

  Widget _buildFormArea(BuildContext context, {required bool compactHeader}) {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 20),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 460),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (compactHeader) ...[
                Row(
                  children: [
                    if (onBack != null)
                      IconButton(
                        onPressed: onBack,
                        icon: const Icon(Icons.arrow_forward_ios_rounded, size: 18),
                        style: IconButton.styleFrom(
                          backgroundColor: MhColors.surface,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                        ),
                      ),
                    const Spacer(),
                    const MhBrandMark(size: 42),
                    const SizedBox(width: 10),
                    Text('مکانیک همراه', style: MhText.h2.copyWith(fontSize: 16)),
                    const Spacer(),
                    const SizedBox(width: 48),
                  ],
                ),
                const SizedBox(height: 20),
              ],
              Container(
                padding: const EdgeInsets.fromLTRB(24, 24, 24, 28),
                decoration: MhDecorations.authCard(),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (!compactHeader && onBack != null)
                      Align(
                        alignment: Alignment.centerRight,
                        child: TextButton.icon(
                          onPressed: onBack,
                          icon: const Icon(Icons.arrow_forward, size: 18),
                          label: const Text('بازگشت'),
                        ),
                      ),
                    if (!compactHeader) ...[
                      const Center(child: MhBrandMark(size: 56)),
                      const SizedBox(height: 18),
                    ],
                    if (flow != null) ...[
                      MhTypeBadge(flow: flow!),
                      const SizedBox(height: 18),
                    ],
                    Text(heading, style: MhText.display.copyWith(fontSize: 26)),
                    const SizedBox(height: 8),
                    Text(subtitle, style: MhText.body),
                    const SizedBox(height: 26),
                    child,
                    if (footer != null) ...[
                      const SizedBox(height: 22),
                      footer!,
                    ],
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

class MhTypeBadge extends StatelessWidget {
  const MhTypeBadge({super.key, required this.flow});

  final UserFlow flow;

  @override
  Widget build(BuildContext context) {
    final isWorkshop = flow == UserFlow.workshop;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: isWorkshop ? const Color(0xFFFEF3C7) : const Color(0xFFDBEAFE),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: isWorkshop ? const Color(0xFFFDE68A) : const Color(0xFFBFDBFE)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            isWorkshop ? Icons.store_outlined : Icons.person_outline,
            size: 16,
            color: isWorkshop ? const Color(0xFFB45309) : MhColors.primary,
          ),
          const SizedBox(width: 6),
          Text(
            isWorkshop ? 'صاحب کسب‌وکار' : 'مشتری خودرو',
            style: TextStyle(
              fontWeight: FontWeight.w700,
              fontSize: 13,
              color: isWorkshop ? const Color(0xFFB45309) : MhColors.primary,
            ),
          ),
        ],
      ),
    );
  }
}

class MhFlowSwitch extends StatelessWidget {
  const MhFlowSwitch({
    super.key,
    required this.current,
    required this.onChanged,
  });

  final UserFlow current;
  final ValueChanged<UserFlow> onChanged;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: const Color(0xFFF1F5F9),
        borderRadius: BorderRadius.circular(MhRadii.md),
        border: Border.all(color: MhColors.border),
      ),
      child: Row(
        children: [
          Expanded(
            child: _FlowPill(
              label: 'مشتری',
              icon: Icons.person_outline,
              selected: current == UserFlow.customer,
              onTap: () => onChanged(UserFlow.customer),
            ),
          ),
          Expanded(
            child: _FlowPill(
              label: 'کسب‌وکار',
              icon: Icons.store_outlined,
              selected: current == UserFlow.workshop,
              onTap: () => onChanged(UserFlow.workshop),
            ),
          ),
        ],
      ),
    );
  }
}

class _FlowPill extends StatelessWidget {
  const _FlowPill({
    required this.label,
    required this.icon,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final IconData icon;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOutCubic,
        padding: const EdgeInsets.symmetric(vertical: 11),
        decoration: BoxDecoration(
          color: selected ? MhColors.surface : Colors.transparent,
          borderRadius: BorderRadius.circular(10),
          boxShadow: selected ? MhShadows.soft : null,
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icon, size: 16, color: selected ? MhColors.primary : MhColors.textLight),
            const SizedBox(width: 6),
            Text(
              label,
              style: TextStyle(
                fontWeight: FontWeight.w700,
                color: selected ? MhColors.dark : MhColors.textLight,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class MhBrandPanel extends StatelessWidget {
  const MhBrandPanel({
    this.flow,
    this.title,
    this.description,
    this.features = const [],
    this.compact = false,
  });

  final UserFlow? flow;
  final String? title;
  final String? description;
  final List<MhAuthFeature> features;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final isWorkshop = flow == UserFlow.workshop;
    final heading = title ??
        (isWorkshop ? 'مدیریت تعمیرگاه در جیب شما' : 'ابزارهای هوشمند نگهداری خودرو');
    final desc = description ??
        (isWorkshop
            ? 'مشتریان، خودروها، فاکتورها و یادآور سرویس — همه در یک پلتفرم موبایلی.'
            : 'تخمین قیمت، محاسبات سرویس و مقالات تخصصی برای مراقبت بهتر از خودرو.');

    return Stack(
      children: [
        Container(
          decoration: BoxDecoration(
            gradient: MhDecorations.brandGradient,
            borderRadius: compact ? BorderRadius.circular(MhRadii.xl) : null,
          ),
        ),
        Positioned.fill(
          child: CustomPaint(painter: MhGridPainter(lineColor: Colors.white.withValues(alpha: 0.04))),
        ),
        Positioned(top: -80, left: -60, child: MhGlowOrb(color: MhColors.primaryLight, size: 260)),
        Padding(
          padding: EdgeInsets.all(compact ? 24 : 48),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Row(
                children: [
                  MhBrandMark(size: 48, onDark: true),
                  SizedBox(width: 12),
                  Text(
                    'مکانیک همراه',
                    style: TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.w700),
                  ),
                ],
              ),
              SizedBox(height: compact ? 20 : 40),
              _AccentHeading(text: heading),
              const SizedBox(height: 12),
              Text(
                desc,
                style: TextStyle(
                  color: Colors.white.withValues(alpha: 0.86),
                  fontSize: compact ? 14 : 16,
                  height: 1.85,
                ),
              ),
              if (features.isNotEmpty) ...[
                SizedBox(height: compact ? 16 : 28),
                ...features.map(
                  (f) => Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: Row(
                      children: [
                        Container(
                          width: 38,
                          height: 38,
                          decoration: BoxDecoration(
                            color: Colors.white.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(11),
                            border: Border.all(color: Colors.white.withValues(alpha: 0.08)),
                          ),
                          child: Icon(f.icon, color: MhColors.accentLight, size: 18),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Text(
                            f.label,
                            style: TextStyle(color: Colors.white.withValues(alpha: 0.94), height: 1.55),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
              if (!compact) const Spacer(),
              if (!compact)
                Text(
                  '© مکانیک همراه — طراحی شده برای تعمیرکاران ایران',
                  style: TextStyle(color: Colors.white.withValues(alpha: 0.48), fontSize: 13),
                ),
            ],
          ),
        ),
      ],
    );
  }
}

class _AccentHeading extends StatelessWidget {
  const _AccentHeading({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    final parts = text.split(' ');
    if (parts.length < 2) {
      return Text(text, style: MhText.display.copyWith(color: Colors.white, fontSize: 30));
    }
    final last = parts.removeLast();
    return RichText(
      text: TextSpan(
        style: MhText.display.copyWith(color: Colors.white, fontSize: 30),
        children: [
          TextSpan(text: '${parts.join(' ')} '),
          TextSpan(text: last, style: const TextStyle(color: MhColors.accentLight)),
        ],
      ),
    );
  }
}

List<MhAuthFeature> featuresForFlow(UserFlow flow) {
  if (flow == UserFlow.workshop) {
    return const [
      MhAuthFeature(icon: Icons.people_outline, label: 'مدیریت مشتریان و خودروها'),
      MhAuthFeature(icon: Icons.notifications_outlined, label: 'یادآور سرویس خودکار'),
      MhAuthFeature(icon: Icons.show_chart, label: 'گزارش فروش روزانه'),
    ];
  }
  return const [
    MhAuthFeature(icon: Icons.calculate_outlined, label: 'تخمین قیمت سرویس'),
    MhAuthFeature(icon: Icons.oil_barrel_outlined, label: 'محاسبه تعویض روغن'),
    MhAuthFeature(icon: Icons.article_outlined, label: 'مقالات نگهداری خودرو'),
  ];
}
