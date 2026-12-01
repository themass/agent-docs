/// 匹配等待：雷达扫描线（棋盘缩略图上转圈）。§6.4。
library;

import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme.dart';

class RadarSweep extends StatefulWidget {
  const RadarSweep({super.key, this.size = 96});
  final double size;

  @override
  State<RadarSweep> createState() => _RadarSweepState();
}

class _RadarSweepState extends State<RadarSweep> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(vsync: this, duration: const Duration(seconds: 2))..repeat();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => SizedBox(
        width: widget.size,
        height: widget.size,
        child: CustomPaint(painter: _SweepPainter(_c.value), child: const SizedBox.expand()),
      );
}

class _SweepPainter extends CustomPainter {
  _SweepPainter(this.t);
  final double t; // 0..1

  @override
  void paint(Canvas canvas, Size size) {
    final c = Offset(size.width / 2, size.height / 2);
    final r = math.min(size.width, size.height) / 2;
    final rings = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1
      ..color = pdStroke;
    for (final f in [1.0, 0.66, 0.33]) {
      canvas.drawCircle(c, r * f, rings);
    }
    // 扫描扇形：从 -90° 起转 60° 渐隐尾
    final angle = -math.pi / 2 + t * 2 * math.pi;
    final sweep = Paint()
      ..shader = SweepGradient(
        startAngle: angle - 0.9,
        endAngle: angle,
        colors: [pdAccent.withValues(alpha: 0), pdAccent.withValues(alpha: 0.45)],
        transform: GradientRotation(angle),
      ).createShader(Offset.zero & size);
    canvas.drawArc(Rect.fromCircle(center: c, radius: r), angle - 0.9, 0.9, true, sweep);
    final spoke = Paint()
      ..strokeWidth = 1.5
      ..color = pdAccent;
    canvas.drawLine(c, c + Offset(math.cos(angle), math.sin(angle)) * r, spoke);
  }

  @override
  bool shouldRepaint(_SweepPainter old) => old.t != t;
}
