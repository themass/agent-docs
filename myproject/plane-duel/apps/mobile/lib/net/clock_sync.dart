/// 客户端对服务端时钟的校准（perf spec §C）。
///
/// 服务端每条下行信封带 `serverNowMs`（GameEnvelopeCodec），客户端采样
/// `serverNowMs - localNow` 的最近 5 个，取中位数作 offset。手机本机走偏
/// （±30 分钟级）时，倒计时这类"绝对时刻比较"仍按服务端时钟读数。
///
/// 与 packages/shared/src/clock-sync.ts 同语义（Dart 手工端口，三端一份口径）。
/// 旧 jar 不发字段 → 不采样 → offset 恒 0 → 行为与改动前一致。
library;

const int _maxSamples = 5;

class ClockSync {
  final List<int> _samples = [];

  /// 收到一帧含 serverNowMs 的信封时调用；localNow 为收帧瞬间的本机毫秒。
  void observe(int serverNowMs, int localNow) {
    _samples.add(serverNowMs - localNow);
    if (_samples.length > _maxSamples) _samples.removeAt(0);
  }

  /// 当前偏移（服务端 - 本机）；无样本为 0。取中位数抗单次抖动/离群。
  int offset() {
    if (_samples.isEmpty) return 0;
    final sorted = [..._samples]..sort();
    final mid = sorted.length >> 1;
    if (sorted.length.isOdd) return sorted[mid];
    // 偶数：中间两个的平均（共享端同口径）
    return (sorted[mid - 1] + sorted[mid]) ~/ 2;
  }

  /// 本机读数换算到服务端时钟。
  int now(int localNow) => localNow + offset();
}

/// 全局单例：ws.dart 喂样本，对局/摆放倒计时读数（同 shared 的 serverClock）。
final ClockSync serverClock = ClockSync();
