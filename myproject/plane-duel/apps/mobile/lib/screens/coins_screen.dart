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
  AppState get app => widget.app;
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

  void _toast(String msgKey) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(widget.app.tr(msgKey))));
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
        _toast('coins.rewardPending'); // 余额由 coins.now 刷新
      default:
        break; // 其余分支 AdService 内已 toast
    }
  }

  /// 账本 reason → 词条（i18n 2026-12-04，与 H5/mini 同口径）：
  /// 'ad-reward' 是旧 jar 的历史口径，映射到 coinReason.ad。
  String _reasonLabel(String reason) =>
      widget.app.tr('coinReason.${reason == 'ad-reward' ? 'ad' : reason}');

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
                child: Text(_adBusy ? app.tr('coins.adBusy') : app.tr('coins.watchAd', {'amount': coinAdGrant})),
              ),
            ],
          ),
        ),
        const SizedBox(height: pdSpace4),
        if (daily != null) ...[
          Text(app.tr('coins.today'), style: pdTitle),
          const SizedBox(height: pdSpace3),
          _quotaRow(app.tr('coins.quotaGame'), daily.gameGrants, coinDailyGameMax),
          _quotaRow(app.tr('coins.quotaTicket'), daily.ticketPlays, coinDailyTicketMax),
          _quotaRow(app.tr('coins.quotaAd'), daily.adGrants, coinAdDailyMax),
          _quotaRow(app.tr('coins.quotaNet'), daily.netGain, coinNetGainMax),
        ],
        const SizedBox(height: pdSpace6),
        Text(app.tr('coins.ledger'), style: pdTitle),
        const SizedBox(height: pdSpace3),
        if (ledger == null)
          Text(app.tr('coins.ledgerLoading'), style: pdCaption)
        else if (ledger.entries.isEmpty)
          Text(app.tr('common.none'), style: pdCaption)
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
        Text(app.tr('coins.tasksSoon'), style: pdCaption), // L3 预留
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
