import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:persian_datetime_picker/persian_datetime_picker.dart';
import 'package:shamsi_date/shamsi_date.dart';

import '../theme/mh_decorations.dart';
import '../theme/mh_theme.dart';
import '../utils/jalali_date.dart';

const String kMhAppLogoAsset = 'assets/logo/mh-app-icon.png';

class MhBrandMark extends StatelessWidget {
  const MhBrandMark({super.key, this.size = 40, this.onDark = false});

  final double size;
  final bool onDark;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(size * 0.22),
        boxShadow: onDark
            ? [
                BoxShadow(
                  color: Colors.black.withValues(alpha: 0.18),
                  blurRadius: 16,
                  offset: const Offset(0, 8),
                ),
              ]
            : MhShadows.soft,
      ),
      clipBehavior: Clip.antiAlias,
      child: Image.asset(
        kMhAppLogoAsset,
        width: size,
        height: size,
        fit: BoxFit.cover,
        errorBuilder: (_, __, ___) => Container(
          color: MhColors.primary,
          child: Icon(Icons.build_rounded, color: Colors.white, size: size * 0.5),
        ),
      ),
    );
  }
}

class MhTextField extends StatelessWidget {
  const MhTextField({
    super.key,
    required this.controller,
    required this.label,
    this.hint,
    this.keyboardType,
    this.inputFormatters,
    this.textDirection,
    this.validator,
    this.prefixIcon,
    this.suffix,
    this.maxLines = 1,
  });

  final TextEditingController controller;
  final String label;
  final String? hint;
  final TextInputType? keyboardType;
  final List<TextInputFormatter>? inputFormatters;
  final TextDirection? textDirection;
  final String? Function(String?)? validator;
  final IconData? prefixIcon;
  final Widget? suffix;
  final int maxLines;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: MhText.label),
        const SizedBox(height: 8),
        TextFormField(
          controller: controller,
          keyboardType: keyboardType,
          inputFormatters: inputFormatters,
          textDirection: textDirection,
          validator: validator,
          maxLines: maxLines,
          style: const TextStyle(fontWeight: FontWeight.w600, color: MhColors.dark),
          decoration: InputDecoration(
            hintText: hint,
            prefixIcon: prefixIcon != null
                ? Icon(prefixIcon, color: MhColors.textLight, size: 20)
                : null,
            suffixIcon: suffix,
          ),
        ),
      ],
    );
  }
}

class MhJalaliDateField extends StatelessWidget {
  const MhJalaliDateField({
    super.key,
    required this.controller,
    required this.label,
    this.hint,
    this.validator,
  });

  final TextEditingController controller;
  final String label;
  final String? hint;
  final String? Function(String?)? validator;

  Future<void> _pickDate(BuildContext context) async {
    final picked = await showPersianDatePicker(
      context: context,
      initialDate: Jalali.now(),
      firstDate: Jalali.now(),
      lastDate: Jalali.now().addYears(2),
    );
    if (picked == null) return;
    controller.text = '${picked.year}/${picked.month.toString().padLeft(2, '0')}/${picked.day.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: MhText.label),
        const SizedBox(height: 8),
        TextFormField(
          controller: controller,
          readOnly: true,
          onTap: () => _pickDate(context),
          validator: validator,
          textDirection: TextDirection.ltr,
          style: const TextStyle(fontWeight: FontWeight.w600, color: MhColors.dark),
          decoration: InputDecoration(
            hintText: hint ?? jalaliToday(),
            suffixIcon: IconButton(
              onPressed: () => _pickDate(context),
              icon: const Icon(Icons.calendar_month_outlined, color: MhColors.textLight, size: 20),
            ),
          ),
        ),
      ],
    );
  }
}

class MhPrimaryButton extends StatelessWidget {
  const MhPrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.loading = false,
    this.icon,
    this.gradient = true,
    this.compact = false,
    this.expand = true,
  });

  final String label;
  final VoidCallback? onPressed;
  final bool loading;
  final IconData? icon;
  final bool gradient;
  final bool compact;
  final bool expand;

  @override
  Widget build(BuildContext context) {
    final disabled = onPressed == null || loading;
    final height = compact ? 46.0 : 54.0;
    final radius = compact ? MhRadii.md : MhRadii.lg;

    final child = loading
        ? SizedBox(
            width: 22,
            height: 22,
            child: CircularProgressIndicator(strokeWidth: 2.2, color: Colors.white.withValues(alpha: 0.95)),
          )
        : Row(
            mainAxisSize: expand ? MainAxisSize.max : MainAxisSize.min,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              if (icon != null) ...[
                Container(
                  width: compact ? 28 : 32,
                  height: compact ? 28 : 32,
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.18),
                    borderRadius: BorderRadius.circular(compact ? 8 : 10),
                  ),
                  child: Icon(icon, size: compact ? 16 : 18, color: Colors.white),
                ),
                SizedBox(width: compact ? 8 : 10),
              ],
              Text(
                label,
                style: TextStyle(
                  fontFamily: MhFonts.family,
                  fontWeight: FontWeight.w800,
                  fontSize: compact ? 14 : 15,
                  letterSpacing: -0.2,
                  color: disabled ? Colors.white.withValues(alpha: 0.85) : Colors.white,
                ),
              ),
            ],
          );

    final button = Material(
      color: Colors.transparent,
      borderRadius: BorderRadius.circular(radius),
      child: InkWell(
        onTap: disabled ? null : onPressed,
        borderRadius: BorderRadius.circular(radius),
        child: Ink(
          height: height,
          decoration: BoxDecoration(
            gradient: !gradient || disabled
                ? null
                : const LinearGradient(
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                    colors: [Color(0xFF3B82F6), MhColors.primary, MhColors.primaryDark],
                  ),
            color: !gradient ? MhColors.primary : (disabled ? MhColors.textLight : null),
            borderRadius: BorderRadius.circular(radius),
            boxShadow: disabled
                ? null
                : [
                    BoxShadow(
                      color: MhColors.primary.withValues(alpha: 0.32),
                      blurRadius: compact ? 14 : 20,
                      offset: Offset(0, compact ? 6 : 8),
                    ),
                  ],
          ),
          child: Center(child: child),
        ),
      ),
    );

    return expand ? SizedBox(width: double.infinity, child: button) : button;
  }
}

class MhSecondaryButton extends StatelessWidget {
  const MhSecondaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.compact = false,
    this.expand = true,
  });

  final String label;
  final VoidCallback? onPressed;
  final IconData? icon;
  final bool compact;
  final bool expand;

  @override
  Widget build(BuildContext context) {
    final height = compact ? 46.0 : 54.0;
    final radius = compact ? MhRadii.md : MhRadii.lg;

    final button = Material(
      color: MhColors.surface,
      borderRadius: BorderRadius.circular(radius),
      child: InkWell(
        onTap: onPressed,
        borderRadius: BorderRadius.circular(radius),
        child: Ink(
          height: height,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(radius),
            border: Border.all(color: MhColors.primary.withValues(alpha: 0.18)),
            boxShadow: MhShadows.soft,
          ),
          child: Row(
            mainAxisSize: expand ? MainAxisSize.max : MainAxisSize.min,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              if (icon != null) ...[
                Container(
                  width: compact ? 28 : 32,
                  height: compact ? 28 : 32,
                  decoration: BoxDecoration(
                    color: MhColors.primary.withValues(alpha: 0.08),
                    borderRadius: BorderRadius.circular(compact ? 8 : 10),
                  ),
                  child: Icon(icon, size: compact ? 16 : 18, color: MhColors.primary),
                ),
                SizedBox(width: compact ? 8 : 10),
              ],
              Text(
                label,
                style: MhText.label.copyWith(
                  color: MhColors.primary,
                  fontWeight: FontWeight.w800,
                  fontSize: compact ? 14 : 15,
                ),
              ),
            ],
          ),
        ),
      ),
    );

    return expand ? SizedBox(width: double.infinity, child: button) : button;
  }
}

class MhErrorBanner extends StatelessWidget {
  const MhErrorBanner({super.key, required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFFFEF2F2),
        borderRadius: BorderRadius.circular(MhRadii.md),
        border: Border.all(color: const Color(0xFFFECACA)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 32,
            height: 32,
            decoration: BoxDecoration(
              color: MhColors.danger.withValues(alpha: 0.12),
              borderRadius: BorderRadius.circular(10),
            ),
            child: const Icon(Icons.error_outline, color: MhColors.danger, size: 18),
          ),
          const SizedBox(width: 10),
          Expanded(child: Text(message, style: const TextStyle(color: MhColors.danger, height: 1.6))),
        ],
      ),
    );
  }
}

class MhSearchField extends StatelessWidget {
  const MhSearchField({
    super.key,
    required this.hint,
    required this.onChanged,
  });

  final String hint;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: MhDecorations.searchField(),
      child: TextField(
        onChanged: onChanged,
        style: MhText.body.copyWith(fontSize: 14, fontWeight: FontWeight.w600, color: MhColors.dark),
        decoration: InputDecoration(
          hintText: hint,
          hintStyle: MhText.caption,
          prefixIcon: Container(
            width: 44,
            alignment: Alignment.center,
            child: const Icon(Icons.search_rounded, color: MhColors.primary, size: 22),
          ),
          border: InputBorder.none,
          enabledBorder: InputBorder.none,
          focusedBorder: InputBorder.none,
          contentPadding: const EdgeInsets.symmetric(vertical: 14),
        ),
      ),
    );
  }
}

class MhInternalHero extends StatelessWidget {
  const MhInternalHero({
    super.key,
    required this.title,
    required this.subtitle,
    this.chips = const [],
    this.icon = Icons.auto_awesome,
    this.accentColor = MhColors.primary,
    this.showBrandLogo = false,
  });

  final String title;
  final String subtitle;
  final List<String> chips;
  final IconData icon;
  final Color accentColor;
  final bool showBrandLogo;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(22),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topRight,
          end: Alignment.bottomLeft,
          colors: [accentColor, Color.lerp(accentColor, MhColors.primaryLight, 0.45)!],
        ),
        borderRadius: BorderRadius.circular(MhRadii.xl),
        boxShadow: [
          BoxShadow(
            color: accentColor.withValues(alpha: 0.28),
            blurRadius: 24,
            offset: const Offset(0, 12),
          ),
        ],
      ),
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Positioned.fill(
            child: ClipRRect(
              borderRadius: BorderRadius.circular(MhRadii.xl),
              child: CustomPaint(painter: MhGridPainter(lineColor: Colors.white.withValues(alpha: 0.06))),
            ),
          ),
          Positioned(
            top: -30,
            left: -20,
            child: MhGlowOrb(color: Colors.white, size: 140),
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (showBrandLogo)
                const MhBrandMark(size: 46, onDark: true)
              else
                Container(
                  width: 46,
                  height: 46,
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.18),
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: Icon(icon, color: Colors.white),
                ),
              const SizedBox(height: 16),
              Text(title, style: MhText.h1.copyWith(color: Colors.white)),
              const SizedBox(height: 8),
              Text(subtitle, style: MhText.body.copyWith(color: Colors.white.withValues(alpha: 0.92))),
              if (chips.isNotEmpty) ...[
                const SizedBox(height: 14),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: chips
                      .map(
                        (c) => Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                          decoration: BoxDecoration(
                            color: Colors.white.withValues(alpha: 0.16),
                            borderRadius: BorderRadius.circular(999),
                            border: Border.all(color: Colors.white.withValues(alpha: 0.18)),
                          ),
                          child: Text(c, style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w600)),
                        ),
                      )
                      .toList(),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}

class MhPageHero extends StatelessWidget {
  const MhPageHero({
    super.key,
    required this.title,
    required this.subtitle,
    this.chips = const [],
  });

  final String title;
  final String subtitle;
  final List<String> chips;

  @override
  Widget build(BuildContext context) {
    return MhInternalHero(title: title, subtitle: subtitle, chips: chips);
  }
}

class MhStatCard extends StatelessWidget {
  const MhStatCard({
    super.key,
    required this.label,
    required this.value,
    required this.icon,
    required this.color,
    this.compact = false,
  });

  final String label;
  final String value;
  final IconData icon;
  final Color color;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: EdgeInsets.all(compact ? 14 : 18),
      decoration: MhDecorations.card(elevated: true),
      child: Row(
        children: [
          Container(
            width: compact ? 42 : 48,
            height: compact ? 42 : 48,
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topRight,
                end: Alignment.bottomLeft,
                colors: [color.withValues(alpha: 0.22), color.withValues(alpha: 0.08)],
              ),
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: color.withValues(alpha: 0.15)),
            ),
            child: Icon(icon, color: color, size: compact ? 20 : 22),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  value,
                  style: MhText.h1.copyWith(fontSize: compact ? 18 : 22),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                Text(label, style: MhText.caption),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class MhStatGrid extends StatelessWidget {
  const MhStatGrid({super.key, required this.items});

  final List<({String label, String value, IconData icon, Color color})> items;

  @override
  Widget build(BuildContext context) {
    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 2,
        mainAxisSpacing: 10,
        crossAxisSpacing: 10,
        childAspectRatio: 1.55,
      ),
      itemCount: items.length,
      itemBuilder: (context, index) {
        final item = items[index];
        return MhStatCard(
          label: item.label,
          value: item.value,
          icon: item.icon,
          color: item.color,
          compact: true,
        );
      },
    );
  }
}

class MhToolCard extends StatelessWidget {
  const MhToolCard({
    super.key,
    required this.title,
    required this.description,
    required this.color,
    required this.icon,
    required this.onTap,
    this.status = 'live',
  });

  final String title;
  final String description;
  final Color color;
  final IconData icon;
  final VoidCallback onTap;
  final String status;

  @override
  Widget build(BuildContext context) {
    final isSoon = status == 'coming_soon';
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: isSoon ? null : onTap,
        borderRadius: BorderRadius.circular(MhRadii.lg),
        child: Ink(
          decoration: MhDecorations.card(elevated: !isSoon),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Container(
                height: 4,
                decoration: BoxDecoration(
                  gradient: LinearGradient(colors: [color, color.withValues(alpha: 0.45)]),
                  borderRadius: const BorderRadius.vertical(top: Radius.circular(MhRadii.lg)),
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(14, 12, 14, 14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Container(
                          width: 46,
                          height: 46,
                          decoration: BoxDecoration(
                            gradient: LinearGradient(
                              begin: Alignment.topRight,
                              end: Alignment.bottomLeft,
                              colors: [color.withValues(alpha: 0.22), color.withValues(alpha: 0.06)],
                            ),
                            borderRadius: BorderRadius.circular(14),
                            border: Border.all(color: color.withValues(alpha: 0.12)),
                          ),
                          child: Icon(icon, color: color, size: 22),
                        ),
                        const Spacer(),
                        _StatusPill(live: !isSoon),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Text(title, style: MhText.h2.copyWith(fontSize: 15), maxLines: 2, overflow: TextOverflow.ellipsis),
                    const SizedBox(height: 6),
                    Text(
                      description,
                      style: MhText.caption.copyWith(height: 1.55),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                    const SizedBox(height: 12),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      decoration: BoxDecoration(
                        color: isSoon ? MhColors.background : color.withValues(alpha: 0.08),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            isSoon ? 'به‌زودی' : 'باز کردن',
                            style: TextStyle(
                              color: isSoon ? MhColors.textLight : color,
                              fontWeight: FontWeight.w800,
                              fontSize: 12,
                            ),
                          ),
                          Icon(Icons.chevron_left, size: 16, color: isSoon ? MhColors.textLight : color),
                        ],
                      ),
                    ),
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

class _StatusPill extends StatelessWidget {
  const _StatusPill({required this.live});

  final bool live;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: live ? const Color(0xFFDCFCE7) : const Color(0xFFF1F5F9),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        live ? 'فعال' : 'به‌زودی',
        style: TextStyle(
          fontSize: 11,
          fontWeight: FontWeight.w700,
          color: live ? const Color(0xFF15803D) : MhColors.textLight,
        ),
      ),
    );
  }
}

class MhResultCard extends StatelessWidget {
  const MhResultCard({super.key, required this.title, required this.rows});

  final String title;
  final List<MapEntry<String, String>> rows;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [const Color(0xFFF0FDF4), const Color(0xFFECFDF5).withValues(alpha: 0.5)],
        ),
        borderRadius: BorderRadius.circular(MhRadii.lg),
        border: Border.all(color: const Color(0xFFBBF7D0)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.check_circle_outline, color: Color(0xFF166534), size: 20),
              const SizedBox(width: 8),
              Text(title, style: const TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF166534))),
            ],
          ),
          const SizedBox(height: 14),
          ...rows.map(
            (row) => Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(row.key, style: MhText.body.copyWith(fontSize: 14)),
                  Text(row.value, style: MhText.h2.copyWith(fontSize: 15)),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class MhSectionTitle extends StatelessWidget {
  const MhSectionTitle({super.key, required this.title, this.icon, this.count});

  final String title;
  final IconData? icon;
  final int? count;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 4,
          height: 24,
          decoration: BoxDecoration(
            gradient: MhDecorations.heroGradient,
            borderRadius: BorderRadius.circular(999),
          ),
        ),
        const SizedBox(width: 10),
        if (icon != null)
          Container(
            width: 34,
            height: 34,
            decoration: BoxDecoration(
              color: MhColors.primary.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: MhColors.primary.withValues(alpha: 0.08)),
            ),
            child: Icon(icon, size: 17, color: MhColors.primary),
          ),
        if (icon != null) const SizedBox(width: 8),
        Expanded(child: Text(title, style: MhText.h2.copyWith(fontSize: 17))),
        if (count != null)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
              color: MhColors.primary.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(999),
            ),
            child: Text(
              '$count',
              style: MhText.caption.copyWith(color: MhColors.primary, fontWeight: FontWeight.w800),
            ),
          ),
      ],
    );
  }
}

class MhEmptyState extends StatelessWidget {
  const MhEmptyState({super.key, required this.message, this.icon = Icons.inbox_outlined});

  final String message;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
          decoration: MhDecorations.card(),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 76,
                height: 76,
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: [MhColors.primary.withValues(alpha: 0.14), MhColors.primary.withValues(alpha: 0.05)],
                  ),
                  borderRadius: BorderRadius.circular(22),
                  border: Border.all(color: MhColors.primary.withValues(alpha: 0.1)),
                ),
                child: Icon(icon, color: MhColors.primary, size: 34),
              ),
              const SizedBox(height: 16),
              Text(message, textAlign: TextAlign.center, style: MhText.body),
            ],
          ),
        ),
      ),
    );
  }
}

class MhBadge extends StatelessWidget {
  const MhBadge({super.key, required this.label, required this.icon, required this.color});

  final String label;
  final IconData icon;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: color.withValues(alpha: 0.15)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: color),
          const SizedBox(width: 4),
          Text(label, style: TextStyle(fontFamily: MhFonts.family, color: color, fontWeight: FontWeight.w700, fontSize: 12)),
        ],
      ),
    );
  }
}

class MhActionTile extends StatelessWidget {
  const MhActionTile({
    super.key,
    required this.icon,
    required this.title,
    required this.onTap,
    this.subtitle,
    this.color = MhColors.primary,
    this.disabled = false,
  });

  final IconData icon;
  final String title;
  final String? subtitle;
  final VoidCallback? onTap;
  final Color color;
  final bool disabled;

  @override
  Widget build(BuildContext context) {
    final tone = disabled ? MhColors.textLight : color;
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: disabled ? null : onTap,
        borderRadius: BorderRadius.circular(MhRadii.lg),
        child: Ink(
          decoration: MhDecorations.card(elevated: !disabled),
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: [tone.withValues(alpha: 0.18), tone.withValues(alpha: 0.06)],
                  ),
                  borderRadius: BorderRadius.circular(13),
                ),
                child: Icon(icon, color: tone, size: 22),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: MhText.h2.copyWith(fontSize: 15, color: disabled ? MhColors.textLight : MhColors.dark)),
                    if (subtitle != null) ...[
                      const SizedBox(height: 2),
                      Text(subtitle!, style: MhText.caption),
                    ],
                  ],
                ),
              ),
              Icon(Icons.chevron_left, color: disabled ? MhColors.border : MhColors.textLight, size: 20),
            ],
          ),
        ),
      ),
    );
  }
}

class MhQuickLinkCard extends StatelessWidget {
  const MhQuickLinkCard({
    super.key,
    required this.icon,
    required this.title,
    required this.onTap,
    this.disabled = false,
  });

  final IconData icon;
  final String title;
  final VoidCallback? onTap;
  final bool disabled;

  @override
  Widget build(BuildContext context) {
    final tone = disabled ? MhColors.textLight : MhColors.primary;
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: disabled ? null : onTap,
        borderRadius: BorderRadius.circular(MhRadii.lg),
        child: Ink(
          decoration: MhDecorations.card(elevated: !disabled),
          padding: const EdgeInsets.all(12),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Container(
                width: 42,
                height: 42,
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: [tone.withValues(alpha: 0.16), tone.withValues(alpha: 0.06)],
                  ),
                  borderRadius: BorderRadius.circular(13),
                ),
                child: Icon(icon, color: tone, size: 22),
              ),
              const SizedBox(height: 8),
              Text(
                title,
                textAlign: TextAlign.center,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: MhText.caption.copyWith(
                  fontWeight: FontWeight.w700,
                  color: disabled ? MhColors.textLight : MhColors.dark,
                  height: 1.35,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class MhInfoTile extends StatelessWidget {
  const MhInfoTile({super.key, required this.icon, required this.label, required this.value});

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: MhDecorations.card(elevated: true),
      child: Row(
        children: [
          Container(
            width: 42,
            height: 42,
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: [MhColors.primary.withValues(alpha: 0.14), MhColors.primary.withValues(alpha: 0.05)],
              ),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(icon, color: MhColors.primary, size: 20),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: MhText.caption),
                const SizedBox(height: 2),
                Text(value, style: MhText.h2.copyWith(fontSize: 15)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

IconData toolIconFor(String icon) {
  switch (icon) {
    case 'oil':
      return Icons.oil_barrel_outlined;
    case 'gauge':
      return Icons.speed_outlined;
    case 'fuel':
      return Icons.local_gas_station_outlined;
    case 'checklist':
      return Icons.checklist_rtl;
    case 'bell':
      return Icons.notifications_outlined;
    case 'search':
      return Icons.search;
    case 'convert':
      return Icons.swap_horiz_rounded;
    case 'markup':
      return Icons.sell_outlined;
    case 'invoice':
      return Icons.receipt_long_outlined;
    case 'torque':
      return Icons.build_circle_outlined;
    case 'obd':
      return Icons.memory_outlined;
    case 'battery':
      return Icons.battery_charging_full_outlined;
    case 'warning':
      return Icons.warning_amber_rounded;
    case 'tools':
      return Icons.handyman_outlined;
    case 'book':
      return Icons.menu_book_outlined;
    case 'store':
      return Icons.storefront_outlined;
    case 'clipboard':
      return Icons.fact_check_outlined;
    case 'wrench':
      return Icons.build_outlined;
    case 'map':
      return Icons.map_outlined;
    default:
      return Icons.calculate_outlined;
  }
}

Color toolColorFor(String color) {
  switch (color) {
    case 'amber':
      return MhColors.accent;
    case 'teal':
      return MhColors.teal;
    case 'green':
      return MhColors.success;
    case 'purple':
      return MhColors.purple;
    case 'rose':
      return const Color(0xFFF43F5E);
    case 'slate':
      return const Color(0xFF64748B);
    case 'orange':
      return const Color(0xFFF97316);
    case 'cyan':
      return const Color(0xFF06B6D4);
    case 'red':
      return const Color(0xFFEF4444);
    case 'indigo':
      return const Color(0xFF6366F1);
    case 'blue':
      return MhColors.primary;
    default:
      return MhColors.primary;
  }
}

String formatPrice(int value) {
  final s = value.toString();
  final buffer = StringBuffer();
  for (var i = 0; i < s.length; i++) {
    if (i > 0 && (s.length - i) % 3 == 0) buffer.write(',');
    buffer.write(s[i]);
  }
  return '${buffer.toString()} تومان';
}
