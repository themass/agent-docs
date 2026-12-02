/// 旧 ClientMessage → v1 {cmd, data}（apps/client socket.ts toCmd 直译）。
/// 视图层发旧形状命令，映射集中在这里，data 对齐 GameHub 各命令解析口径。
library;

import 'ws.dart';

void send(GameSocket ws, Map<String, dynamic> msg) {
  final m = msg['type'] as String;
  switch (m) {
    case 'auth':
      return; // Java 侧握手即鉴权，没有 auth 命令
    case 'setNickname':
      ws.sendCmd('nickname.set', {'nickname': msg['nickname']});
    case 'createRoom':
      ws.sendCmd('room.create', {'capacity': msg['capacity'], 'rules': msg['rules'], 'listed': msg['listed']});
    case 'joinRoom':
      ws.sendCmd('room.join', {'roomCode': msg['roomCode']});
    case 'joinListed':
      // GameHub.joinRoomMaybeListed：room.join 带 tableId 走列表语义
      ws.sendCmd('room.join', {'tableId': msg['tableId']});
    case 'updateRules':
      ws.sendCmd('room.rules', {'rules': msg['rules']});
    case 'setReady':
      ws.sendCmd('room.ready', {'ready': msg['ready'], 'rulesVersion': msg['rulesVersion']});
    case 'queueJoin':
      ws.sendCmd('queue.join', msg['ticket'] != null
          ? {'capacity': msg['capacity'], 'preset': msg['preset'], 'ticket': msg['ticket']}
          : {'capacity': msg['capacity'], 'preset': msg['preset']});
    case 'queueLeave':
      ws.sendCmd('queue.leave', {});
    case 'createPractice':
      ws.sendCmd('practice.create', {'capacity': msg['capacity'], 'preset': msg['preset']});
    case 'kick':
      ws.sendCmd('room.kick', {'playerId': msg['playerId']});
    case 'setListed':
      ws.sendCmd('room.listed', {'listed': msg['listed']});
    case 'roomListSubscribe':
      ws.sendCmd('room.list', {'subscribe': true, 'capacity': msg['capacity']});
    case 'roomListUnsubscribe':
      ws.sendCmd('room.list', {'subscribe': false});
    case 'placePlane':
      ws.sendCmd('game.place', {'planes': msg['planes']});
    case 'fire':
      ws.sendCmd('game.fire', {'row': msg['row'], 'col': msg['col']});
    case 'useItem':
      // Java 现网一律回 UNSUPPORTED（道具未开放），仍映射保持命令面完整
      ws.sendCmd('game.item', {'itemId': msg['itemId']});
    case 'leaveRoom':
      ws.sendCmd('room.leave', {});
    case 'profileRequest':
      ws.sendCmd('profile.get', {});
    case 'rankListRequest':
      ws.sendCmd('rank.list', {});
    case 'coinRequest':
      ws.sendCmd('coins.ledger', {});
    case 'adRewardRequest':
      ws.sendCmd('coin.adReward', {'adRef': msg['slot']});
    case 'campaignStart':
      ws.sendCmd('campaign.start', {'seq': msg['seq']});
    case 'campaignStateRequest':
      ws.sendCmd('campaign.state', {});
  }
}
