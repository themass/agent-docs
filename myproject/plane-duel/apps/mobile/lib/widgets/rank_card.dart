/// 段位卡：首页常驻（§6.5）。rank/档案来自 store，跨桌保留。
library;

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../rules/rank.dart';
import '../theme.dart';

class RankCard extends StatelessWidget {
  const RankCard({super.key, required this.app, required this.tier, required this.stars, required this.nickname, this.lossStreak = 0});
  final AppState app;
  final int tier;
  final int stars;
  final String nickname;
  final int lossStreak;

  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(pdSpace4),
        decoration: pdCard(),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(nickname.isEmpty ? '——' : nickname, style: pdTitle),
            const SizedBox(height: pdSpace2),
            Row(
              children: [
                const Icon(Icons.shield_outlined, color: pdAccent, size: 20),
                const SizedBox(width: pdSpace2),
                Text(app.tr('rank.tier.$tier'), style: pdBody.copyWith(fontWeight: FontWeight.w700, color: pdAccent)),
                const SizedBox(width: pdSpace3),
                // 星数用实心/空心双编码，不靠颜色承载信息
                for (var i = 0; i < (tierLabel(tier).isEmpty ? 0 : _starSlot(tier)); i++)
                  Icon(i < stars ? Icons.star : Icons.star_border, size: 16, color: i < stars ? pdGold : pdInkSoft),
              ],
            ),
            if (lossStreak > 0) ...[
              const SizedBox(height: pdSpace2),
              Text(app.tr('rank.lossStreak', {'n': lossStreak}), style: pdCaption.copyWith(color: pdWarn)),
            ],
          ],
        ),
      );

  /// 该段位星数槽位（将星为单槽"将"，显示 1 颗星即可）
  int _starSlot(int tier) {
    final cap = starCap(tier);
    return cap.isInfinite ? 1 : cap.toInt();
  }
}
