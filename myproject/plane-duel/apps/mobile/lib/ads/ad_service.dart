/// App 广告腿（spec §5.4 App 腿 / 计划 Task 29）：两段式与小程序同账，核销走
/// 平台 S2S——ad.start 拿 challenge → 播完（ended）后**不发** coin.adReward，
/// 广告平台服务器带 challenge GET /api/game/v1/ad/callback（验签+一次性核销）→
/// 服务端发币后 WS 推 coins.now。App 端只负责起播与把 challenge 塞进 SDK
/// extra（adRef 同样进 extra，平台原样回传对账；服务端不判定 adRef）。
///
/// 真机桥接是 PangleAdProvider（MethodChannel `com.sspacee.planeduel/ads`）：
/// app id 一律 `--dart-define=AD_PANGLE_APP_ID` 注入，绝不写死进仓库。
/// 开发/测试用 MockAdProvider 直接"看完"。
library;

import 'dart:async';

import 'package:flutter/services.dart';

enum AdResult {
  /// 用户完整看完（S2S 会来核销）
  ended,

  /// 中途关掉——不发放
  skipped,

  /// 加载/播放失败
  failed,
}

abstract class AdProvider {
  /// challenge 必须传给广告 SDK（extra 字段）——平台 S2S 回调按它核销。
  Future<AdResult> showRewarded({required String adRef, required String challenge});
}

/// 开发/测试：直接模拟"看完"。
class MockAdProvider implements AdProvider {
  @override
  Future<AdResult> showRewarded({required String adRef, required String challenge}) async => AdResult.ended;
}

/// 测试替身：可控结果。
class FailingAdProvider implements AdProvider {
  const FailingAdProvider({this.showResult = AdResult.failed});
  final AdResult showResult;
  @override
  Future<AdResult> showRewarded({required String adRef, required String challenge}) async => showResult;
}

/// 穿山甲（Pangle）桥接占位：宿主侧（Android/iOS）实现同名 MethodChannel 方法
/// `showRewarded{adRef, challenge, appId}` 回 'ended'|'skipped'|'failed'。
/// appId 从 --dart-define=AD_PANGLE_APP_ID 来，未注入时本类不被装配（见 defaultAdProvider）。
class PangleAdProvider implements AdProvider {
  const PangleAdProvider();

  static const MethodChannel channel = MethodChannel('com.sspacee.planeduel/ads');

  /// 编译期注入（--dart-define=AD_PANGLE_APP_ID）；仓库里不出现真实 app id。
  static const String appId = String.fromEnvironment('AD_PANGLE_APP_ID');

  @override
  Future<AdResult> showRewarded({required String adRef, required String challenge}) async {
    try {
      final r = await channel.invokeMethod<String>('showRewarded', {
        'adRef': adRef,
        'challenge': challenge,
        'appId': appId,
      });
      return switch (r) {
        'ended' => AdResult.ended,
        'skipped' => AdResult.skipped,
        _ => AdResult.failed,
      };
    } on PlatformException {
      return AdResult.failed;
    }
  }
}

/// 未注入 app id（开发期 / CI）走 Mock，注入后走穿山甲桥接。
AdProvider defaultAdProvider() => PangleAdProvider.appId.isEmpty ? MockAdProvider() : const PangleAdProvider();

/// 插屏（result→大厅节奏用，见 interstitial_gate 判定）。未开通/频次受限/
/// 桥接未实现都静默——插屏只是节奏，不是功能（mini showInterstitial 同口径）。
Future<void> showInterstitialAd() async {
  try {
    await PangleAdProvider.channel.invokeMethod('showInterstitial');
  } catch (_) {
    /* 静默 */
  }
}

enum AdOutcome {
  /// 看完；金币稍后经 WS coins.now 到账（S2S 异步）
  rewarded,

  /// 没看完——明确提示
  notEnded,

  /// 服务端没发 challenge（超时/广告未开放）
  noChallenge,

  /// 广告本身加载/播放失败
  adError,
}

typedef SendCmd = void Function(String cmd, Map<String, Object?> data);
typedef ChallengeCb = void Function(String challenge);
typedef Unsub = void Function();

/// 一次完整看广告流程（apps/mini/src/ads/rewarded.ts watchRewarded 同构，
/// 差别只在第②段：小程序发 coin.adReward，App 等 S2S——这里播完即结束）。
class AdService {
  AdService({
    required this.sendCmd,
    required this.provider,
    required this.onChallenge,
    required this.toast,
    this.challengeTimeoutMs = 5000,
  });

  final SendCmd sendCmd;
  final AdProvider provider;

  /// 订阅一次性 ad.challenge（来自 WS ad.challenge 事件）；返回退订。
  final Unsub Function(ChallengeCb cb) onChallenge;

  /// toast 出口：收到的是词条 key（ad.*），渲染层 t()/tr() 翻译（i18n 2026-12-04，与 mini 同口径）
  final void Function(String msgKey) toast;
  final int challengeTimeoutMs; // 服务端 TTL 5min，这里更短——用户等不了

  int _seq = 0;
  String _makeAdRef(int nowMs) {
    _seq += 1;
    return 'app-${nowMs.toRadixString(36)}-${_seq.toRadixString(36)}';
  }

  Future<AdOutcome> watchRewarded(String slot, {required int nowMs}) {
    final adRef = _makeAdRef(nowMs);
    return _run(adRef);
  }

  Future<AdOutcome> _run(String adRef) async {
    final box = CompleterBox<AdOutcome>();
    // 计时器后置但取消句柄前置：同步回 challenge 的 fake 在 sendCmd 前就进回调
    Timer? timer;
    void cancelTimer() => timer?.cancel();
    void finish(AdOutcome o) {
      if (box.done) return;
      cancelTimer();
      box.complete(o);
    }

    final unsub = onChallenge((challenge) async {
      if (box.done) return;
      cancelTimer();
      final r = await provider.showRewarded(adRef: adRef, challenge: challenge);
      switch (r) {
        case AdResult.ended:
          // 不发 coin.adReward：App 腿核销走平台 S2S → WS coins.now
          finish(AdOutcome.rewarded);
        case AdResult.skipped:
          toast('ad.watchFull');
          finish(AdOutcome.notEnded);
        case AdResult.failed:
          toast('ad.loadFail');
          finish(AdOutcome.adError);
      }
    });
    if (!box.done) sendCmd('ad.start', {'adRef': adRef});

    timer = Timer(Duration(milliseconds: challengeTimeoutMs), () => finish(AdOutcome.noChallenge));
    if (box.done) timer.cancel();

    final outcome = await box.future;
    unsub();
    return outcome;
  }
}

/// 极小一次性 completer（可重复 complete 忽略）。
class CompleterBox<T> {
  final _completer = Completer<T>();
  bool get done => _completer.isCompleted;
  Future<T> get future => _completer.future;
  void complete(T value) {
    if (!_completer.isCompleted) _completer.complete(value);
  }
}
