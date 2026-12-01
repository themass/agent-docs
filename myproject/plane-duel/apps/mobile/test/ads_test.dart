// Task 29：广告腿。两段式与小程序同账（ad.start → ad.challenge），但 App 腿的
// 核销走平台 S2S（GET /api/game/v1/ad/callback）→ 服务端 WS 推 coins.now——
// App 端播完不发 coin.adReward。插屏纯函数（频控）+ duel phase 拒绝门。
import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/ads/ad_service.dart';
import 'package:plane_duel/ads/interstitial_gate.dart';
import 'package:plane_duel/net/protocol.dart';

class _RecordingSend {
  final List<(String, Map<String, Object?>)> calls = [];
  void call(String cmd, Map<String, Object?> data) => calls.add((cmd, data));
}

void main() {
  group('AdProvider', () {
    test('MockAdProvider 直接 ended', () async {
      expect(await MockAdProvider().showRewarded(adRef: 'x', challenge: 'c'), AdResult.ended);
    });

    test('FailingAdProvider 可注入失败（测试替身口径）', () async {
      expect(await const FailingAdProvider().showRewarded(adRef: 'x', challenge: 'c'), AdResult.failed);
    });
  });

  group('watchRewarded 两段式', () {
    test('challenge 到手 → 播完 ended → rewarded（不发 coin.adReward，等 S2S）', () async {
      final send = _RecordingSend();
      final svc = AdService(
        sendCmd: send.call,
        provider: MockAdProvider(),
        onChallenge: (cb) {
          cb('chal-1');
          return () {};
        },
        toast: (_) {},
      );
      final outcome = await svc.watchRewarded('coins-page', nowMs: 1000);
      expect(outcome, AdOutcome.rewarded);
      expect(send.calls.length, 1);
      final (cmd, data) = send.calls.single;
      expect(cmd, 'ad.start');
      expect(data, {'adRef': 'app-rs-1'}); // 1000 → 36 进制 "rs"
    });

    test('没等到 challenge → no-challenge，不起播', () async {
      final send = _RecordingSend();
      final svc = AdService(
        sendCmd: send.call,
        provider: MockAdProvider(),
        onChallenge: (cb) => () {}, // 永不回 challenge
        toast: (_) {},
        challengeTimeoutMs: 50,
      );
      expect(await svc.watchRewarded('coins-page', nowMs: 1), AdOutcome.noChallenge);
      expect(send.calls.length, 1); // 只有 ad.start
    });

    test('没看完 → not-ended，不发放（S2S 也不会来）', () async {
      final svc = AdService(
        sendCmd: (_, __) {},
        provider: const FailingAdProvider(showResult: AdResult.skipped),
        onChallenge: (cb) {
          cb('chal-1');
          return () {};
        },
        toast: (_) {},
      );
      expect(await svc.watchRewarded('coins-page', nowMs: 1), AdOutcome.notEnded);
    });

    test('广告加载/播放失败 → ad-error', () async {
      final svc = AdService(
        sendCmd: (_, __) {},
        provider: const FailingAdProvider(),
        onChallenge: (cb) {
          cb('chal-42');
          return () {};
        },
        toast: (_) {},
      );
      expect(await svc.watchRewarded('coins-page', nowMs: 1), AdOutcome.adError);
    });

    test('provider 收到 (adRef, challenge)——challenge 进 SDK extra 供 S2S 回传', () async {
      var gotRef = '', gotChal = '';
      final svc = AdService(
        sendCmd: (_, __) {},
        provider: _CaptureProvider((ref, chal) {
          gotRef = ref;
          gotChal = chal;
          return AdResult.ended;
        }),
        onChallenge: (cb) {
          cb('chal-42');
          return () {};
        },
        toast: (_) {},
      );
      await svc.watchRewarded('coins-page', nowMs: 7);
      expect(gotRef, 'app-7-1'); // 7 的 36 进制就是 7
      expect(gotChal, 'chal-42');
    });
  });

  group('插屏频控（纯函数）', () {
    test('bumpGames：无记录从 1 起，lastShownAtMs 保留', () {
      expect(bumpGames(null), InterstitialStat(games: 1, lastShownAtMs: 0));
      expect(bumpGames(InterstitialStat(games: 2, lastShownAtMs: 99)).games, 3);
      expect(bumpGames(InterstitialStat(games: 2, lastShownAtMs: 99)).lastShownAtMs, 99);
    });

    test('interstitialDue：≥3 局且距上次 ≥5min', () {
      const fiveMin = 5 * 60 * 1000;
      expect(interstitialDue(null, 10000), false);
      expect(interstitialDue(const InterstitialStat(games: 2, lastShownAtMs: 0), fiveMin * 10), false);
      expect(interstitialDue(const InterstitialStat(games: 3, lastShownAtMs: 0), fiveMin - 1), false);
      expect(interstitialDue(const InterstitialStat(games: 3, lastShownAtMs: 0), fiveMin), true);
    });

    test('gate：duel phase 一律拒绝（对局内不得插屏）', () {
      const stat = InterstitialStat(games: 9, lastShownAtMs: 0);
      expect(shouldShowInterstitial(stage: 'duel', stat: stat, nowMs: 10 * 60 * 1000), false);
      expect(shouldShowInterstitial(stage: 'place', stat: stat, nowMs: 10 * 60 * 1000), false);
      expect(shouldShowInterstitial(stage: 'result', stat: stat, nowMs: 10 * 60 * 1000), true);
      expect(shouldShowInterstitial(stage: 'lobby', stat: stat, nowMs: 10 * 60 * 1000), true);
    });
  });

  test('协议：ad.challenge 事件映射为 adChallenge 消息', () {
    final out = fromEvt('ad.challenge', {'challenge': 'c1', 'expiresInMs': 300000}, AuthFlag());
    expect(out, [
      {'type': 'adChallenge', 'challenge': 'c1', 'expiresInMs': 300000},
    ]);
  });
}

class _CaptureProvider implements AdProvider {
  const _CaptureProvider(this.onShow);
  final AdResult Function(String adRef, String challenge) onShow;
  @override
  Future<AdResult> showRewarded({required String adRef, required String challenge}) async => onShow(adRef, challenge);
}
