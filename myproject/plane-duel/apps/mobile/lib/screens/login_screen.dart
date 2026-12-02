/// 登录屏：正式登录页（token 不进 URL/不入日志），登录/注册/找回密码三模式
/// 共用一套卡片与表单语言（apps/client views/Login.vue 对应）。
library;

import 'dart:async';

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../net/auth.dart';
import '../theme.dart';
import '../widgets/flight_illustration.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.app, this.expired = false});
  final AppState app;

  /// 登录过期进入时带场景文案（过期覆盖层复用本页）。
  final bool expired;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

enum _Mode { login, register, reset }

class _LoginScreenState extends State<LoginScreen> {
  _Mode _mode = _Mode.login;
  int _resetStep = 1;

  final _name = TextEditingController();
  final _pwd = TextEditingController();
  final _rePwd = TextEditingController();
  final _email = TextEditingController();
  final _code = TextEditingController();
  bool _busy = false;
  String _error = '';
  String _notice = '';
  int _countdown = 0;
  Timer? _timer;

  @override
  void dispose() {
    _timer?.cancel();
    for (final c in [_name, _pwd, _rePwd, _email, _code]) {
      c.dispose();
    }
    super.dispose();
  }

  void _startCountdown() {
    _countdown = 60;
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 1), (t) {
      setState(() => _countdown--);
      if (_countdown <= 0) t.cancel();
    });
  }

  Future<void> _run(Future<void> Function() action, {void Function()? onDone}) async {
    setState(() {
      _busy = true;
      _error = '';
    });
    try {
      await action();
      if (!mounted) return;
      onDone?.call();
    } on AuthFailure catch (e) {
      if (!mounted) return;
      setState(() => _error = e.message); // 一律透出服务端中文文案
    } catch (_) {
      if (!mounted) return;
      setState(() => _error = '网络异常，请稍后再试');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _clear() => setState(() {
        _error = '';
        _notice = '';
      });

  @override
  Widget build(BuildContext context) {
    final heading = switch (_mode) {
      _Mode.reset => '重置密码',
      _ => widget.expired ? '登录已过期，请重新登录' : '登录飞机对决',
    };
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(pdSpace6),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 380),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const FlightIllustration(),
                  const SizedBox(height: pdSpace2),
                  Text('飞机对决', textAlign: TextAlign.center, style: pdDisplay.copyWith(letterSpacing: 3)),
                  const Text('布阵 · 探索 · 击落', textAlign: TextAlign.center, style: pdCaption),
                  const SizedBox(height: pdSpace6),
                  Container(
                    padding: const EdgeInsets.all(pdSpace4),
                    decoration: pdCard(),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(heading, style: pdTitle),
                        const SizedBox(height: pdSpace4),
                        ..._fields(),
                        if (_error.isNotEmpty) ...[
                          const SizedBox(height: pdSpace3),
                          Semantics(
                            liveRegion: true,
                            child: Text(_error, style: pdCaption.copyWith(color: pdKill)),
                          ),
                        ],
                        if (_notice.isNotEmpty) ...[
                          const SizedBox(height: pdSpace3),
                          Text(_notice, style: pdCaption.copyWith(color: pdOk)),
                        ],
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  List<Widget> _fields() {
    switch (_mode) {
      case _Mode.login:
        return [
          _field(_name, '用户名'),
          const SizedBox(height: pdSpace3),
          _field(_pwd, '密码', secret: true, onSubmit: _doLogin),
          const SizedBox(height: pdSpace4),
          FilledButton(onPressed: _busy ? null : _doLogin, style: pdMainButton(), child: Text(_busy ? '登录中…' : '登录')),
          const SizedBox(height: pdSpace3),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.register; _clear(); }), child: const Text('注册新账号')),
              TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.reset; _resetStep = 1; _clear(); }), child: const Text('忘记密码')),
            ],
          ),
        ];
      case _Mode.register:
        return [
          _field(_name, '用户名'),
          const SizedBox(height: pdSpace3),
          _field(_pwd, '密码', secret: true),
          const SizedBox(height: pdSpace3),
          _field(_rePwd, '确认密码', secret: true),
          const SizedBox(height: pdSpace3),
          _field(_email, '邮箱（可选，用于找回密码）'),
          const SizedBox(height: pdSpace4),
          FilledButton(onPressed: _busy ? null : _doRegister, style: pdPrimaryButton(), child: Text(_busy ? '注册中…' : '注册并登录')),
          const SizedBox(height: pdSpace3),
          TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.login; _clear(); }), child: const Text('返回登录')),
        ];
      case _Mode.reset:
        if (_resetStep == 1) {
          return [
            _field(_email, '注册邮箱'),
            const SizedBox(height: pdSpace4),
            FilledButton(
              onPressed: _busy || _countdown > 0 ? null : _doFindpass,
              style: pdPrimaryButton(),
              child: Text(_countdown > 0 ? '重新发送（$_countdown）' : '发送验证码'),
            ),
            const SizedBox(height: pdSpace3),
            TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.login; _clear(); }), child: const Text('返回登录')),
          ];
        }
        return [
          _field(_code, '验证码'),
          const SizedBox(height: pdSpace3),
          _field(_pwd, '新密码', secret: true),
          const SizedBox(height: pdSpace3),
          _field(_rePwd, '确认新密码', secret: true),
          const SizedBox(height: pdSpace4),
          FilledButton(onPressed: _busy ? null : _doResetpass, style: pdPrimaryButton(), child: Text(_busy ? '重置中…' : '重置密码')),
          const SizedBox(height: pdSpace3),
          TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.login; _resetStep = 1; _clear(); }), child: const Text('返回登录')),
        ];
    }
  }

  Widget _field(TextEditingController c, String label, {bool secret = false, VoidCallback? onSubmit}) => TextField(
        controller: c,
        obscureText: secret,
        enabled: !_busy,
        textInputAction: TextInputAction.next,
        onSubmitted: onSubmit == null ? null : (_) => onSubmit(),
        decoration: InputDecoration(labelText: label),
      );

  void _doLogin() {
    if (_busy) return;
    _run(() async {
      await widget.app.auth.login(_name.text.trim(), _pwd.text);
      widget.app.connectAfterLogin();
    });
  }

  void _doRegister() {
    if (_busy) return;
    if (_pwd.text != _rePwd.text) {
      setState(() => _error = '两次输入的密码不一致');
      return;
    }
    _run(() async {
      await widget.app.auth.register(_name.text.trim(), _pwd.text, _rePwd.text, _email.text.trim());
      widget.app.connectAfterLogin();
    });
  }

  void _doFindpass() {
    _run(() async {
      await widget.app.auth.findpass(_email.text.trim());
      _startCountdown();
      setState(() {
        _resetStep = 2;
        _notice = '验证码已发送（若邮箱未绑定账号也不会提示，防枚举）';
      });
    });
  }

  void _doResetpass() {
    if (_busy) return;
    if (_pwd.text != _rePwd.text) {
      setState(() => _error = '两次输入的密码不一致');
      return;
    }
    _run(() async {
      await widget.app.auth.resetpass(_email.text.trim(), _code.text.trim(), _pwd.text, _rePwd.text);
      setState(() {
        _mode = _Mode.login;
        _pwd.clear();
        _notice = '密码已重置，请登录';
      });
    });
  }
}
