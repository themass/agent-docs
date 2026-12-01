/// 昵称清洗与屏蔽词（packages/shared/src/nickname.ts + nickname-blocklist.ts 直译）。
/// 清洗：去控制字符与首尾空白，按码点计 1–12 个字符（runes），否则回退。
library;

/// 以这些词开头的昵称会被拒绝，防止冒充电脑与官方（已归一化：小写）。
const List<String> reservedPrefixes = ['电脑', '机器人', '系统', '官方', '管理员', 'admin', 'gm', 'bot'];

/// 出现在昵称任意位置即拒绝。
const List<String> reservedContains = ['🤖'];

// TODO(P5): 这只是一份很短的种子表。公开上线前必须换成经授权、人工审核过的正式词库。
const List<String> profanity = ['傻逼', '操你', 'fuck', 'shit'];

// 归一化之后仍需单独去掉的字符：空白、控制字符（\p{Cc}）、零宽、分隔符 ·._-*
final RegExp _strip = RegExp(r'[\s\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2060\ufeff\u00b7._\-*]');

/// 全角 → 半角折叠（JS NFKC 里对本表生效的那一子集：ASCII 区的全角形式，
/// FF01–FF5E → 0021–005E，全角空格 U+3000 由 _strip 的 \s 处理）。
/// Dart stdlib 无 NFKC；权威全量归一化在服务端 Nickname.java，
/// 客户端这层只是提前拦截，不追求与 NFKC 全等。
String _foldFullwidth(String s) {
  final out = StringBuffer();
  for (final r in s.runes) {
    out.writeCharCode(r >= 0xFF01 && r <= 0xFF5E ? r - 0xFEE0 : r);
  }
  return out.toString();
}

/// 全角折叠 → 小写 → 去空白、分隔符、零宽与控制字符。
String normalizeForBlocklist(String s) => _foldFullwidth(s).toLowerCase().replaceAll(_strip, '');

bool isNicknameBlocked(String nickname) {
  final n = normalizeForBlocklist(nickname);
  if (reservedPrefixes.any((p) => n.startsWith(p))) return true;
  if (reservedContains.any((w) => n.contains(w))) return true;
  return profanity.any((w) => n.contains(w));
}

/// 昵称是字符串且未命中保留字前缀或屏蔽词。
bool isNicknameAllowed(Object? input) => input is String && !isNicknameBlocked(input);

final RegExp _controlChars = RegExp(r'[\u0000-\u001f\u007f-\u009f]');

const int _maxNicknameLength = 12;

String sanitizeNickname(Object? input, String fallback) {
  if (input is! String) return fallback;
  final cleaned = input.replaceAll(_controlChars, '').trim();
  final length = cleaned.runes.length; // 码点计数：与 JS [...s].length 对齐（emoji 记 1）
  return length >= 1 && length <= _maxNicknameLength ? cleaned : fallback;
}
