/// 涟漪 + 爆散粒子覆盖层（Task 28）：数学在 fx/particles（与 shared fx 同一
/// 来源，用例表钉死），本文件只管起爆与绘制。duel_screen 用 AnimationController
/// 每帧驱动 repaint；粒子按"每绘制帧 16ms"步进——与 H5 BoardCanvas 的 raf
/// 差值同口径，且逐帧确定（golden 友好）。
library;

import 'package:flutter/material.dart';

import '../fx/particles.dart';
import '../theme.dart';

/// 一次起爆：格 (row,col) 中心为原点；particles=null 表示只有涟漪（miss）。
class Burst {
  Burst({required this.row, required this.col, required this.t0, required this.color, required this.particles})
      : lastT = 0;
  final int row;
  final int col;
  final int t0; // 起爆时刻（epoch ms）：真实时钟剔除用（掉帧/滚出屏幕时不无限挂）
  final Color color;
  List<Particle>? particles; // 相对爆点的本地坐标
  int paints = 0; // 已绘制帧数
  int lastT = 0; // 粒子已步进到的毫秒（paints*16 口径）

  /// 起爆至今（按绘制帧计）：涟漪与粒子推进都以此为时刻
  int get elapsed => paints * 16;

  /// 满寿命后不再可见，调用方剔除
  bool get dead => elapsed > particleLifeMs;
}

/// kind 与 H5 burst() 一致：miss 只涟漪；body 24 粒（hit 色）；head 36 粒（kill 色）。
Burst newBurst(int row, int col, String kind, int nowMs) => Burst(
      row: row,
      col: col,
      t0: nowMs,
      color: switch (kind) {
        'body' => pdHit,
        'head' => pdKill,
        _ => pdMiss,
      },
      particles: kind == 'miss' ? null : spawnParticles(0, 0, kind == 'head' ? 36 : 24),
    );

class ShotFxPainter extends CustomPainter {
  ShotFxPainter({required this.boardSize, required this.bursts, super.repaint});

  final int boardSize;
  final List<Burst> bursts;

  @override
  void paint(Canvas canvas, Size size) {
    final cell = size.width / boardSize;
    for (final b in bursts) {
      if (b.dead) continue;
      b.paints++;
      final c = Offset((b.col + 0.5) * cell, (b.row + 0.5) * cell);
      // 涟漪：3 层同心圆，逻辑半径 8/16/24 按格缩放（(f.r*cell)/8，同 H5）
      for (final f in rippleFrames(b.elapsed.toDouble())) {
        if (f.alpha <= 0) continue;
        canvas.drawCircle(
          c,
          (f.r * cell) / 8,
          Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = 2
            ..color = b.color.withValues(alpha: f.alpha * 0.9),
        );
      }
      // 粒子：把本帧（16ms）步进去再画（life<=0 的画布不画，fx.ts 口径）
      final target = b.paints * 16;
      if (target > b.lastT) {
        b.particles = stepParticles(b.particles ?? const <Particle>[], (target - b.lastT).toDouble());
        b.lastT = target;
      }
      for (final p in b.particles ?? const <Particle>[]) {
        if (p.life <= 0) continue;
        canvas.drawRect(
          Rect.fromLTWH(c.dx + p.x - 1.2, c.dy + p.y - 1.2, 2.4, 2.4),
          Paint()..color = b.color.withValues(alpha: (p.life / particleLifeMs).clamp(0.0, 1.0)),
        );
      }
    }
  }

  @override
  bool shouldRepaint(ShotFxPainter old) => true; // 动画帧驱动，每帧都重画
}
