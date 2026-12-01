/// 协议与领域类型（对应 packages/shared/src/types.ts）。
///
/// 硬约束：对方飞机的机头坐标任何时刻都不得下发到对手——
/// 所有"对手视角"类型里都不允许出现 planes。
library;

class Cell {
  const Cell({required this.row, required this.col});
  final int row;
  final int col;

  String get key => '$row,$col';

  @override
  bool operator ==(Object other) => other is Cell && other.row == row && other.col == col;
  @override
  int get hashCode => Object.hash(row, col);
  @override
  String toString() => '($row,$col)';
}

/// 一架 3×3 飞机：机身 8 格由 head 推导，不落库。
class Plane {
  const Plane({required this.id, required this.head});
  final String id;
  final Cell head;
}
