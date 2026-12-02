// 运营层纯函数（ops plan Task 12）：checkinBarText / campaignGroups——
// packages/shared/test/ops.test.ts 的同口径字面量（三端文案逐字一致）。
import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/net/api.dart';
import 'package:plane_duel/net/protocol.dart';
import 'package:plane_duel/rules/campaign.dart';

/// 假 transport：拦截器直接 resolve，不触网（api.dart 的 checkin 三态与 errno 闸门）。
Dio fakeDio(Map<String, dynamic> body, {int status = 200}) {
  final dio = Dio();
  dio.interceptors.add(InterceptorsWrapper(
    onRequest: (req, handler) =>
        handler.resolve(Response(requestOptions: req, statusCode: status, data: body)),
  ));
  return dio;
}

void main() {
  group('checkin HTTP（ops plan Task 12）', () {
    test('GET /coins/checkin errno=0 → CheckinView 三字段', () async {
      final v = await fetchCheckin('t', dio: fakeDio({
        'errno': 0,
        'data': {'streak': 3, 'canCheckin': true, 'nextReward': 40},
      }));
      expect(v.streak, 3);
      expect(v.canCheckin, true);
      expect(v.nextReward, 40);
    });

    test('errno!=0 抛服务端文案（旧 jar 404 文案也不静默）', () async {
      await expectLater(
        fetchCheckin('t', dio: fakeDio({'errno': 404, 'error': '打卡未开放'})),
        throwsA(predicate((e) => e is Exception && e.toString().contains('打卡未开放'))),
      );
    });

    test('POST 成功回 {granted,balance,streak,nextReward}', () async {
      final r = await postCheckin('t', dio: fakeDio({
        'errno': 0,
        'data': {'granted': 40, 'balance': 160, 'streak': 4, 'nextReward': 50},
      }));
      expect(r.granted, 40);
      expect(r.balance, 160);
      expect(r.streak, 4);
      expect(r.nextReward, 50);
    });
  });

  test('campaign.state evt → campaignState 消息（null bestMoves → null）', () {
    final out = fromEvt('campaign.state', {
      'levels': [
        {'seq': 1, 'won': true, 'bestMoves': 9},
        {'seq': 2, 'won': false, 'bestMoves': null},
      ],
      'next': 3,
    }, AuthFlag());
    expect(out.single['type'], 'campaignState');
    expect(out.single['next'], 3);
    final levels = (out.single['levels'] as List).cast<Map<String, dynamic>>();
    expect(levels[0]['won'], true);
    expect(levels[1]['bestMoves'], null);
  });

  group('checkinBarText', () {
    test('已打卡', () {
      expect(checkinBarText(CheckinView(streak: 3, canCheckin: false, nextReward: 50)),
          '今日已打卡 · 连击 3 天 · 明日 +50');
    });
    test('未打卡有连击', () {
      expect(checkinBarText(CheckinView(streak: 2, canCheckin: true, nextReward: 40)),
          '连击 2 天 · 打卡 +40');
    });
    test('首日未打卡', () {
      expect(checkinBarText(CheckinView(streak: 0, canCheckin: true, nextReward: 20)), '今日打卡 +20');
    });
  });

  group('campaignGroups（三态与服务端严格解锁同口径）', () {
    test('无进度：首关可打其余锁定，4 章各 5 关', () {
      final g = campaignGroups(campaignLevels, const []);
      expect(g.length, 4);
      expect(g.map((c) => c.items.length).toList(), [5, 5, 5, 5]);
      expect(g[0].items[0].state, CampaignLevelState.available);
      expect(g[0].items[1].state, CampaignLevelState.locked);
    });

    test('通关 1：1 为 cleared、2 解锁、3 锁定', () {
      final g = campaignGroups(campaignLevels, const [(seq: 1, won: true, bestMoves: 9)]);
      expect(g[0].items[0].state, CampaignLevelState.cleared);
      expect(g[0].items[1].state, CampaignLevelState.available);
      expect(g[0].items[2].state, CampaignLevelState.locked);
    });

    test('输过未通关：同关重开（不惩罚）', () {
      final g = campaignGroups(campaignLevels, const [(seq: 1, won: false, bestMoves: null)]);
      expect(g[0].items[0].state, CampaignLevelState.available);
      expect(g[0].items[1].state, CampaignLevelState.locked);
    });

    test('全通：末关 cleared，无 available', () {
      final states = [for (var i = 1; i <= 20; i++) (seq: i, won: true, bestMoves: 10)];
      final g = campaignGroups(campaignLevels, states);
      expect(g[3].items[4].state, CampaignLevelState.cleared);
      expect(g.every((c) => c.items.every((i) => i.state != CampaignLevelState.available)), true);
    });

    test('目录 = V005 种子镜像：20 关、label「第 N 关」（带空格）、章 5 关一组', () {
      expect(campaignLevels.length, 20);
      expect(campaignLevels.first.label, '第 1 关');
      expect(campaignLevels.last.label, '第 20 关');
      expect(campaignLevels[4].chapter, 1);
      expect(campaignLevels[5].chapter, 2);
    });
  });
}
