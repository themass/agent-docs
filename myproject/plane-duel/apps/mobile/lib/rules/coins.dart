/// 金币账本（packages/shared/src/coins.ts 直译）：纯函数与常量。
///
/// 三条铁律（§18.4 法规红线）：
/// 1. 金币只在 玩家 ↔ 系统 之间流动，永不在玩家之间转移；
/// 2. 门票归系统回收，奖励是固定额，与对手付了多少无关；
/// 3. 每日净增封顶——金币产出受控，不能无限刷。
library;

class CoinEntry {
  const CoinEntry({required this.id, required this.at, required this.delta, required this.reason});
  final String id;
  final DateTime at;
  final int delta;
  final String reason;
}

class CoinsState {
  const CoinsState({required this.balance, required this.ledger});
  final int balance;
  final List<CoinEntry> ledger;
}

/// 当日计数器；day 翻转时整体换新（旧值作废）。
class DailyState {
  const DailyState({
    required this.day,
    required this.loginDone,
    required this.gameGrants,
    required this.ticketPlays,
    required this.adGrants,
    required this.netGain,
  });
  final String day;
  final bool loginDone;
  final int gameGrants;
  final int ticketPlays;
  final int adGrants;
  final int netGain;

  DailyState copyWith({bool? loginDone, int? gameGrants, int? ticketPlays, int? adGrants, int? netGain}) => DailyState(
        day: day,
        loginDone: loginDone ?? this.loginDone,
        gameGrants: gameGrants ?? this.gameGrants,
        ticketPlays: ticketPlays ?? this.ticketPlays,
        adGrants: adGrants ?? this.adGrants,
        netGain: netGain ?? this.netGain,
      );

  Map<String, Object?> toJson() => {
        'day': day,
        'loginDone': loginDone,
        'gameGrants': gameGrants,
        'ticketPlays': ticketPlays,
        'adGrants': adGrants,
        'netGain': netGain,
      };

  @override
  bool operator ==(Object other) =>
      other is DailyState &&
      other.day == day &&
      other.loginDone == loginDone &&
      other.gameGrants == gameGrants &&
      other.ticketPlays == ticketPlays &&
      other.adGrants == adGrants &&
      other.netGain == netGain;
  @override
  int get hashCode => Object.hash(day, loginDone, gameGrants, ticketPlays, adGrants, netGain);
}

// ---------------------------------------------------------------- 常量（§廿二.2，对 COIN 常量表）

const int coinLoginGrant = 50;
const int coinGameGrant = 5;
const int coinDailyGameMax = 20;
const int coinDailyTicketMax = 20;
const int coinNetGainMax = 500; // 每日净增封顶（支出为负数，会把净值拉回来）
const int coinAdGrant = 30;
const int coinAdDailyMax = 5;
const int coinLedgerMax = 100; // 明细保留条数；更早的折进 balance

/// 不受净增上限约束的 reason：退款是还回自己的钱；赛季发币 4 周一次，不是可刷产出；
/// 闯关奖励每关只付一次（campaign:{uid}:{seq}），与 season-grant 同理（ops spec §5.5）
const Set<String> _netExempt = {'ticket-refund', 'season-grant', 'campaign'};

/// 打卡奖励表（ops spec §5.1）：第 7 天封顶，之后回 day1（服务端按 streak 取模）。
/// 打卡入净增封顶（与 game 同类，不进 _netExempt）。
const List<int> checkinRewards = [20, 30, 40, 50, 60, 80, 120];

// ---------------------------------------------------------------- 纯函数

/// 本地日（00:00 翻转）的日期键（与 TS dayKey 同格式：月/日不补零）。
String dayKey(DateTime now) => '${now.year}-${now.month}-${now.day}';

DailyState initialDaily(DateTime now) => DailyState(
      day: dayKey(now),
      loginDone: false,
      gameGrants: 0,
      ticketPlays: 0,
      adGrants: 0,
      netGain: 0,
    );

/// 跨日自动翻转（纯函数，返回同对象或新对象）。
DailyState rollDaily(DailyState daily, DateTime now) => daily.day == dayKey(now) ? daily : initialDaily(now);

class CoinOp {
  const CoinOp({required this.reason, required this.id, required this.at, required this.delta});
  final String reason; // 'login'|'game'|'ticket-fee'|'ticket-win'|'ticket-refund'|'ad'|'season-grant'|'checkin'|'campaign'
  final String id; // 幂等键：reason:ref；同 id 重复调用是 no-op
  final DateTime at;
  final int delta; // 期望变动：收入正、支出负
}

class CoinResult {
  const CoinResult({
    required this.coins,
    required this.daily,
    required this.applied,
    required this.capped,
    required this.insufficient,
  });
  final CoinsState coins;
  final DailyState daily;
  final int applied; // 实际入账（0 = 被幂等吞掉或被上限截成 0）
  final bool capped; // 有金额被净增上限截掉
  final bool insufficient; // 余额不足以支出（调用方应拒绝本次操作）
}

/// 一笔账（§廿二.1/§廿二.2）：幂等 → 日计数 → 净增封顶 → 余额/明细更新。
/// 支出（delta < 0）不受净增上限，但余额不足时整体拒绝（insufficient）。
CoinResult applyCoin(CoinsState coins, DailyState daily, CoinOp op) {
  final d0 = rollDaily(daily, op.at);
  if (coins.ledger.any((e) => e.id == op.id)) {
    return CoinResult(coins: coins, daily: d0, applied: 0, capped: false, insufficient: false);
  }

  if (op.delta < 0 && coins.balance + op.delta < 0) {
    return CoinResult(coins: coins, daily: d0, applied: 0, capped: false, insufficient: true);
  }

  var delta = op.delta;
  var capped = false;
  if (delta > 0 && !_netExempt.contains(op.reason)) {
    // 分 reason 日限（评审 #3）：完成对局 20 局/日——只进 daily 计数不检查等于没限
    if (op.reason == 'game' && d0.gameGrants >= coinDailyGameMax) {
      return CoinResult(coins: coins, daily: d0, applied: 0, capped: true, insufficient: false);
    }
    final room = coinNetGainMax - d0.netGain;
    if (room <= 0) return CoinResult(coins: coins, daily: d0, applied: 0, capped: true, insufficient: false);
    if (delta > room) {
      delta = room;
      capped = true;
    }
  }

  final entry = CoinEntry(id: op.id, at: op.at, delta: delta, reason: op.reason);
  final ledger = [entry, ...coins.ledger];
  if (ledger.length > coinLedgerMax) ledger.removeRange(coinLedgerMax, ledger.length);

  var nextDaily = DailyState(
    day: d0.day,
    loginDone: d0.loginDone,
    gameGrants: op.reason == 'game' ? d0.gameGrants + 1 : d0.gameGrants,
    ticketPlays: d0.ticketPlays,
    adGrants: op.reason == 'ad' ? d0.adGrants + 1 : d0.adGrants,
    netGain: _netExempt.contains(op.reason) ? d0.netGain : d0.netGain + delta,
  );
  if (op.reason == 'login') nextDaily = nextDaily.copyWith(loginDone: true);

  return CoinResult(
    coins: CoinsState(balance: coins.balance + delta, ledger: ledger),
    daily: nextDaily,
    applied: delta,
    capped: capped,
    insufficient: false,
  );
}

/// 门票消耗计数在真正开局时走这里（不是 applyCoin 的账目，是配额）。
bool canPlayTicket(DailyState daily) => daily.ticketPlays < coinDailyTicketMax;

DailyState bumpTicketPlays(DailyState daily, DateTime now) {
  final d0 = rollDaily(daily, now);
  return d0.copyWith(ticketPlays: d0.ticketPlays + 1);
}

/// 赛季段位奖励：(tier+1)×50，元帅 400（§廿二.5）。
int seasonGrant(int tier) => (tier + 1) * 50;
