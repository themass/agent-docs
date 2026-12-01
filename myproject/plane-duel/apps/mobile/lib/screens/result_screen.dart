/// 结算屏：排名翻牌（SplitFlap）+ 金币增减 + 再来一局（§6.5 对局流第四段）。
/// 排名数据在 table.lastResult（TableResult）；金币 flash 来自 coinsChanged。
/// "返回大厅"是插屏唯一出口（ads/interstitial_gate：≥3 局 && ≥5min；对局内不打断）。
library;

import 'package:flutter/material.dart';

import '../ads/ad_service.dart';
import '../ads/interstitial_gate.dart';
import '../app_state.dart';
import '../theme.dart';
import '../widgets/split_flap.dart';

class ResultScreen extends StatelessWidget {
  const ResultScreen({super.key, required this.app});
  final AppState app;

  Future<void> _leaveToLobby(BuildContext context) async {
    // 一局结束先记账（mini result.vue 同口径）
    final prefs = InterstitialPrefs();
    final stat = bumpGames(await prefs.load());
    final now = DateTime.now().millisecondsSinceEpoch;
    if (shouldShowInterstitial(stage: 'result', stat: stat, nowMs: now)) {
      await showInterstitialAd();
      await prefs.save(InterstitialStat(games: 0, lastShownAtMs: now));
    } else {
      await prefs.save(stat);
    }
    app.send({'type': 'leaveRoom'});
    app.store.resetToLobby();
  }

  @override
  Widget build(BuildContext context) {
    final s = app.store.state;
    final result = s.table?.lastResult;
    if (result == null) {
      return const Center(child: Text('没有结算数据', style: pdCaption));
    }
    final ranking = [for (final r in ((result['ranking'] as List?) ?? const []).cast<Map<String, dynamic>>()) r];
    final me = s.playerId;
    final win = ranking.isNotEmpty && ranking[0]['playerId'] == me;
    final bots = ((result['botIds'] as List?) ?? const []).cast<String>();

    return ListView(
      padding: const EdgeInsets.all(pdSpace4),
      children: [
        Text(win ? '胜利' : '结算', style: pdDisplay.copyWith(color: win ? pdOk : pdInk)),
        const SizedBox(height: pdSpace2),
        Text(
          switch (result['reason']) {
            'head' => '旗舰被击沉',
            'destroyed' => '全部飞机被击落',
            'timeout' => '回合耗尽，按战果判定',
            _ => '对局结束',
          },
          style: pdCaption,
        ),
        if (bots.isNotEmpty) ...[
          const SizedBox(height: pdSpace2),
          Text('本局有电脑 🤖 · 不计段位', style: pdCaption.copyWith(color: pdWarn)),
        ],
        const SizedBox(height: pdSpace6),
        for (var i = 0; i < ranking.length && i < 8; i++)
          Padding(
            padding: const EdgeInsets.only(bottom: pdSpace2),
            child: SplitFlap(
              index: i,
              child: Container(
                padding: const EdgeInsets.all(pdSpace3),
                decoration: pdCard(),
                child: Row(
                  children: [
                    Text('#${ranking[i]['rank']}', style: pdNumber.copyWith(color: i == 0 ? pdWarn : pdInkSoft, fontSize: 18)),
                    const SizedBox(width: pdSpace3),
                    Expanded(
                      child: Text(
                        ranking[i]['playerId'] == me ? '${s.nickname}（我）' : ranking[i]['playerId'].toString(),
                        style: pdBody,
                      ),
                    ),
                    Text('命中 ${ranking[i]['hits'] ?? 0}', style: pdCaption),
                  ],
                ),
              ),
            ),
          ),
        if (s.rankFlash != null) ...[
          const SizedBox(height: pdSpace4),
          Center(
            child: Text(
              '段位 ${s.rankFlash!.delta >= 0 ? '+' : ''}${s.rankFlash!.delta} ★',
              style: pdTitle.copyWith(color: s.rankFlash!.delta >= 0 ? pdOk : pdKill),
            ),
          ),
        ],
        if (s.coinFlash != null) ...[
          const SizedBox(height: pdSpace2),
          Center(
            child: Text(
              '金币 ${s.coinFlash!.delta >= 0 ? '+' : ''}${s.coinFlash!.delta}',
              style: pdBody.copyWith(color: s.coinFlash!.delta >= 0 ? pdWarn : pdKill),
            ),
          ),
        ],
        const SizedBox(height: pdSpace6),
        Row(
          children: [
            Expanded(
              child: FilledButton(
                style: pdPrimaryButton(),
                onPressed: () {
                  app.send({'type': 'queueJoin', 'capacity': 3, 'preset': 'standard'});
                },
                child: const Text('再来一局'),
              ),
            ),
            const SizedBox(width: pdSpace3),
            OutlinedButton(
              style: pdGhostButton(),
              onPressed: () => _leaveToLobby(context),
              child: const Text('返回大厅'),
            ),
          ],
        ),
      ],
    );
  }
}
