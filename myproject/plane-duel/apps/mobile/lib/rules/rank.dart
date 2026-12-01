/// 段位系统（packages/shared/src/rank.ts 直译）：星制 + 隐藏 MMR 双轨。
/// MMR 从不下发给客户端（星数是显示壳，匹配按 MMR）。
library;

import 'dart:math' as math;

class RankState {
  const RankState({required this.tier, required this.stars, required this.mmr, required this.lossStreak});
  final int tier;
  final int stars;
  final int mmr;
  final int lossStreak;

  Map<String, Object?> toJson() => {'tier': tier, 'stars': stars, 'mmr': mmr, 'lossStreak': lossStreak};

  @override
  bool operator ==(Object other) =>
      other is RankState &&
      other.tier == tier &&
      other.stars == stars &&
      other.mmr == mmr &&
      other.lossStreak == lossStreak;
  @override
  int get hashCode => Object.hash(tier, stars, mmr, lossStreak);
}

const List<String> tiers = ['列兵', '新兵', '少尉', '上尉', '少校', '上校', '准将', '元帅'];
const int tierMarshal = 7; // 元帅无星数上限，按星数排名
const List<int> _starCaps = [3, 3, 5, 5, 5, 5, 5, 5];

/// 该段位的星数上限（stars ∈ [0, cap)；元帅 Infinity）。
double starCap(int tier) => tier >= tierMarshal ? double.infinity : _starCaps[tier].toDouble();

String tierLabel(int tier) => tiers[tier < 0 ? 0 : (tier > tierMarshal ? tierMarshal : tier)];

const int initialMmr = 1200;

RankState initialRank() => const RankState(tier: 0, stars: 0, mmr: initialMmr, lossStreak: 0);

// ---------------------------------------------------------------- Elo

const int eloK = 32;

/// 与 JS Math.round 同口径：floor(x + 0.5)（正半进位；Dart 的 .round() 是远离零，不能用）。
int _round(double x) => (x + 0.5).floor();

double eloExpected(int mmr, int opponentMmr) => 1 / (1 + math.pow(10, (opponentMmr - mmr) / 400));

/// K=32 的 Elo 增量，四舍五入（与 JS Math.round 对齐）。
int eloDelta(int mmr, int opponentMmr, int score) => _round(eloK.toDouble() * (score - eloExpected(mmr, opponentMmr)));

// ---------------------------------------------------------------- 升降星

class RankApply {
  const RankApply(this.state, this.delta);
  final RankState state;
  final int delta;
}

/// 一局计分局的星数结算：
/// - 胜：+1 星；星满晋级、新段 0 星、MMR 补 40；元帅无上限
/// - 负：−1 星；0 星降一级并落到满星；列兵 0 星不跌（垫底保护）
/// - 保星局：连败满 3 场的那一败不扣星，计数器随后清零
RankApply applyOutcome(RankState prev, String outcome, int opponentMmr) {
  if (outcome == 'win') {
    var tier = prev.tier;
    var stars = prev.stars;
    var mmr = prev.mmr + eloDelta(prev.mmr, opponentMmr, 1);
    if (prev.tier >= tierMarshal) {
      stars = prev.stars + 1;
    } else if (prev.stars + 1 >= starCap(prev.tier)) {
      tier = prev.tier + 1;
      stars = 0;
      mmr += 40; // 升段同向微调（spec §21.2）
    } else {
      stars = prev.stars + 1;
    }
    return RankApply(RankState(tier: tier, stars: stars, mmr: mmr, lossStreak: 0), 1);
  }

  final mmr = prev.mmr + eloDelta(prev.mmr, opponentMmr, 0);
  final lossStreak = prev.lossStreak + 1;
  if (lossStreak >= 3) {
    return RankApply(RankState(tier: prev.tier, stars: prev.stars, mmr: mmr, lossStreak: 0), 0);
  }
  if (prev.stars > 0) {
    return RankApply(RankState(tier: prev.tier, stars: prev.stars - 1, mmr: mmr, lossStreak: lossStreak), -1);
  }
  if (prev.tier == 0) {
    return RankApply(RankState(tier: 0, stars: 0, mmr: mmr, lossStreak: lossStreak), 0);
  }
  final tier = prev.tier - 1;
  return RankApply(
    RankState(tier: tier, stars: starCap(tier).toInt() - 1, mmr: mmr, lossStreak: lossStreak),
    -1,
  );
}

// ---------------------------------------------------------------- 匹配分桶

const int mmrBucketSize = 120;
const int matchRelaxMs = 15000;

/// 与 JS Math.round 同口径（正半进位）。
int _roundHalfUp(double x) => (x + 0.5).floor();

int mmrBucket(int mmr) => _roundHalfUp(mmr / mmrBucketSize);

/// 同桶立即放行；跨桶按桶距逐级放宽（相邻 15s、隔两桶 30s…）。
bool matchRelaxGate(int mmrA, int mmrB, int waitedMs) {
  final gap = (mmrBucket(mmrA) - mmrBucket(mmrB)).abs();
  if (gap == 0) return true;
  return waitedMs >= matchRelaxMs * gap;
}
