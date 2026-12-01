/// 插屏频控（§廿二.4 / 计划 Task 29）：只在"结算 → 返回大厅"触发，对局内任何
/// 路径不得调用。计数存 SharedPreferences（key 见下），判定逻辑是纯函数——
/// 与 apps/mini/src/ads/rewarded.ts 的同名口径一致（≥3 局 && 距上次 ≥5min）。
library;

import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

const String interstitialKey = 'plane-duel:interstitial';

class InterstitialStat {
  const InterstitialStat({required this.games, required this.lastShownAtMs});
  final int games; // 自上次展示以来的局数
  final int lastShownAtMs; // 上次展示时刻（0 = 从没展示）

  Map<String, Object?> toJson() => {'games': games, 'lastShownAtMs': lastShownAtMs};

  @override
  bool operator ==(Object other) =>
      other is InterstitialStat && other.games == games && other.lastShownAtMs == lastShownAtMs;

  @override
  int get hashCode => Object.hash(games, lastShownAtMs);

  static InterstitialStat? fromJson(Object? raw) {
    if (raw is! Map) return null;
    return InterstitialStat(games: (raw['games'] as num?)?.toInt() ?? 0, lastShownAtMs: (raw['lastShownAtMs'] as num?)?.toInt() ?? 0);
  }
}

InterstitialStat bumpGames(InterstitialStat? s) =>
    InterstitialStat(games: (s?.games ?? 0) + 1, lastShownAtMs: s?.lastShownAtMs ?? 0);

bool interstitialDue(InterstitialStat? s, int nowMs, {int minGames = 3, int minGapMs = 5 * 60 * 1000}) {
  if (s == null || s.games < minGames) return false;
  return nowMs - s.lastShownAtMs >= minGapMs;
}

/// 展示门（Review Focus：对局内不得插屏）：只有 result/lobby 两段可能放行；
/// duel/place/waiting 一律拒绝——就算计数早已满足。
bool shouldShowInterstitial({required String stage, required InterstitialStat? stat, required int nowMs}) {
  if (stage != 'result' && stage != 'lobby') return false;
  return interstitialDue(stat, nowMs);
}

/// 存取包装（SharedPreferences 只在这层出现；判定全在上面纯函数里）。
class InterstitialPrefs {
  InterstitialPrefs({SharedPreferences? prefs}) : _prefs = prefs;
  SharedPreferences? _prefs;

  Future<SharedPreferences> get _p async => _prefs ??= await SharedPreferences.getInstance();

  Future<InterstitialStat?> load() async {
    final p = await _p;
    final raw = p.getString(interstitialKey);
    if (raw == null) return null;
    try {
      return InterstitialStat.fromJson(jsonDecode(raw));
    } catch (_) {
      return null;
    }
  }

  Future<void> save(InterstitialStat s) async {
    final p = await _p;
    await p.setString(interstitialKey, jsonEncode(s.toJson()));
  }
}
