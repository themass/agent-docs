/// Flutter 语言层：locale + t()（与 apps/client/src/i18n/locale.ts、
/// apps/mini/src/i18n/locale.ts 同口径）。
///
/// 词表真相在 packages/shared/src/i18n/dicts；本包用 strings.dart（pnpm i18n
/// 生成）。选择持久化走 SharedPreferences（键 plane-duel:locale，与 H5/小程序同名）；
/// 无存储时按平台 localeName 归一（normalizeLocale：ja/ko/en 前缀命中，其余回 zh）。
///
/// state.error 存的是 **key**（err.XXX / room.kicked / …），渲染层用 t() 翻译；
/// store 与语言解耦。语言切换 = AppState.setLocale → notifyListeners → 全树重建。
library;

import 'dart:ui' show PlatformDispatcher;

import 'package:shared_preferences/shared_preferences.dart';

import 'strings.dart';

const String kLocaleKey = 'plane-duel:locale';
const List<String> kLocales = ['zh', 'en', 'ja', 'ko'];

/// 'zh_CN'/'en-US'/'ja_JP'/'ko_KR'/… → 四语言之一（口径同 shared normalizeLocale）。
String normalizeLocale(String tag) {
  final t = tag.toLowerCase();
  if (t.startsWith('ja')) return 'ja';
  if (t.startsWith('ko')) return 'ko';
  if (t.startsWith('en')) return 'en';
  return 'zh';
}

/// 词表查取 + {x} 插值；缺失回退 zh，再缺原样返回 key（与 H5 t() 一致）。
String translate(String locale, String key, [Map<String, Object>? params]) {
  final raw = kDicts[locale]?[key] ?? kDicts['zh']?[key];
  if (raw == null) return key;
  if (params == null) return raw;
  return raw.replaceAllMapped(RegExp(r'\{(\w+)\}'), (m) {
    final v = params[m.group(1)!];
    return v == null ? m.group(0)! : '$v';
  });
}

/// 当前语言（AppState 持有；页面经 app.t() 用）。
class LocaleState {
  LocaleState({SharedPreferences? prefs}) : _prefs = prefs;

  SharedPreferences? _prefs;
  String _locale = 'zh';
  String get locale => _locale;

  /// 懒取共享偏好（构造时拿不到异步实例；测试无插件则保持 null，只走内存态）。
  Future<SharedPreferences?> _ensurePrefs() async {
    if (_prefs != null) return _prefs;
    try {
      _prefs = await SharedPreferences.getInstance();
    } catch (_) {
      _prefs = null;
    }
    return _prefs;
  }

  /// 冷启动：存储 → 平台语言 → zh。在 runApp 前 await。
  Future<void> load() async {
    final stored = (await _ensurePrefs())?.getString(kLocaleKey);
    if (stored != null && stored.isNotEmpty) {
      _locale = normalizeLocale(stored);
      return;
    }
    _locale = normalizeLocale(_deviceTag());
  }

  static String _deviceTag() {
    try {
      final l = PlatformLocale.current();
      if (l == null) return 'zh';
      return l.countryCode == null ? l.languageCode : '${l.languageCode}_${l.countryCode}';
    } catch (_) {
      return 'zh';
    }
  }

  Future<void> setLocale(String loc) async {
    if (!kLocales.contains(loc)) return;
    _locale = loc;
    final p = await _ensurePrefs();
    if (p != null) await p.setString(kLocaleKey, loc);
  }

  /// zh→en→ja→ko→zh 循环（语言按钮用）。
  Future<String> nextLocale() async {
    final i = kLocales.indexOf(_locale);
    final next = kLocales[(i + 1) % kLocales.length];
    await setLocale(next);
    return next;
  }
}

/// 设备语言桥（测试里可覆盖；运行时取 PlatformDispatcher 首选项）。
class PlatformLocale {
  static LocaleTag? Function() current = () {
    try {
      final l = PlatformDispatcher.instance.locales.first;
      return LocaleTag(l.languageCode, l.countryCode);
    } catch (_) {
      return null;
    }
  };
}

/// 设备 locale 的最小面（测试可注入 fake；运行时来自 PlatformDispatcher）。
class LocaleTag {
  const LocaleTag(this.languageCode, this.countryCode);
  final String languageCode;
  final String? countryCode;
}
