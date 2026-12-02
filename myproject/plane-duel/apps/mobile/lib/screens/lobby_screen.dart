/// 大厅屏：段位卡 + 主按钮"开始对决"（上次档位）+ 四专区卡 + 金币条 + 好友房
/// （§6.5 首页）。开始对决/专区都进 ZoneScreen；好友房在页内弹层输入 6 位房号。
library;

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../net/api.dart';
import '../rules/campaign.dart';
import '../rules/ruleset.dart';
import '../theme.dart';
import '../widgets/coin_bar.dart';
import '../widgets/rank_card.dart';

class LobbyScreen extends StatefulWidget {
  const LobbyScreen({
    super.key,
    required this.app,
    required this.onZone,
    this.onCampaign = _noCampaign,
    this.loadCheckin,
  });
  final AppState app;
  final void Function(String preset) onZone;
  /// 闯关卡点击（main 里 push CampaignScreen）
  final void Function() onCampaign;

  /// 打卡状态注入点（测试离线驱动）；null 用真实 GET /coins/checkin，失败整条隐藏。
  final Future<CheckinView> Function()? loadCheckin;

  static void _noCampaign() {}

  @override
  State<LobbyScreen> createState() => _LobbyScreenState();
}

class _LobbyScreenState extends State<LobbyScreen> {
  /// 上次档位（本地记忆；与服务端无关，纯体验连续性）
  String _lastPreset = 'standard';
  String _joinCode = '';
  String _nickDraft = '';

  /// 打卡条（ops §5.1）：拉不到（旧 jar/离线）保持 null → 整条不渲染
  CheckinView? _checkin;
  bool _checkingIn = false;

  @override
  void initState() {
    super.initState();
    _nickDraft = widget.app.store.state.nickname;
    final load = widget.loadCheckin ??
        () => widget.app.auth.token.isEmpty
            ? Future.error(Exception('no token'))
            : fetchCheckin(widget.app.auth.token);
    load().then(
      (v) {
        if (mounted) setState(() => _checkin = v);
      },
      onError: (_) {},
    );
  }

  void _doCheckin() {
    final v = _checkin;
    if (_checkingIn || v == null || !v.canCheckin) return;
    _checkingIn = true;
    postCheckin(widget.app.auth.token).then(
      (r) {
        if (!mounted) return;
        widget.app.store.state.coins = r.balance;
        setState(() => _checkin = CheckinView(streak: r.streak, canCheckin: false, nextReward: r.nextReward));
      },
      onError: (_) {}, // 服务端幂等，再点一次安全
    ).whenComplete(() => _checkingIn = false);
  }

  void _showRename() {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: pdBgCard,
        title: const Text('改名', style: pdTitle),
        content: TextField(
          controller: TextEditingController(text: _nickDraft),
          decoration: const InputDecoration(labelText: '昵称（1–12 字）'),
          onChanged: (v) => _nickDraft = v,
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('取消')),
          FilledButton(
            onPressed: () {
              widget.app.send({'type': 'setNickname', 'nickname': _nickDraft.trim()});
              Navigator.pop(context);
            },
            style: pdPrimaryButton(),
            child: const Text('保存'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.app.store.state;
    return ListView(
      padding: const EdgeInsets.all(pdSpace4),
      children: [
        if (_checkin != null) ...[
          _checkinBar(_checkin!),
          const SizedBox(height: pdSpace3),
        ],
        Row(
          children: [
            Expanded(
              child: RankCard(
                tier: s.profile?.rank.tier ?? 0,
                stars: s.profile?.rank.stars ?? 0,
                lossStreak: s.profile?.rank.lossStreak ?? 0,
                nickname: s.nickname,
              ),
            ),
          ],
        ),
        const SizedBox(height: pdSpace3),
        Row(
          children: [
            Expanded(child: CoinBar(coins: s.coins, flash: s.coinFlash)),
            const SizedBox(width: pdSpace3),
            IconButton(
              onPressed: _showRename,
              icon: const Icon(Icons.edit_outlined, color: pdInkSoft),
              tooltip: '改名',
              style: IconButton.styleFrom(backgroundColor: pdBgCard),
            ),
          ],
        ),
        const SizedBox(height: pdSpace6),
        FilledButton(
          style: pdPrimaryButton().copyWith(
            padding: WidgetStateProperty.all(const EdgeInsets.symmetric(horizontal: pdSpace6, vertical: pdSpace4)),
            textStyle: WidgetStateProperty.all(const TextStyle(fontSize: pdTitleSize, fontWeight: FontWeight.w700)),
          ),
          onPressed: () => widget.onZone(_lastPreset),
          child: Text('开始对决 · ${presetLabels[_lastPreset]}'),
        ),
        const SizedBox(height: pdSpace6),
        Text('专区', style: pdTitle),
        const SizedBox(height: pdSpace3),
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: pdSpace3,
          crossAxisSpacing: pdSpace3,
          childAspectRatio: 1.9,
          children: [
            for (final id in presets.keys) _zoneCard(id),
          ],
        ),
        const SizedBox(height: pdSpace6),
        // 闯关卡（ops §5.5）：入口与专区并列，打电脑一关一关解锁
        InkWell(
          borderRadius: BorderRadius.circular(pdRadiusCard),
          onTap: widget.onCampaign,
          child: Container(
            padding: const EdgeInsets.all(pdSpace4),
            decoration: pdCard(),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('闯关', style: pdTitle.copyWith(color: pdAccent)),
                      Text('打电脑 · 一关一关解锁', style: pdCaption),
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right, color: pdInkSoft),
              ],
            ),
          ),
        ),
        const SizedBox(height: pdSpace6),
        Text('好友房', style: pdTitle),
        const SizedBox(height: pdSpace2),
        Text('6 位房号 · 和朋友开黑', style: pdCaption),
        const SizedBox(height: pdSpace3),
        Row(
          children: [
            Expanded(
              child: TextField(
                decoration: const InputDecoration(labelText: '房间号'),
                keyboardType: TextInputType.number,
                maxLength: 6,
                onChanged: (v) => _joinCode = v,
              ),
            ),
            const SizedBox(width: pdSpace3),
            FilledButton(
              style: pdPrimaryButton(),
              onPressed: () {
                if (_joinCode.length == 6) widget.app.send({'type': 'joinRoom', 'roomCode': _joinCode});
              },
              child: const Text('加入好友房'),
            ),
          ],
        ),
      ],
    );
  }

  /// 打卡条（ops §5.1）：扁卡片，可点时 accent 描边（文案 = shared checkinBarText 口径）
  Widget _checkinBar(CheckinView v) => InkWell(
        borderRadius: BorderRadius.circular(pdRadiusButton),
        onTap: v.canCheckin ? _doCheckin : null,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: pdSpace4, vertical: pdSpace3),
          decoration: BoxDecoration(
            color: pdBgCard,
            borderRadius: BorderRadius.circular(pdRadiusButton),
            border: Border.all(color: v.canCheckin ? pdAccent : pdStroke),
          ),
          child: Row(
            children: [
              Icon(v.canCheckin ? Icons.check_circle_outline : Icons.check_circle, color: v.canCheckin ? pdAccent : pdInkSoft, size: 20),
              const SizedBox(width: pdSpace2),
              Expanded(child: Text(checkinBarText(v), style: pdBody)),
            ],
          ),
        ),
      );

  Widget _zoneCard(String presetId) => InkWell(
        borderRadius: BorderRadius.circular(pdRadiusCard),
        onTap: () {
          setState(() => _lastPreset = presetId);
          widget.onZone(presetId);
        },
        child: Container(
          padding: const EdgeInsets.all(pdSpace4),
          decoration: pdCard(),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(presetLabels[presetId]!, style: pdTitle.copyWith(color: pdAccent)),
              Text('${presets[presetId]!.boardSize}×${presets[presetId]!.boardSize} · ${presets[presetId]!.planeCount} 机 · ${presets[presetId]!.turnSeconds}s',
                  style: pdCaption),
            ],
          ),
        ),
      );
}
