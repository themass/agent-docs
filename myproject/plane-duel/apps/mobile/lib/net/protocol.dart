/// v1 信封事件 → 旧 ServerMessage 形状（apps/client/src/net/socket.ts fromEvt 直译）。
/// store 只认旧形状，映射集中在这里，视图层零改动。
library;

/// auth 是每次连接的闭包状态：ready 只在该连接首见 profile.now 时合成一次。
class AuthFlag {
  bool authed = false;
}

String mapErrorCode(String code, String message) {
  // protocol.md 的有意收敛：旧码表里没有的按语义映射回旧词表，视图文案不用改
  if (code == 'UNKNOWN_CMD') return 'UNKNOWN_TYPE';
  if (code == 'BALANCE_LOW') return 'NOT_ENOUGH_COINS';
  if (code == 'QUOTA_EXCEEDED') return message.contains('广告') ? 'AD_LIMIT' : 'DAILY_TICKET_LIMIT';
  return code;
}

/// 一条事件可能展开成多条消息（profile.now → ready+profile）。
List<Map<String, dynamic>> fromEvt(String evt, Map<String, dynamic> d, AuthFlag auth) {
  switch (evt) {
    case 'profile.now':
      final out = <Map<String, dynamic>>[];
      final playerId = (d['userId'] ?? '').toString();
      if (!auth.authed && playerId.isNotEmpty) {
        // Java 没有 ready：首见档案即"认证完成"，合成一条喂 store（playerId=平台 userId）
        auth.authed = true;
        out.add({'type': 'ready', 'playerId': playerId, 'token': '', 'nickname': d['nickname'] ?? ''});
      }
      final rank = (d['rank'] as Map?)?.cast<String, dynamic>() ?? {'tier': 0, 'stars': 0, 'lossStreak': 0};
      out.add({
        'type': 'profile',
        'profile': {
          'nickname': d['nickname'] ?? '',
          'rank': {'tier': rank['tier'] ?? 0, 'stars': rank['stars'] ?? 0, 'lossStreak': rank['lossStreak'] ?? 0},
          'season': d['season'] ?? 0,
          'stats': {
            'wins': rank['wins'] ?? 0,
            'losses': rank['losses'] ?? 0,
            'totalHits': rank['totalHits'] ?? 0,
            'bestTier': rank['bestTier'] ?? 0,
            'bestStars': rank['bestStars'] ?? 0,
            'streak': rank['streak'] ?? 0,
            'scoringGames': rank['scoringGames'] ?? 0,
          },
          // WS 的 profile.now 不带 recent（对局历史走 HTTP /matches/recent），视图按空列表渲染
          'recent': <Object>[],
          'coins': ((d['coins'] as Map?)?['balance']) ?? 0,
        },
      });
      return out;
    case 'table.state':
      // 私有开局快照是 {table, game} 包装（HubOutbound.snapshotNode），其余为裸 TableView
      if (d['table'] != null) {
        return [
          {'type': 'state', 'table': d['table'], 'game': d['game']}
        ];
      }
      return [
        {'type': 'tableState', 'table': d}
      ];
    case 'table.kicked':
      return [
        {'type': 'kicked', 'roomCode': d['roomCode']}
      ];
    case 'table.closed':
      return [
        {'type': 'roomClosed'}
      ];
    case 'queue.status':
      // data 字段名与旧 queueStatus 逐字对齐（GameHub queueStatusNode），整包透传
      return [
        {'type': 'queueStatus', ...d}
      ];
    case 'queue.timeout':
      return [
        {'type': 'queueTimeout'}
      ];
    case 'room.list':
      return [
        {'type': 'roomList', 'capacity': d['capacity'], 'entries': d['entries'] ?? <Object>[]}
      ];
    case 'phase.changed':
      return [
        {'type': 'phaseChanged', 'phase': d['phase'], 'deadlineAt': d['deadlineAt'], 'turn': d['turn'], 'round': d['round']}
      ];
    case 'game.planeAccepted':
      return [
        {'type': 'planeAccepted', 'planes': d['planes'] ?? <Object>[]}
      ];
    case 'game.shot':
      return [
        {'type': 'shotResult', 'by': d['by'], 'row': d['row'], 'col': d['col'], 'result': d['result'], 'planeId': d['planeId'], 'nextTurn': d['nextTurn']}
      ];
    case 'game.destroyed':
      return [
        {'type': 'planeDestroyed', 'ownerId': d['ownerId'], 'planeId': d['planeId']}
      ];
    case 'game.over':
      return [
        {'type': 'gameOver', 'result': {'ranking': d['ranking'], 'reason': d['reason']}}
      ];
    case 'game.submitted':
      return [
        {'type': 'submitted', 'playerId': d['playerId'], 'round': d['round']}
      ];
    case 'game.roundResult':
      // data 字段名与旧 roundResult 逐字对齐（EngineEventCodec.RoundResult），整包透传
      return [
        {'type': 'roundResult', ...d}
      ];
    case 'game.playerOut':
      return [
        {'type': 'playerOut', 'playerId': d['playerId'], 'round': d['round']}
      ];
    case 'player.presence':
      return [
        {'type': 'presence', 'playerId': d['playerId'], 'connected': d['connected']}
      ];
    case 'rank.changed':
      return [
        {'type': 'rankChanged', 'delta': d['delta'], 'rank': d['rank'], 'reason': d['reason']}
      ];
    case 'rank.list':
      return [
        {'type': 'rankList', 'season': d['season'], 'entries': d['entries'] ?? <Object>[]}
      ];
    case 'coins.now':
      return [
        {'type': 'coinsChanged', 'delta': d['delta'], 'reason': d['reason'], 'balance': d['balance'], if (d['capped'] == true) 'capped': true}
      ];
    case 'coins.ledger':
      // Java 条目 {entryKey,reason,delta,atMs} → 旧 CoinEntry；WS 不下发当日配额（daily=null，账本页有判空）
      final ledger = [
        for (final e in ((d['ledger'] as List?) ?? <Object>[]).cast<Map<String, dynamic>>())
          {'id': e['entryKey'], 'at': e['atMs'], 'delta': e['delta'], 'reason': e['reason']},
      ];
      return [
        {'type': 'coins', 'balance': d['balance'], 'ledger': ledger, 'daily': null}
      ];
    case 'campaign.state':
      // {levels:[{seq,won,bestMoves}],next}（GameHub.campaignStateNode）；整包透传
      return [
        {'type': 'campaignState', 'levels': d['levels'] ?? <Object>[], 'next': d['next'] ?? 0}
      ];
    case 'ad.challenge':
      // App 广告腿第①段（Task 29）：一次性 challenge 交给 ads/AdService；
      // store 不消费（apply 里未知 type 忽略）
      return [
        {'type': 'adChallenge', 'challenge': d['challenge'], 'expiresInMs': d['expiresInMs']}
      ];
    case 'error':
      final message = (d['message'] ?? '') as String;
      return [
        {'type': 'error', 'code': mapErrorCode((d['code'] ?? '') as String, message), 'message': message}
      ];
    default:
      return const []; // 未映射事件忽略（与 H5 一致：console.warn 只在 dev 有意义）
  }
}
