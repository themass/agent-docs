/// 登录屏：正式登录页（token 不进 URL/不入日志），登录/注册/找回密码三模式
/// 共用一套卡片与表单语言（apps/client views/Login.vue 对应）。
library;

import 'dart:async';

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../widgets/lang_button.dart';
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
      setState(() => _error = e.message); // 服务端文案（AuthFailure 兜底已给词条 key，渲染层 tr()）
    } catch (_) {
      if (!mounted) return;
      setState(() => _error = 'login.networkErr');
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
      _Mode.reset => widget.app.tr('login.reset'),
      _ => widget.expired ? widget.app.tr('login.expired') : widget.app.tr('login.title'),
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
                  Text(widget.app.tr('app.name'), textAlign: TextAlign.center, style: pdDisplay.copyWith(letterSpacing: 3)),
                  Text(widget.app.tr('app.tagline'), textAlign: TextAlign.center, style: pdCaption),
                  Align(
                    alignment: Alignment.centerRight,
                    child: LangButton(app: widget.app),
                  ),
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
                            child: Text(widget.app.tr(_error), style: pdCaption.copyWith(color: pdKill)),
                          ),
                        ],
                        if (_notice.isNotEmpty) ...[
                          const SizedBox(height: pdSpace3),
                          Text(widget.app.tr(_notice), style: pdCaption.copyWith(color: pdOk)),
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
          _field(_name, widget.app.tr('login.username')),
          const SizedBox(height: pdSpace3),
          _field(_pwd, widget.app.tr('login.password'), secret: true, onSubmit: _doLogin),
          const SizedBox(height: pdSpace4),
          FilledButton(onPressed: _busy ? null : _doLogin, style: pdMainButton(), child: Text(widget.app.tr(_busy ? 'login.submitting' : 'login.submit'))),
          const SizedBox(height: pdSpace3),
          // spaceBetween 在 en/ko 长文案下会溢出（375pt 屏实测）：Wrap 兜底换行
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            spacing: pdSpace2,
            children: [
              TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.register; _clear(); }), child: Text(widget.app.tr('login.register'))),
              TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.reset; _resetStep = 1; _clear(); }), child: Text(widget.app.tr('login.forgot'))),
            ],
          ),
        ];
      case _Mode.register:
        return [
          _field(_name, widget.app.tr('login.username')),
          const SizedBox(height: pdSpace3),
          _field(_pwd, widget.app.tr('login.password'), secret: true),
          const SizedBox(height: pdSpace3),
          _field(_rePwd, widget.app.tr('login.confirmPassword'), secret: true),
          const SizedBox(height: pdSpace3),
          _field(_email, widget.app.tr('login.emailOptional')),
          const SizedBox(height: pdSpace4),
          FilledButton(onPressed: _busy ? null : _doRegister, style: pdPrimaryButton(), child: Text(widget.app.tr(_busy ? 'login.registering' : 'login.registerDo'))),
          const SizedBox(height: pdSpace3),
          TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.login; _clear(); }), child: Text(widget.app.tr('login.back'))),
        ];
      case _Mode.reset:
        if (_resetStep == 1) {
          return [
            _field(_email, widget.app.tr('login.email')),
            const SizedBox(height: pdSpace4),
            FilledButton(
              onPressed: _busy || _countdown > 0 ? null : _doFindpass,
              style: pdPrimaryButton(),
              child: Text(_countdown > 0
                  ? widget.app.tr('login.resend', {'countdown': '${_countdown}s'})
                  : widget.app.tr('login.sendCode')),
            ),
            const SizedBox(height: pdSpace3),
            TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.login; _clear(); }), child: Text(widget.app.tr('login.back'))),
          ];
        }
        return [
          _field(_code, widget.app.tr('login.code')),
          const SizedBox(height: pdSpace3),
          _field(_pwd, widget.app.tr('login.newPassword'), secret: true),
          const SizedBox(height: pdSpace3),
          _field(_rePwd, widget.app.tr('login.confirmNew'), secret: true),
          const SizedBox(height: pdSpace4),
          FilledButton(onPressed: _busy ? null : _doResetpass, style: pdPrimaryButton(), child: Text(widget.app.tr(_busy ? 'login.resetting' : 'login.reset'))),
          const SizedBox(height: pdSpace3),
          TextButton(onPressed: _busy ? null : () => setState(() { _mode = _Mode.login; _resetStep = 1; _clear(); }), child: Text(widget.app.tr('login.back'))),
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
      setState(() => _error = 'login.pwMismatch');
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
        _notice = 'login.codeSent';
      });
    });
  }

  void _doResetpass() {
    if (_busy) return;
    if (_pwd.text != _rePwd.text) {
      setState(() => _error = 'login.pwMismatch');
      return;
    }
    _run(() async {
      await widget.app.auth.resetpass(_email.text.trim(), _code.text.trim(), _pwd.text, _rePwd.text);
      setState(() {
        _mode = _Mode.login;
        _pwd.clear();
        _notice = 'login.resetDone';
      });
    });
  }
}
