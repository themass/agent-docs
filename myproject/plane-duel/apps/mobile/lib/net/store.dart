/// 响应式状态仓库（packages/client/src/net/store.ts 直译）。
/// apply 是纯归约：消息进、状态改，不碰网络，因此可以单测。
/// 输入是 ws 事件映射后的旧形状 ServerMessage（Map），与 H5 共用 fixture。
library;

import 'package:flutter/foundation.dart';

import '../rules/campaign.dart';
import '../rules/types.dart';

class SeatView {
  SeatView({required this.seat, required this.playerId, required this.nickname, required this.ready, required this.connected, required this.bot});
  final int seat;
  final String playerId;
  final String nickname;
  bool ready;
  bool connected;
  final bool bot;

  static SeatView fromJson(Map<String, dynamic> j) => SeatView(
        seat: j['seat'] as int,
        playerId: j['playerId'] as String,
        nickname: j['nickname'] as String,
        ready: j['ready'] as bool,
        connected: j['connected'] as bool,
        bot: j['bot'] as bool,
      );
}

class TableView {
  TableView({
    required this.roomCode,
    required this.kind,
    required this.capacity,
    required this.rules,
    required this.rulesVersion,
    required this.listed,
    required this.hostId,
    required this.phase,
    required this.seats,
    required this.lastResult,
  });
  final String roomCode;
  final String kind;
  final int capacity;
  final Map<String, dynamic> rules;
  final int rulesVersion;
  final bool listed;
  final String? hostId;
  final String phase; // 'waiting' | 'inGame'
  final List<SeatView?> seats;
  final Map<String, dynamic>? lastResult; // TableResult（rank/reason/botIds），原样存

  static TableView fromJson(Map<String, dynamic> j) => TableView(
        roomCode: j['roomCode'] as String,
        kind: j['kind'] as String,
        capacity: j['capacity'] as int,
        rules: (j['rules'] as Map).cast<String, dynamic>(),
        rulesVersion: j['rulesVersion'] as int,
        listed: j['listed'] as bool,
        hostId: j['hostId'] as String?,
        phase: j['phase'] as String,
        seats: [for (final s in (j['seats'] as List)) s == null ? null : SeatView.fromJson((s as Map).cast<String, dynamic>())],
        lastResult: j['lastResult'] == null ? null : (j['lastResult'] as Map).cast<String, dynamic>(),
      );
}

class OtherPlayerView {
  OtherPlayerView({required this.playerId, required this.connected, required this.alive, required this.planesDestroyed, required this.submitted});
  final String playerId;
  bool connected;
  bool alive;
  int planesDestroyed;
  bool submitted;

  static OtherPlayerView fromJson(Map<String, dynamic> j) => OtherPlayerView(
        playerId: j['playerId'] as String,
        connected: j['connected'] as bool,
        alive: j['alive'] as bool,
        planesDestroyed: j['planesDestroyed'] as int,
        submitted: j['submitted'] as bool,
      );
}

class YouView {
  YouView({
    required this.planes,
    required this.planesDestroyed,
    required this.alive,
    required this.shots,
    required this.incoming,
    required this.submitted,
    required this.pendingShot,
  });
  final List<Map<String, dynamic>> planes;
  int planesDestroyed;
  bool alive;
  final List<Map<String, dynamic>> shots; // TargetShot
  final List<Map<String, dynamic>> incoming; // IncomingShot
  bool submitted;
  Cell? pendingShot;

  static YouView fromJson(Map<String, dynamic> j) => YouView(
        planes: [for (final p in (j['planes'] as List)) (p as Map).cast<String, dynamic>()],
        planesDestroyed: j['planesDestroyed'] as int,
        alive: j['alive'] as bool,
        shots: [for (final s in (j['shots'] as List)) (s as Map).cast<String, dynamic>()],
        incoming: [for (final s in (j['incoming'] as List)) (s as Map).cast<String, dynamic>()],
        submitted: j['submitted'] as bool,
        pendingShot: j['pendingShot'] == null ? null : Cell(row: (j['pendingShot']['row']) as int, col: (j['pendingShot']['col']) as int),
      );
}

class GameView {
  GameView({required this.mode, required this.phase, required this.deadlineAt, required this.turn, required this.round, required this.you, required this.others});
  final String mode; // 'duel' | 'melee'
  String phase; // 'placing' | 'playing' | 'paused' | 'finished'
  int? deadlineAt;
  String? turn;
  int? round;
  final YouView you;
  final List<OtherPlayerView> others;

  static GameView fromJson(Map<String, dynamic> j) => GameView(
        mode: j['mode'] as String,
        phase: j['phase'] as String,
        deadlineAt: (j['deadlineAt'] as num?)?.toInt(),
        turn: j['turn'] as String?,
        round: (j['round'] as num?)?.toInt(),
        you: YouView.fromJson((j['you'] as Map).cast<String, dynamic>()),
        others: [for (final o in (j['others'] as List)) OtherPlayerView.fromJson((o as Map).cast<String, dynamic>())],
      );
}

class RankSummary {
  const RankSummary({required this.tier, required this.stars, required this.lossStreak});
  final int tier;
  final int stars;
  final int lossStreak;

  static RankSummary fromJson(Map<String, dynamic> j) => RankSummary(
        tier: j['tier'] as int,
        stars: j['stars'] as int,
        lossStreak: j['lossStreak'] as int,
      );
}

class ProfileStats {
  ProfileStats({required this.wins, required this.losses, required this.totalHits, required this.bestTier, required this.bestStars, required this.streak, required this.scoringGames});
  final int wins;
  final int losses;
  final int totalHits;
  final int bestTier;
  final int bestStars;
  final int streak;
  final int scoringGames;

  static ProfileStats fromJson(Map<String, dynamic> j) => ProfileStats(
        wins: j['wins'] as int,
        losses: j['losses'] as int,
        totalHits: j['totalHits'] as int,
        bestTier: j['bestTier'] as int,
        bestStars: j['bestStars'] as int,
        streak: j['streak'] as int,
        scoringGames: j['scoringGames'] as int,
      );
}

class ProfileView {
  ProfileView({required this.nickname, required this.rank, required this.season, required this.stats, required this.recent, required this.coins});
  final String nickname;
  final RankSummary rank;
  final int season;
  final ProfileStats stats;
  final List<Map<String, dynamic>> recent; // GameSummary
  final int coins;

  static ProfileView fromJson(Map<String, dynamic> j) => ProfileView(
        nickname: j['nickname'] as String,
        rank: RankSummary.fromJson((j['rank'] as Map).cast<String, dynamic>()),
        season: j['season'] as int,
        stats: ProfileStats.fromJson((j['stats'] as Map).cast<String, dynamic>()),
        recent: [for (final r in (j['recent'] as List)) (r as Map).cast<String, dynamic>()],
        coins: j['coins'] as int,
      );
}

class QueueState {
  QueueState({required this.capacity, required this.preset, required this.waiting, required this.botFillAt, required this.humansNeeded, this.ticket});
  final int capacity;
  final String preset;
  final int waiting;
  final int? botFillAt;
  final int humansNeeded;
  final String? ticket;
}

class CoinLedger {
  CoinLedger({required this.balance, required this.entries, required this.daily, required this.at});
  int balance;
  final List<Map<String, dynamic>> entries; // CoinEntry
  final Map<String, dynamic>? daily; // 当日配额（WS 不下发时为 null）
  final int at;
}

class GameState {
  String? playerId;
  String nickname = '';
  TableView? table;
  GameView? game;
  QueueState? queue;
  bool queueTimedOut = false;
  ({int capacity, List<Map<String, dynamic>> entries})? roomList;
  bool kicked = false;
  bool resultDismissed = false;
  bool roomClosed = false;
  String? error;
  ProfileView? profile;
  ({int season, List<Map<String, dynamic>> entries, int at})? rankList;
  ({int delta, int tier, int stars})? rankFlash;
  int coins = 0;
  CoinLedger? coinLedger;
  ({int delta, String reason})? coinFlash;
  /// 闯关进度缓存（campaign.state）；null = 尚未收到（旧 jar 永远 null）
  CampaignSnapshot? campaign;

  void reset() {
    playerId = null;
    nickname = '';
    table = null;
    game = null;
    queue = null;
    queueTimedOut = false;
    roomList = null;
    kicked = false;
    resultDismissed = false;
    roomClosed = false;
    error = null;
    profile = null;
    rankList = null;
    rankFlash = null;
    coins = 0;
    coinLedger = null;
    coinFlash = null;
    campaign = null; // 闯关页每次打开重发 campaign.state，缓存不跨牌桌存活
  }
}

const Map<String, String> _errorText = {
  'ROOM_NOT_FOUND': '房间不存在',
  'ROOM_FULL': '房间已满',
  'REPEAT_SHOT': '这一格已经打过了',
  'INVALID_PLACEMENT': '飞机必须完整放在棋盘内',
  'PAUSED': '对手掉线中，请稍候',
  'ALREADY_IN_ROOM': '对局进行中，不能再开新局',
  'BAD_TOKEN': '身份校验失败，请刷新页面',
  'NOT_HOST': '只有房主可以修改规则',
  'ROOM_IN_GAME': '对局进行中',
  'NOT_IN_QUEUE': '你不在排队中',
  'BAD_RULES': '规则不合法',
  'OUT_OF_RANGE': '超出棋盘范围',
  'WRONG_PHASE': '现在不能这样操作',
  'NOT_IN_ROOM': '你不在房间中',
  'TARGET_NOT_FOUND': '该玩家不在房间中',
  'TARGET_READY': '对方已准备，不能移出',
  'BANNED': '你已被移出该房间，不能再加入',
  'STALE_RULES': '房主刚修改了规则，请确认后再准备',
  'NOT_ENOUGH_COINS': '金币不足，先打一局攒点吧',
  'DAILY_TICKET_LIMIT': '今天门票局次数已用完',
  'AD_LIMIT': '今天的广告奖励次数已用完',
};

class GameStore extends ChangeNotifier {
  final GameState state = GameState();

  String _errorTextFor(String code) {
    if (code == 'NOT_YOUR_TURN') return state.game?.mode == 'melee' ? '本轮你已开过炮' : '还没轮到你';
    return _errorText[code] ?? '操作失败';
  }

  /// 内容相同的 lastResult（每次解析出的都是新对象）不算变化。
  static String _resultKey(TableView? t) => jsonEncodeText(t?.lastResult);

  static String jsonEncodeText(Object? v) => v == null ? 'null' : v.toString();

  void apply(Map<String, dynamic> m) {
    switch (m['type'] as String) {
      case 'ready':
        state.playerId = m['playerId'] as String;
        state.nickname = m['nickname'] as String;
        return;
      case 'tableState':
        final table = TableView.fromJson((m['table'] as Map).cast<String, dynamic>());
        final prev = state.table;
        if (_resultKey(prev) != _resultKey(table)) state.resultDismissed = false;
        if (prev != null && prev.roomCode != table.roomCode) state.game = null;
        if (table.phase == 'inGame') {
          state.rankFlash = null;
          state.coinFlash = null;
        }
        state.table = table;
        state.queue = null;
        state.queueTimedOut = false;
        state.roomClosed = false;
        state.kicked = false;
        return;
      case 'state':
        final table = TableView.fromJson((m['table'] as Map).cast<String, dynamic>());
        if (_resultKey(state.table) != _resultKey(table)) state.resultDismissed = false;
        state.table = table;
        state.game = m['game'] == null ? null : GameView.fromJson((m['game'] as Map).cast<String, dynamic>());
        state.queue = null;
        state.queueTimedOut = false;
        state.roomClosed = false;
        state.kicked = false;
        return;
      case 'queueStatus':
        state.queue = QueueState(
          capacity: m['capacity'] as int,
          preset: m['preset'] as String,
          waiting: m['waiting'] as int,
          botFillAt: (m['botFillAt'] as num?)?.toInt(),
          humansNeeded: m['humansNeeded'] as int,
          ticket: m['ticket'] as String?, // v4 服务端不带；新服务端只在客户端指定门票档时回显
        );
        state.queueTimedOut = false;
        return;
      case 'queueTimeout':
        state.queue = null;
        state.queueTimedOut = true;
        return;
      case 'roomList':
        state.roomList = (capacity: m['capacity'] as int, entries: [for (final e in (m['entries'] as List)) (e as Map).cast<String, dynamic>()]);
        return;
      case 'kicked':
        // 服务端已释放座位：本地回大厅，并留下"被移出"的提示
        resetToLobby();
        state.kicked = true;
        state.error = '你已被房主移出房间';
        return;
      case 'playerOut':
        final g = state.game;
        if (g == null) return;
        for (final o in g.others) {
          if (o.playerId == m['playerId']) {
            o.alive = false;
            o.submitted = false;
          }
        }
        return;
      case 'phaseChanged':
        final g = state.game;
        if (g == null) return;
        g.phase = m['phase'] as String;
        g.deadlineAt = (m['deadlineAt'] as num?)?.toInt();
        if (m['turn'] != null) g.turn = m['turn'] as String;
        if (m['round'] != null) g.round = (m['round'] as num).toInt();
        return;
      case 'planeAccepted':
        if (state.game != null) {
          state.game!.you.planes
            ..clear()
            ..addAll([for (final p in (m['planes'] as List)) (p as Map).cast<String, dynamic>()]);
        }
        return;
      case 'shotResult':
        final g = state.game;
        if (g == null) return;
        if (m['by'] == state.playerId) {
          final targetId = g.others.isNotEmpty ? g.others[0].playerId : null;
          if (targetId != null) {
            g.you.shots.add({'targetId': targetId, 'row': m['row'], 'col': m['col'], 'result': m['result'], 'planeId': m['planeId']});
          }
        } else {
          g.you.incoming.add({'by': m['by'], 'row': m['row'], 'col': m['col'], 'result': m['result'], 'planeId': m['planeId']});
        }
        g.turn = m['nextTurn'] as String;
        return;
      case 'planeDestroyed':
        final g = state.game;
        if (g == null) return;
        if (m['ownerId'] == state.playerId) {
          g.you.planesDestroyed += 1;
        } else {
          for (final o in g.others) {
            if (o.playerId == m['ownerId']) o.planesDestroyed += 1;
          }
        }
        return;
      case 'submitted':
        // 服务端把"谁提交了"广播给全桌，包括自己——自己的那条写进 you，
        // "已开炮"状态不依赖本地乐观标记（M1）。
        if (state.game != null) {
          if (m['playerId'] == state.playerId) state.game!.you.submitted = true;
          for (final o in state.game!.others) {
            if (o.playerId == m['playerId']) o.submitted = true;
          }
        }
        return;
      case 'roundResult':
        final g = state.game;
        if (g == null) return;
        g.you.shots.addAll([for (final s in (m['shots'] as List)) (s as Map).cast<String, dynamic>()]);
        g.you.incoming.addAll([for (final s in (m['incoming'] as List)) (s as Map).cast<String, dynamic>()]);
        for (final d in (m['destroyed'] as List).cast<Map<String, dynamic>>()) {
          if (d['playerId'] == state.playerId) {
            g.you.planesDestroyed = d['planesDestroyed'] as int;
          } else {
            for (final o in g.others) {
              if (o.playerId == d['playerId']) o.planesDestroyed = d['planesDestroyed'] as int;
            }
          }
        }
        for (final id in (m['eliminated'] as List).cast<String>()) {
          if (id == state.playerId) {
            g.you.alive = false;
          } else {
            for (final o in g.others) {
              if (o.playerId == id) o.alive = false;
            }
          }
        }
        for (final o in g.others) {
          o.submitted = false;
        }
        // 整轮结算 = 新一轮开始：本人的"已开炮"同样清零（评审 B1）
        g.you.submitted = false;
        return;
      case 'presence':
        for (final o in state.game?.others ?? <OtherPlayerView>[]) {
          if (o.playerId == m['playerId']) o.connected = m['connected'] as bool;
        }
        for (final seat in state.table?.seats ?? <SeatView?>[]) {
          if (seat != null && seat.playerId == m['playerId']) seat.connected = m['connected'] as bool;
        }
        return;
      case 'gameOver':
        // 排名随后由 tableState.lastResult 带来；这里只收尾对局视图
        if (state.game != null) {
          state.game!.phase = 'finished';
          state.game!.deadlineAt = null;
        }
        return;
      case 'roomClosed':
        state.roomClosed = true;
        return;
      case 'profile':
        state.profile = ProfileView.fromJson((m['profile'] as Map).cast<String, dynamic>());
        state.coins = state.profile!.coins; // 档案是余额的权威来源
        return;
      case 'rankChanged':
        if (m['reason'] == 'scoring') {
          final rank = (m['rank'] as Map).cast<String, dynamic>();
          state.rankFlash = (delta: m['delta'] as int, tier: rank['tier'] as int, stars: rank['stars'] as int);
        } else {
          state.rankFlash = null; // 赛季重置：提示后不常驻
        }
        return;
      case 'rankList':
        state.rankList = (
          season: m['season'] as int,
          entries: [for (final e in (m['entries'] as List)) (e as Map).cast<String, dynamic>()],
          at: DateTime.now().millisecondsSinceEpoch,
        );
        return;
      case 'coins':
        state.coins = m['balance'] as int;
        state.coinLedger = CoinLedger(
          balance: m['balance'] as int,
          entries: [for (final e in (m['ledger'] as List)) (e as Map).cast<String, dynamic>()],
          daily: m['daily'] == null ? null : (m['daily'] as Map).cast<String, dynamic>(),
          at: DateTime.now().millisecondsSinceEpoch,
        );
        return;
      case 'coinsChanged':
        state.coins = m['balance'] as int;
        // 账本页开着时同步余额，页头与金币条不互相矛盾（评审 #7）
        if (state.coinLedger != null) state.coinLedger!.balance = m['balance'] as int;
        final reason = m['reason'] as String;
        if (reason == 'ticket-win' || reason == 'game' || reason == 'ticket-fee' || reason == 'ticket-refund') {
          state.coinFlash = (delta: m['delta'] as int, reason: reason);
        }
        return;
      case 'error':
        state.error = _errorTextFor(m['code'] as String);
        return;
      case 'campaignState':
        state.campaign = (
          next: m['next'] as int,
          levels: [
            for (final e in (m['levels'] as List).cast<Map<String, dynamic>>())
              (
                seq: e['seq'] as int,
                won: e['won'] as bool,
                bestMoves: (e['bestMoves'] as num?)?.toInt(),
              ),
          ],
        );
        return;
    }
  }

  /// 离开等待中的牌桌时服务端不回消息，客户端自行复位。
  void resetToLobby() {
    // P3/P4：档案、榜单与金币跟着玩家走，不随牌桌复位（否则回大厅卡片瞬间空白）
    final playerId = state.playerId;
    final nickname = state.nickname;
    final profile = state.profile;
    final rankList = state.rankList;
    final coins = state.coins;
    final coinLedger = state.coinLedger;
    state.reset();
    state.playerId = playerId;
    state.nickname = nickname;
    state.profile = profile;
    state.rankList = rankList;
    state.coins = coins;
    state.coinLedger = coinLedger;
  }

  /// 关闭结算页，回到等候室
  void dismissResult() => state.resultDismissed = true;
}
