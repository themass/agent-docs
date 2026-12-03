/// 登录/注册/找回密码与本地 token（Vpn-Token）存取。
/// apps/client/src/net/auth.ts 直译（fetch → dio，localStorage → flutter_secure_storage）。
///
/// 契约：全部 POST + application/json，统一 JsonResult {errno, data, error}；
/// HTTP 非 2xx 或 errno !== 0 一律抛错。message 面（i18n 2026-12-04，与 shared
/// i18n/legacy.ts、H5 auth.ts、mini api-mp.ts 同口径）：服务端固定中文经
/// kServerLoginErrors（pnpm i18n 生成）换成词条 key；未知文案原样透传；
/// 无文案抛 fallback key（login.fail 等）——渲染层 tr()。
///
/// 红线：token 绝不进页面 URL，也不写日志——只进 secure storage 与 WS 握手参数。
library;

import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../i18n/strings.dart';
import 'api.dart';

const String vpnTokenKey = 'plane-duel:vpnToken';

class LoginResult {
  const LoginResult({required this.token, required this.name});
  final String token;
  final String name;
}

class AuthFailure implements Exception {
  AuthFailure(this.message);
  final String message;
  @override
  String toString() => message;
}

class AuthClient {
  AuthClient({Dio? dio, FlutterSecureStorage? storage})
      : _dio = dio ?? Dio(),
        _storage = storage ?? const FlutterSecureStorage();

  final Dio _dio;
  final FlutterSecureStorage _storage;

  /// 内存镜像：启动时从 secure storage 载入，供 WS 握手同步取用。
  String _token = '';
  String get token => _token;

  Future<void> load() async {
    _token = await _storage.read(key: vpnTokenKey) ?? '';
  }

  /// 清掉本地 token（退出登录用；登录过期回登录页时刻意不清，成功登录才覆盖）。
  Future<void> clear() async {
    _token = '';
    await _storage.delete(key: vpnTokenKey);
  }

  Future<Map<String, dynamic>> _post(String path, Object payload, String fallback) async {
    late Response<dynamic> res;
    try {
      res = await _dio.post<dynamic>('$_apiBase$path',
          data: payload, options: Options(contentType: Headers.jsonContentType));
    } on DioException catch (e) {
      final status = e.response?.statusCode;
      throw AuthFailure(status == null ? fallback : 'HTTP $status');
    }
    if (res.statusCode != 200) throw AuthFailure('HTTP ${res.statusCode}');
    final body = (res.data as Map?)?.cast<String, dynamic>() ?? const <String, dynamic>{};
    if (body['errno'] != 0) throw AuthFailure(_serverError(body['error'] as String?, fallback));
    return body;
  }

  static const String _apiBase = defaultApiBase;

  /// 服务端固定中文 → 词条 key（对表 shared legacy；未命中原样，t()/tr() 兜底显示原文）。
  static String _serverError(String? error, String fallback) =>
      error == null ? fallback : (kServerLoginErrors[error] ?? error);

  /// 登录成功即写入 secure storage 并返回 {token, name}；失败抛错（带服务端文案）。
  Future<LoginResult> login(String name, String pwd) async {
    final body = await _post('/login', {'name': name, 'pwd': pwd}, 'login.fail');
    final data = body['data'];
    if (data == null) throw AuthFailure(_serverError(body['error'] as String?, 'login.fail'));
    final d = (data as Map).cast<String, dynamic>();
    final result = LoginResult(token: d['token'] as String, name: d['name'] as String);
    _token = result.token;
    await _storage.write(key: vpnTokenKey, value: result.token);
    return result;
  }

  /// 注册新账号；email 可空串。成功后自动 login 直接进游戏；注册失败不会发起登录。
  Future<LoginResult> register(String name, String pwd, String rePwd, String email) async {
    await _post('/register', {'name': name, 'pwd': pwd, 'rePwd': rePwd, 'email': email}, 'login.registerFail');
    return login(name, pwd);
  }

  /// 找回密码 step1：向邮箱发验证码。服务端刻意不区分邮箱是否绑定账号（防枚举）。
  Future<void> findpass(String email) => _post('/findpass', {'email': email}, 'login.sendFail');

  /// 找回密码 step2：验证码 + 新密码；失败透出服务端文案。
  Future<void> resetpass(String email, String code, String pwd, String rePwd) =>
      _post('/resetpass', {'email': email, 'code': code, 'pwd': pwd, 'rePwd': rePwd}, 'login.resetFail');
}
