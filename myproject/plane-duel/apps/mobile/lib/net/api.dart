/// 游戏 HTTP 读接口（/api/game/v1/**，鉴权同 WS：Vpn-Token 头）。
/// apps/client/src/net/http.ts 直译（fetch → dio）。
///
/// WS 的 profile.now 刻意不带 recent（对局历史见 api.md），档案页的近期战绩
/// 从这里拉：GET /matches/recent → `GameResponse<List<MatchBrief>>`，映射成
/// GameSummary 喂档案页。
library;

import 'package:dio/dio.dart';

import '../rules/campaign.dart';

/// 线上 API 基址（nginx /vvv 前缀，域名 game.sspacee.com）。
const String defaultApiBase = 'https://game.sspacee.com/vvv/api/game/v1';

// ---------------------------------------------------------------- 打卡（ops spec §5.1）

/// GET /coins/checkin → {streak,canCheckin,nextReward}（服务端权威）。
/// 失败抛错由大厅静默处理（整条打卡条隐藏，与 H5/小程序同语义）。
Future<CheckinView> fetchCheckin(String token, {Dio? dio}) async {
  final body = await _get('/coins/checkin', token, dio);
  final d = (body['data'] as Map).cast<String, dynamic>();
  return CheckinView(
    streak: (d['streak'] as num).toInt(),
    canCheckin: d['canCheckin'] as bool,
    nextReward: (d['nextReward'] as num).toInt(),
  );
}

class CheckinResult {
  const CheckinResult({required this.granted, required this.balance, required this.streak, required this.nextReward});
  final int granted;
  final int balance;
  final int streak;
  final int nextReward;
}

/// POST /coins/checkin → {granted,balance,streak,nextReward}。
/// granted=0 是幂等重放不是错误（服务端按 day_key 去重）。
Future<CheckinResult> postCheckin(String token, {Dio? dio}) async {
  final res = await (dio ?? Dio()).post<Map<String, dynamic>>(
    '$defaultApiBase/coins/checkin',
    options: Options(headers: {'Vpn-Token': token}, responseType: ResponseType.json),
  );
  if (res.statusCode != 200) throw Exception('HTTP ${res.statusCode}');
  final body = res.data ?? const <String, dynamic>{};
  final errno = body['errno'];
  final data = body['data'];
  if (errno != 0 || data == null) throw Exception((body['error'] as String?) ?? 'errno $errno');
  final d = (data as Map).cast<String, dynamic>();
  return CheckinResult(
    granted: (d['granted'] as num).toInt(),
    balance: (d['balance'] as num).toInt(),
    streak: (d['streak'] as num).toInt(),
    nextReward: (d['nextReward'] as num).toInt(),
  );
}

Future<Map<String, dynamic>> _get(String path, String token, Dio? dio) async {
  final res = await (dio ?? Dio()).get<Map<String, dynamic>>(
    '$defaultApiBase$path',
    options: Options(headers: {'Vpn-Token': token}, responseType: ResponseType.json),
  );
  if (res.statusCode != 200) throw Exception('HTTP ${res.statusCode}');
  final body = res.data ?? const <String, dynamic>{};
  final errno = body['errno'];
  final data = body['data'];
  if (errno != 0 || data == null) throw Exception((body['error'] as String?) ?? 'errno $errno');
  return body;
}

class MatchBrief {
  const MatchBrief({
    required this.matchId,
    required this.mode,
    required this.preset,
    required this.capacity,
    required this.startedAtMs,
    required this.endedAtMs,
    required this.finalRank,
    required this.hits,
    required this.deltaStar,
    required this.win,
    required this.scoring,
  });

  final String matchId;
  final String mode;
  final String preset;
  final int capacity;
  final int startedAtMs;
  final int endedAtMs;
  final int finalRank;
  final int hits;
  final int deltaStar;
  final int win;
  final int scoring;

  factory MatchBrief.fromJson(Map<String, dynamic> j) => MatchBrief(
        matchId: j['matchId'] as String,
        mode: j['mode'] as String,
        preset: j['preset'] as String,
        capacity: (j['capacity'] as num).toInt(),
        startedAtMs: (j['startedAtMs'] as num).toInt(),
        endedAtMs: (j['endedAtMs'] as num).toInt(),
        finalRank: (j['finalRank'] as num).toInt(),
        hits: (j['hits'] as num).toInt(),
        deltaStar: (j['deltaStar'] as num).toInt(),
        win: (j['win'] as num).toInt(),
        scoring: (j['scoring'] as num).toInt(),
      );
}

/// 与 store.ProfileView.recent 元素同形状（旧 shared GameSummary）。
class GameSummary {
  const GameSummary({
    required this.id,
    required this.at,
    required this.mode,
    required this.preset,
    required this.capacity,
    required this.rank,
    required this.withBots,
    required this.win,
    required this.hits,
    required this.delta,
  });

  final String id;
  final int at;
  final String mode;
  final String preset;
  final int capacity;
  final int rank;
  final bool withBots;
  final bool win;
  final int hits;
  final int delta;
}

/// 拉近期战绩（只含 finished=1 的局）；失败抛错由调用方静默处理（档案页有空态兜底）。
Future<List<GameSummary>> fetchRecent(String token, {int limit = 10, Dio? dio}) async {
  final res = await (dio ?? Dio()).get<Map<String, dynamic>>(
    '$defaultApiBase/matches/recent',
    queryParameters: {'limit': limit},
    options: Options(headers: {'Vpn-Token': token}, responseType: ResponseType.json),
  );
  if (res.statusCode != 200) throw Exception('HTTP ${res.statusCode}');
  final body = res.data ?? const <String, dynamic>{};
  final errno = body['errno'];
  final data = body['data'];
  if (errno != 0 || data == null) throw Exception((body['error'] as String?) ?? 'errno $errno');
  return [
    for (final m in (data as List).cast<Map<String, dynamic>>())
      MatchBrief.fromJson(m).toSummary(),
  ];
}

extension MatchBriefX on MatchBrief {
  GameSummary toSummary() => GameSummary(
        id: matchId,
        at: startedAtMs,
        mode: mode,
        preset: preset,
        capacity: capacity,
        rank: finalRank,
        // 服务端 scoring=0 ⇔ 有电脑参与（人机/练习局）
        withBots: scoring == 0,
        win: win == 1,
        hits: hits,
        delta: deltaStar,
      );
}
