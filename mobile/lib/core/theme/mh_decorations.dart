import 'package:flutter/material.dart';

import 'mh_theme.dart';

class MhDecorations {
  static const brandGradient = LinearGradient(
    begin: Alignment.topRight,
    end: Alignment.bottomLeft,
    colors: [Color(0xFF0F172A), Color(0xFF1E3A8A), MhColors.primary],
  );

  static const heroGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [MhColors.primary, Color(0xFF3B82F6)],
  );

  static const authBackdrop = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [Color(0xFFEFF6FF), MhColors.background, MhColors.background],
  );

  static BoxDecoration card({Color? color, bool elevated = false}) => BoxDecoration(
        color: color ?? MhColors.surface,
        borderRadius: BorderRadius.circular(MhRadii.lg),
        border: Border.all(color: MhColors.border),
        boxShadow: elevated ? MhShadows.card : MhShadows.soft,
      );

  static BoxDecoration authCard() => BoxDecoration(
        color: MhColors.surface,
        borderRadius: BorderRadius.circular(MhRadii.xl),
        border: Border.all(color: MhColors.border.withValues(alpha: 0.8)),
        boxShadow: MhShadows.card,
      );

  static BoxDecoration searchField() => BoxDecoration(
        color: MhColors.surface,
        borderRadius: BorderRadius.circular(MhRadii.lg),
        border: Border.all(color: MhColors.border),
        boxShadow: MhShadows.soft,
      );

  static BoxDecoration accentTopCard(Color accent, {bool elevated = true}) => BoxDecoration(
        color: MhColors.surface,
        borderRadius: BorderRadius.circular(MhRadii.lg),
        border: Border.all(color: MhColors.border),
        boxShadow: elevated ? MhShadows.card : MhShadows.soft,
      );
}

class MhGridPainter extends CustomPainter {
  MhGridPainter({this.lineColor = const Color(0x0FFFFFFF), this.step = 48});

  final Color lineColor;
  final double step;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = lineColor
      ..strokeWidth = 1;
    for (var x = 0.0; x < size.width; x += step) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), paint);
    }
    for (var y = 0.0; y < size.height; y += step) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), paint);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class MhGlowOrb extends StatelessWidget {
  const MhGlowOrb({super.key, this.color = MhColors.primaryLight, this.size = 280});

  final Color color;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        gradient: RadialGradient(
          colors: [color.withValues(alpha: 0.28), color.withValues(alpha: 0)],
        ),
      ),
    );
  }
}
