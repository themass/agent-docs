/// 决斗屏：双方棋盘（duel 镜像 / melee 多方）+ 开炮 + 回合计时（§6.5 对局流第三段）。
/// 命中涟漪/击沉粒子在 Task 28 接入（fx/particles）；这里保回合语义与触觉。
library;

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../app_state.dart';
import '../rules/rules.dart';
import '../rules/types.dart';
import '../theme.dart';
import '../widgets/board_grid.dart';

class DuelScreen extends StatefulWidget {
  const DuelScreen({super.key, required this.app});
  final AppState app;

  @override
  State<DuelScreen> createState() => _DuelScreenState();
}

class _DuelScreenState extends State<DuelScreen> with SingleTickerProviderStateMixin {
  Cell? _selected;
  late final Timer _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
    if (mounted) setState(() {}); // 驱动倒计时文本
  });

  AppState get app => widget.app;

  @override
  void dispose() {
    _ticker.cancel();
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

  @override
  Widget build(BuildContext context) {
    final s = app.store.state;
    final g = s.game;
    if (g == null) return const Center(child: Text('对局未开始', style: pdCaption));

    final melee = g.mode == 'melee';
    final yourTurn = melee ? !g.you.submitted && g.you.alive : g.turn == s.playerId;
    final boardSize = (s.table?.rules['boardSize'] as num?)?.toInt() ?? 10;

    final remaining = g.deadlineAt == null ? null : ((g.deadlineAt! - DateTime.now().millisecondsSinceEpoch) / 1000).ceil();

    return ListView(
      padding: const EdgeInsets.all(pdSpace4),
      children: [
        Row(
          children: [
            Expanded(child: Text(melee ? '混战 · 第 ${g.round ?? 1} 轮' : '决斗', style: pdTitle)),
            if (g.phase == 'paused')
              Text('已暂停 · 对手掉线中', style: pdCaption.copyWith(color: pdWarn))
            else if (remaining != null && g.phase == 'playing')
              Text('${remaining}s',
                  style: pdNumber.copyWith(fontSize: 20, color: remaining <= 5 ? pdKill : pdInk, fontWeight: FontWeight.w700)),
          ],
        ),
        const SizedBox(height: pdSpace3),
        Text('你的海空', style: pdCaption),
        BoardGrid(
          boardSize: boardSize,
          planes: [for (final p in g.you.planes) {'row': p['row'], 'col': p['col']}],
          shots: [
            for (final e in g.you.incoming)
              {'row': e['row'], 'col': e['col'], 'result': e['result']},
          ],
        ),
        const SizedBox(height: pdSpace4),
        Text(melee ? '目标棋盘（点选后用「开炮」）' : '对手海域（点一格开炮）', style: pdCaption),
        BoardGrid(
          boardSize: boardSize,
          shots: [
            for (final e in g.you.shots)
              {'row': e['row'], 'col': e['col'], 'result': e['result']},
          ],
          highlight: _selected,
          onTapCell: melee ? (c) => setState(() => _selected = c) : (!yourTurn ? null : _fire),
        ),
        const SizedBox(height: pdSpace4),
        if (!g.you.alive)
          Text('你已出局，可继续观看', style: pdCaption.copyWith(color: pdInkSoft))
        else if (melee && g.you.submitted)
          Text('已开炮，等待其他人…', style: pdCaption.copyWith(color: pdOk))
        else if (melee)
          Row(
            children: [
              Expanded(
                child: FilledButton(
                  style: pdPrimaryButton(),
                  onPressed: _selected == null ? null : () => _fire(_selected!),
                  child: const Text('开炮'),
                ),
              ),
              const SizedBox(width: pdSpace3),
              Text('点一格选中，再按「开炮」', style: pdCaption),
            ],
          )
        else if (!yourTurn)
          Text('等待对手落子…', style: pdCaption),
        if (s.error != null) ...[
          const SizedBox(height: pdSpace3),
          Text(s.error!, style: pdCaption.copyWith(color: pdKill)),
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
                Text('击落 ${o.planesDestroyed}', style: pdCaption),
                if (!o.alive) Text(' · 出局', style: pdCaption.copyWith(color: pdKill)),
              ],
            ),
          ),
      ],
    );
  }
}
