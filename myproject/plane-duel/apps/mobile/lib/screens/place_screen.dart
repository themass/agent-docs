/// 摆放屏：棋盘 + 自动摆放 + 提交（§6.5 对局流第二段）。
/// 拖拽微调留到 Task 28 的 painter 落地后接入；先保"自动摆放 → 就绪"闭环。
library;

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../rules/placement.dart';
import '../rules/types.dart';
import '../theme.dart';
import '../widgets/board_grid.dart';

class PlaceScreen extends StatefulWidget {
  const PlaceScreen({super.key, required this.app});
  final AppState app;

  @override
  State<PlaceScreen> createState() => _PlaceScreenState();
}

class _PlaceScreenState extends State<PlaceScreen> {
  List<Cell>? _draft;
  int _rngCursor = 0;

  AppState get app => widget.app;

  int get _boardSize {
    final rules = app.store.state.table?.rules;
    return rules == null ? 10 : (rules['boardSize'] as num).toInt();
  }

  int get _planeCount {
    final rules = app.store.state.table?.rules;
    return rules == null ? 1 : (rules['planeCount'] as num).toInt();
  }

  void _reroll() {
    setState(() {
      _draft = autoPlace(_boardSize, _planeCount, () {
          // 与 H5 一致的可重复随机（测试/回放友好）：线性同余即可，摆法只求合法
          _rngCursor = (_rngCursor * 1103515245 + 12345) & 0x7fffffff;
          return _rngCursor / 0x7fffffff;
        });
    });
  }

  @override
  Widget build(BuildContext context) {
    final g = app.store.state.game;
    final submitted = g != null && g.you.planes.isNotEmpty;
    if (_draft == null && !submitted) _reroll();

    final placed = submitted
        ? g.you.planes
        : [for (final c in (_draft ?? const <Cell>[])) {'row': c.row, 'col': c.col}];

    return ListView(
      padding: const EdgeInsets.all(pdSpace4),
      children: [
        Row(
          children: [
            Expanded(child: Text(app.tr('place.title'), style: pdTitle)),
            Text('${app.tr('lobby.roomCode')} ${app.store.state.table?.roomCode ?? ''}', style: pdCaption),
          ],
        ),
        const SizedBox(height: pdSpace3),
        BoardGrid(boardSize: _boardSize, planes: placed),
        const SizedBox(height: pdSpace4),
        if (submitted)
          Text(app.tr('common.readyWait'), style: pdCaption.copyWith(color: pdOk))
        else
          Row(
            children: [
              OutlinedButton(style: pdGhostButton(), onPressed: _reroll, child: Text(app.tr('place.rearrange'))),
              const SizedBox(width: pdSpace3),
              Expanded(
                // 摆放页英雄动作 = 就绪（金色），换摆法降为次级
                child: FilledButton(
                  style: pdMainButton(),
                  onPressed: () => app.send({
                    'type': 'placePlane',
                    'planes': [for (final c in _draft ?? const <Cell>[]) {'row': c.row, 'col': c.col}],
                  }),
                  child: Text(app.tr('place.ready')),
                ),
              ),
            ],
          ),
        const SizedBox(height: pdSpace3),
        TextButton(onPressed: () => app.send({'type': 'leaveRoom'}), child: Text(app.tr('place.leave'))),
      ],
    );
  }
}
