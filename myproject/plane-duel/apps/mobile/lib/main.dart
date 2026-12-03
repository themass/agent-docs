/// 应用入口：planeduel 主题 + 流程路由（§6.5）+ 底部导航 3 tab（对决/档案/更多）。
library;

import 'package:flutter/material.dart';

import 'app_state.dart';
import 'net/store.dart';
import 'screens/campaign_screen.dart';
import 'screens/coins_screen.dart';
import 'screens/duel_screen.dart';
import 'screens/lobby_screen.dart';
import 'screens/login_screen.dart';
import 'screens/me_screen.dart';
import 'screens/place_screen.dart';
import 'screens/result_screen.dart';
import 'screens/waiting_screen.dart';
import 'screens/zone_screen.dart';
import 'theme.dart';

void main() {
  runApp(const PlaneDuelApp());
}

class PlaneDuelApp extends StatelessWidget {
  const PlaneDuelApp({super.key, this.app});

  /// 测试注入离线 AppState；正式入口为 null（自建真实 AuthClient）。
  final AppState? app;

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: (app ?? AppState()).tr('app.name'),
        debugShowCheckedModeBanner: false,
        theme: pdTheme(),
        home: _Root(app: app ?? AppState()),
      );
}

/// 登录态 + 对局流的顶层路由：store 状态驱动，页面不自己跳对局屏。
class _Root extends StatefulWidget {
  const _Root({required this.app});
  final AppState app;

  @override
  State<_Root> createState() => _RootState();
}

/// 对局流分段（纯函数，测试直驱）：null = 大厅 tab；其余为对局流段。
class PlaneDuelFlow {
  static String? stage({
    required bool roomClosed,
    required bool hasTable,
    String tablePhase = 'waiting',
    bool hasLastResult = false,
    bool resultDismissed = false,
    bool hasGame = false,
    String gamePhase = 'playing',
  }) {
    if (roomClosed) return 'closed';
    if (!hasTable) return null;
    if (tablePhase == 'waiting') {
      // 有 lastResult 且未关闭 → 结算覆盖在等候之上
      if (hasLastResult && !resultDismissed) return 'result';
      return 'waiting';
    }
    if (!hasGame) return 'waiting';
    switch (gamePhase) {
      case 'placing':
        return 'place';
      case 'playing':
      case 'paused':
        return 'duel';
      default:
        return hasLastResult && !resultDismissed ? 'result' : 'waiting';
    }
  }

  static String? of(GameState s) => stage(
        roomClosed: s.roomClosed,
        hasTable: s.table != null,
        tablePhase: s.table?.phase ?? 'waiting',
        hasLastResult: s.table?.lastResult != null,
        resultDismissed: s.resultDismissed,
        hasGame: s.game != null,
        gamePhase: s.game?.phase ?? 'playing',
      );
}

class _RootState extends State<_Root> {
  AppState get _app => widget.app;
  bool _booted = false;

  @override
  void initState() {
    super.initState();
    _app.addListener(() => setState(() {}));
    _app.bootstrap().then((hasToken) {
      if (!mounted) return;
      setState(() {
        _booted = true;
      });
      if (hasToken) _app.connectAfterLogin();
    });
  }

  @override
  void dispose() {
    _app.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_booted) return const Scaffold(body: Center(child: CircularProgressIndicator(color: pdAccent)));

    if (_app.auth.token.isEmpty || (_app.expired && _app.store.state.table == null)) {
      return LoginScreen(app: _app, expired: _app.expired);
    }

    final s = _app.store.state;
    // 对局流优先于 tab：牌桌在就渲染对局流对应段
    final stage = PlaneDuelFlow.of(s);
    if (stage != null) {
      return Scaffold(
        body: SafeArea(child: _flowBody(stage)),
        appBar: AppBar(
          title: Text(_flowTitle(stage)),
          actions: [
            if (s.error != null && stage == 'waiting') // 对局屏错误在页内展示，等候室兜底
              IconButton(
                icon: const Icon(Icons.error_outline, color: pdWarn),
                onPressed: () => ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_app.tr(s.error!)))),
              ),
          ],
        ),
      );
    }

    return _Shell(app: _app);
  }


  String _flowTitle(String stage) => switch (stage) {
        'waiting' => _app.tr('flow.waiting'),
        'place' => _app.tr('flow.place'),
        'duel' => _app.tr('flow.duel'),
        'result' => _app.tr('flow.result'),
        _ => _app.tr('room.closed'),
      };

  Widget _flowBody(String stage) => switch (stage) {
        'waiting' => WaitingScreen(app: _app),
        'place' => PlaceScreen(app: _app),
        'duel' => DuelScreen(app: _app),
        'result' => ResultScreen(app: _app),
        _ => Center(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(_app.tr('room.closedByHost'), style: pdTitle),
                const SizedBox(height: pdSpace4),
                FilledButton(
                  style: pdPrimaryButton(),
                  onPressed: () => _app.store.resetToLobby(),
                  child: Text(_app.tr('result.toLobby')),
                ),
              ],
            ),
          ),
      };
}

/// 底部导航 3 tab：对决 / 档案 / 更多（§6.5）。
class _Shell extends StatefulWidget {
  const _Shell({required this.app});
  final AppState app;

  @override
  State<_Shell> createState() => _ShellState();
}

class _ShellState extends State<_Shell> {
  int _tab = 0;

  @override
  Widget build(BuildContext context) {
    final pages = [
      LobbyScreen(
        app: widget.app,
        // push 的路由必须自带 Scaffold：无 Scaffold 的裸 ListView 页面透明，
        // 转场下面未重绘的区域渲染成黑（2026-12-03 真机实测踩过）。
        onZone: (preset) => Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => Scaffold(body: SafeArea(child: ZoneScreen(app: widget.app, preset: preset)))),
        ),
        onCampaign: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => CampaignScreen(app: widget.app))),
      ),
      MeScreen(
        app: widget.app,
        onCoins: () => Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => Scaffold(body: SafeArea(child: CoinsScreen(app: widget.app)))),
        ),
      ),
      _MoreScreen(app: widget.app),
    ];
    return Scaffold(
      body: SafeArea(child: pages[_tab]),
      bottomNavigationBar: NavigationBar(
        backgroundColor: pdBgCard,
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
        destinations: [
          NavigationDestination(icon: Icon(Icons.waves_outlined), selectedIcon: Icon(Icons.waves), label: widget.app.tr('nav.duel')),
          NavigationDestination(icon: Icon(Icons.person_outline), selectedIcon: Icon(Icons.person), label: widget.app.tr('nav.me')),
          NavigationDestination(icon: Icon(Icons.more_horiz), selectedIcon: Icon(Icons.more_horiz), label: widget.app.tr('nav.more')),
        ],
      ),
    );
  }
}

/// 更多：设置（音效/震动占位）+ 关于。广告入口在金币页；对局内零广告（§七）。
class _MoreScreen extends StatelessWidget {
  const _MoreScreen({required this.app});
  final AppState app;

  @override
  Widget build(BuildContext context) => ListView(
        padding: const EdgeInsets.all(pdSpace4),
        children: [
          Text(app.tr('more.settings'), style: pdTitle),
          const SizedBox(height: pdSpace3),
          SwitchListTile(
            title: Text(app.tr('more.sound'), style: pdBody),
            value: true,
            onChanged: (_) {}, // L3：接系统音量与静音开关
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(pdRadiusCard), side: const BorderSide(color: pdStroke)),
          ),
          const SizedBox(height: pdSpace2),
          SwitchListTile(
            title: Text(app.tr('more.haptics'), style: pdBody),
            value: true,
            onChanged: (_) {}, // L3：HapticFeedback 总开关
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(pdRadiusCard), side: const BorderSide(color: pdStroke)),
          ),
          const SizedBox(height: pdSpace6),
          Text('${app.tr('app.name')} v1.0.0', style: pdCaption),
          Text(app.tr('app.tagline'), style: pdCaption),
        ],
      );
}
