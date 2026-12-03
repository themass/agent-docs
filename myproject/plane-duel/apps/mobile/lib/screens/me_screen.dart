/// 档案屏：战绩 / 段位详情 / 金币入口 / 改名 / 退出登录（§6.5）。
/// 近期战绩来自 HTTP /matches/recent（WS 的 profile.now 刻意不带），失败静默有空态。
library;

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../net/api.dart';
import '../theme.dart';
import '../widgets/rank_card.dart';

class MeScreen extends StatefulWidget {
  const MeScreen({super.key, required this.app, required this.onCoins});
  final AppState app;
  final VoidCallback onCoins;

  @override
  State<MeScreen> createState() => _MeScreenState();
}

class _MeScreenState extends State<MeScreen> {
  AppState get app => widget.app;
  List<GameSummary>? _recent;
  bool _loadingRecent = false;
  String _recentError = '';

  @override
  void initState() {
    super.initState();
    widget.app.store.addListener(_maybeLoad);
    _maybeLoad();
  }

  @override
  void dispose() {
    widget.app.store.removeListener(_maybeLoad);
    super.dispose();
  }

  /// 档案到手后才拉战绩（token 也在登录后才有效）；一次进屏拉一次。
  void _maybeLoad() {
    if (_loadingRecent || _recent != null || widget.app.store.state.profile == null) return;
    _loadingRecent = true;
    fetchRecent(widget.app.auth.token).then((list) {
      if (!mounted) return;
      setState(() {
        _recent = list;
        _loadingRecent = false;
      });
    }, onError: (e) {
      if (!mounted) return;
      setState(() {
        _recentError = 'me.statsFail';
        _loadingRecent = false;
      });
    });
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.app.store.state;
    final p = s.profile;
    return ListView(
      padding: const EdgeInsets.all(pdSpace4),
      children: [
        RankCard(
          app: widget.app,
          tier: p?.rank.tier ?? 0,
          stars: p?.rank.stars ?? 0,
          lossStreak: p?.rank.lossStreak ?? 0,
          nickname: s.nickname,
        ),
        const SizedBox(height: pdSpace3),
        if (p != null)
          Container(
            padding: const EdgeInsets.all(pdSpace4),
            decoration: pdCard(),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(app.tr('rank.seasonN', {'n': p.season}), style: pdCaption),
                const SizedBox(height: pdSpace3),
                Wrap(
                  spacing: pdSpace6,
                  runSpacing: pdSpace3,
                  children: [
                    _stat(app.tr('me.wins'), p.stats.wins, pdOk),
                    _stat(app.tr('me.losses'), p.stats.losses, pdKill),
                    _stat(app.tr('me.totalHits'), p.stats.totalHits, pdHit),
                    _stat(app.tr('me.bestRank'), '${app.tr('rank.tier.${p.stats.bestTier}')} ${p.stats.bestStars}★', pdWarn),
                    _stat(app.tr('me.streak'), p.stats.streak, pdAccent),
                    _stat(app.tr('me.seasonGames'), p.stats.scoringGames, pdInk),
                  ],
                ),
              ],
            ),
          ),
        const SizedBox(height: pdSpace6),
        Row(
          children: [
            Expanded(child: Text(app.tr('me.recent'), style: pdTitle)),
            IconButton(
              onPressed: () {
                setState(() {
                  _recent = null;
                  _loadingRecent = false;
                  _recentError = '';
                });
                _maybeLoad();
              },
              icon: const Icon(Icons.refresh, color: pdInkSoft),
              tooltip: app.tr('common.refresh'),
            ),
          ],
        ),
        const SizedBox(height: pdSpace3),
        if (_loadingRecent)
          const Padding(padding: EdgeInsets.all(pdSpace4), child: Center(child: CircularProgressIndicator(color: pdAccent)))
        else if (_recent == null)
          Text(_recentError.isEmpty ? app.tr('me.noRecent') : app.tr(_recentError), style: pdCaption)
        else if (_recent!.isEmpty)
          Text(app.tr('me.noRecentFull'), style: pdCaption)
        else
          for (final m in _recent!)
            Padding(
              padding: const EdgeInsets.only(bottom: pdSpace2),
              child: Container(
                padding: const EdgeInsets.all(pdSpace3),
                decoration: pdCard(),
                child: Row(
                  children: [
                    Text(m.win ? app.tr('me.wins') : app.tr('me.losses'), style: pdBody.copyWith(fontWeight: FontWeight.w700, color: m.win ? pdOk : pdKill)),
                    const SizedBox(width: pdSpace3),
                    Expanded(
                      child: Text(
                        '${app.tr('preset.${m.preset}')} · ${switch (m.mode) { 'melee' => app.tr('me.melee'), 'campaign' => app.tr('me.campaign'), _ => app.tr('duel.melee') }}${m.withBots ? ' · ${app.tr('me.botNote')}' : ''}',
                        style: pdCaption,
                      ),
                    ),
                    Text('${app.tr('result.rankN', {'n': m.rank})} · ${m.delta >= 0 ? '+' : ''}${m.delta}★', style: pdCaption),
                  ],
                ),
              ),
            ),
        const SizedBox(height: pdSpace6),
        Row(
          children: [
            Expanded(
              child: OutlinedButton(style: pdGhostButton(), onPressed: widget.onCoins, child: Text(app.tr('coins.title'))),
            ),
            const SizedBox(width: pdSpace3),
            OutlinedButton(
              style: pdGhostButton().copyWith(foregroundColor: WidgetStateProperty.all(pdKill)),
              onPressed: () => _confirmLogout(context),
              child: Text(app.tr('common.logout')),
            ),
          ],
        ),
      ],
    );
  }

  Widget _stat(String label, Object value, Color color) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('$value', style: pdNumber.copyWith(fontSize: 20, color: color)),
          Text(label, style: pdCaption),
        ],
      );

  void _confirmLogout(BuildContext context) {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: pdBgCard,
        title: Text(app.tr('common.logout'), style: pdTitle),
        content: Text(app.tr('me.logoutConfirm'), style: pdBody),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: Text(app.tr('common.cancel'))),
          FilledButton(
            onPressed: () {
              Navigator.pop(context);
              widget.app.logout();
            },
            style: pdPrimaryButton().copyWith(backgroundColor: WidgetStateProperty.all(pdKill), foregroundColor: WidgetStateProperty.all(pdInk)),
            child: Text(app.tr('me.logoutDo')),
          ),
        ],
      ),
    );
  }
}
