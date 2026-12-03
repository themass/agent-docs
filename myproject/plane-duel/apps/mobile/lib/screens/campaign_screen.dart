/// 闯关屏（ops spec §5.5，与 H5 Campaign.vue 同语义）：章 → 关卡地图。
///
/// 目录走 campaignLevels（V005 种子镜像）；进度 = store.campaign
/// （进屏即发 campaign.state 请求）。点可打的关发 campaign.start——服务端把
/// 玩家直接落进牌桌流，_Root 随之整屏切对局流；本页监听 store 自行 pop，
/// 不然牌桌会被压在关地图下面。
///
/// 视觉：一条航线上排编号节点（休闲闯关游戏的通行做法）——已通关绿、
/// 当前关金且最大、未解锁灰小，章头带进度。
library;

// 每个 screen 都带 material 弃用 info（环境噪声）；新文件不抬高基线计数。
// ignore_for_file: deprecated_member_use
import 'package:flutter/material.dart';

import '../app_state.dart';
import '../rules/campaign.dart';
import '../theme.dart';

class CampaignScreen extends StatefulWidget {
  const CampaignScreen({super.key, required this.app});
  final AppState app;

  @override
  State<CampaignScreen> createState() => _CampaignScreenState();
}

class _CampaignScreenState extends State<CampaignScreen> {
  AppState get app => widget.app;

  @override
  void initState() {
    super.initState();
    app.store.addListener(_onStore);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) app.send({'type': 'campaignStateRequest'});
    });
  }

  @override
  void dispose() {
    app.store.removeListener(_onStore);
    super.dispose();
  }

  void _onStore() {
    if (!mounted) return;
    // 进桌（含被服务端拒后的旧桌）：对局流归 _Root 整屏渲染，本页让位
    if (app.store.state.table != null && Navigator.of(context).canPop()) {
      Navigator.of(context).pop();
    }
    setState(() {});
  }

  void _startLevel(int seq) {
    app.send({'type': 'campaignStart', 'seq': seq});
  }

  @override
  Widget build(BuildContext context) {
    final s = app.store.state;
    final groups = campaignGroups(campaignLevels, s.campaign?.levels ?? const []);
    final cleared = groups.fold<int>(0, (n, g) => n + g.items.where((i) => i.state == CampaignLevelState.cleared).length);
    return Scaffold(
      appBar: AppBar(title: Text(app.tr('campaign.title'))),
      body: ListView(
        padding: const EdgeInsets.all(pdSpace4),
        children: [
          if (s.error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: pdSpace3),
              child: Text(app.tr(s.error!), style: pdCaption.copyWith(color: pdWarn)),
            ),
          Container(
            padding: const EdgeInsets.all(pdSpace4),
            decoration: pdCard(),
            child: Row(children: [
              const SizedBox(width: 52, height: 52, child: CustomPaint(painter: _BadgePainter())),
              const SizedBox(width: pdSpace3),
              Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(app.tr('campaign.briefTitle'), style: pdTitle),
                Text(app.tr('campaign.briefSub'), style: pdCaption),
              ])),
              Text('$cleared/${campaignLevels.length}', style: pdNumber.copyWith(color: pdAccent, fontSize: 18)),
            ]),
          ),
          const SizedBox(height: pdSpace6),
          for (final g in groups) ...[
            _chapterHeader(g),
            const SizedBox(height: pdSpace3),
            _levelPath(g.items),
            const SizedBox(height: pdSpace6),
          ],
          Text(app.tr('campaign.strictRule'), style: pdCaption),
        ],
      ),
    );
  }

  /// 章头：章号 + 本章通关数 + 一条细进度轨
  Widget _chapterHeader(CampaignGroup g) {
    final won = g.items.where((i) => i.state == CampaignLevelState.cleared).length;
    return Row(
      children: [
        Text(app.tr('campaign.chapterN', {'n': g.chapter}), style: pdTitle),
        const SizedBox(width: pdSpace3),
        Expanded(
          child: LayoutBuilder(builder: (context, c) => Stack(children: [
            Container(
              height: 6,
              decoration: BoxDecoration(
                color: pdBgRaised,
                borderRadius: BorderRadius.circular(pdRadiusChip),
              ),
            ),
            FractionallySizedBox(
              widthFactor: g.items.isEmpty ? 0 : won / g.items.length,
              child: Container(
                height: 6,
                decoration: BoxDecoration(
                  gradient: const LinearGradient(colors: [pdHit, pdAccent]),
                  borderRadius: BorderRadius.circular(pdRadiusChip),
                ),
              ),
            ),
          ])),
        ),
        const SizedBox(width: pdSpace2),
        Text('$won/${g.items.length}', style: pdCaption.copyWith(fontWeight: FontWeight.w700)),
      ],
    );
  }

  /// 关卡航线：节点一字排开，节点之间画虚线段（章内 5 关，一屏放得下）。
  Widget _levelPath(List<CampaignItem> items) {
    final children = <Widget>[];
    for (var i = 0; i < items.length; i++) {
      children.add(_levelNode(items[i]));
      if (i != items.length - 1) children.add(_routeSeg(cleared: items[i].state == CampaignLevelState.cleared));
    }
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: children,
    );
  }

  /// 节点之间的航线段：上一关已通关 = 实线（航迹已飞通），否则虚线。
  Widget _routeSeg({required bool cleared}) => Expanded(
        child: SizedBox(
          height: 10,
          child: CustomPaint(painter: _RoutePainter(cleared: cleared)),
        ),
      );

  /// 关卡节点：编号在圆心，状态用「填充色 + 角标」双编码。
  Widget _levelNode(CampaignItem item) {
    final locked = item.state == CampaignLevelState.locked;
    final cleared = item.state == CampaignLevelState.cleared;
    final available = !locked && !cleared;
    final d = available ? 64.0 : 52.0;
    return InkWell(
      borderRadius: BorderRadius.circular(pdRadiusChip),
      // 服务端严格解锁：已通关不可重打（CAMPAIGN_LOCKED），未解锁不可点
      onTap: locked || cleared ? null : () => _startLevel(item.level.seq),
      child: SizedBox(
        width: d,
        height: d,
        child: Stack(
          alignment: Alignment.center,
          children: [
            Container(
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: cleared ? pdOk : available ? pdAction : pdBgRaised,
                border: Border.all(
                  color: cleared ? const Color(0xFF185C40) : available ? pdActionDeep : pdStroke,
                  width: available ? 2.5 : 1.5,
                ),
                boxShadow: available
                    ? const [BoxShadow(color: Color(0x4DFFA623), blurRadius: 14, spreadRadius: 2)]
                    : const [BoxShadow(color: Color(0x120F536D), blurRadius: 6, offset: Offset(0, 2))],
              ),
            ),
            Text(
              '${item.level.seq}',
              style: TextStyle(
                fontSize: available ? 22 : 18,
                fontWeight: FontWeight.w800,
                color: cleared ? const Color(0xFFFFFFFF) : available ? pdOnAction : pdInkSoft,
                height: 1.1,
              ),
            ),
            // 状态角标：✓=已通关，🔒=未解锁，▶=下一站
            Positioned(
              right: -2,
              bottom: -2,
              child: Container(
                padding: const EdgeInsets.all(3),
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: cleared ? const Color(0xFF185C40) : available ? pdOnAction : pdBgCard,
                  border: Border.all(color: cleared ? const Color(0xFF185C40) : available ? pdOnAction : pdStroke),
                ),
                child: Icon(
                  cleared ? Icons.check_rounded : available ? Icons.play_arrow_rounded : Icons.lock_outline,
                  size: 12,
                  color: cleared ? pdGold : available ? pdAction : pdInkSoft,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// 节点之间的航线段画刷。
class _RoutePainter extends CustomPainter {
  const _RoutePainter({required this.cleared});
  final bool cleared;

  @override
  void paint(Canvas canvas, Size size) {
    final y = size.height / 2;
    final p = Paint()
      ..color = cleared ? pdAccent : pdStroke
      ..strokeWidth = cleared ? 3 : 2
      ..style = PaintingStyle.stroke;
    if (cleared) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), p);
    } else {
      for (var x = 0.0; x < size.width; x += 10) {
        canvas.drawLine(Offset(x, y), Offset((x + 5).clamp(0, size.width), y), p);
      }
    }
  }

  @override
  bool shouldRepaint(covariant _RoutePainter old) => old.cleared != cleared;
}

/// 章头徽章：小圆牌 + 飞机剪影（与登录页插画同一视觉母题）。
class _BadgePainter extends CustomPainter {
  const _BadgePainter();

  @override
  void paint(Canvas canvas, Size size) {
    final c = Offset(size.width / 2, size.height / 2);
    canvas.drawCircle(c, size.width / 2, Paint()..color = const Color(0xFFDCEFF7));
    canvas.drawCircle(c, size.width / 2 - 3, Paint()
      ..color = pdAccent
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2);
    canvas.save();
    canvas.translate(c.dx, c.dy);
    canvas.rotate(-0.5);
    final s = size.width / 90;
    final plane = Path()
      ..moveTo(0, -18 * s)
      ..lineTo(4 * s, -8 * s)
      ..lineTo(18 * s, 6 * s)
      ..lineTo(18 * s, 9 * s)
      ..lineTo(4 * s, 6 * s)
      ..lineTo(3 * s, 14 * s)
      ..lineTo(9 * s, 18 * s)
      ..lineTo(9 * s, 20 * s)
      ..lineTo(0, 18 * s)
      ..lineTo(-9 * s, 20 * s)
      ..lineTo(-9 * s, 18 * s)
      ..lineTo(-3 * s, 14 * s)
      ..lineTo(-18 * s, 9 * s)
      ..lineTo(-18 * s, 6 * s)
      ..lineTo(-4 * s, -8 * s)
      ..close();
    canvas.drawPath(plane, Paint()..color = const Color(0xFF216C94));
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant CustomPainter old) => false;
}
