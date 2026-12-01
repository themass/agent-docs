/// 纯函数游戏规则（packages/shared/src/rules.ts 直译）。
/// 无 IO、无时间、无随机；棋盘尺寸一律走参数，不读常量。
library;

import 'types.dart';

/// 一架飞机的 9 格（以机头为中心的 3×3）。不检查越界。
List<Cell> cellsOfPlane(Cell head) {
  final cells = <Cell>[];
  for (var row = head.row - 1; row <= head.row + 1; row++) {
    for (var col = head.col - 1; col <= head.col + 1; col++) {
      cells.add(Cell(row: row, col: col));
    }
  }
  return cells;
}

/// 机头能否让整架飞机落在棋盘内（合法范围 1..boardSize-2）。
bool isPlacementValid(Cell head, int boardSize) {
  return head.row >= 1 && head.row <= boardSize - 2 && head.col >= 1 && head.col <= boardSize - 2;
}

class PlacementCheck {
  const PlacementCheck._(this.ok, this.reason);
  const PlacementCheck.ok() : this._(true, null);
  const PlacementCheck.fail(String reason) : this._(false, reason);
  final bool ok;
  final String? reason;

  Map<String, Object?> toJson() => ok ? {'ok': true} : {'ok': false, 'reason': reason};

  @override
  bool operator ==(Object other) => other is PlacementCheck && other.ok == ok && other.reason == reason;
  @override
  int get hashCode => Object.hash(ok, reason);
}

/// 校验一组机头。检查顺序即优先级：count → outOfBounds → overlap。
PlacementCheck checkPlacement(List<Cell> heads, int boardSize, int planeCount) {
  if (heads.length != planeCount) return const PlacementCheck.fail('count');
  for (final head in heads) {
    if (!isPlacementValid(head, boardSize)) return const PlacementCheck.fail('outOfBounds');
  }
  final seen = <String>{};
  for (final head in heads) {
    for (final cell in cellsOfPlane(head)) {
      if (!seen.add(cell.key)) return const PlacementCheck.fail('overlap');
    }
  }
  return const PlacementCheck.ok();
}

class ShotResolution {
  const ShotResolution._(this.result, this.planeId);
  const ShotResolution.miss() : this._('miss', null);
  const ShotResolution.body(String planeId) : this._('body', planeId);
  const ShotResolution.head(String planeId) : this._('head', planeId);
  final String result;
  final String? planeId;

  Map<String, Object?> toJson() => planeId == null ? {'result': result} : {'result': result, 'planeId': planeId};

  @override
  bool operator ==(Object other) => other is ShotResolution && other.result == result && other.planeId == planeId;
  @override
  int get hashCode => Object.hash(result, planeId);
}

/// 一炮打在 planes 上的结果。必须先判机头再判机身：机头也在 9 格里，
/// 顺序反了会把机头误判成 body。
ShotResolution resolveShot(List<Plane> planes, Cell cell) {
  final target = cell.key;
  for (final plane in planes) {
    if (plane.head.key == target) return ShotResolution.head(plane.id);
  }
  for (final plane in planes) {
    for (final c in cellsOfPlane(plane.head)) {
      if (c.key == target) return ShotResolution.body(plane.id);
    }
  }
  return const ShotResolution.miss();
}

/// 由已命中的机身格推导可能的机头位置：8 邻域内的合法位置（不含命中格本身），
/// 多个命中取交集；无命中时返回全部合法位置。
List<Cell> candidateHeads(List<Cell> bodyHits, int boardSize) {
  List<Cell> allValid() {
    final out = <Cell>[];
    for (var row = 1; row <= boardSize - 2; row++) {
      for (var col = 1; col <= boardSize - 2; col++) {
        out.add(Cell(row: row, col: col));
      }
    }
    return out;
  }

  if (bodyHits.isEmpty) return allValid();
  var candidates = allValid();
  for (final hit in bodyHits) {
    final hitKey = hit.key;
    candidates = candidates
        .where((h) => h.key != hitKey && cellsOfPlane(h).any((c) => c.key == hitKey))
        .toList();
    if (candidates.isEmpty) break;
  }
  return candidates;
}

/// 所有飞机都被击落 ⇒ 该方输。空列表视为已结束（防御性）。
bool isAllPlanesDestroyed(List<Plane> planes, List<String> destroyedPlaneIds) {
  return planes.every((p) => destroyedPlaneIds.contains(p.id));
}

/// 这一格是否已经打过。
bool isRepeatShot(Set<String> shotKeys, Cell cell) => shotKeys.contains(cell.key);

/// 棋盘上所有未打过的格子（超时代打用）。
List<Cell> unshotCells(int boardSize, Set<String> shotKeys) {
  final out = <Cell>[];
  for (var row = 0; row < boardSize; row++) {
    for (var col = 0; col < boardSize; col++) {
      final cell = Cell(row: row, col: col);
      if (!shotKeys.contains(cell.key)) out.add(cell);
    }
  }
  return out;
}
