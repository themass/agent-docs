/// 金币与任务屏：余额 + 当日配额 + 账本流水 + 看视频得金币入口
/// （§6.5；每日任务卡 L3 预留；广告腿 Task 29：ads/AdService 两段式）。
library;

import 'package:flutter/material.dart';

import '../ads/ad_service.dart';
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
  bool _adBusy = false;

  @override
  void initState() {
    super.initState();
    // 进屏拉账本（WS coins.ledger）
    widget.app.send({'type': 'coinRequest'});
    widget.app.adToast = _toast;
  }

  @override
  void dispose() {
    widget.app.adToast = null;
    super.dispose();
  }

  void _toast(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  /// App 腿两段式（Task 29）：ad.start 拿 challenge → 平台激励视频看完 →
  /// 核销走平台 S2S（GET /api/game/v1/ad/callback 验签）→ 服务端发币后 WS 推
  /// coins.now（store 已接，余额自动刷新）。App 端不发 coin.adReward。
  Future<void> _watchAd() async {
    if (_adBusy) return;
    setState(() => _adBusy = true);
    final outcome = await widget.app.ad.watchRewarded('coins-page', nowMs: DateTime.now().millisecondsSinceEpoch);
    if (mounted) setState(() => _adBusy = false);
    switch (outcome) {
      case AdOutcome.rewarded:
        _toast('奖励到账中…'); // 余额由 coins.now 刷新
      default:
        break; // 其余分支 AdService 内已 toast
    }
  }

  String _reasonLabel(String reason) => switch (reason) {
        'login' => '每日登录',
        'game' => '对局奖励',
        'ticket-fee' => '门票',
        'ticket-refund' => '门票退还',
        'ticket-win' => '门票局胜利',
        'ad-reward' => '广告奖励',
        'season-grant' => '赛季发放',
        'checkin' => '每日打卡',
        'campaign' => '闯关奖励',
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
                onPressed: _adBusy ? null : _watchAd,
                child: Text(_adBusy ? '广告播放中…' : '看视频 +$coinAdGrant'),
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
            Text(label, style: pdBody),
            const SizedBox(width: pdSpace2),
            // 进度条是弹性元素：裸 Row 里无界宽度会让 LinearProgressIndicator(CustomPaint)
            // 抛 infinite-width 断言——下发 daily 时真机直接崩（2026-12-03 golden 渲染发现）。
            Expanded(
              child: ClipRRect(
                borderRadius: BorderRadius.circular(pdRadiusChip),
                child: LinearProgressIndicator(
                  value: max == 0 ? 0 : (used / max).clamp(0.0, 1.0),
                  backgroundColor: pdBgRaised,
                  color: used >= max ? pdKill : pdAccent,
                  minHeight: 6,
                ),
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
