// 时钟校准（perf spec §C）：与 packages/shared/src/clock-sync.ts 同语义——
// 最近 5 个 (serverNowMs - localNow) 样本取中位数；无样本 offset=0（旧 jar 行为）。
import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/net/clock_sync.dart';

void main() {
  group('ClockSync', () {
    test('无样本 offset=0（旧 jar 无 serverNowMs → 行为不变）', () {
      expect(ClockSync().offset(), 0);
    });

    test('单样本直接采用', () {
      final c = ClockSync();
      c.observe(1000, 900);
      expect(c.offset(), 100);
    });

    test('离群样本被中位数压掉', () {
      final c = ClockSync();
      for (final s in [100, 105, 95, 10000]) { c.observe(s + 1000000, 1000000); }
      expect(c.offset(), greaterThanOrEqualTo(95));
      expect(c.offset(), lessThanOrEqualTo(105));
    });

    test('样本数封顶 5：旧样本被挤掉', () {
      final c = ClockSync();
      c.observe(5000, 0); // 一次巨大偏置，随后被 5 个正常样本全部挤掉
      for (var i = 0; i < 5; i++) { c.observe(10 + i, 0); }
      expect(c.offset(), lessThanOrEqualTo(12));
    });

    test('±30 分钟手机走偏可被校准（now() 对齐服务端）', () {
      final c = ClockSync();
      final skew = 30 * 60 * 1000;
      for (var i = 0; i < 3; i++) { c.observe(1000000 + skew, 1000000); }
      expect(c.now(2000000), 2000000 + skew);
    });

    test('偶数样本取中间两个的平均', () {
      final c = ClockSync();
      c.observe(100, 0);
      c.observe(200, 0);
      expect(c.offset(), 150);
    });
  });
}
