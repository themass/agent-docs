/// 登录页标题：Text Scramble 解码（"飞机对决"逐字解密，赛博感）。§6.4。
library;

import 'dart:async';

import 'package:flutter/material.dart';

import '../theme.dart';

class ScrambleTitle extends StatefulWidget {
  const ScrambleTitle({super.key, required this.text});
  final String text;

  @override
  State<ScrambleTitle> createState() => _ScrambleTitleState();
}

class _ScrambleTitleState extends State<ScrambleTitle> {
  static const _pool = '飞机对决海空战鹰雷达巡航鱼雷航母编队闪电';
  late Timer _timer;
  int _frame = 0;

  @override
  void initState() {
    super.initState();
    // 每帧推进一个字的"锁定"，未锁定的位置滚动随机字符
    _timer = Timer.periodic(const Duration(milliseconds: 60), (_) {
      if (!mounted) return;
      _frame++;
      if (_frame > widget.text.length * 4 + 6) {
        _timer.cancel();
        return;
      }
      setState(() {});
    });
  }

  @override
  void dispose() {
    _timer.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final locked = (_frame ~/ 4).clamp(0, widget.text.length);
    final buf = StringBuffer();
    for (var i = 0; i < widget.text.length; i++) {
      buf.write(i < locked ? widget.text[i] : _pool[(i * 7 + _frame * 3) % _pool.length]);
    }
    return Text(buf.toString(), style: pdDisplay.copyWith(color: pdAccent));
  }
}
