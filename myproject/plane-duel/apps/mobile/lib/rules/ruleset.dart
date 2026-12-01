/// 规则预设与校验（packages/shared/src/ruleset.ts 直译）。
library;

const int boardMin = 6;
const int boardMax = 16;
const int planeHardMax = 6;
const double maxDensity = 0.3;
const List<int> turnSecondsList = [10, 15, 20, 30, 45, 60];

class RuleSet {
  const RuleSet({required this.boardSize, required this.planeCount, required this.turnSeconds, required this.hintAllowed});
  final int boardSize;
  final int planeCount;
  final int turnSeconds;
  final bool hintAllowed;

  Map<String, Object?> toJson() => {
        'boardSize': boardSize,
        'planeCount': planeCount,
        'turnSeconds': turnSeconds,
        'hintAllowed': hintAllowed,
      };
}

const Map<String, RuleSet> presets = {
  'beginner': RuleSet(boardSize: 8, planeCount: 1, turnSeconds: 30, hintAllowed: true),
  'standard': RuleSet(boardSize: 10, planeCount: 1, turnSeconds: 20, hintAllowed: true),
  'advanced': RuleSet(boardSize: 12, planeCount: 2, turnSeconds: 20, hintAllowed: false),
  'expert': RuleSet(boardSize: 14, planeCount: 3, turnSeconds: 15, hintAllowed: false),
};

const Map<String, String> presetLabels = {
  'beginner': '新手',
  'standard': '标准',
  'advanced': '进阶',
  'expert': '专家',
};

/// 与 JS 同式的浮点 floor：((0.3 * n) * n) / 9。
int maxPlanes(int boardSize) {
  final densityCap = ((maxDensity * boardSize) * boardSize / 9).floor();
  return planeHardMax < densityCap ? planeHardMax : densityCap;
}

class ValidateResult {
  const ValidateResult.ok(this.rules) : reason = null;
  const ValidateResult.fail(this.reason) : rules = null;
  final RuleSet? rules;
  final String? reason; // 'shape'|'boardSize'|'planeCount'|'turnSeconds'

  Map<String, Object?> toJson() =>
      rules != null ? {'ok': true, 'rules': rules!.toJson()} : {'ok': false, 'reason': reason};

  @override
  bool operator ==(Object other) =>
      other is ValidateResult &&
      other.reason == reason &&
      (rules == other.rules || (rules != null && other.rules != null && _mapEq(rules!.toJson(), other.rules!.toJson())));
  @override
  int get hashCode => Object.hash(reason, rules?.toJson());

  static bool _mapEq(Map<String, Object?> a, Map<String, Object?> b) {
    if (a.length != b.length) return false;
    for (final k in a.keys) {
      if (b[k] != a[k]) return false;
    }
    return true;
  }
}

/// 校验未知输入是否为合法 RuleSet，返回只含四个字段的新对象。
/// 检查顺序：shape → boardSize → planeCount → turnSeconds。
ValidateResult validateRuleSet(Object? input) {
  if (input is! Map) return const ValidateResult.fail('shape');
  final o = input;
  if (!(o.containsKey('boardSize') && o.containsKey('planeCount') && o.containsKey('turnSeconds') && o.containsKey('hintAllowed'))) {
    return const ValidateResult.fail('shape');
  }
  final boardSize = o['boardSize'];
  final planeCount = o['planeCount'];
  final turnSeconds = o['turnSeconds'];
  final hintAllowed = o['hintAllowed'];
  if (hintAllowed is! bool) return const ValidateResult.fail('shape');
  if (boardSize is! int || boardSize < boardMin || boardSize > boardMax) {
    return const ValidateResult.fail('boardSize');
  }
  if (planeCount is! int || planeCount < 1 || planeCount > maxPlanes(boardSize)) {
    return const ValidateResult.fail('planeCount');
  }
  if (turnSeconds is! int || !turnSecondsList.contains(turnSeconds)) {
    return const ValidateResult.fail('turnSeconds');
  }
  return ValidateResult.ok(RuleSet(boardSize: boardSize, planeCount: planeCount, turnSeconds: turnSeconds, hintAllowed: hintAllowed));
}

/// 布阵阶段时长（秒）：30 + 15 × 飞机数。
int placeSeconds(RuleSet rules) => 30 + 15 * rules.planeCount;

/// 飞机格数占棋盘总格数的比例。
double planeDensity(RuleSet rules) => (rules.planeCount * 9) / (rules.boardSize * rules.boardSize);

bool isCapacity(Object? n) => n == 2 || n == 3 || n == 4;
