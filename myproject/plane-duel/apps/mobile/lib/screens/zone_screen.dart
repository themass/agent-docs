/// 专区屏：匹配排队（雷达动画）/ 人机练习 / 公开房间列表（§6.5）。
library;

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../net/store.dart';
import '../rules/ruleset.dart';
import '../theme.dart';
import '../widgets/radar_sweep.dart';

class ZoneScreen extends StatefulWidget {
  const ZoneScreen({super.key, required this.app, required this.preset});
  final AppState app;
  final String preset;

  @override
  State<ZoneScreen> createState() => _ZoneScreenState();
}

class _ZoneScreenState extends State<ZoneScreen> {
  AppState get app => widget.app;
  String get preset => widget.preset;

  @override
  void dispose() {
    // 离屏退订（与 H5 Zone 卸载一致；专区固定 3 人桌）
    app.send({'type': 'roomListUnsubscribe'});
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final s = app.store.state;
    final q = s.queue;
    // 专区固定 3 人桌（与 H5 Zone 一致：人满且全员准备才开局）
    const capacity = 3;

    if (q != null) {
      return _queueView(context, q);
    }
    if (s.queueTimedOut) {
      return _timedOutView(context);
    }

    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) app.send({'type': 'roomListSubscribe', 'capacity': capacity});
    });
    return ListView(
      padding: const EdgeInsets.all(pdSpace4),
      children: [
        Text(app.tr('zone.title', {'preset': app.tr('preset.$preset')}), style: pdTitle),
        const SizedBox(height: pdSpace2),
        Text(app.tr('zone.botFill'), style: pdCaption),
        const SizedBox(height: pdSpace4),
        // 专区唯一英雄动作 = 开始匹配（人机/好友房降为次级）
        FilledButton(
          style: pdMainButton(),
          onPressed: () => app.send({'type': 'queueJoin', 'capacity': capacity, 'preset': preset}),
          child: Text(app.tr('zone.start')),
        ),
        const SizedBox(height: pdSpace3),
        OutlinedButton(
          style: pdGhostButton(),
          onPressed: () => app.send({'type': 'createPractice', 'capacity': capacity, 'preset': preset}),
          child: Text('${app.tr('zone.practiceTitle')} · ${app.tr('waiting.practice')}'),
        ),
        const SizedBox(height: pdSpace3),
        OutlinedButton(
          style: pdGhostButton(),
          onPressed: _createFriendRoom,
          child: Text(app.tr('zone.createFriends')),
        ),
        const SizedBox(height: pdSpace6),
        Text(app.tr('zone.publicRoom'), style: pdTitle),
        const SizedBox(height: pdSpace3),
        _roomList(context, capacity),
      ],
    );
  }

  Widget _queueView(BuildContext context, QueueState q) => Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const RadarSweep(),
            const SizedBox(height: pdSpace6),
            Text(app.tr('zone.matching'), style: pdTitle),
            const SizedBox(height: pdSpace2),
            Text(app.tr('zone.queueAt', {'waiting': q.waiting, 'needed': q.humansNeeded}), style: pdCaption),
            if (q.ticket != null) ...[
              const SizedBox(height: pdSpace2),
              Text(app.tr('zone.ticketGame'), style: pdCaption.copyWith(color: pdWarn)),
            ],
            const SizedBox(height: pdSpace6),
            OutlinedButton(
              style: pdGhostButton(),
              onPressed: () => app.send({'type': 'queueLeave'}),
              child: Text(app.tr('zone.cancelQueue')),
            ),
            const SizedBox(height: pdSpace2),
            Text(app.tr('zone.anytimeQuit'), style: pdCaption),
          ],
        ),
      );

  Widget _timedOutView(BuildContext context) => Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.hourglass_empty, color: pdWarn, size: 40),
            const SizedBox(height: pdSpace3),
            Text(app.tr('zone.matchTimeout'), style: pdTitle),
            const SizedBox(height: pdSpace2),
            Text(app.tr('zone.botFillAgain'), style: pdCaption),
            const SizedBox(height: pdSpace4),
            FilledButton(
              style: pdMainButton(),
              onPressed: () => app.send({'type': 'queueJoin', 'capacity': 3, 'preset': preset}),
              child: Text(app.tr('common.retry')),
            ),
          ],
        ),
      );

  void _createFriendRoom() {
    // 规则按当前专区预设，公开位默认关（点房间号复制分享在等候室）
    app.send({'type': 'createRoom', 'capacity': 2, 'rules': presets[preset]!.toJson(), 'listed': false});
  }

  Widget _roomList(BuildContext context, int capacity) {
    final entries = app.store.state.roomList?.entries ?? const <Map<String, dynamic>>[];
    if (entries.isEmpty) {
      return Padding(
        padding: const EdgeInsets.symmetric(vertical: pdSpace4),
        child: Text(app.tr('zone.noPublic'), style: pdCaption),
      );
    }
    return Column(
      children: [
        for (final e in entries)
          Padding(
            padding: const EdgeInsets.only(bottom: pdSpace2),
            child: ListTile(
              tileColor: pdBgCard,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(pdRadiusCard), side: const BorderSide(color: pdStroke)),
              title: Text((e['nickname'] ?? app.tr('zone.publicRoom')).toString(), style: pdBody),
              subtitle: Text(app.tr('zone.seatsOf', {'seats': e['seats'] ?? 0, 'total': e['capacity'] ?? capacity}), style: pdCaption),
              trailing: FilledButton(
                style: pdPrimaryButton(),
                onPressed: () => app.send({'type': 'joinListed', 'tableId': e['tableId']}),
                child: Text(app.tr('zone.join')),
              ),
            ),
          ),
      ],
    );
  }
}
