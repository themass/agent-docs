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
import '../widgets/lang_button.dart';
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
        title: Text(widget.app.tr('common.rename'), style: pdTitle),
        content: TextField(
          controller: TextEditingController(text: _nickDraft),
          decoration: InputDecoration(labelText: widget.app.tr('common.nickname')),
          onChanged: (v) => _nickDraft = v,
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: Text(widget.app.tr('common.cancel'))),
          FilledButton(
            onPressed: () {
              widget.app.send({'type': 'setNickname', 'nickname': _nickDraft.trim()});
              Navigator.pop(context);
            },
            style: pdPrimaryButton(),
            child: Text(widget.app.tr('common.save')),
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
        Row(
          children: [
            const Icon(Icons.flight_rounded, color: pdAccent, size: 28),
            const SizedBox(width: pdSpace2),
            Text(widget.app.tr('app.name'), style: pdTitle.copyWith(fontWeight: FontWeight.w800)),
            const Spacer(),
            Text(widget.app.tr('app.tagline'), style: pdCaption),
            const SizedBox(width: pdSpace2),
            LangButton(app: widget.app),
          ],
        ),
        const SizedBox(height: pdSpace3),
        Row(
          children: [
            Expanded(
              child: RankCard(
                app: widget.app,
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
              tooltip: widget.app.tr('common.rename'),
              style: IconButton.styleFrom(backgroundColor: pdBgCard),
            ),
          ],
        ),
        const SizedBox(height: pdSpace6),
        _heroCta(),
        if (_checkin != null) ...[
          const SizedBox(height: pdSpace3),
          _checkinBar(_checkin!),
        ],
        const SizedBox(height: pdSpace6),
        Text(widget.app.tr('lobby.zonePick'), style: pdTitle),
        const SizedBox(height: pdSpace3),
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: pdSpace3,
          crossAxisSpacing: pdSpace3,
          childAspectRatio: 1.7,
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
                      Text(widget.app.tr('lobby.campaign'), style: pdTitle.copyWith(color: pdAccent)),
                      Text(widget.app.tr('lobby.campaignSub'), style: pdCaption),
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right, color: pdInkSoft),
              ],
            ),
          ),
        ),
        const SizedBox(height: pdSpace6),
        Text(widget.app.tr('lobby.friends'), style: pdTitle),
        const SizedBox(height: pdSpace2),
        Text(widget.app.tr('lobby.friendsSub'), style: pdCaption),
        const SizedBox(height: pdSpace3),
        Row(
          children: [
            Expanded(
              child: TextField(
                decoration: InputDecoration(labelText: widget.app.tr('lobby.roomCode')),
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
              child: Text(widget.app.tr('lobby.joinRoom')),
            ),
          ],
        ),
      ],
    );
  }

  /// 英雄按钮：全屏唯一金 CTA，带副标题（上次档位），一拇指可达。
  Widget _heroCta() {
    final tr = widget.app.tr;
    return FilledButton(
      style: pdMainButton(),
      onPressed: () => widget.onZone(_lastPreset),
      child: Column(
        children: [
          Text(tr('lobby.heroCta')),
          Text(tr('lobby.heroSub', {'title': tr('preset.$_lastPreset')}),
              style: pdCaption.copyWith(color: pdGoldInk, fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }

  /// 打卡条（ops §5.1）：扁卡片，可点时 accent 描边（三态词条 key，与 H5/小程序同口径）
  Widget _checkinBar(CheckinView v) {
    final tr = widget.app.tr;
    final text = !v.canCheckin
        ? tr('checkin.doneBar', {'streak': v.streak, 'next': v.nextReward})
        : v.streak <= 0
            ? tr('checkin.firstBar', {'next': v.nextReward})
            : tr('checkin.streakBar', {'streak': v.streak, 'next': v.nextReward});
    return InkWell(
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
              Expanded(child: Text(text, style: pdBody)),
            ],
          ),
        ),
      );
  }

  /// 战场卡：左上角微型棋盘预览（画布上放 N 架机）——先看图再读参数。
  Widget _zoneCard(String presetId) {
    final r = presets[presetId]!;
    return InkWell(
      borderRadius: BorderRadius.circular(pdRadiusCard),
      onTap: () {
        setState(() => _lastPreset = presetId);
        widget.onZone(presetId);
      },
      child: Container(
        padding: const EdgeInsets.all(pdSpace3),
        decoration: pdCard(),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Row(
              children: [
                SizedBox(width: 30, height: 30, child: CustomPaint(painter: _ZonePreviewPainter(size: r.boardSize, planes: r.planeCount))),
                const SizedBox(width: pdSpace2),
                Expanded(child: Text(widget.app.tr('preset.$presetId'), style: pdTitle.copyWith(color: pdAccent))),
              ],
            ),
            // 11 号小字：窄卡上「14×14 · 3 机 · 15s」不换行不溢出
            Text(widget.app.tr('lobby.zoneSpec', {'size': r.boardSize, 'planes': r.planeCount, 'seconds': r.turnSeconds}),
                maxLines: 1, overflow: TextOverflow.ellipsis, style: pdCaption),
          ],
        ),
      ),
    );
  }
}

/// 微型棋盘：格线 +  planeCount 架机位标记（纯装饰，信息在文字里）。
class _ZonePreviewPainter extends CustomPainter {
  const _ZonePreviewPainter({required this.size, required this.planes});
  final int size;
  final int planes;

  @override
  void paint(Canvas canvas, Size s) {
    final cell = s.width / size;
    final frame = Paint()
      ..color = pdGridLine
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1;
    canvas.drawRRect(RRect.fromRectAndRadius(Offset.zero & s, const Radius.circular(6)), frame);
    final grid = Paint()
      ..color = pdGridLine
      ..style = PaintingStyle.stroke
      ..strokeWidth = 0.6;
    for (var i = 1; i < size; i++) {
      canvas.drawLine(Offset(i * cell, 0), Offset(i * cell, s.height), grid);
      canvas.drawLine(Offset(0, i * cell), Offset(s.width, i * cell), grid);
    }
    final mark = Paint()..color = pdAccent;
    final spots = [(1, 1), (3, 2), (2, 4), (4, 1), (1, 3), (4, 4)];
    for (var i = 0; i < planes && i < spots.length; i++) {
      final (cx, cy) = spots[i];
      if (cx >= size || cy >= size) continue;
      final c = Offset((cx + 0.5) * cell, (cy + 0.5) * cell);
      canvas.drawCircle(c, cell * 0.34, mark);
      canvas.drawLine(c - Offset(cell * 0.34, 0), c + Offset(cell * 0.34, 0), Paint()
        ..color = pdOnAccent
        ..strokeWidth = 1);
    }
  }

  @override
  bool shouldRepaint(covariant _ZonePreviewPainter old) => old.size != size || old.planes != planes;
}
