/// 等候室屏：座位 + 准备 + 房主规则/踢人 + 房间号分享（§6.5 对局流第一段）。
library;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../app_state.dart';
import '../net/store.dart';
import '../rules/ruleset.dart';
import '../theme.dart';

class WaitingScreen extends StatelessWidget {
  const WaitingScreen({super.key, required this.app});
  final AppState app;

  bool _isHost(TableView t) => t.hostId != null && t.hostId == app.store.state.playerId;

  @override
  Widget build(BuildContext context) {
    final t = app.store.state.table;
    if (t == null) {
      return Center(child: Text(app.tr('room.notInRoom'), style: pdCaption));
    }
    final me = app.store.state.playerId;
    final seat = t.seats.where((s) => s != null && s.playerId == me).firstOrNull;
    final practice = t.kind == 'practice';

    return ListView(
      padding: const EdgeInsets.all(pdSpace4),
      children: [
        Row(
          children: [
            Expanded(
              child: InkWell(
                onTap: () {
                  Clipboard.setData(ClipboardData(text: t.roomCode));
                  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(app.tr('common.copied'))));
                },
                child: Container(
                  padding: const EdgeInsets.all(pdSpace4),
                  decoration: pdCard(),
                  child: Row(
                    children: [
                      Text(t.roomCode, style: pdTitle.copyWith(letterSpacing: 6, color: pdAccent)),
                      const SizedBox(width: pdSpace3),
                      const Icon(Icons.copy_rounded, size: 16, color: pdInkSoft),
                      const SizedBox(width: pdSpace2),
                      Expanded(child: Text(app.tr('waiting.copyHint'), style: pdCaption, overflow: TextOverflow.ellipsis)),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
        if (practice) ...[
          const SizedBox(height: pdSpace2),
          Text(app.tr('waiting.practice'), style: pdCaption.copyWith(color: pdWarn)),
        ],
        const SizedBox(height: pdSpace6),
        Text(app.tr('common.seats'), style: pdTitle),
        const SizedBox(height: pdSpace3),
        for (var i = 0; i < t.seats.length; i++)
          Padding(
            padding: const EdgeInsets.only(bottom: pdSpace2),
            child: _seatRow(context, t, i, seat: t.seats[i]),
          ),
        const SizedBox(height: pdSpace6),
        Row(
          children: [
            Expanded(
              // 等候室英雄动作 = 就绪（开局钥匙），金色；离开退到幽灵位
              child: FilledButton(
                style: seat != null && seat.ready ? pdPrimaryButton() : pdMainButton(),
                onPressed: seat == null
                    ? null
                    : () => app.send({'type': 'setReady', 'ready': !(seat.ready), 'rulesVersion': t.rulesVersion}),
                child: Text(seat != null && seat.ready ? app.tr('common.unready') : app.tr('common.ready')),
              ),
            ),
            const SizedBox(width: pdSpace3),
            OutlinedButton(
              style: pdGhostButton(),
              onPressed: () => app.send({'type': 'leaveRoom'}),
              child: Text(app.tr('common.leaveRoom')),
            ),
          ],
        ),
        const SizedBox(height: pdSpace6),
        Text(app.tr('common.rules'), style: pdTitle),
        const SizedBox(height: pdSpace2),
        Text(
          app.tr('waiting.rulesLine', {'size': t.rules['boardSize'], 'planes': t.rules['planeCount'], 'seconds': t.rules['turnSeconds']}) +
              (t.rules['hintAllowed'] == true ? ' · ${app.tr('rules.hintOn')}' : ''),
          style: pdCaption,
        ),
        if (t.seats.any((s) => s != null && s.bot)) ...[
          const SizedBox(height: pdSpace2),
          Text(app.tr('waiting.botAtTable'), style: pdCaption),
        ],
        if (_isHost(t)) ...[
          const SizedBox(height: pdSpace3),
          Row(
            children: [
              OutlinedButton(
                style: pdGhostButton(),
                onPressed: () => app.send({'type': 'setListed', 'listed': !t.listed}),
                child: Text(t.listed ? app.tr('waiting.unpublish') : app.tr('waiting.publish')),
              ),
              const SizedBox(width: pdSpace3),
              OutlinedButton(style: pdGhostButton(), onPressed: () => _editRules(context, t), child: Text(app.tr('waiting.editRules'))),
            ],
          ),
        ],
      ],
    );
  }

  Widget _seatRow(BuildContext context, TableView t, int i, {SeatView? seat}) {
    if (seat == null) {
      return Container(
        padding: const EdgeInsets.all(pdSpace3),
        decoration: pdCard(),
        child: Row(children: [Icon(Icons.person_outline, color: pdInkSoft, size: 18), const SizedBox(width: pdSpace3), Text(app.tr('common.emptySeat'), style: pdCaption)]),
      );
    }
    return Container(
      padding: const EdgeInsets.all(pdSpace3),
      decoration: pdCard(),
      child: Row(
        children: [
          Icon(seat.bot ? Icons.smart_toy_outlined : Icons.person_outline, size: 18, color: seat.bot ? pdWarn : pdInkSoft),
          const SizedBox(width: pdSpace3),
          Expanded(child: Text(seat.nickname + (seat.playerId == app.store.state.playerId ? app.tr('common.me') : ''), style: pdBody)),
          if (!seat.connected) Text(app.tr('common.offline'), style: pdCaption.copyWith(color: pdWarn)),
          if (seat.ready) Text(app.tr('common.readyDone'), style: pdCaption.copyWith(color: pdOk)),
          if (_isHost(t) && !seat.ready && !seat.bot) ...[
            const SizedBox(width: pdSpace3),
            IconButton(
              icon: const Icon(Icons.person_remove_alt_1_outlined, size: 18, color: pdKill),
              tooltip: app.tr('seat.kick'),
              onPressed: () => app.send({'type': 'kick', 'playerId': seat.playerId}),
            ),
          ],
        ],
      ),
    );
  }

  void _editRules(BuildContext context, TableView t) {
    int boardSize = (t.rules['boardSize'] as num).toInt();
    int planeCount = (t.rules['planeCount'] as num).toInt();
    int turnSeconds = (t.rules['turnSeconds'] as num).toInt();
    bool hint = t.rules['hintAllowed'] == true;

    showDialog<void>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setPopup) {
          final check = validateRuleSet({
            'boardSize': boardSize,
            'planeCount': planeCount,
            'turnSeconds': turnSeconds,
            'hintAllowed': hint,
          });
          return AlertDialog(
            backgroundColor: pdBgCard,
            title: Text(app.tr('waiting.editRules'), style: pdTitle),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                _stepper(app.tr('waiting.boardSize'), boardSize, boardMin, boardMax, (v) => setPopup(() => boardSize = v)),
                _stepper(
                    app.tr('waiting.planeCount'),
                    planeCount,
                    1,
                    // 与 JS 同式：((0.3*n)*n/9) 的 floor
                    ((0.3 * boardSize) * boardSize / 9).floor().clamp(1, 6),
                    (v) => setPopup(() => planeCount = v)),
                const SizedBox(height: pdSpace2),
                Text(app.tr('waiting.turnSeconds'), style: pdCaption),
                Wrap(
                  spacing: pdSpace2,
                  children: [
                    for (final s in turnSecondsList)
                      ChoiceChip(
                        label: Text('${s}s'),
                        selected: turnSeconds == s,
                        onSelected: (_) => setPopup(() => turnSeconds = s),
                      ),
                  ],
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(app.tr('waiting.hintAllow'), style: pdBody),
                  value: hint,
                  onChanged: (v) => setPopup(() => hint = v),
                ),
                if (check.rules == null) Text(check.reason == null ? app.tr('waiting.rulesInvalid') : app.tr(check.reason!), style: pdCaption.copyWith(color: pdKill)),
              ],
            ),
            actions: [
              TextButton(onPressed: () => Navigator.pop(context), child: Text(app.tr('common.cancel'))),
              FilledButton(
                onPressed: check.rules != null
                    ? () {
                        app.send({
                          'type': 'updateRules',
                          'rules': RuleSet(boardSize: boardSize, planeCount: planeCount, turnSeconds: turnSeconds, hintAllowed: hint).toJson(),
                        });
                        Navigator.pop(context);
                      }
                    : null,
                style: pdPrimaryButton(),
                child: Text(app.tr('common.save')),
              ),
            ],
          );
        },
      ),
    );
  }

  Widget _stepper(String label, int value, int min, int max, ValueChanged<int> onChanged) => Row(
        children: [
          Expanded(child: Text(label, style: pdBody)),
          IconButton(onPressed: value > min ? () => onChanged(value - 1) : null, icon: const Icon(Icons.remove)),
          Text('$value', style: pdNumber),
          IconButton(onPressed: value < max ? () => onChanged(value + 1) : null, icon: const Icon(Icons.add)),
        ],
      );
}
