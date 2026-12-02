// 九屏冒烟测试（Task 27）：登录屏 pump、大厅出现"开始对决"，对局流分段纯函数。
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/app_state.dart';
import 'package:plane_duel/main.dart';
import 'package:plane_duel/net/auth.dart';
import 'package:plane_duel/rules/campaign.dart';
import 'package:plane_duel/screens/lobby_screen.dart';

/// 离线 AuthClient：不触网、不碰 secure storage。
class FakeAuth extends AuthClient {
  FakeAuth() : super(dio: Dio());
  @override
  Future<void> load() async {}
  @override
  Future<void> clear() async {}
}

void main() {
  testWidgets('登录屏 pump：出现标题与登录按钮', (tester) async {
    // 注入离线 AppState：不碰 secure storage，bootstrap 立刻回（无 token → 登录页）
    await tester.pumpWidget(PlaneDuelApp(app: AppState(auth: FakeAuth())));
    await tester.pump(); // bootstrap future
    await tester.pump(); // 登录页首帧
    expect(find.text('登录飞机对决'), findsOneWidget);
    expect(find.widgetWithText(FilledButton, '登录'), findsOneWidget);
  });

  testWidgets('大厅：段位卡 + 开始对决 + 金币条 + 好友房', (tester) async {
    final app = AppState(auth: FakeAuth());
    app.store.apply({'type': 'ready', 'playerId': 'me', 'token': '', 'nickname': '海鸥'});
    app.store.apply({
      'type': 'profile',
      'profile': {
        'nickname': '海鸥',
        'rank': {'tier': 2, 'stars': 1, 'lossStreak': 0},
        'season': 1,
        'stats': {'wins': 3, 'losses': 1, 'totalHits': 20, 'bestTier': 2, 'bestStars': 1, 'streak': 2, 'scoringGames': 4},
        'recent': <Object>[],
        'coins': 120,
      },
    });
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(body: LobbyScreen(app: app, onZone: (_) {})),
    ));
    await tester.pump();
    // 英雄按钮：主句「开始对决」+ 副句带上次档位
    expect(find.text('开始对决'), findsOneWidget);
    expect(find.text('当前战区 · 标准'), findsOneWidget);
    expect(find.text('120'), findsOneWidget);
    expect(find.text('海鸥'), findsWidgets);
    // 好友房区在折叠线下：ListView 懒构建，滚到可见再断言
    await tester.dragUntilVisible(find.text('好友房'), find.byType(ListView), const Offset(0, -120));
    expect(find.text('好友房'), findsOneWidget);
    await tester.dragUntilVisible(find.text('加入好友房'), find.byType(ListView), const Offset(0, -120));
    expect(find.text('加入好友房'), findsOneWidget);
  });

  testWidgets('大厅：打卡条（注入态）+ 闯关入口', (tester) async {
    final app = AppState(auth: FakeAuth());
    app.store.apply({'type': 'ready', 'playerId': 'me', 'token': '', 'nickname': '海鸥'});
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: LobbyScreen(
          app: app,
          onZone: (_) {},
          onCampaign: () {},
          loadCheckin: () async => CheckinView(streak: 2, canCheckin: true, nextReward: 40),
        ),
      ),
    ));
    await tester.pump(); // checkin future
    expect(find.text('连击 2 天 · 打卡 +40'), findsOneWidget);
    // 闯关卡在折叠线下：懒构建，滚到可见再断言
    await tester.dragUntilVisible(find.text('闯关'), find.byType(ListView), const Offset(0, -120));
    expect(find.text('闯关'), findsOneWidget);
  });

  testWidgets('大厅：离线取不到打卡 → 打卡条隐藏（闯关入口仍在）', (tester) async {
    final app = AppState(auth: FakeAuth());
    app.store.apply({'type': 'ready', 'playerId': 'me', 'token': '', 'nickname': '海鸥'});
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: LobbyScreen(app: app, onZone: (_) {}, onCampaign: () {}, loadCheckin: () async => throw Exception('404')),
      ),
    ));
    await tester.pump();
    await tester.pump();
    expect(find.textContaining('打卡'), findsNothing);
    await tester.dragUntilVisible(find.text('闯关'), find.byType(ListView), const Offset(0, -120));
    expect(find.text('闯关'), findsOneWidget);
  });

  test('对局流分段：waiting/place/duel/result/closed', () {
    expect(PlaneDuelFlow.stage(roomClosed: false, hasTable: false), isNull);
    expect(PlaneDuelFlow.stage(roomClosed: false, hasTable: true), 'waiting');
    expect(PlaneDuelFlow.stage(roomClosed: false, hasTable: true, hasLastResult: true), 'result');
    expect(PlaneDuelFlow.stage(roomClosed: false, hasTable: true, hasLastResult: true, resultDismissed: true), 'waiting');
    expect(PlaneDuelFlow.stage(roomClosed: false, hasTable: true, tablePhase: 'inGame', hasGame: true, gamePhase: 'placing'), 'place');
    expect(PlaneDuelFlow.stage(roomClosed: false, hasTable: true, tablePhase: 'inGame', hasGame: true, gamePhase: 'playing'), 'duel');
    expect(PlaneDuelFlow.stage(roomClosed: false, hasTable: true, tablePhase: 'inGame', hasGame: true, gamePhase: 'paused'), 'duel');
    expect(PlaneDuelFlow.stage(roomClosed: false, hasTable: true, tablePhase: 'inGame', hasGame: true, gamePhase: 'finished', hasLastResult: true), 'result');
    expect(PlaneDuelFlow.stage(roomClosed: true, hasTable: true), 'closed');
  });
}
