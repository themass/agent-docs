/// 应用级装配：AuthClient + GameSocket + GameStore 的生命周期归一。
/// 页面只认 AppState（登录、连接、发命令、读 store.state）。
library;

import 'package:flutter/foundation.dart';

import 'ads/ad_service.dart';
import 'i18n/locale.dart';
import 'net/auth.dart';
import 'net/commands.dart' as cmds;
import 'net/store.dart';
import 'net/ws.dart';

class AppState extends ChangeNotifier {
  AppState({AuthClient? auth, LocaleState? locale})
      : auth = auth ?? AuthClient(),
        localeState = locale ?? LocaleState() {
    ad = AdService(
      // ad.start 走当前连接；没连上就静默，challenge 超时路径会给提示
      sendCmd: (cmd, data) => _socket?.sendCmd(cmd, data),
      provider: defaultAdProvider(),
      onChallenge: (cb) {
        _adChallenges.add(cb);
        return () => _adChallenges.remove(cb);
      },
      toast: (msg) => adToast?.call(msg),
    );
  }

  final AuthClient auth;
  final GameStore store = GameStore();

  /// 语言层（i18n 2026-12-04）：页面经 t()/tr() 取文案；切换即 notifyListeners 全树重建。
  final LocaleState localeState;
  String get locale => localeState.locale;
  String tr(String key, [Map<String, Object>? params]) => translate(locale, key, params);
  Future<void> setLocale(String loc) async {
    await localeState.setLocale(loc);
    notifyListeners();
  }

  Future<void> cycleLocale() async {
    await localeState.nextLocale();
    notifyListeners();
  }

  /// App 广告腿（Task 29）：coins 页调 ad.watchRewarded；challenge 事件在此中转。
  late final AdService ad;

  /// toast 出口由当前页注入（ScaffoldMessenger 需要 context）；页退出时清掉。
  void Function(String message)? adToast;
  final List<void Function(String challenge)> _adChallenges = [];

  GameSocket? _socket;
  bool _expired = false;
  bool get expired => _expired;
  bool get connected => _socket != null;

  /// 启动：读 locale 与 secure storage 的 token；有 token 直接连（登录页只在无 token/过期时出现）。
  Future<bool> bootstrap() async {
    await localeState.load();
    await auth.load();
    return auth.token.isNotEmpty;
  }

  /// 登录成功后建连（WS 首见 profile.now 合成 ready → store）。
  void connectAfterLogin() {
    _expired = false;
    _openSocket();
  }

  void _openSocket() {
    _socket?.close();
    final ws = GameSocket(
      baseUrl: defaultWsUrl,
      token: auth.token,
      onExpired: () {
        // token 失效：清内存态回登录页（secure storage 里的旧 token 留给登录页预填判断）
        _expired = true;
        _socket = null;
        store.resetToLobby();
        notifyListeners();
      },
    );
    ws.onMessage((m) {
      if (m['type'] == 'adChallenge') {
        // 广告腿中转：给等 challenge 的 AdService（一次性，全部通知即可）
        final c = (m['challenge'] ?? '').toString();
        if (c.isNotEmpty) {
          for (final cb in List.of(_adChallenges)) {
            cb(c);
          }
        }
        return; // store 不消费
      }
      store.apply(m);
      notifyListeners();
    });
    ws.connect();
    _socket = ws;
    notifyListeners();
  }

  /// 发旧形状 ClientMessage（命令映射在 net/commands.dart）。
  void send(Map<String, dynamic> msg) {
    final ws = _socket;
    if (ws != null) cmds.send(ws, msg);
  }

  void logout() {
    _socket?.close();
    _socket = null;
    store.resetToLobby();
    auth.clear();
    _expired = false;
    notifyListeners();
  }

  @override
  void dispose() {
    _socket?.close();
    store.dispose();
    super.dispose();
  }
}
