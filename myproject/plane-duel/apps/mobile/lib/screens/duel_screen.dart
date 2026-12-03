/// 决斗屏：双方棋盘（duel 镜像 / melee 多方）+ 开炮 + 回合计时（§6.5 对局流第三段）。
/// 命中涟漪/击沉粒子在 fx/particles + board_painter（与 H5 同一数学），
/// 击沉同拍 HapticFeedback.mediumImpact()；reduced-motion 下不起爆。
library;

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../app_state.dart';
import '../net/clock_sync.dart';
import '../fx/particles.dart';
import '../rules/rules.dart';
import '../rules/types.dart';
import '../theme.dart';
import '../widgets/board_grid.dart';
import '../widgets/board_painter.dart';

class DuelScreen extends StatefulWidget {
  const DuelScreen({super.key, required this.app});
  final AppState app;

  @override
  State<DuelScreen> createState() => _DuelScreenState();
}

class _DuelScreenState extends State<DuelScreen> with TickerProviderStateMixin {
  Cell? _selected;
  late final Timer _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
    if (mounted) setState(() {}); // 驱动倒计时文本
  });

  // —— fx：shot 事件 → 起爆，AnimationController 每帧重画 ——
  late final AnimationController _fxController = AnimationController(vsync: this, duration: const Duration(days: 1));
  final List<Burst> _ownBursts = []; // 对手棋盘上我打出的弹
  final List<Burst> _incomingBursts = []; // 我的海面上挨的弹
  final Set<String> _seenShots = {};
  final Set<String> _seenIncoming = {};

  AppState get app => widget.app;
  bool _firstSync = true;

  @override
  void initState() {
    super.initState();
    app.store.addListener(_onStore);
    // 动画心跳里剔除过期爆散：无 store 事件时也能自己收场（同 H5 raf 循环）
    _fxController.addListener(() {
      final now = DateTime.now().millisecondsSinceEpoch;
      _pruneBursts(now);
      if (_ownBursts.isEmpty && _incomingBursts.isEmpty) {
        _fxController.stop();
        if (mounted) setState(() {});
      }
    });
    // 进场先把已有 shot 建档（半路进屏不放旧爆），之后的事件才起爆
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      _syncBursts(_firstSync);
      _firstSync = false;
    });
  }

  void _onStore() {
    if (!mounted) return;
    _syncBursts(_firstSync);
    _firstSync = false;
    setState(() {});
  }

  @override
  void dispose() {
    app.store.removeListener(_onStore);
    _ticker.cancel();
    _fxController.dispose();
    super.dispose();
  }

  void _fire(Cell cell) {
    final g = app.store.state.game;
    if (g == null || g.phase != 'playing') return;
    final keys = {for (final s in g.you.shots) Cell(row: s['row'] as int, col: s['col'] as int).key};
    if (isRepeatShot(keys, cell)) return;
    app.send({'type': 'fire', 'row': cell.row, 'col': cell.col});
    _selected = null;
    HapticFeedback.selectionClick();
  }

  /// store 变化后 diff：新出现的 shot/incoming 记录起爆（首帧只建档不起爆）。
  void _syncBursts(bool firstSync) {
    final g = app.store.state.game;
    if (g == null) {
      _ownBursts.clear();
      _incomingBursts.clear();
      _seenShots.clear();
      _seenIncoming.clear();
      _fxController.stop();
      return;
    }
    final reduced = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    final now = DateTime.now().millisecondsSinceEpoch;
    for (final s in g.you.shots) {
      final key = '${s['targetId']}/${s['row']},${s['col']}';
      if (_seenShots.add(key) && !firstSync && !reduced) {
        _ownBursts.add(newBurst(s['row'] as int, s['col'] as int, s['result']?.toString() ?? 'miss', now));
        if (s['result'] == 'head') HapticFeedback.mediumImpact(); // 击沉同拍
      }
    }
    for (final e in g.you.incoming) {
      final key = '${e['by']}/${e['row']},${e['col']}';
      if (_seenIncoming.add(key) && !firstSync && !reduced) {
        _incomingBursts.add(newBurst(e['row'] as int, e['col'] as int, e['result']?.toString() ?? 'miss', now));
      }
    }
    _pruneBursts(now);
    if (_ownBursts.isNotEmpty || _incomingBursts.isNotEmpty) {
      if (!_fxController.isAnimating) _fxController.repeat();
    } else {
      _fxController.stop();
    }
  }

  void _pruneBursts(int now) {
    _ownBursts.removeWhere((b) => now - b.t0 > particleLifeMs);
    _incomingBursts.removeWhere((b) => now - b.t0 > particleLifeMs);
  }

  @override
  Widget build(BuildContext context) {
    final s = app.store.state;
    final g = s.game;
    if (g == null) return Center(child: Text(app.tr('duel.notStarted'), style: pdCaption));

    final melee = g.mode == 'melee';
    final yourTurn = melee ? !g.you.submitted && g.you.alive : g.turn == s.playerId;
    final boardSize = (s.table?.rules['boardSize'] as num?)?.toInt() ?? 10;
    final planeTotal = (s.table?.rules['planeCount'] as num?)?.toInt() ?? 1;

    // perf spec §C：倒计时按校准后的服务端时钟读数（手机走偏不影响读秒）
    final remaining =
        g.deadlineAt == null ? null : ((g.deadlineAt! - serverClock.now(DateTime.now().millisecondsSinceEpoch)) / 1000).ceil();

    return ListView(
      padding: const EdgeInsets.all(pdSpace4),
      children: [
        Row(
          children: [
            Expanded(child: Text(melee ? app.tr('melee.roundN', {'n': g.round ?? 1}) : app.tr('duel.melee'), style: pdTitle)),
            if (g.phase == 'paused')
              Text(app.tr('duel.paused'), style: pdCaption.copyWith(color: pdWarn))
            else if (remaining != null && g.phase == 'playing')
              Text('${remaining}s',
                  style: pdNumber.copyWith(fontSize: 20, color: remaining <= 5 ? pdKill : pdInk, fontWeight: FontWeight.w700)),
          ],
        ),
        const SizedBox(height: pdSpace3),
        Text(app.tr('duel.yourSea'), style: pdCaption),
        BoardGrid(
          boardSize: boardSize,
          planes: [for (final p in g.you.planes) {'row': p['row'], 'col': p['col']}],
          shots: [
            for (final e in g.you.incoming)
              {'row': e['row'], 'col': e['col'], 'result': e['result']},
          ],
          painter: _incomingBursts.isEmpty
              ? null
              : ShotFxPainter(boardSize: boardSize, bursts: _incomingBursts, repaint: _fxController),
        ),
        const SizedBox(height: pdSpace4),
        Text(melee ? app.tr('duel.targetBoard') : app.tr('duel.enemySea'), style: pdCaption),
        BoardGrid(
          boardSize: boardSize,
          shots: [
            for (final e in g.you.shots)
              {'row': e['row'], 'col': e['col'], 'result': e['result']},
          ],
          highlight: _selected,
          onTapCell: melee ? (c) => setState(() => _selected = c) : (!yourTurn ? null : _fire),
          painter: _ownBursts.isEmpty
              ? null
              : ShotFxPainter(boardSize: boardSize, bursts: _ownBursts, repaint: _fxController),
        ),
        const SizedBox(height: pdSpace4),
        if (!g.you.alive)
          Text(app.tr('duel.youOut'), style: pdCaption.copyWith(color: pdInkSoft))
        else if (melee && g.you.submitted)
          Text(app.tr('duel.firedWait'), style: pdCaption.copyWith(color: pdOk))
        else if (melee)
          Row(
            children: [
              Expanded(
                // 对决页英雄动作 = 开炮（金色）
                child: FilledButton(
                  style: pdMainButton(),
                  onPressed: _selected == null ? null : () => _fire(_selected!),
                  child: Text(app.tr('duel.fire')),
                ),
              ),
              const SizedBox(width: pdSpace3),
              Text(app.tr('duel.tapThenFire'), style: pdCaption),
            ],
          )
        else if (!yourTurn)
          Text(app.tr('duel.waitMove'), style: pdCaption),
        if (s.error != null) ...[
          const SizedBox(height: pdSpace3),
          Text(app.tr(s.error!), style: pdCaption.copyWith(color: pdKill)),
        ],
        const SizedBox(height: pdSpace4),
        for (final o in g.others)
          Padding(
            padding: const EdgeInsets.only(bottom: pdSpace2),
            child: Row(
              children: [
                Icon(o.connected ? Icons.circle : Icons.circle_outlined, size: 10, color: o.connected ? pdOk : pdInkSoft),
                const SizedBox(width: pdSpace2),
                Text(o.playerId, style: pdCaption),
                const Spacer(),
                Text('${o.planesDestroyed}/$planeTotal', style: pdCaption),
                if (!o.alive) Text(' · ${app.tr('melee.out')}', style: pdCaption.copyWith(color: pdKill)),
              ],
            ),
          ),
      ],
    );
  }
}
