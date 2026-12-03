/// 语言切换按钮（i18n 2026-12-04）：循环 中→EN→日→한。
/// 与 H5 LangButton / 小程序 LangButton 同语义；点击经 AppState 切换并广播重建。
library;

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../theme.dart';

class LangButton extends StatelessWidget {
  const LangButton({super.key, required this.app});

  final AppState app;

  static const Map<String, String> _short = {'zh': '中', 'en': 'EN', 'ja': '日', 'ko': '한'};

  @override
  Widget build(BuildContext context) => TextButton(
        onPressed: () => app.cycleLocale(),
        style: TextButton.styleFrom(
          foregroundColor: pdInkSoft,
          padding: const EdgeInsets.symmetric(horizontal: pdSpace2),
          visualDensity: VisualDensity.compact,
        ),
        child: Text('🌐 ${_short[app.locale] ?? '中'}', style: pdCaption),
      );
}
