/// 金币条：余额 + 变化闪示（coinFlash 来自 store）。首页常驻。
library;

import 'package:flutter/material.dart';

import '../theme.dart';

class CoinBar extends StatelessWidget {
  const CoinBar({super.key, required this.coins, this.flash});
  final int coins;
  final ({int delta, String reason})? flash;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: pdSpace4, vertical: pdSpace2),
        decoration: pdCard(),
        child: Row(
          children: [
            const Icon(Icons.monetization_on, color: pdWarn, size: 18),
            const SizedBox(width: pdSpace2),
            Text('$coins', style: pdNumber.copyWith(color: pdWarn)),
            if (flash != null) ...[
              const SizedBox(width: pdSpace3),
              Text(
                '${flash!.delta > 0 ? '+' : ''}${flash!.delta}',
                style: pdCaption.copyWith(color: flash!.delta >= 0 ? pdOk : pdKill, fontWeight: FontWeight.w700),
              ),
            ],
          ],
        ),
      );
}
