// Task 28：起爆表 + 覆盖绘制器语义。数学本身在 rules_parity_test（用例表钉死）；
// 这里钉"事件→起爆"与 painter 的帧推进不越界。
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/fx/particles.dart';
import 'package:plane_duel/widgets/board_painter.dart';

void main() {
  test('newBurst：kind 决定粒子数与颜色，miss 只涟漪', () {
    final miss = newBurst(2, 3, 'miss', 1000);
    expect(miss.particles, isNull);
    expect(miss.row, 2);
    expect(miss.col, 3);
    expect(miss.t0, 1000);

    final body = newBurst(0, 0, 'body', 0);
    expect(body.particles!.length, 24);
    final head = newBurst(0, 0, 'head', 0);
    expect(head.particles!.length, 36);
    // 起点全在爆点（本地坐标原点）
    for (final p in head.particles!) {
      expect(p.x, 0);
      expect(p.y, 0);
      expect(p.life, particleLifeMs.toDouble());
    }
  });

  test('Burst 帧推进：elapsed=paints*16，600ms 后判 dead', () {
    final b = newBurst(0, 0, 'head', 0);
    expect(b.elapsed, 0);
    expect(b.dead, false);
    b.paints = particleLifeMs ~/ 16; // 37 帧 ≈ 592ms
    expect(b.elapsed, 37 * 16);
    expect(b.dead, false);
    b.paints++;
    expect(b.elapsed, 38 * 16);
    expect(b.dead, true);
  });

  test('ShotFxPainter.paint 逐帧步进粒子且不越界（10 帧不抛）', () {
    final bursts = [newBurst(1, 1, 'head', 0), newBurst(2, 2, 'body', 0), newBurst(0, 0, 'miss', 0)];
    final painter = ShotFxPainter(boardSize: 10, bursts: bursts);
    final canvas = ui.Canvas(ui.PictureRecorder());
    for (var i = 0; i < 10; i++) {
      painter.paint(canvas, const Size(300, 300));
    }
    for (final b in bursts) {
      expect(b.paints, 10);
      // 粒子已按帧步进：10 帧 = 160ms，life 应减到 600-160=440
      final ps = b.particles;
      if (ps != null) {
        for (final p in ps) {
          expect(p.life, closeTo(440, 1e-9));
        }
      }
    }
  });
}
