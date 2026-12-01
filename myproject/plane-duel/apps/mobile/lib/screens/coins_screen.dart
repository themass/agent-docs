/// 金币与任务屏：余额 + 当日配额 + 账本流水 + 看视频得金币入口
/// （§6.5；每日任务卡 L3 预留；广告腿 Task 29 接入 ad.start）。
library;

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../rules/coins.dart';
import '../theme.dart';

class CoinsScreen extends StatefulWidget {
  const CoinsScreen({super.key, required this.app});
  final AppState app;

  @override
  State<CoinsScreen> createState() => _CoinsScreenState();
}

class _CoinsScreenState extends State<CoinsScreen> {
  @override
  void initState() {
    super.initState();
    // 进屏拉账本（WS coins.ledger）
    widget.app.send({'type': 'coinRequest'});
  }

  String _reasonLabel(String reason) => switch (reason) {
        'login' => '每日登录',
        'game' => '对局奖励',
        'ticket-fee' => '门票',
        'ticket-refund' => '门票退还',
        'ticket-win' => '门票局胜利',
        'ad-reward' => '广告奖励',
        'season-grant' => '赛季发放',
        _ => reason,
      };

  @override
  Widget build(BuildContext context) {
    final s = widget.app.store.state;
    final ledger = s.coinLedger;
    final dailyMap = ledger?.daily;
    final daily = dailyMap == null
        ? null
        : DailyState(
            day: dailyMap['day'] as String,
            loginDone: dailyMap['loginDone'] as bool,
            gameGrants: dailyMap['gameGrants'] as int,
            ticketPlays: dailyMap['ticketPlays'] as int,
            adGrants: (dailyMap['adGrants'] as int?) ?? 0,
            netGain: dailyMap['netGain'] as int,
          );

    return ListView(
      padding: const EdgeInsets.all(pdSpace4),
      children: [
        Container(
          padding: const EdgeInsets.all(pdSpace4),
          decoration: pdCard(),
          child: Row(
            children: [
              const Icon(Icons.monetization_on, color: pdWarn, size: 28),
              const SizedBox(width: pdSpace3),
              Text('${s.coins}', style: pdNumber.copyWith(fontSize: 28, color: pdWarn)),
              const Spacer(),
              OutlinedButton(
                style: pdGhostButton(),
                onPressed: () {
                  // Task 29：ad.start challenge → 平台激励视频 → S2S 回调 → WS coins.now。
                  // 这里先发命令占位；广告 SDK 桥接在 lib/ads/。
                  widget.app.send({'type': 'adRewardRequest', 'slot': 'coins-page'});
                },
                child: const Text('看视频 +$coinAdGrant'),
              ),
            ],
          ),
        ),
        const SizedBox(height: pdSpace4),
        if (daily != null) ...[
          Text('今日', style: pdTitle),
          const SizedBox(height: pdSpace3),
          _quotaRow('对局奖励', daily.gameGrants, coinDailyGameMax),
          _quotaRow('门票局', daily.ticketPlays, coinDailyTicketMax),
          _quotaRow('广告奖励', daily.adGrants, coinAdDailyMax),
          _quotaRow('当日净收益上限', daily.netGain, coinNetGainMax),
        ],
        const SizedBox(height: pdSpace6),
        Text('流水', style: pdTitle),
        const SizedBox(height: pdSpace3),
        if (ledger == null)
          Text('账本加载中…', style: pdCaption)
        else if (ledger.entries.isEmpty)
          Text('暂无记录', style: pdCaption)
        else
          for (final e in ledger.entries)
            Padding(
              padding: const EdgeInsets.only(bottom: pdSpace2),
              child: Container(
                padding: const EdgeInsets.all(pdSpace3),
                decoration: pdCard(),
                child: Row(
                  children: [
                    Expanded(child: Text(_reasonLabel((e['reason'] ?? '').toString()), style: pdBody)),
                    Text('${(e['delta'] as int) >= 0 ? '+' : ''}${e['delta']}',
                        style: pdNumber.copyWith(color: (e['delta'] as int) >= 0 ? pdOk : pdKill)),
                    const SizedBox(width: pdSpace3),
                    Text(_fmtAt(e['at']), style: pdCaption),
                  ],
                ),
              ),
            ),
        const SizedBox(height: pdSpace6),
        Text('每日任务 · 即将上线', style: pdCaption), // L3 预留
      ],
    );
  }

  Widget _quotaRow(String label, int used, int max) => Padding(
        padding: const EdgeInsets.only(bottom: pdSpace2),
        child: Row(
          children: [
            Expanded(child: Text(label, style: pdBody)),
            ClipRRect(
              borderRadius: BorderRadius.circular(pdRadiusChip),
              child: LinearProgressIndicator(
                value: max == 0 ? 0 : (used / max).clamp(0.0, 1.0),
                backgroundColor: pdBgRaised,
                color: used >= max ? pdKill : pdAccent,
                minHeight: 6,
              ),
            ),
            const SizedBox(width: pdSpace3),
            Text('$used/$max', style: pdCaption),
          ],
        ),
      );

  String _fmtAt(Object? at) {
    if (at == null) return '';
    final dt = at is int ? DateTime.fromMillisecondsSinceEpoch(at) : DateTime.parse(at.toString());
    String two(int v) => v.toString().padLeft(2, '0');
    return '${two(dt.month)}-${two(dt.day)} ${two(dt.hour)}:${two(dt.minute)}';
  }
}
