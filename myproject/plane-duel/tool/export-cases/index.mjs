/**
 * 规则用例表导出（计划 Task 24，规则防漂移的单点）。
 *
 * 每条用例先在本脚本（TS 源码，@plane-duel/shared 真实现）里断言通过，才写进
 * tool/cases/rules.json；Dart 侧（apps/mobile/test/rules_parity_test.dart）
 * 读同一份文件逐 case 断言。任何一端改了规则却没同步——用例表对不上，CI 红。
 *
 * 运行：pnpm cases（tsx 直跑；共享包没在根 workspace 链接，走相对路径导入）。
 * fn 分派：place|autoPlace|resolveShot|rankChange|rollDaily|applyCoin|
 *          sanitize|nickAllowed|ruleset|maxPlanes|initialDaily|
 *          fxRipple|fxSpawnCount|fxSpawn|fxStep|fxLifeZero|fxFall
 * input/expect 全部 JSON 可序列化；随机源以 rngSeq 数组给出，两端都按
 * `rngSeq[k++ % rngSeq.length]` 回放，保证确定性一致。
 * dayKey 用本地时区（两端同机执行）：涉及日期键的用例只用不带 Z 的本地时刻。
 */
import assert from 'node:assert/strict'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  applyCoin,
  applyOutcome,
  autoPlace,
  checkPlacement,
  initialDaily,
  maxPlanes,
  resolveShot,
  rippleFrames,
  spawnParticles,
  stepParticles,
  rollDaily,
  sanitizeNickname,
  isNicknameAllowed,
  validateRuleSet,
} from '../../packages/shared/src/index.ts'

const here = dirname(fileURLToPath(import.meta.url))
const OUT = resolve(here, '../cases/rules.json')

const c = (row, col) => ({ row, col })
const rank = (tier, stars, mmr, lossStreak = 0) => ({ tier, stars, mmr, lossStreak })
const daily = (day, o = {}) => ({ day, loginDone: false, gameGrants: 0, ticketPlays: 0, adGrants: 0, netGain: 0, ...o })
const coins = (balance, ledgerIds = []) => ({ balance, ledger: ledgerIds.map((id) => ({ id, at: 0, delta: 1, reason: 'game' })) })

const cases = []
function add(id, fn, input, run, expect) {
  const got = run(input)
  assert.deepEqual(got, expect, `用例 ${id} 在 TS 实现上不成立`)
  cases.push({ id, fn, input, expect })
}
/** 按 rngSeq 循环回放的 rng（Dart 侧同口径） */
const replay = (rngSeq) => {
  let k = 0
  return () => rngSeq[k++ % rngSeq.length]
}

// ---------------------------------------------------------- place（checkPlacement）
add('place-ok-basic', 'place', { heads: [c(1, 1)], boardSize: 10, planeCount: 1 }, (i) => checkPlacement(i.heads, i.boardSize, i.planeCount), { ok: true })
add('place-ok-two-apart', 'place', { heads: [c(1, 1), c(1, 4)], boardSize: 10, planeCount: 2 }, (i) => checkPlacement(i.heads, i.boardSize, i.planeCount), { ok: true })
add('place-count-wrong', 'place', { heads: [c(1, 1)], boardSize: 10, planeCount: 2 }, (i) => checkPlacement(i.heads, i.boardSize, i.planeCount), { ok: false, reason: 'count' })
add('place-edge-head', 'place', { heads: [c(0, 5)], boardSize: 10, planeCount: 1 }, (i) => checkPlacement(i.heads, i.boardSize, i.planeCount), { ok: false, reason: 'outOfBounds' })
add('place-right-edge', 'place', { heads: [c(9, 9)], boardSize: 10, planeCount: 1 }, (i) => checkPlacement(i.heads, i.boardSize, i.planeCount), { ok: false, reason: 'outOfBounds' })
add('place-last-legal', 'place', { heads: [c(8, 8)], boardSize: 10, planeCount: 1 }, (i) => checkPlacement(i.heads, i.boardSize, i.planeCount), { ok: true })
add('place-overlap', 'place', { heads: [c(1, 1), c(2, 2)], boardSize: 10, planeCount: 2 }, (i) => checkPlacement(i.heads, i.boardSize, i.planeCount), { ok: false, reason: 'overlap' })
add('place-count-priority', 'place', { heads: [c(0, 0)], boardSize: 10, planeCount: 2 }, (i) => checkPlacement(i.heads, i.boardSize, i.planeCount), { ok: false, reason: 'count' })

// ---------------------------------------------------------- autoPlace（rngSeq 回放）
add(
  'auto-place-zero-rng',
  'autoPlace',
  { boardSize: 10, planeCount: 2, rngSeq: [0, 0, 0] },
  (i) => {
    const heads = autoPlace(i.boardSize, i.planeCount, replay(i.rngSeq))
    assert.deepEqual(checkPlacement(heads, i.boardSize, i.planeCount), { ok: true })
    return heads
  },
  autoPlace(10, 2, () => 0),
)
add(
  'auto-place-cycling-rng',
  'autoPlace',
  { boardSize: 12, planeCount: 4, rngSeq: [0.5, 0.13, 0.77, 0.42, 0.91, 0.05, 0.66, 0.31, 0.88, 0.24] },
  (i) => {
    const heads = autoPlace(i.boardSize, i.planeCount, replay(i.rngSeq))
    assert.deepEqual(checkPlacement(heads, i.boardSize, i.planeCount), { ok: true })
    return heads
  },
  autoPlace(12, 4, replay([0.5, 0.13, 0.77, 0.42, 0.91, 0.05, 0.66, 0.31, 0.88, 0.24])),
)

// ---------------------------------------------------------- resolveShot
const planes = [
  { id: 'p1', head: c(2, 2) },
  { id: 'p2', head: c(6, 6) },
]
add('shot-miss', 'resolveShot', { planes, cell: c(0, 0) }, (i) => resolveShot(i.planes, i.cell), { result: 'miss' })
add('shot-head-priority', 'resolveShot', { planes, cell: c(2, 2) }, (i) => resolveShot(i.planes, i.cell), { result: 'head', planeId: 'p1' })
add('shot-body', 'resolveShot', { planes, cell: c(1, 1) }, (i) => resolveShot(i.planes, i.cell), { result: 'body', planeId: 'p1' })
add('shot-body-adjacent-plane', 'resolveShot', { planes, cell: c(6, 5) }, (i) => resolveShot(i.planes, i.cell), { result: 'body', planeId: 'p2' })

// ---------------------------------------------------------- rankChange（applyOutcome）
add('rank-win-basic', 'rankChange', { state: rank(0, 1, 1200), outcome: 'win', opponentMmr: 1200 }, (i) => applyOutcome(i.state, i.outcome, i.opponentMmr), {
  state: rank(0, 2, 1216),
  delta: 1,
})
add('rank-win-promote', 'rankChange', { state: rank(0, 2, 1200), outcome: 'win', opponentMmr: 1200 }, (i) => applyOutcome(i.state, i.outcome, i.opponentMmr), {
  state: rank(1, 0, 1256),
  delta: 1,
})
add('rank-loss-star', 'rankChange', { state: rank(2, 3, 1300), outcome: 'loss', opponentMmr: 1300 }, (i) => applyOutcome(i.state, i.outcome, i.opponentMmr), {
  state: rank(2, 2, 1284, 1),
  delta: -1,
})
add('rank-loss-demote', 'rankChange', { state: rank(2, 0, 1300), outcome: 'loss', opponentMmr: 1300 }, (i) => applyOutcome(i.state, i.outcome, i.opponentMmr), {
  state: rank(1, 2, 1284, 1),
  delta: -1,
})
add('rank-loss-shelf-bottom', 'rankChange', { state: rank(0, 0, 1150), outcome: 'loss', opponentMmr: 1200 }, (i) => applyOutcome(i.state, i.outcome, i.opponentMmr), {
  state: rank(0, 0, 1136, 1),
  delta: 0,
})
add('rank-keep-star-third-loss', 'rankChange', { state: rank(3, 2, 1400, 2), outcome: 'loss', opponentMmr: 1400 }, (i) => applyOutcome(i.state, i.outcome, i.opponentMmr), {
  state: rank(3, 2, 1384, 0),
  delta: 0,
})
add('rank-elo-underdog-win', 'rankChange', { state: rank(1, 1, 1000), outcome: 'win', opponentMmr: 1400 }, (i) => applyOutcome(i.state, i.outcome, i.opponentMmr), {
  state: rank(1, 2, 1029),
  delta: 1,
})

// ---------------------------------------------------------- rollDaily（本地时刻，无 Z）
add('roll-same-day', 'rollDaily', { daily: daily('2026-12-1', { gameGrants: 3 }), now: Date.parse('2026-12-01T12:00:00') }, (i) => rollDaily(i.daily, i.now), daily('2026-12-1', { gameGrants: 3 }))
add('roll-next-day', 'rollDaily', { daily: daily('2026-12-1', { gameGrants: 3, netGain: 300 }), now: Date.parse('2026-12-02T00:05:00') }, (i) => rollDaily(i.daily, i.now), daily('2026-12-2'))

// ---------------------------------------------------------- applyCoin
add('coin-basic-grant', 'applyCoin', { coins: coins(100), daily: daily('2026-12-1'), op: { reason: 'game', id: 'g:1', at: Date.parse('2026-12-01T10:00:00'), delta: 5 } }, (i) => {
  const r = applyCoin(i.coins, i.daily, i.op)
  return { balance: r.coins.balance, applied: r.applied, capped: r.capped, insufficient: r.insufficient, netGain: r.daily.netGain, gameGrants: r.daily.gameGrants }
}, { balance: 105, applied: 5, capped: false, insufficient: false, netGain: 5, gameGrants: 1 })
add('coin-idempotent', 'applyCoin', { coins: coins(100, ['g:1']), daily: daily('2026-12-1'), op: { reason: 'game', id: 'g:1', at: Date.parse('2026-12-01T10:00:00'), delta: 5 } }, (i) => {
  const r = applyCoin(i.coins, i.daily, i.op)
  return { balance: r.coins.balance, applied: r.applied, capped: r.capped, insufficient: r.insufficient }
}, { balance: 100, applied: 0, capped: false, insufficient: false })
add('coin-net-gain-cut', 'applyCoin', { coins: coins(100), daily: daily('2026-12-1', { netGain: 490 }), op: { reason: 'game', id: 'g:2', at: Date.parse('2026-12-01T10:00:00'), delta: 20 } }, (i) => {
  const r = applyCoin(i.coins, i.daily, i.op)
  return { balance: r.coins.balance, applied: r.applied, capped: r.capped, insufficient: r.insufficient }
}, { balance: 110, applied: 10, capped: true, insufficient: false })
add('coin-refund-exempt', 'applyCoin', { coins: coins(100), daily: daily('2026-12-1', { netGain: 500 }), op: { reason: 'ticket-refund', id: 'r:1', at: Date.parse('2026-12-01T10:00:00'), delta: 50 } }, (i) => {
  const r = applyCoin(i.coins, i.daily, i.op)
  return { balance: r.coins.balance, applied: r.applied, capped: r.capped, insufficient: r.insufficient, netGain: r.daily.netGain }
}, { balance: 150, applied: 50, capped: false, insufficient: false, netGain: 500 })
add('coin-insufficient', 'applyCoin', { coins: coins(30), daily: daily('2026-12-1'), op: { reason: 'ticket-fee', id: 't:1', at: Date.parse('2026-12-01T10:00:00'), delta: -50 } }, (i) => {
  const r = applyCoin(i.coins, i.daily, i.op)
  return { balance: r.coins.balance, applied: r.applied, capped: r.capped, insufficient: r.insufficient }
}, { balance: 30, applied: 0, capped: false, insufficient: true })
add('coin-game-daily-cap', 'applyCoin', { coins: coins(100), daily: daily('2026-12-1', { gameGrants: 20 }), op: { reason: 'game', id: 'g:9', at: Date.parse('2026-12-01T10:00:00'), delta: 5 } }, (i) => {
  const r = applyCoin(i.coins, i.daily, i.op)
  return { balance: r.coins.balance, applied: r.applied, capped: r.capped, insufficient: r.insufficient }
}, { balance: 100, applied: 0, capped: true, insufficient: false })
add('coin-cross-day-roll', 'applyCoin', { coins: coins(100), daily: daily('2026-11-30', { netGain: 500 }), op: { reason: 'game', id: 'g:3', at: Date.parse('2026-12-01T00:01:00'), delta: 5 } }, (i) => {
  const r = applyCoin(i.coins, i.daily, i.op)
  return { balance: r.coins.balance, applied: r.applied, capped: r.capped, netGain: r.daily.netGain }
}, { balance: 105, applied: 5, capped: false, netGain: 5 })
// 运营层新 reason（ops spec §5.1/§5.5）：打卡入净增封顶，闯关豁免
add('coin-checkin-counts-to-net', 'applyCoin', { coins: coins(100), daily: daily('2026-12-1', { netGain: 490 }), op: { reason: 'checkin', id: 'checkin:7:2026-12-1', at: Date.parse('2026-12-01T10:00:00'), delta: 40 } }, (i) => {
  const r = applyCoin(i.coins, i.daily, i.op)
  return { balance: r.coins.balance, applied: r.applied, capped: r.capped, netGain: r.daily.netGain }
}, { balance: 110, applied: 10, capped: true, netGain: 500 })
add('coin-campaign-exempt', 'applyCoin', { coins: coins(100), daily: daily('2026-12-1', { netGain: 500 }), op: { reason: 'campaign', id: 'campaign:7:1', at: Date.parse('2026-12-01T10:00:00'), delta: 30 } }, (i) => {
  const r = applyCoin(i.coins, i.daily, i.op)
  return { balance: r.coins.balance, applied: r.applied, capped: r.capped, netGain: r.daily.netGain }
}, { balance: 130, applied: 30, capped: false, netGain: 500 })

// ---------------------------------------------------------- sanitize / nickAllowed
add('nick-trim-ctrl', 'sanitize', { value: '  小\u0007明  ', fallback: '玩家' }, (i) => sanitizeNickname(i.value, i.fallback), '小明')
add('nick-over-12', 'sanitize', { value: '一二三四五六七八九十一二三', fallback: '兜底' }, (i) => sanitizeNickname(i.value, i.fallback), '兜底')
add('nick-emoji-counts', 'sanitize', { value: '😀😀😀😀😀😀😀😀😀😀', fallback: '兜底' }, (i) => sanitizeNickname(i.value, i.fallback), '😀😀😀😀😀😀😀😀😀😀')
add('nick-nonstring', 'sanitize', { value: 42, fallback: '兜底' }, (i) => sanitizeNickname(i.value, i.fallback), '兜底')
add('nick-empty', 'sanitize', { value: '   ', fallback: '兜底' }, (i) => sanitizeNickname(i.value, i.fallback), '兜底')
add('allow-basic', 'nickAllowed', { value: '小飞' }, (i) => isNicknameAllowed(i.value), true)
add('allow-bot-prefix', 'nickAllowed', { value: 'Bot hunter' }, (i) => isNicknameAllowed(i.value), false)
add('allow-fullwidth-bot', 'nickAllowed', { value: 'Ｂot' }, (i) => isNicknameAllowed(i.value), false)
add('allow-robot-cn', 'nickAllowed', { value: '机器人小飞' }, (i) => isNicknameAllowed(i.value), false)
add('allow-robot-cat-ok', 'nickAllowed', { value: '机器猫' }, (i) => isNicknameAllowed(i.value), true)
add('allow-profanity', 'nickAllowed', { value: 'big fucker' }, (i) => isNicknameAllowed(i.value), false)
add('allow-emoji-robot', 'nickAllowed', { value: '小飞🤖' }, (i) => isNicknameAllowed(i.value), false)

// ---------------------------------------------------------- ruleset（validateRuleSet / maxPlanes）
add('ruleset-ok', 'ruleset', { input: { boardSize: 10, planeCount: 2, turnSeconds: 20, hintAllowed: true } }, (i) => validateRuleSet(i.input), {
  ok: true,
  rules: { boardSize: 10, planeCount: 2, turnSeconds: 20, hintAllowed: true },
})
add('ruleset-shape', 'ruleset', { input: { boardSize: 10 } }, (i) => validateRuleSet(i.input), { ok: false, reason: 'shape' })
add('ruleset-board-too-big', 'ruleset', { input: { boardSize: 17, planeCount: 1, turnSeconds: 20, hintAllowed: true } }, (i) => validateRuleSet(i.input), { ok: false, reason: 'boardSize' })
add('ruleset-plane-over-density', 'ruleset', { input: { boardSize: 8, planeCount: 3, turnSeconds: 20, hintAllowed: true } }, (i) => validateRuleSet(i.input), { ok: false, reason: 'planeCount' })
add('ruleset-turn-off-list', 'ruleset', { input: { boardSize: 10, planeCount: 1, turnSeconds: 21, hintAllowed: true } }, (i) => validateRuleSet(i.input), { ok: false, reason: 'turnSeconds' })
add('max-planes-10', 'maxPlanes', { boardSize: 10 }, (i) => maxPlanes(i.boardSize), 3)
add('max-planes-14', 'maxPlanes', { boardSize: 14 }, (i) => maxPlanes(i.boardSize), 6)
add('max-planes-6', 'maxPlanes', { boardSize: 6 }, (i) => maxPlanes(i.boardSize), 1)

// dayKey 依赖本地时区：用例只断言"initialDaily 的键与 rollDaily 现算的键一致"，
// Dart 侧同样用本地时间——跨端一致性靠同机执行保证（CI 单机）。
add('daily-consistent-daykey', 'initialDaily', { now: Date.parse('2026-12-01T12:00:00') }, (i) => {
  const d = initialDaily(i.now)
  assert.equal(d.day, rollDaily(daily('impossible-day'), i.now).day)
  return { loginDone: d.loginDone, netGain: d.netGain }
}, { loginDone: false, netGain: 0 })

// ---------------------------------------------------------- fx（特效共享数学，Task 28）
// 粒子跨端逐位一致是刻意设计（fx.ts 无 Math.random）：spawn 与 step 的输出
// 全浮点直比——JS 与 Dart 都是 IEEE754 double，同表达式同结果。
const round3 = (v) => Math.round(v * 1000) / 1000
const fx3 = (list) => list.map((p) => ({ x: round3(p.x), y: round3(p.y), vx: round3(p.vx), vy: round3(p.vy), life: p.life }))

add('fx-ripple-at-0', 'fxRipple', { t: 0 }, (i) => rippleFrames(i.t), [
  { r: 0, alpha: 1 },
  { r: 0, alpha: 1 },
  { r: 0, alpha: 1 },
])
add('fx-ripple-at-100', 'fxRipple', { t: 100 }, (i) => rippleFrames(i.t), [
  { r: 4, alpha: 0.5 },
  { r: 7.111111111111111, alpha: 0.5555555555555556 },
  { r: 9, alpha: 0.625 },
])
add('fx-ripple-at-200', 'fxRipple', { t: 200 }, (i) => rippleFrames(i.t), [
  { r: 8, alpha: 0 },
  { r: 16, alpha: 0 },
  { r: 24, alpha: 0 },
])
add('fx-ripple-clamp-neg', 'fxRipple', { t: -50 }, (i) => rippleFrames(i.t), rippleFrames(0))
add('fx-ripple-clamp-over', 'fxRipple', { t: 400 }, (i) => rippleFrames(i.t), rippleFrames(200))

add('fx-spawn-clamp-low', 'fxSpawnCount', { x: 0, y: 0, count: 5 }, (i) => spawnParticles(i.x, i.y, i.count).length, 20)
add('fx-spawn-clamp-high', 'fxSpawnCount', { x: 0, y: 0, count: 99 }, (i) => spawnParticles(i.x, i.y, i.count).length, 40)
add('fx-spawn-in-range', 'fxSpawnCount', { x: 0, y: 0, count: 24 }, (i) => spawnParticles(i.x, i.y, i.count).length, 24)
// body=24 / head=36 是 H5 burst 的实际取数：钉前 3 粒（黄金角 + 整数散列速度）
add('fx-spawn-head-3', 'fxSpawn', { x: 2, y: 3, count: 36, take: 3 }, (i) => fx3(spawnParticles(i.x, i.y, i.count).slice(0, i.take)), [
  { x: 2, y: 3, vx: 0.6, vy: 0, life: 600 },
  { x: 2, y: 3, vx: -0.914, vy: 0.837, life: 600 },
  { x: 2, y: 3, vx: 0.077, vy: -0.875, life: 600 },
])
add('fx-spawn-body-3', 'fxSpawn', { x: 0, y: 0, count: 24, take: 3 }, (i) => fx3(spawnParticles(i.x, i.y, i.count).slice(0, i.take)), [
  { x: 0, y: 0, vx: 0.6, vy: 0, life: 600 },
  { x: 0, y: 0, vx: -0.914, vy: 0.837, life: 600 },
  { x: 0, y: 0, vx: 0.077, vy: -0.875, life: 600 },
])
// 一步 100ms：life 线性减、端点阻力中点积分（drag=(start+end)/2/…），逐位钉死
add('fx-step-once-100', 'fxStep', { ps: spawnParticles(1, 2, 20).slice(0, 3), dt: 100 }, (i) => fx3(stepParticles(i.ps, i.dt)), [
  { x: 4.438, y: 4.292, vx: 0.55, vy: 0.367, life: 500 },
  { x: -4.235, y: 9.087, vx: -0.838, vy: 1.134, life: 500 },
  { x: 1.44, y: -0.721, vx: 0.07, vy: -0.435, life: 500 },
])
// 整段 600ms 全部 life=0（消亡靠数学，不靠画布清）
add('fx-step-life-zero', 'fxLifeZero', { ps: spawnParticles(0, 0, 24), dt: 600 }, (i) => stepParticles(i.ps, i.dt).every((p) => p.life <= 0), true)
// 重力单调性（fx.ts 注释钉的那条）：两段的总下坠之和为整数级，直接钉值
add('fx-gravity-monotone', 'fxFall', { x: 3, y: 4, count: 30 }, (i) => {
  const ps = spawnParticles(i.x, i.y, i.count)
  const whole = stepParticles(ps, 600)
  const half = stepParticles(ps, 300)
  const wholeFall = whole.reduce((acc, p, k) => acc + (p.y - ps[k].y), 0)
  const twoHalf = stepParticles(half, 300).reduce((acc, p, k) => acc + (p.y - half[k].y), 0)
  assert.ok(wholeFall > twoHalf, '一次 600ms 下坠必须大于两个 300ms 半程')
  return { whole: round3(wholeFall), twoHalf: round3(twoHalf) }
}, { whole: 1334.396, twoHalf: 292.387 })

mkdirSync(dirname(OUT), { recursive: true })
writeFileSync(OUT, JSON.stringify({ version: 1, generatedBy: 'tool/export-cases/index.mjs', cases }, null, 2) + '\n')
console.log(`已导出 ${cases.length} 条用例 → ${OUT}`)
