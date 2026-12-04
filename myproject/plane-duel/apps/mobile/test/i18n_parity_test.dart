// i18n 对表（2026-12-04）：strings.dart（生成物）必须与 tool/cases/i18n.json
// （shared 词表导出）逐键逐字一致——与 rules_parity_test 同一 CI 红模式：
// 手改生成物、或改了词表没跑 `pnpm i18n`，这里红。
// 另外盯 translate/normalizeLocale 的口径（与 H5/mini locale.ts 对齐）。
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/i18n/locale.dart';
import 'package:plane_duel/i18n/strings.dart';

void main() {
  final table = jsonDecode(File('../../tool/cases/i18n.json').readAsStringSync()) as Map<String, dynamic>;
  final locales = (table['locales'] as Map).cast<String, dynamic>();

  test('四语言键与文案与导出表逐字一致', () {
    expect(kDicts.keys.toSet(), locales.keys.toSet());
    for (final loc in ['zh', 'en', 'ja', 'ko']) {
      final want = (locales[loc] as Map).cast<String, String>();
      final got = kDicts[loc]!;
      expect(got.keys.toSet(), want.keys.toSet(), reason: '$loc 键集漂移（跑 pnpm i18n）');
      for (final k in want.keys) {
        expect(got[k], want[k], reason: '$loc/$k 文案漂移');
      }
    }
  });

  test('zh 词表覆盖关键命名空间（导出脚本漏目录时这里先红）', () {
    final zh = kDicts['zh']!;
    for (final prefix in ['app.', 'common.', 'login.', 'lobby.', 'zone.', 'waiting.', 'place.', 'duel.', 'result.', 'me.', 'coins.', 'campaign.', 'checkin.', 'ad.', 'err.', 'coinReason.', 'rank.', 'preset.', 'room.', 'seat.', 'aria.', 'flow.']) {
      expect(zh.keys.any((k) => k.startsWith(prefix)), isTrue, reason: '缺少 $prefix* 词条');
    }
    // 服务端 40 码的 err.* 词条都在（协议 code-first：客户端按 code 查表）
    expect(zh.containsKey('err.ROOM_FULL'), isTrue);
    expect(zh.containsKey('err.QUOTA_EXCEEDED'), isTrue);
  });

  test('服务端 HTTP 登录中文映射对表（kServerLoginErrors ↔ 导出表）', () {
    final want = (table['serverLoginErrors'] as Map).cast<String, String>();
    expect(kServerLoginErrors, want);
    // 每条目标 key 都必须在四语言词表里，否则 tr() 会退回中文原文
    for (final key in want.values) {
      for (final loc in ['zh', 'en', 'ja', 'ko']) {
        expect(kDicts[loc]!.containsKey(key), isTrue, reason: '$loc 缺 $key');
      }
    }
    // zh 侧逐字回原文：中文用户看到的服务端文案一字不变
    for (final entry in want.entries) {
      expect(kDicts['zh']![entry.value], entry.key);
    }
  });

  test('translate：目标语言 → zh 回退 → 原样 key；{x} 插值', () {
    expect(translate('en', 'lobby.heroCta'), (locales['en'] as Map)['lobby.heroCta']);
    // en 缺 key（构造）→ zh 值；zh 也缺 → key 原样
    expect(translate('ja', 'err.NO_SUCH_CODE_XYZ'), 'err.NO_SUCH_CODE_XYZ');
    expect(translate('en', 'checkin.streakBar', {'streak': 2, 'next': 40}),
        contains('2'));
    // 插值缺参：占位原样保留（与 H5 t() 一致）
    expect(translate('zh', 'checkin.firstBar'), '今日打卡 +{next}');
    // zh 数值插值直接用参数
    expect(translate('zh', 'checkin.firstBar', {'next': 30}), '今日打卡 +30');
  });

  test('normalizeLocale：ja/ko/en 前缀命中，其余回 zh', () {
    expect(normalizeLocale('en-US'), 'en');
    expect(normalizeLocale('ja_JP'), 'ja');
    expect(normalizeLocale('ko'), 'ko');
    expect(normalizeLocale('zh-CN'), 'zh');
    expect(normalizeLocale('fr-FR'), 'zh');
    expect(normalizeLocale(''), 'zh');
  });

  test('LocaleState：无存储按设备语言；setLocale/nextLocale 循环', () async {
    // 无 prefs 路径：设备语言 ja → 载入即 ja；循环 ja→ko→zh→en→ja
    final prev = PlatformLocale.current;
    PlatformLocale.current = () => const LocaleTag('ja', 'JP');
    try {
      final st = LocaleState();
      await st.load();
      expect(st.locale, 'ja');
      expect(await st.nextLocale(), 'ko');
      expect(await st.nextLocale(), 'zh');
      expect(await st.nextLocale(), 'en');
      expect(await st.nextLocale(), 'ja');
    } finally {
      PlatformLocale.current = prev;
    }
  });
}
