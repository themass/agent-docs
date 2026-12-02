/// WebSocket 连接：Java 服务端（vvv-game）v1 协议适配层
/// （apps/client/src/net/socket.ts connectSocket 直译）。
///
/// 线上一律是 docs/game/protocol.md 的信封协议：
///   → {v:1, cmd, seq, data}    ← {v:1, evt, seq, ref, data}
///
/// 鉴权：握手用 `?vpnToken=` 查询参数（GameHandshakeInterceptor 两条路径之一）。
/// token 由 app 层从 flutter_secure_storage 读出后传入；绝不进页面可见的 URL。
///
/// 身份：平台 userId（字符串即 playerId）。服务端连接即推 profile.now，
/// 客户端再发一次 profile.get 兜底（store 幂等）。
///
/// 自动重连：1s 起指数退避到 8s。Java 顶号用普通关闭码，不区分 superseded。
/// channelFor / scheduler 可注入：测试用假 channel + 记录退避序列。
library;

import 'dart:async';
import 'dart:convert';

import 'package:stream_channel/stream_channel.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import 'clock_sync.dart';
import 'protocol.dart';

typedef ChannelFactory = StreamChannel<dynamic> Function(String url);
typedef ReconnectScheduler = void Function(void Function() fn, int ms);

/// 重连放弃判定（纯函数，便于单测）：整个连接生命周期内从未认证成功
/// （一次 profile.now 都没收到过）且重连尝试已达 threshold 次 → 认为 token
/// 已失效，停止重连、回登录页。认证成功过一次就照常无限重连。
bool shouldStopReconnectAsExpired(bool everAuthed, int reconnectAttempts, [int threshold = 3]) {
  return !everAuthed && reconnectAttempts >= threshold;
}

/// 线上 WS 入口（nginx /vvv 前缀 + WS Upgrade；域名 game.sspacee.com）。
const String defaultWsUrl = 'wss://game.sspacee.com/vvv/api/game/ws';

class GameSocket {
  GameSocket({
    required this.baseUrl,
    required this.token,
    ChannelFactory? channelFor,
    this.scheduler,
    this.onExpired,
  }) : _channelFor = channelFor ?? ((url) => WebSocketChannel.connect(Uri.parse(url)));

  final String baseUrl;
  final String token;
  final ChannelFactory _channelFor;
  /// 重连定时器注入（测试记录退避序列）；null 用 dart:async Timer。
  final ReconnectScheduler? scheduler;
  /// 登录过期（从未认证成功 + 重连触顶）时触发；app 层清空内存态弹回登录页。
  final void Function()? onExpired;

  final List<void Function(Map<String, dynamic>)> _listeners = [];
  StreamChannel<dynamic>? _channel;
  AuthFlag _auth = AuthFlag();
  int _seq = 0;
  int _delay = 1000;
  bool _stopped = false;
  bool _everAuthed = false;
  int _reconnects = 0;
  bool _gotEvent = false;
  void Function()? _pending;
  Timer? _timer;

  void connect() {
    _stopped = false;
    _open();
  }

  void onMessage(void Function(Map<String, dynamic>) cb) => _listeners.add(cb);

  void _open() {
    if (_stopped) return;
    _auth = AuthFlag(); // 重连后 ready 重新合成（playerId 不变，store 重复应用无害）
    _gotEvent = false;
    final url = '$baseUrl${baseUrl.contains('?') ? '&' : '?'}vpnToken=${Uri.encodeComponent(token)}';
    final ch = _channelFor(url);
    _channel = ch;
    ch.stream.listen(
      (raw) {
        dynamic m;
        try {
          m = jsonDecode(raw is String ? raw : utf8.decode(raw as List<int>));
        } catch (_) {
          return; // 无法解析的服务端消息：忽略
        }
        if (m is! Map) return;
        // perf spec §C：信封级 serverNowMs（旧 jar 无此字段 → 不校准，offset 恒 0）
        final serverNow = m['serverNowMs'];
        if (serverNow is int) serverClock.observe(serverNow, DateTime.now().millisecondsSinceEpoch);
        final evt = m['evt'];
        if (evt is! String) return;
        final d = (m['data'] as Map?)?.cast<String, dynamic>() ?? const {};
        for (final out in fromEvt(evt, d, _auth)) {
          for (final l in _listeners) {
            l(out);
          }
        }
        if (_auth.authed) _everAuthed = true;
        _gotEvent = true;
      },
      onDone: _onDisconnected,
      onError: (_) {
        // 与 H5 的 onerror 对齐：走关闭路径触发重连
        try {
          ch.sink.close();
        } catch (_) {}
      },
      cancelOnError: false,
    );
    // 服务端连接即推 profile.now；这里再要一次兜底（channel 未就绪时由实现缓冲）
    _sendRaw('profile.get', const {});
  }

  void _sendRaw(String cmd, Map<String, dynamic> data) {
    final ch = _channel;
    if (ch == null) return;
    try {
      ch.sink.add(jsonEncode({'v': 1, 'cmd': cmd, 'seq': ++_seq, 'data': data}));
    } catch (_) {
      // 连接已断：等重连后上层重发
    }
  }

  void sendCmd(String cmd, Map<String, dynamic> data) => _sendRaw(cmd, data);

  void _onDisconnected() {
    if (_stopped) return;
    if (_gotEvent) _delay = 1000; // 连接活过至少一条事件：退避重新起算
    if (shouldStopReconnectAsExpired(_everAuthed, _reconnects)) {
      _stopped = true; // 不再重连；用户在登录页重登后整条链路重建
      _channel = null;
      onExpired?.call();
      return;
    }
    _reconnects += 1;
    _pending = _open;
    final ms = _delay;
    _delay = ms * 2 > 8000 ? 8000 : ms * 2;
    if (scheduler != null) {
      scheduler!(() => runPendingReconnect(), ms);
    } else {
      _timer = Timer(Duration(milliseconds: ms), () => runPendingReconnect());
    }
  }

  /// 执行挂起的重连（默认定时器到点自动调；测试手动调）。重复调用安全。
  void runPendingReconnect() {
    final fn = _pending;
    _pending = null;
    if (fn == null || _stopped) return;
    fn();
  }

  void close() {
    _stopped = true;
    _timer?.cancel();
    _timer = null;
    _pending = null;
    try {
      _channel?.sink.close();
    } catch (_) {}
    _channel = null;
  }
}
