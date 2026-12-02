/// 闯关屏（ops spec §5.5，与 H5 Campaign.vue 同语义）：章 → 关列表，三态。
///
/// 目录走 campaignLevels（V005 种子镜像）；进度 = store.campaign
/// （进屏即发 campaign.state 请求）。点可打的关发 campaign.start——服务端把
/// 玩家直接落进牌桌流，_Root 随之整屏切对局流；本页监听 store 自行 pop，
/// 不然牌桌会被压在关地图下面。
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
    return Scaffold(
      appBar: AppBar(title: const Text('闯关')),
      body: ListView(
        padding: const EdgeInsets.all(pdSpace4),
        children: [
          if (s.error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: pdSpace3),
              child: Text(s.error!, style: pdCaption.copyWith(color: pdWarn)),
            ),
          for (final g in groups) ...[
            Text('第 ${g.chapter} 章', style: pdTitle.copyWith(color: pdInkSoft)),
            const SizedBox(height: pdSpace2),
            Wrap(
              spacing: pdSpace2,
              runSpacing: pdSpace2,
              children: [for (final item in g.items) _levelTile(item)],
            ),
            const SizedBox(height: pdSpace4),
          ],
          Text('严格解锁：打赢上一关才开下一关；输不惩罚，可重打。每关奖励只发一次。', style: pdCaption),
        ],
      ),
    );
  }

  Widget _levelTile(CampaignItem item) {
    final locked = item.state == CampaignLevelState.locked;
    final cleared = item.state == CampaignLevelState.cleared;
    return InkWell(
      borderRadius: BorderRadius.circular(pdRadiusButton),
      onTap: locked ? null : () => _startLevel(item.level.seq),
      child: Container(
        width: 72,
        height: 72,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: pdBgCard,
          borderRadius: BorderRadius.circular(pdRadiusButton),
          border: Border.all(color: item.state == CampaignLevelState.available ? pdAccent : pdStroke),
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(item.level.label, style: pdCaption.copyWith(color: locked ? pdInkSoft : pdInk)),
            Text(cleared ? '✓' : locked ? '🔒' : '▶',
                style: pdBody.copyWith(color: cleared ? pdOk : locked ? pdInkSoft : pdAccent)),
          ],
        ),
      ),
    );
  }
}
