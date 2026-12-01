/// 对局特效共享数学的 Dart 移植（packages/shared/src/fx.ts 逐式对应）。
///
/// 无 Math.random：粒子角度黄金角均布、速度整数散列——同一 (x,y,count)
/// 在 H5 Canvas、小程序与这里得到同一批粒子（跨端观感一致的单一来源）。
/// 用例表 fxRipple/fxSpawnCount/fxSpawn/fxStep/fxLifeZero/fxFall 逐条钉死
/// （tool/cases/rules.json，Task 28）。
library;

// JS Math.cos/sin 与 dart:math 同为 libm 双精度；用例在三位小数上钉值，
// 平台差异不会跨过（fx.ts 刻意避免随机，跨端逐位一致）。
import 'dart:math' as math;

const int rippleMs = 200;
const int rippleLayers = 3;
const int particleLifeMs = 600;

class RippleFrame {
  const RippleFrame(this.r, this.alpha);
  final double r;
  final double alpha;
}

const List<double> _maxRadii = [8, 16, 24];

/// t 为涟漪起爆后的绝对毫秒数（0..rippleMs，超界钳到末帧）。
List<RippleFrame> rippleFrames(double tMs) {
  final t = tMs.clamp(0.0, rippleMs.toDouble());
  final out = <RippleFrame>[];
  for (var i = 0; i < rippleLayers; i++) {
    final start = i * 20.0; // 错峰起步（t=0 首层 r=0 alpha=1）
    final span = rippleMs - start;
    final k = ((t - start) / span).clamp(0.0, 1.0);
    out.add(RippleFrame(_maxRadii[i] * k, 1 - k));
  }
  return out;
}

class Particle {
  const Particle({required this.x, required this.y, required this.vx, required this.vy, required this.life});
  final double x;
  final double y;
  final double vx;
  final double vy;
  final double life;
}

/// 在 (x,y) 爆 count 粒（钳到 [20,40]）。起点全在爆点、life 满格。
List<Particle> spawnParticles(double x, double y, int count) {
  final n = count.clamp(20, 40);
  final out = <Particle>[];
  for (var i = 0; i < n; i++) {
    final angle = i * 2.39996; // 黄金角（rad）
    final speed = 0.6 + (i * 7919 % 97) / 97; // 0.6..1.6 确定分布
    out.add(Particle(x: x, y: y, vx: math.cos(angle) * speed, vy: math.sin(angle) * speed, life: particleLifeMs.toDouble()));
  }
  return out;
}

/// 推进 dtMs 毫秒，返回新列表（不改入参）。重力 0.004/毫秒²，阻力=life
/// 线性衰减按步中点积分——保证"一次 600ms 的下坠 > 两次 300ms"。
/// life 到 0 的粒子留在列表里（alpha=0），由调用方剔除。
List<Particle> stepParticles(List<Particle> list, double dtMs) {
  const g = 0.004;
  return [
    for (final p in list)
      () {
        final life = (p.life - dtMs).clamp(0.0, double.infinity);
        final drag = (p.life / particleLifeMs + life / particleLifeMs) / 2;
        final vy = p.vy + g * dtMs;
        final dt = dtMs / 16;
        return Particle(x: p.x + p.vx * drag * dt, y: p.y + vy * drag * dt, vx: p.vx * drag, vy: vy * drag, life: life);
      }(),
  ];
}
