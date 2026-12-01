/// 结算排名：翻牌落定（Split-Flap 思想，逐名翻出）。§6.4。
library;

import 'package:flutter/material.dart';


class SplitFlap extends StatefulWidget {
  const SplitFlap({super.key, required this.index, required this.child});
  final int index; // 落定顺序（第 index 个延迟 index*160ms 翻出）
  final Widget child;

  @override
  State<SplitFlap> createState() => _SplitFlapState();
}

class _SplitFlapState extends State<SplitFlap> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(vsync: this, duration: const Duration(milliseconds: 420));

  @override
  void initState() {
    super.initState();
    Future.delayed(Duration(milliseconds: 160 * widget.index), () {
      if (mounted) _c.forward();
    });
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: _c,
        builder: (context, child) => Opacity(
          opacity: _c.value.clamp(0.0, 1.0),
          child: Transform.rotate(
            angle: (1 - _c.value) * -0.5,
            alignment: Alignment.bottomCenter,
            child: child,
          ),
        ),
        child: widget.child,
      );
}
