// store 纯归约测试（Task 26）：喂 apps/client store.test.ts 同款 ServerMessage
// JSON（ws 事件映射后的旧形状），断言状态迁移。Dart store 是 client store.ts 直译。
import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/net/store.dart';

Map<String, dynamic> rulesJson() => {'boardSize': 10, 'planeCount': 1, 'turnSeconds': 20, 'hintAllowed': true};

Map<String, dynamic> tableJson({String roomCode = '123456', String phase = 'waiting', Object? lastResult}) => {
      'roomCode': roomCode,
      'kind': 'friend',
      'capacity': 2,
      'rules': rulesJson(),
      'rulesVersion': 0,
      'listed': false,
      'hostId': 'me',
      'phase': phase,
      'seats': [
        {'seat': 0, 'playerId': 'me', 'nickname': '我', 'ready': false, 'connected': true, 'bot': false},
        {'seat': 1, 'playerId': 'op', 'nickname': '他', 'ready': false, 'connected': true, 'bot': false},
      ],
      'lastResult': lastResult,
    };

Map<String, dynamic> resultJson(String winner) => {
      'reason': 'head',
      'botIds': <String>[],
      'ranking': [
        {'playerId': winner, 'rank': 1, 'eliminatedRound': null, 'hits': 3},
        {'playerId': winner == 'me' ? 'op' : 'me', 'rank': 2, 'eliminatedRound': null, 'hits': 1},
      ],
    };

Map<String, dynamic> duelGameJson({String phase = 'playing', String? turn = 'me', Object? youOverride}) => {
      'mode': 'duel',
      'phase': phase,
      'deadlineAt': 100,
      'turn': turn,
      'round': null,
      'you': {
        'planes': [
          {'row': 3, 'col': 3},
        ],
        'planesDestroyed': 0,
        'alive': true,
        'shots': <Object>[],
        'incoming': <Object>[],
        'submitted': false,
        'pendingShot': null,
        ...?youOverride as Map<String, dynamic>?,
      },
      'others': [
        {'playerId': 'op', 'connected': true, 'alive': true, 'planesDestroyed': 0, 'submitted': false},
      ],
    };

Map<String, dynamic> meleeGameJson() => {
      'mode': 'melee',
      'phase': 'playing',
      'deadlineAt': 100,
      'turn': null,
      'round': 1,
      'you': {
        'planes': [
          {'row': 3, 'col': 3},
        ],
        'planesDestroyed': 0,
        'alive': true,
        'shots': <Object>[],
        'incoming': <Object>[],
        'submitted': false,
        'pendingShot': null,
      },
      'others': [
        for (final id in ['a', 'b', 'c']) {'playerId': id, 'connected': true, 'alive': true, 'planesDestroyed': 0, 'submitted': false},
      ],
    };

GameStore withGame(Map<String, dynamic> game, {Map<String, dynamic>? table}) {
  final s = GameStore();
  s.apply({'type': 'ready', 'playerId': 'me', 'token': 't', 'nickname': '我'});
  s.apply({'type': 'state', 'table': table ?? tableJson(phase: 'inGame'), 'game': game});
  return s;
}

void main() {
  test('ready 记录 playerId 与昵称', () {
    final s = GameStore();
    s.apply({'type': 'ready', 'playerId': 'me', 'token': 't', 'nickname': '勇敢的海鸥'});
    expect(s.state.playerId, 'me');
    expect(s.state.nickname, '勇敢的海鸥');
  });

  test('tableState 替换 table；lastResult 内容变化才重置 resultDismissed', () {
    final s = GameStore();
    s.apply({'type': 'tableState', 'table': tableJson()});
    expect(s.state.table?.roomCode, '123456');
    s.apply({'type': 'tableState', 'table': tableJson(lastResult: resultJson('me'))});
    expect(s.state.resultDismissed, false);
    s.state.resultDismissed = true;
    // 内容相同的 lastResult（新对象）不重置
    s.apply({'type': 'tableState', 'table': tableJson(lastResult: resultJson('me'))});
    expect(s.state.resultDismissed, true);
    s.apply({'type': 'tableState', 'table': tableJson(lastResult: resultJson('op'))});
    expect(s.state.resultDismissed, false);
  });

  test('duel：shotResult 写 shots（targetId=对手）或 incoming，并更新 turn', () {
    final s = withGame(duelGameJson());
    s.apply({'type': 'shotResult', 'by': 'me', 'row': 1, 'col': 1, 'result': 'miss', 'planeId': 'p0', 'nextTurn': 'op'});
    expect(s.state.game!.you.shots, [
      {'targetId': 'op', 'row': 1, 'col': 1, 'result': 'miss', 'planeId': 'p0'},
    ]);
    expect(s.state.game!.you.incoming, isEmpty);
    expect(s.state.game!.turn, 'op');
    s.apply({'type': 'shotResult', 'by': 'op', 'row': 2, 'col': 2, 'result': 'body', 'planeId': 'p0', 'nextTurn': 'me'});
    expect(s.state.game!.you.incoming, [
      {'by': 'op', 'row': 2, 'col': 2, 'result': 'body', 'planeId': 'p0'},
    ]);
    expect(s.state.game!.turn, 'me');
  });

  test('planeDestroyed 累加被击落一方的 planesDestroyed', () {
    final s = withGame(duelGameJson());
    s.apply({'type': 'planeDestroyed', 'ownerId': 'op', 'planeId': 'p0'});
    expect(s.state.game!.others[0].planesDestroyed, 1);
    s.apply({'type': 'planeDestroyed', 'ownerId': 'me', 'planeId': 'p0'});
    expect(s.state.game!.you.planesDestroyed, 1);
  });

  test('melee：roundResult 追加与淘汰标记，清全部 submitted（含自己，评审 B1）', () {
    final s = withGame(meleeGameJson());
    s.apply({'type': 'submitted', 'playerId': 'a', 'round': 1});
    s.apply({'type': 'submitted', 'playerId': 'me', 'round': 1});
    s.apply({
      'type': 'roundResult',
      'round': 1,
      'shots': [
        {'targetId': 'a', 'row': 4, 'col': 4, 'result': 'body', 'planeId': 'p0'},
      ],
      'incoming': [
        {'by': 'a', 'row': 3, 'col': 3, 'result': 'miss', 'planeId': 'p0'},
      ],
      'destroyed': [
        {'playerId': 'a', 'planesDestroyed': 1},
      ],
      'eliminated': ['a'],
    });
    final g = s.state.game!;
    expect(g.you.shots, hasLength(1));
    expect(g.you.incoming, hasLength(1));
    expect(g.others.firstWhere((o) => o.playerId == 'a').planesDestroyed, 1);
    expect(g.others.firstWhere((o) => o.playerId == 'a').alive, false);
    expect(g.others.every((o) => !o.submitted), true);
    expect(g.you.submitted, false); // 第二轮还能开炮
    // 自己被淘汰
    s.apply({'type': 'roundResult', 'round': 2, 'shots': <Object>[], 'incoming': <Object>[], 'destroyed': <Object>[], 'eliminated': ['me']});
    expect(g.you.alive, false);
  });

  test('presence 同步 others 与 table.seats 的 connected', () {
    final s = withGame(meleeGameJson());
    s.apply({'type': 'presence', 'playerId': 'c', 'connected': false});
    expect(s.state.game!.others[2].connected, false);
    expect(s.state.game!.others[0].connected, true);
    final d = withGame(duelGameJson());
    d.apply({'type': 'presence', 'playerId': 'op', 'connected': false});
    expect(d.state.table!.seats[1]!.connected, false);
  });

  test('phaseChanged 更新 phase/deadlineAt/turn/round；不带 turn 时保留', () {
    final s = withGame(duelGameJson());
    s.apply({'type': 'phaseChanged', 'phase': 'paused', 'deadlineAt': null});
    expect(s.state.game!.phase, 'paused');
    expect(s.state.game!.deadlineAt, null);
    s.apply({'type': 'phaseChanged', 'phase': 'playing', 'deadlineAt': 5000, 'turn': 'op'});
    expect(s.state.game!.turn, 'op');
    final m = withGame(meleeGameJson());
    m.apply({'type': 'phaseChanged', 'phase': 'playing', 'deadlineAt': 777, 'round': 2});
    expect(m.state.game!.round, 2);
    expect(m.state.game!.turn, null);
  });

  test('state 整体替换 table 与 game；game=null 清空', () {
    final s = withGame(duelGameJson());
    s.apply({'type': 'shotResult', 'by': 'me', 'row': 1, 'col': 1, 'result': 'miss', 'planeId': 'p0', 'nextTurn': 'op'});
    s.apply({'type': 'state', 'table': tableJson(roomCode: '654321', phase: 'inGame'), 'game': duelGameJson(turn: 'op')});
    expect(s.state.table!.roomCode, '654321');
    expect(s.state.game!.you.shots, isEmpty);
    s.apply({'type': 'state', 'table': tableJson(), 'game': null});
    expect(s.state.game, null);
  });

  test('换牌桌（roomCode 不同）丢弃旧 game；同桌 tableState 保留', () {
    final s = withGame(duelGameJson());
    s.apply({'type': 'tableState', 'table': tableJson(roomCode: '999999')});
    expect(s.state.game, null);
    final s2 = withGame(duelGameJson());
    s2.apply({'type': 'tableState', 'table': tableJson(phase: 'waiting', lastResult: resultJson('me'))});
    expect(s2.state.game!.phase, 'playing'); // 同桌不换 game
  });

  test('queueStatus/queueTimeout：排队状态迁移', () {
    final s = GameStore();
    s.apply({'type': 'queueStatus', 'capacity': 3, 'preset': 'standard', 'waiting': 2, 'botFillAt': null, 'humansNeeded': 0});
    expect(s.state.queue!.waiting, 2);
    expect(s.state.queue!.ticket, null);
    s.apply({'type': 'queueStatus', 'capacity': 2, 'preset': 'standard', 'waiting': 1, 'botFillAt': 5000, 'humansNeeded': 1, 'ticket': 'standard'});
    expect(s.state.queue!.ticket, 'standard');
    s.apply({'type': 'queueTimeout'});
    expect(s.state.queue, null);
    expect(s.state.queueTimedOut, true);
    s.apply({'type': 'tableState', 'table': tableJson()});
    expect(s.state.queueTimedOut, false);
  });

  test('kicked：回大厅 + kicked + 提示，身份保留', () {
    final s = withGame(duelGameJson(phase: 'placing'), table: tableJson());
    s.apply({'type': 'kicked', 'roomCode': '123456'});
    expect(s.state.table, null);
    expect(s.state.game, null);
    expect(s.state.kicked, true);
    expect(s.state.error, 'room.kicked');
    expect(s.state.playerId, 'me');
  });

  test('playerOut 标死并清 submitted，重复投递幂等', () {
    final s = withGame(meleeGameJson());
    s.apply({'type': 'submitted', 'playerId': 'b', 'round': 1});
    s.apply({'type': 'playerOut', 'playerId': 'b', 'round': 1});
    final b = s.state.game!.others.firstWhere((o) => o.playerId == 'b');
    expect(b.alive, false);
    expect(b.submitted, false);
    s.apply({'type': 'playerOut', 'playerId': 'b', 'round': 1});
    expect(b.alive, false);
  });

  test('profile 镜像余额；rankChanged(scoring) 记 rankFlash；新一局清除', () {
    final s = GameStore();
    s.apply({
      'type': 'profile',
      'profile': {
        'nickname': '我',
        'rank': {'tier': 1, 'stars': 2, 'lossStreak': 0},
        'season': 1,
        'stats': {'wins': 5, 'losses': 2, 'totalHits': 40, 'bestTier': 1, 'bestStars': 2, 'streak': 2, 'scoringGames': 7},
        'recent': <Object>[],
        'coins': 50,
      },
    });
    expect(s.state.coins, 50);
    expect(s.state.profile!.stats.wins, 5);
    s.apply({'type': 'rankChanged', 'delta': 1, 'rank': {'tier': 1, 'stars': 3, 'lossStreak': 0}, 'reason': 'scoring'});
    expect(s.state.rankFlash!.delta, 1);
    s.apply({'type': 'tableState', 'table': tableJson(phase: 'inGame')});
    expect(s.state.rankFlash, null);
    // 档案跨桌保留
    expect(s.state.profile!.stats.wins, 5);
  });

  test('coins 快照 + coinsChanged 同步余额与账本；按 reason 记 flash', () {
    final s = GameStore();
    final daily = {'day': '2026-11-20', 'loginDone': true, 'gameGrants': 1, 'ticketPlays': 0, 'adGrants': 0, 'netGain': 55};
    s.apply({'type': 'coins', 'balance': 55, 'ledger': [
      {'id': 'game:g1', 'at': 1, 'delta': 5, 'reason': 'game'},
    ], 'daily': daily});
    expect(s.state.coins, 55);
    expect(s.state.coinLedger!.entries, hasLength(1));
    s.apply({'type': 'coinsChanged', 'delta': -50, 'reason': 'ticket-fee', 'balance': 5});
    expect(s.state.coins, 5);
    expect(s.state.coinLedger!.balance, 5); // 账本页开着：同步（评审 #7）
    expect(s.state.coinFlash, (delta: -50, reason: 'ticket-fee'));
    // login/ad 不记 flash
    s.apply({'type': 'coinsChanged', 'delta': 50, 'reason': 'login', 'balance': 55});
    expect(s.state.coinFlash, (delta: -50, reason: 'ticket-fee'));
    // 未拉过账本不凭空创建
    final s2 = GameStore();
    s2.apply({'type': 'coinsChanged', 'delta': 50, 'reason': 'login', 'balance': 50});
    expect(s2.state.coinLedger, null);
  });

  test('roomClosed 标记；进新牌桌清除；resetToLobby 保留身份/档案/金币', () {
    final s = withGame(duelGameJson());
    s.apply({'type': 'coins', 'balance': 120, 'ledger': <Object>[], 'daily': {'day': '2026-11-20', 'loginDone': false, 'gameGrants': 0, 'ticketPlays': 0, 'adGrants': 0, 'netGain': 0}});
    s.apply({'type': 'roomClosed'});
    expect(s.state.roomClosed, true);
    s.resetToLobby();
    expect(s.state.table, null);
    expect(s.state.game, null);
    expect(s.state.coins, 120);
    expect(s.state.playerId, 'me');
    expect(s.state.nickname, '我');
    s.apply({'type': 'tableState', 'table': tableJson()});
    expect(s.state.roomClosed, false);
  });

  test('错误 → 词条 key（i18n 2026-12-04，与 H5/mini store 同口径）', () {
    final s = GameStore();
    s.apply({'type': 'error', 'code': 'ROOM_FULL', 'message': ''});
    expect(s.state.error, 'err.ROOM_FULL');
    s.apply({'type': 'error', 'code': 'SOMETHING_ELSE', 'message': ''});
    expect(s.state.error, 'err.SOMETHING_ELSE');
    final d = withGame(duelGameJson());
    d.apply({'type': 'error', 'code': 'NOT_YOUR_TURN', 'message': ''});
    expect(d.state.error, 'err.NOT_YOUR_TURN');
    final m = withGame(meleeGameJson());
    m.apply({'type': 'error', 'code': 'NOT_YOUR_TURN', 'message': ''});
    expect(m.state.error, 'err.NOT_YOUR_TURN_MELEE');
    // QUOTA_EXCEEDED 一码两用 → 中性词条；旧别名 → 细分词条
    s.apply({'type': 'error', 'code': 'QUOTA_EXCEEDED', 'message': ''});
    expect(s.state.error, 'err.QUOTA_EXCEEDED');
    s.apply({'type': 'error', 'code': 'DAILY_TICKET_LIMIT', 'message': ''});
    expect(s.state.error, 'err.QUOTA_EXCEEDED_TICKET');
    s.apply({'type': 'error', 'code': 'AD_LIMIT', 'message': ''});
    expect(s.state.error, 'err.QUOTA_EXCEEDED_AD');
    s.apply({'type': 'error', 'code': 'NOT_ENOUGH_COINS', 'message': ''});
    expect(s.state.error, 'err.BALANCE_LOW');
  });

  test('gameOver 收尾对局视图（phase=finished、清 deadline）', () {
    final s = withGame(duelGameJson());
    s.apply({'type': 'gameOver', 'result': resultJson('me')});
    expect(s.state.game!.phase, 'finished');
    expect(s.state.game!.deadlineAt, null);
  });

  test('campaignState 缓存进度快照（ops plan Task 12）', () {
    final s = GameStore();
    expect(s.state.campaign, null);
    s.apply({
      'type': 'campaignState',
      'levels': [
        {'seq': 1, 'won': true, 'bestMoves': 9},
        {'seq': 2, 'won': false, 'bestMoves': null},
      ],
      'next': 3,
    });
    expect(s.state.campaign!.next, 3);
    expect(s.state.campaign!.levels.length, 2);
    expect(s.state.campaign!.levels.first.seq, 1);
    expect(s.state.campaign!.levels.first.won, true);
    // 与 client/mini store 逐字一致：闯关快照随牌桌复位清空（闯关页每次打开重发 campaign.state）
    s.apply({'type': 'tableState', 'table': tableJson()});
    s.resetToLobby();
    expect(s.state.campaign, null);
  });
}
