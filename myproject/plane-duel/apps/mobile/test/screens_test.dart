// 九屏冒烟测试（Task 27）：登录屏 pump、大厅出现"开始对决"，对局流分段纯函数。
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/app_state.dart';
import 'package:plane_duel/i18n/locale.dart';
import 'package:plane_duel/main.dart';
import 'package:plane_duel/net/auth.dart';
import 'package:plane_duel/net/store.dart';
import 'package:plane_duel/rules/campaign.dart';
import 'package:plane_duel/screens/coins_screen.dart';
import 'package:plane_duel/screens/lobby_screen.dart';
import 'package:plane_duel/screens/login_screen.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// 离线 AuthClient：不触网、不碰 secure storage。
class FakeAuth extends AuthClient {
  FakeAuth() : super(dio: Dio());
  @override
  Future<void> load() async {}
  @override
  Future<void> clear() async {}
}

void main() {
  // i18n（2026-12-04）：flutter_test 的设备 locale 默认 en-US，会把界面翻成英文——
  // 本文件的断言是中文词表值，所以钉住设备语言为 zh（LocaleState 无 prefs 时按它归一）。
  final zhDevice = PlatformLocale.current;
  setUpAll(() {
    SharedPreferences.setMockInitialValues({});
    PlatformLocale.current = () => const LocaleTag('zh', 'CN');
  });
  tearDownAll(() => PlatformLocale.current = zhDevice);

  testWidgets('登录屏 pump：出现标题与登录按钮', (tester) async {
    // 注入离线 AppState：不碰 secure storage，bootstrap 立刻回（无 token → 登录页）
    await tester.pumpWidget(PlaneDuelApp(app: AppState(auth: FakeAuth())));
    // bootstrap 含 locale 懒取 prefs 的多次 await 往返：泵到登录页出现（spinner 会无限动画，不能用 pumpAndSettle）
    for (var i = 0; i < 30 && find.byType(LoginScreen).evaluate().isEmpty; i++) {
      await tester.pump();
    }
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
    expect(find.text('上次：标准'), findsOneWidget); // lobby.heroSub（zh 词表值）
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
    expect(find.text('连签 2 天 · 打卡 +40'), findsOneWidget); // checkin.streakBar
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

  // 回归：服务端下发 daily（运营层每日配额）时金币页必须能渲染——
  // _quotaRow 的 LinearProgressIndicator 若不包 Expanded，裸 Row 下 CustomPaint
  // 拿到无限宽约束抛断言崩溃（2026-12-03 golden 渲染发现，已修）。
  testWidgets('金币页：下发 daily 配额时渲染四条 quotaRow 不崩', (tester) async {
    final app = AppState(auth: FakeAuth());
    app.store.apply({'type': 'ready', 'playerId': 'me', 'token': '', 'nickname': '海鸥'});
    final s = app.store.state;
    s.coins = 128;
    s.coinLedger = CoinLedger(
      balance: 128,
      entries: [
        {'reason': 'login', 'delta': 50, 'at': 1733000000000},
        {'reason': 'ticket-fee', 'delta': -5, 'at': 1733001000000},
      ],
      daily: {'day': '2026-12-03', 'loginDone': true, 'gameGrants': 3, 'ticketPlays': 1, 'adGrants': 2, 'netGain': 60},
      at: 1733002000000,
    );
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(body: SafeArea(child: CoinsScreen(app: app))),
    ));
    await tester.pumpAndSettle();
    // 四条 quotaRow 的用量/上限文本都在 → daily 真正下发并渲染
    expect(find.text('3/20'), findsOneWidget); // 对局奖励 gameGrants
    expect(find.text('1/20'), findsOneWidget); // 门票局 ticketPlays
    expect(find.text('2/5'), findsOneWidget); // 广告奖励 adGrants
    expect(find.text('60/500'), findsOneWidget); // 当日净收益上限 netGain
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
