// ws 连接层测试（Task 26）：url 拼 ?vpnToken=、v1 信封、事件映射、退避重连与过期判定。
// 假 channel：web_socket_channel 的 StreamChannel 对拷——server 喂入站事件，
// client 捕获出站帧；关 server 流即触发 onDone（断线）路径。
import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:stream_channel/stream_channel.dart';
import 'package:plane_duel/net/clock_sync.dart';
import 'package:plane_duel/net/ws.dart';

class FakeChannel {
  final server = StreamController<dynamic>(); // server → client
  final client = StreamController<dynamic>(); // client → server
  late final StreamChannel<dynamic> channel = StreamChannel(server.stream, client.sink);
  void sendToClient(Map<String, dynamic> frame) => server.add(jsonEncode(frame));
}

List<Map<String, dynamic>> capture(FakeChannel ch) {
  final frames = <Map<String, dynamic>>[];
  ch.client.stream.listen((f) => frames.add(jsonDecode(f as String) as Map<String, dynamic>));
  return frames;
}

GameSocket makeSocket(FakeChannel Function() next, {required List<int> delays, void Function()? onExpired}) {
  return GameSocket(
    baseUrl: 'wss://x/ws',
    token: 't',
    channelFor: (_) => next().channel,
    scheduler: (fn, ms) => delays.add(ms),
    onExpired: onExpired,
  );
}

void main() {
  group('连接与信封', () {
    test('url 追加 ?vpnToken=（URL 编码）', () {
      final urls = <String>[];
      final ch = FakeChannel();
      final ws = GameSocket(
        baseUrl: 'wss://example.test/vvv/api/game/ws',
        token: 'tok 1',
        channelFor: (url) {
          urls.add(url);
          return ch.channel;
        },
        scheduler: (fn, ms) => fn(),
      );
      ws.connect();
      expect(urls.single, 'wss://example.test/vvv/api/game/ws?vpnToken=tok%201');
      ws.close();
    });

    test('开连即要 profile.get，信封 v1，seq 自增', () async {
      final ch = FakeChannel();
      final frames = capture(ch);
      final ws = GameSocket(baseUrl: 'wss://x/ws', token: 't', channelFor: (_) => ch.channel, scheduler: (fn, ms) => fn());
      ws.connect();
      await pumpEventQueue();
      expect(frames, hasLength(1));
      expect(frames[0], {'v': 1, 'cmd': 'profile.get', 'seq': 1, 'data': <String, dynamic>{}});
      ws.sendCmd('room.join', {'roomCode': '1'});
      await pumpEventQueue();
      expect(frames[1]['seq'], 2);
      expect(frames[1]['cmd'], 'room.join');
      ws.close();
    });

    test('evt → ServerMessage；首见 profile.now 合成 ready（每连接一次）', () async {
      final ch = FakeChannel();
      final ws = GameSocket(baseUrl: 'wss://x/ws', token: 't', channelFor: (_) => ch.channel, scheduler: (fn, ms) => fn());
      final got = <Map<String, dynamic>>[];
      ws.onMessage(got.add);
      ws.connect();
      ch.sendToClient({'v': 1, 'evt': 'profile.now', 'data': {'userId': 'u1', 'nickname': '小明', 'coins': {'balance': 7}}});
      await pumpEventQueue();
      expect(got[0]['type'], 'ready');
      expect(got[0]['playerId'], 'u1');
      expect(got[1]['type'], 'profile');
      expect((got[1]['profile'] as Map)['coins'], 7);
      ch.sendToClient({'v': 1, 'evt': 'profile.now', 'data': {'userId': 'u1'}});
      await pumpEventQueue();
      expect(got.where((m) => m['type'] == 'ready'), hasLength(1));
      ch.sendToClient({
        'v': 1,
        'evt': 'coins.ledger',
        'data': {
          'balance': 9,
          'ledger': [
            {'entryKey': 'game:g1', 'atMs': 1, 'delta': 5, 'reason': 'game'},
          ],
        },
      });
      await pumpEventQueue();
      expect(got.last['type'], 'coins');
      expect((got.last['ledger'] as List)[0]['id'], 'game:g1');
      ws.close();
    });

    test('error 码收敛：QUOTA_EXCEEDED 按 message 分流、BALANCE_LOW→NOT_ENOUGH_COINS', () async {
      final ch = FakeChannel();
      final ws = GameSocket(baseUrl: 'wss://x/ws', token: 't', channelFor: (_) => ch.channel, scheduler: (fn, ms) => fn());
      final got = <Map<String, dynamic>>[];
      ws.onMessage(got.add);
      ws.connect();
      ch.sendToClient({'v': 1, 'evt': 'error', 'data': {'code': 'QUOTA_EXCEEDED', 'message': '今日广告奖励次数已用完'}});
      await pumpEventQueue();
      expect(got.last['code'], 'AD_LIMIT');
      ch.sendToClient({'v': 1, 'evt': 'error', 'data': {'code': 'QUOTA_EXCEEDED', 'message': '今日门票局次数已用完'}});
      await pumpEventQueue();
      expect(got.last['code'], 'DAILY_TICKET_LIMIT');
      ch.sendToClient({'v': 1, 'evt': 'error', 'data': {'code': 'BALANCE_LOW', 'message': '金币不足'}});
      await pumpEventQueue();
      expect(got.last['code'], 'NOT_ENOUGH_COINS');
      ws.close();
    });
  });

  group('重连退避', () {
    test('断线 1s 起指数退避到 8s（认证成功过才能超过触顶点）', () async {
      final delays = <int>[];
      final chans = <FakeChannel>[];
      FakeChannel next() {
        final c = FakeChannel();
        chans.add(c);
        return c;
      }

      final ws = makeSocket(next, delays: delays);
      ws.connect();
      chans[0].sendToClient({'v': 1, 'evt': 'profile.now', 'data': {'userId': 'u1'}});
      await pumpEventQueue(); // everAuthed：退避不被过期判定打断
      for (var i = 0; i < 5; i++) {
        chans.last.server.close();
        await pumpEventQueue();
        ws.runPendingReconnect();
      }
      expect(delays, [1000, 2000, 4000, 8000, 8000]); // 封顶 8s
      ws.close();
    });

    test('shouldStopReconnectAsExpired 纯函数', () {
      expect(shouldStopReconnectAsExpired(false, 2), false);
      expect(shouldStopReconnectAsExpired(false, 3), true);
      expect(shouldStopReconnectAsExpired(true, 9), false);
    });

    test('从未认证成功 + 重连触顶 → onExpired 一次，不再重连', () async {
      final delays = <int>[];
      final chans = <FakeChannel>[];
      var expired = 0;
      FakeChannel next() {
        final c = FakeChannel();
        chans.add(c);
        return c;
      }

      final ws = makeSocket(next, delays: delays, onExpired: () => expired++);
      ws.connect();
      // 前 3 次断线：各重连一次（reconnects 1..3）
      for (var i = 0; i < 3; i++) {
        chans.last.server.close();
        await pumpEventQueue();
        ws.runPendingReconnect();
      }
      expect(chans.length, 4);
      // 第 4 次断线：reconnects=3 触顶 → expired，停止重连
      chans.last.server.close();
      await pumpEventQueue();
      expect(expired, 1);
      ws.runPendingReconnect(); // 已停：no-op
      expect(chans.length, 4);
      ws.close();
    });

    test('认证成功过 → 无限重连，不 expired', () async {
      final delays = <int>[];
      final chans = <FakeChannel>[];
      var expired = 0;
      FakeChannel next() {
        final c = FakeChannel();
        chans.add(c);
        return c;
      }

      final ws = makeSocket(next, delays: delays, onExpired: () => expired++);
      ws.connect();
      chans[0].sendToClient({'v': 1, 'evt': 'profile.now', 'data': {'userId': 'u1'}});
      await pumpEventQueue();
      for (var i = 0; i < 8; i++) {
        chans.last.server.close();
        await pumpEventQueue();
        ws.runPendingReconnect();
      }
      expect(expired, 0);
      expect(delays.length, 8);
      ws.close();
    });
  });

  group('信封 serverNowMs 校准（perf spec §C）', () {
    test('带字段的帧喂 serverClock；旧 jar 帧不污染', () async {
      final ch = FakeChannel();
      final ws = GameSocket(baseUrl: 'wss://x/ws', token: 't', channelFor: (_) => ch.channel, scheduler: (fn, ms) => fn());
      ws.connect();
      final skew = 7 * 60 * 1000;
      for (var i = 0; i < 3; i++) {
        ch.sendToClient({'v': 1, 'evt': 'phase.changed', 'seq': i, 'ref': null,
          'serverNowMs': DateTime.now().millisecondsSinceEpoch + skew, 'data': {'phase': 'playing'}});
        await pumpEventQueue();
      }
      final off = serverClock.offset();
      expect(off, greaterThanOrEqualTo(skew - 50));
      expect(off, lessThanOrEqualTo(skew + 50));
      ch.sendToClient({'v': 1, 'evt': 'phase.changed', 'data': {'phase': 'playing'}}); // 旧 jar 无字段
      await pumpEventQueue();
      expect(serverClock.now(DateTime.now().millisecondsSinceEpoch) - DateTime.now().millisecondsSinceEpoch, greaterThan(0));
      ws.close();
    });
  });
}
