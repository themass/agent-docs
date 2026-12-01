// 规则对表测试（Task 25）：读 tool/cases/rules.json（Task 24 由 TS 实现导出、
// 每条已在 TS 上断言通过），按 fn 分派到 Dart 移植，逐 case 深比较。
// 两端任何一侧改了规则而另一侧没跟上——这条 CI 红。
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/fx/particles.dart';
import 'package:plane_duel/rules/coins.dart';
import 'package:plane_duel/rules/nickname.dart';
import 'package:plane_duel/rules/placement.dart';
import 'package:plane_duel/rules/rank.dart';
import 'package:plane_duel/rules/rules.dart';
import 'package:plane_duel/rules/ruleset.dart';
import 'package:plane_duel/rules/types.dart';

/// 从任意 cwd（flutter test 默认包根）向上找用例表。
String _findCaseTable() {
  var dir = Directory.current.absolute.path;
  for (var i = 0; i < 8; i++) {
    final f = File('$dir/tool/cases/rules.json');
    if (f.existsSync()) return f.path;
    final parent = Directory(dir).parent.path;
    if (parent == dir) break;
    dir = parent;
  }
  throw StateError('找不到 tool/cases/rules.json（镜像根应在 apps/mobile 之上）');
}

Cell _cell(Map<String, dynamic> j) => Cell(row: j['row'] as int, col: j['col'] as int);
List<Cell> _cells(List<dynamic> j) => [for (final e in j) _cell(e as Map<String, dynamic>)];
List<Plane> _planes(List<dynamic> j) => [
      for (final e in j)
        Plane(id: (e as Map<String, dynamic>)['id'] as String, head: _cell(e['head'] as Map<String, dynamic>)),
    ];
RankState _rank(Map<String, dynamic> j) => RankState(
      tier: j['tier'] as int,
      stars: j['stars'] as int,
      mmr: j['mmr'] as int,
      lossStreak: j['lossStreak'] as int,
    );
DailyState _daily(Map<String, dynamic> j) => DailyState(
      day: j['day'] as String,
      loginDone: j['loginDone'] as bool,
      gameGrants: j['gameGrants'] as int,
      ticketPlays: j['ticketPlays'] as int,
      adGrants: j['adGrants'] as int,
      netGain: j['netGain'] as int,
    );
CoinsState _coins(Map<String, dynamic> j) => CoinsState(
      balance: j['balance'] as int,
      ledger: [
        for (final e in (j['ledger'] as List))
          CoinEntry(
            id: (e as Map<String, dynamic>)['id'] as String,
            at: DateTime.fromMillisecondsSinceEpoch(e['at'] as int),
            delta: e['delta'] as int,
            reason: e['reason'] as String,
          ),
      ],
    );

// —— fx 用例辅助 ——（round3 与导出侧 Math.round(v*1000)/1000 同式：
// Dart round 同为 ties→+∞，IEEE754 逐位一致）
Particle _particle(Map<String, dynamic> j) => Particle(
      x: (j['x'] as num).toDouble(),
      y: (j['y'] as num).toDouble(),
      vx: (j['vx'] as num).toDouble(),
      vy: (j['vy'] as num).toDouble(),
      life: (j['life'] as num).toDouble(),
    );
List<Map<String, Object?>> _fx3(List<Particle> ps) => [
      for (final p in ps)
        {'x': _round3(p.x), 'y': _round3(p.y), 'vx': _round3(p.vx), 'vy': _round3(p.vy), 'life': p.life},
    ];
double _round3(double v) => (v * 1000).round() / 1000;
double _fall(List<Particle> stepped, List<Particle> base) {
  var acc = 0.0;
  for (var i = 0; i < stepped.length; i++) {
    acc += stepped[i].y - base[i].y;
  }
  return acc;
}

/// 用例表里的时刻是 TS Date.parse 的本地时刻（无 Z）→ Dart 本地 DateTime。
/// epoch 两端一致，dayKey 两端都用本地时区：同机执行即同结果（CI 单机）。
DateTime _localNow(num epochMs) => DateTime.fromMillisecondsSinceEpoch(epochMs.toInt());

void main() {
  final tablePath = _findCaseTable();
  final table = jsonDecode(File(tablePath).readAsStringSync()) as Map<String, dynamic>;
  final cases = (table['cases'] as List).cast<Map<String, dynamic>>();

  test('用例表 $tablePath 全绿', () {
    expect(table['version'], 1);
    expect(cases.length, greaterThan(0));
    for (final tcase in cases) {
      final id = tcase['id'] as String;
      final fn = tcase['fn'] as String;
      final input = tcase['input'] as Map<String, dynamic>;
      final expectVal = tcase['expect'];
      late Object? got;

      switch (fn) {
        case 'place':
          got = checkPlacement(_cells(input['heads'] as List), input['boardSize'] as int, input['planeCount'] as int).toJson();
          break;
        case 'autoPlace':
          final rngSeq = (input['rngSeq'] as List).cast<num>();
          var k = 0;
          final heads = autoPlace(
            input['boardSize'] as int,
            input['planeCount'] as int,
            () => rngSeq[k++ % rngSeq.length].toDouble(),
          );
          got = [for (final h in heads) {'row': h.row, 'col': h.col}];
          break;
        case 'resolveShot':
          got = resolveShot(_planes(input['planes'] as List), _cell(input['cell'] as Map<String, dynamic>)).toJson();
          break;
        case 'rankChange':
          final r = applyOutcome(
            _rank(input['state'] as Map<String, dynamic>),
            input['outcome'] as String,
            input['opponentMmr'] as int,
          );
          got = {'state': r.state.toJson(), 'delta': r.delta};
          break;
        case 'rollDaily':
          got = rollDaily(_daily(input['daily'] as Map<String, dynamic>), _localNow(input['now'] as num)).toJson();
          break;
        case 'applyCoin':
          final r = applyCoin(
            _coins(input['coins'] as Map<String, dynamic>),
            _daily(input['daily'] as Map<String, dynamic>),
            CoinOp(
              reason: input['op']['reason'] as String,
              id: input['op']['id'] as String,
              at: _localNow(input['op']['at'] as num),
              delta: input['op']['delta'] as int,
            ),
          );
          // 只回显 expect 里出现的字段（TS 导出侧同样只投影这些）
          final exp = expectVal as Map<String, dynamic>;
          final full = <String, Object?>{
            'balance': r.coins.balance,
            'applied': r.applied,
            'capped': r.capped,
            'insufficient': r.insufficient,
            'netGain': r.daily.netGain,
            'gameGrants': r.daily.gameGrants,
          };
          got = {for (final k in exp.keys) k: full[k]};
          break;
        case 'sanitize':
          got = sanitizeNickname(input['value'], input['fallback'] as String);
          break;
        case 'nickAllowed':
          got = isNicknameAllowed(input['value']);
          break;
        case 'ruleset':
          got = validateRuleSet(input['input']).toJson();
          break;
        case 'maxPlanes':
          got = maxPlanes(input['boardSize'] as int);
          break;
        case 'initialDaily':
          final now = _localNow(input['now'] as num);
          final d = initialDaily(now);
          // day 键与 rollDaily 现算一致（两端同机同 tz）
          expect(
            d.day,
            rollDaily(DailyState(day: 'impossible-day', loginDone: false, gameGrants: 0, ticketPlays: 0, adGrants: 0, netGain: 0), now).day,
            reason: '$id day 键不一致',
          );
          got = {'loginDone': d.loginDone, 'netGain': d.netGain};
          break;
        case 'fxRipple':
          got = [for (final f in rippleFrames((input['t'] as num).toDouble())) {'r': f.r, 'alpha': f.alpha}];
          break;
        case 'fxSpawnCount':
          got = spawnParticles((input['x'] as num).toDouble(), (input['y'] as num).toDouble(), input['count'] as int).length;
          break;
        case 'fxSpawn':
          {
            final n = input['take'] as int;
            final ps = spawnParticles((input['x'] as num).toDouble(), (input['y'] as num).toDouble(), input['count'] as int).take(n).toList();
            got = _fx3(ps);
          }
          break;
        case 'fxStep':
          {
            final ps = [for (final e in (input['ps'] as List)) _particle(e as Map<String, dynamic>)];
            got = _fx3(stepParticles(ps, (input['dt'] as num).toDouble()));
          }
          break;
        case 'fxLifeZero':
          {
            final ps = [for (final e in (input['ps'] as List)) _particle(e as Map<String, dynamic>)];
            got = stepParticles(ps, (input['dt'] as num).toDouble()).every((p) => p.life <= 0);
          }
          break;
        case 'fxFall':
          {
            final ps = spawnParticles((input['x'] as num).toDouble(), (input['y'] as num).toDouble(), input['count'] as int);
            final whole = stepParticles(ps, 600);
            final half = stepParticles(ps, 300);
            final wholeFall = _fall(whole, ps);
            final twoHalf = _fall(stepParticles(half, 300), half);
            expect(wholeFall > twoHalf, true, reason: '$id 一次 600ms 下坠必须大于两个 300ms 半程');
            got = {'whole': _round3(wholeFall), 'twoHalf': _round3(twoHalf)};
          }
          break;
        default:
          fail('用例表出现未知 fn：$fn（Dart 分派未覆盖）');
      }

      expect(got, expectVal, reason: '用例 $id（$fn）');
    }
  });

  // candidateHeads / isAllPlanesDestroyed 不在跨端用例表里（只在提示与判负路径用）
  // ——纯 Dart 性质断言，口径见 rules.ts 注释。
  test('candidateHeads 8 邻域口径', () {
    final all = candidateHeads(const [], 6);
    expect(all.length, 4 * 4); // 1..boardSize-2
    expect(all.first, const Cell(row: 1, col: 1));
    // 棋盘角落机身格 → 候选只剩一个合法机头
    expect(candidateHeads([const Cell(row: 0, col: 0)], 6), [const Cell(row: 1, col: 1)]);
    // 合法机头区角落 (1,1)：三个机头都盖得住它
    expect(candidateHeads([const Cell(row: 1, col: 1)], 6), [const Cell(row: 1, col: 2), const Cell(row: 2, col: 1), const Cell(row: 2, col: 2)]);
    // 命中格自身不会是机头；候选全在命中格 8 邻域
    final two = candidateHeads([const Cell(row: 3, col: 3), const Cell(row: 3, col: 4)], 10);
    expect(two, isNot(contains(const Cell(row: 3, col: 3))));
    expect(two.every((h) => (h.row - 3).abs() <= 1 && (h.col - 3).abs() <= 1), true);
  });

  test('isAllPlanesDestroyed 空列表视为已结束', () {
    expect(isAllPlanesDestroyed([], const <String>[]), true);
    final ps = _planes([
      {'id': 'p1', 'head': {'row': 2, 'col': 2}},
      {'id': 'p2', 'head': {'row': 5, 'col': 5}},
    ]);
    expect(isAllPlanesDestroyed(ps, ['p1']), false);
    expect(isAllPlanesDestroyed(ps, ['p1', 'p2']), true);
  });
}
