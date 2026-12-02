import 'dart:math' as math;
// 与其它 screen/widget 同口径：material 弃用 info 属环境噪声，不抬高基线。
// ignore_for_file: deprecated_member_use
import 'package:flutter/material.dart';

/// Original, lightweight illustration used on the sign-in screen.
class FlightIllustration extends StatelessWidget {
  const FlightIllustration({super.key});

  @override
  Widget build(BuildContext context) => const SizedBox(
        height: 150,
        child: CustomPaint(painter: _FlightPainter(), child: SizedBox.expand()),
      );
}

class _FlightPainter extends CustomPainter {
  const _FlightPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final sky = Paint()..color = const Color(0xFFD9EEF5);
    final cloud = Paint()..color = const Color(0xFFFFFDF4);
    canvas.drawRRect(RRect.fromRectAndRadius(Offset.zero & size, const Radius.circular(24)), sky);
    for (final cloudData in [(0.13, 0.65, 22.0), (0.79, 0.3, 18.0), (0.82, 0.72, 25.0)]) {
      final x = size.width * cloudData.$1;
      final y = size.height * cloudData.$2;
      canvas.drawCircle(Offset(x, y), cloudData.$3, cloud);
      canvas.drawCircle(Offset(x + cloudData.$3, y + 4), cloudData.$3 * .7, cloud);
    }
    canvas.save();
    canvas.translate(size.width * .5, size.height * .48);
    canvas.rotate(-math.pi / 9);
    final plane = Path()
      ..moveTo(0, -54)..quadraticBezierTo(12, -52, 13, -25)
      ..lineTo(14, -10)..lineTo(55, 12)..lineTo(55, 24)
      ..lineTo(14, 13)..lineTo(12, 35)..lineTo(25, 44)
      ..lineTo(25, 51)..lineTo(0, 45)..lineTo(-25, 51)
      ..lineTo(-25, 44)..lineTo(-12, 35)..lineTo(-14, 13)
      ..lineTo(-55, 24)..lineTo(-55, 12)..lineTo(-14, -10)
      ..lineTo(-13, -25)..quadraticBezierTo(-12, -52, 0, -54)..close();
    canvas.drawPath(plane, Paint()..color = const Color(0xFF216C94));
    canvas.drawOval(const Rect.fromLTWH(-5, -34, 10, 20), Paint()..color = const Color(0xFFFFD671));
    canvas.drawCircle(const Offset(0, 10), 5, Paint()..color = const Color(0xFFFFD671));
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
