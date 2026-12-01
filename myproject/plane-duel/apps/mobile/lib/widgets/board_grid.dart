/// 棋盘布局 + 手势 + 状态渲染（Task 27）。海面渐变/网格由本文件的 painter 画，
/// 命中/击沉/未中的双编码 marks（色+形状）也在这里；Task 28 的 BoardPainter 会把
/// 粒子与涟漪叠在之上（fx/particles）。
library;

import 'package:flutter/material.dart';

import '../rules/types.dart';
import '../theme.dart';

/// shot 结果 → 编码：miss=冷灰点、body=亮青环、head=珊瑚叉（色+形双编码）。
class ShotMark {
  const ShotMark({required this.row, required this.col, required this.result});
  final int row;
  final int col;
  final String result; // 'miss' | 'body' | 'head'
}

class BoardGrid extends StatelessWidget {
  const BoardGrid({
    super.key,
    required this.boardSize,
    this.onTapCell,
    this.highlight,
    this.planes = const <Map<String, Object?>>[],
    this.shots = const <Map<String, Object?>>[],
    this.painter,
  });

  final int boardSize;
  final void Function(Cell cell)? onTapCell;
  /// 点选待开炮格的高亮
  final Cell? highlight;
  /// 本机/对手已摆飞机（head 格；机身格 Task 28 起由 cellsOfPlane 展开）
  final List<Map<String, Object?>> planes;
  /// 射击结果 {row, col, result}
  final List<Map<String, Object?>> shots;
  /// 覆盖绘制器（Task 28 粒子层）
  final CustomPainter? painter;

  @override
  Widget build(BuildContext context) => AspectRatio(
        aspectRatio: 1,
        child: LayoutBuilder(builder: (context, box) {
          final cell = box.maxWidth / boardSize;
          final tap = onTapCell;
          return GestureDetector(
            behavior: HitTestBehavior.opaque,
            onTapUp: tap == null
                ? null
                : (d) {
                    final col = (d.localPosition.dx / cell).floor();
                    final row = (d.localPosition.dy / cell).floor();
                    if (row >= 0 && row < boardSize && col >= 0 && col < boardSize) tap(Cell(row: row, col: col));
                  },
            child: CustomPaint(
              painter: _BoardBasePainter(
                boardSize: boardSize,
                highlight: highlight,
                planes: planes,
                shots: shots,
              ),
              foregroundPainter: painter,
              size: Size.infinite,
            ),
          );
        }),
      );
}

class _BoardBasePainter extends CustomPainter {
  _BoardBasePainter({required this.boardSize, this.highlight, this.planes = const [], this.shots = const []});
  final int boardSize;
  final Cell? highlight;
  final List<Map<String, Object?>> planes;
  final List<Map<String, Object?>> shots;

  @override
  void paint(Canvas canvas, Size size) {
    final cell = size.width / boardSize;
    final bg = Paint()
      ..shader = const LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [pdSeaTop, pdSeaBottom])
          .createShader(Offset.zero & size);
    canvas.drawRect(Offset.zero & size, bg);

    final grid = Paint()
      ..color = pdGridLine
      ..strokeWidth = 1;
    for (var i = 1; i < boardSize; i++) {
      canvas.drawLine(Offset(i * cell, 0), Offset(i * cell, size.height), grid);
      canvas.drawLine(Offset(0, i * cell), Offset(size.width, i * cell), grid);
    }

    if (highlight != null) {
      final h = Paint()..color = pdAccent.withValues(alpha: 0.25);
      canvas.drawRect(Rect.fromLTWH(highlight!.col * cell, highlight!.row * cell, cell, cell), h);
    }

    // 已摆飞机：head 格画机身符号（▲），内缩一格留呼吸
    final planePaint = Paint()..color = pdAccent.withValues(alpha: 0.9);
    for (final p in planes) {
      final row = (p['row'] as num).toInt();
      final col = (p['col'] as num).toInt();
      final r = Rect.fromLTWH(col * cell + cell * 0.2, row * cell + cell * 0.2, cell * 0.6, cell * 0.6);
      final path = Path()
        ..moveTo(r.center.dx, r.top)
        ..lineTo(r.right, r.bottom)
        ..lineTo(r.center.dx, r.bottom - cell * 0.15)
        ..lineTo(r.left, r.bottom)
        ..close();
      canvas.drawPath(path, planePaint);
    }

    // 射击 marks：双编码（§6.1 对比度底线）
    for (final s in shots) {
      final row = (s['row'] as num).toInt();
      final col = (s['col'] as num).toInt();
      final center = Offset(col * cell + cell / 2, row * cell + cell / 2);
      final result = s['result']?.toString() ?? 'miss';
      switch (result) {
        case 'miss':
          canvas.drawCircle(center, cell * 0.12, Paint()..color = pdMiss);
        case 'body':
          canvas.drawCircle(
            center,
            cell * 0.3,
            Paint()
              ..style = PaintingStyle.stroke
              ..strokeWidth = 2
              ..color = pdHit,
          );
        case 'head':
          final x = Paint()
            ..strokeWidth = 2.5
            ..color = pdKill;
          final d = cell * 0.28;
          canvas.drawLine(center - Offset(d, d), center + Offset(d, d), x);
          canvas.drawLine(center + Offset(d, -d), center - Offset(d, d), x);
      }
    }

    final border = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1
      ..color = pdStroke;
    canvas.drawRect(Rect.fromLTWH(0, 0, size.width, size.height), border);
  }

  @override
  bool shouldRepaint(_BoardBasePainter old) =>
      old.boardSize != boardSize || old.highlight != highlight || old.planes != planes || old.shots != shots;
}
