/// 自动摆放（packages/shared/src/placement.ts 直译）。
/// 随机性只来自传入的 rng；同一随机序列两端回放结果一致。
library;

import 'rules.dart';
import 'types.dart';

const int _maxAttempts = 200;

/// 返回 planeCount 个互不重叠、全在棋盘内的机头。
List<Cell> autoPlace(int boardSize, int planeCount, double Function() rng) {
  final all = <Cell>[];
  for (var row = 1; row <= boardSize - 2; row++) {
    for (var col = 1; col <= boardSize - 2; col++) {
      all.add(Cell(row: row, col: col));
    }
  }

  for (var attempt = 0; attempt < _maxAttempts; attempt++) {
    final order = all.toList();
    for (var i = order.length - 1; i > 0; i--) {
      final j = (rng() * (i + 1)).floor();
      final tmp = order[i];
      order[i] = order[j];
      order[j] = tmp;
    }
    final used = <String>{};
    final heads = <Cell>[];
    for (final head in order) {
      final cells = cellsOfPlane(head);
      if (cells.any((c) => used.contains(c.key))) continue;
      for (final c in cells) {
        used.add(c.key);
      }
      heads.add(head);
      if (heads.length == planeCount) return heads;
    }
  }

  // 保底：机头取 (1+3i, 1+3j) 的整齐网格，行优先。
  final perAxis = ((boardSize - 3) / 3).floor() + 1;
  final heads = <Cell>[];
  for (var i = 0; i < perAxis && heads.length < planeCount; i++) {
    for (var j = 0; j < perAxis && heads.length < planeCount; j++) {
      heads.add(Cell(row: 1 + 3 * i, col: 1 + 3 * j));
    }
  }
  return heads;
}
