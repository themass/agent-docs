/// 运营层纯函数（ops spec §5.1 打卡 / §5.5 闯关）：
/// packages/shared/src/ops.ts 的 Dart 直译，文案字面量三端逐字一致。
///
/// 打勾/解锁判定在服务端（GameCampaignService.unlocked）；这里只做同一口径的
/// 展示重算（严格顺序解锁：highestWon+1 可打），保证地图渲染三端逐位一致。
/// `campaignLevels` 是 V005 种子 20 关的打包镜像（admin 不改目录：seq 封闭）。
library;

// ---------------------------------------------------------------- 打卡（§5.1）

/// GET /coins/checkin 的 data（服务端权威；nextReward 按 canCheckin 语义为「下一笔」）。
class CheckinView {
  const CheckinView({required this.streak, required this.canCheckin, required this.nextReward});
  final int streak;
  final bool canCheckin;
  final int nextReward;
}

/// 大厅打卡条文案（与 shared checkinBarText 字面量逐字一致）：
/// 已打卡 → 「今日已打卡 · 连击 N 天 · 明日 +R」；
/// 未打卡有连击 → 「连击 N 天 · 打卡 +R」；首日未打卡 → 「今日打卡 +R」。
String checkinBarText(CheckinView v) {
  if (!v.canCheckin) return '今日已打卡 · 连击 ${v.streak} 天 · 明日 +${v.nextReward}';
  if (v.streak <= 0) return '今日打卡 +${v.nextReward}';
  return '连击 ${v.streak} 天 · 打卡 +${v.nextReward}';
}

// ---------------------------------------------------------------- 闯关（§5.5）

/// game_campaign_level 行的客户端视图。
class CampaignLevel {
  const CampaignLevel({required this.seq, required this.chapter, required this.label});
  final int seq;
  final int chapter;
  final String label;
}

/// campaign.state evt data.levels 的元素（record：与 WS JSON 对位）。
typedef CampaignStateEntry = ({int seq, bool won, int? bestMoves});

enum CampaignLevelState { locked, available, cleared }

typedef CampaignItem = ({CampaignLevel level, CampaignLevelState state});
typedef CampaignGroup = ({int chapter, List<CampaignItem> items});

/// store 层的闯关缓存（campaign.state evt data 原样；null = 尚未收到/旧 jar）。
typedef CampaignSnapshot = ({int next, List<CampaignStateEntry> levels});

/// 关卡目录（V005 种子逐行对齐：label「第 N 关」带空格、章 5 关一组）。
final List<CampaignLevel> campaignLevels = List.unmodifiable([
  for (var i = 0; i < 20; i++) CampaignLevel(seq: i + 1, chapter: i ~/ 5 + 1, label: '第 ${i + 1} 关'),
]);

/// 关卡地图分组：章按首现顺序成组；三态与服务端严格解锁同口径——
/// won → cleared；seq == 最高通关+1 → available（输过也算，不惩罚可重打）；其余 locked。
List<CampaignGroup> campaignGroups(List<CampaignLevel> levels, List<CampaignStateEntry> states) {
  final wonSeq = {for (final s in states) if (s.won) s.seq};
  var highestWon = 0;
  for (final s in states) {
    if (s.won && s.seq > highestWon) highestWon = s.seq;
  }
  final groups = <CampaignGroup>[];
  for (final level in levels) {
    final state = wonSeq.contains(level.seq)
        ? CampaignLevelState.cleared
        : level.seq == highestWon + 1
            ? CampaignLevelState.available
            : CampaignLevelState.locked;
    if (groups.isNotEmpty && groups.last.chapter == level.chapter) {
      groups.last.items.add((level: level, state: state));
    } else {
      groups.add((chapter: level.chapter, items: [(level: level, state: state)]));
    }
  }
  return groups;
}
