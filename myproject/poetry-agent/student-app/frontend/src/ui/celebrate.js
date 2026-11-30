/**
 * 学完的庆祝时刻:学生写下「他为什么写这首诗」并拿到回应的那一刻,撒一把
 * 朱砂与墨色的纸屑——克制、两小股、像落英,不是生日派对。
 *
 * 纪律(和氛围层同一套):
 *  - 装饰专用。没有它,文字回应一模一样;绝不挡住、延迟或替代评估结果。
 *  - 降级门复用 atmosphereAllowed:prefers-reduced-motion、关闭图片与动画、低内存、
 *    氛围开关——任何一道门都静默不启动。confetti 自己在 draw 时还会再查一次
 *    reduced motion(disableForReducedMotion),双保险。
 *  - 第三方来源:vendor/canvas-confetti.js(ISC,原样 vendor,唯一使用者)。
 */
import { atmosphereAllowed } from './atmosphere.js';
import confetti from '../vendor/canvas-confetti.js';

/** 从令牌取色,不写死 hex(朱砂/黛青/苔绿三色系,加墨)。 */
function tokenColors(doc) {
  const cs = getComputedStyle(doc.documentElement);
  const pick = name => (cs.getPropertyValue(name) || '').trim();
  const hexes = ['--accent', '--fact', '--interp', '--ink'].map(pick).filter(Boolean);
  return hexes.length ? hexes : ['#b5342a', '#2d4a5e', '#4f6d4b', '#1f1e1b'];
}

/**
 * 撒一把。enabled 由调用方用 atmosphereAllowed 算好;失败绝不 throw——
 * 庆祝塌了不能把学生的回应一起带走。
 */
export function celebrate({ enabled, doc = globalThis.document }) {
  if (!enabled || !doc) return;
  try {
    const colors = tokenColors(doc);
    // 两小股从下方角落斜着进,像被风卷起的落英;各 ~40 片,总量低于粒子上限。
    const burst = origin => confetti({
      particleCount: 40,
      angle: origin.x === 0 ? 65 : 115,
      spread: 55,
      startVelocity: 32,
      gravity: 0.9,
      ticks: 160,
      origin,
      colors,
      disableForReducedMotion: true,   // 库在 draw 时再查一次系统减少动效
      zIndex: 40,                       // 高于 sheet-backdrop(30),不高于它做遮罩的意义
    });
    burst({ x: 0.05, y: 0.95 });
    setTimeout(() => burst({ x: 0.95, y: 0.95 }), 180);
  } catch { /* 画不出就没有,回应照旧 */ }
}
