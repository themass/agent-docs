/**
 * 服务端 HTTP 中文错误文案 → 词条 key（i18n 2026-12-04）。
 *
 * GameLoginController（/api/game/v1/login|register|findpass|resetpass）出固定中文
 * ——服务端文案定案不迁 key，且已发布的旧客户端会原样渲染 body.error。新客户端经本表
 * 把已知中文先换成 key 再交给 t()：zh 词表值逐字抄自服务端文案，中文显示不变；
 * 非中文 locale 显示译文。未命中的文案原样透传（t() miss 即原样），
 * 与 WS 侧 err.<code> 的 code-first 口径一致。改服务端文案需同步本表（服务端 javadoc 已注明）。
 */
export const SERVER_LOGIN_ERROR_KEYS: Readonly<Record<string, string>> = {
  '用户名和密码不能为空': 'login.fillCred', // 服务端原文；fillAccount 是本地校验文案，不共用
  '登录失败，请稍后再试': 'login.fail',
  '系统繁忙，请稍后再试': 'login.systemBusy',
  '用户名或密码错误': 'login.badPw',
  '账号异常，请稍后再试': 'login.accountErr',
  '登录设备过多，请稍后再试': 'login.tooManyDevices',
  '两次输入的密码不一致': 'login.pwMismatch',
  '注册失败，请稍后再试': 'login.registerFail',
  '用户名已存在': 'login.nameTaken',
  '邮箱不能为空': 'login.emailEmpty',
  '邮件发送失败，请稍后再试': 'login.mailFail',
  '发送失败，请稍后再试': 'login.sendFail',
  '邮箱、验证码和密码不能为空': 'login.fillReset',
  '验证码已过期，请重新获取': 'login.codeExpired',
  '重置失败，请稍后再试': 'login.resetFail',
  // WxAuthController（/wxlogin、/wxbind）同口径固定中文
  '微信登录失败，请重试': 'login.wxRetry',
  '微信授权失败，请重试': 'login.wxAuthRetry',
  '该微信已绑定其他账号': 'login.wxBoundOther',
}

/** 已知服务端中文 → key；未知返回 undefined（调用方原样透传）。 */
export function serverLoginErrorKey(msg: string): string | undefined {
  return SERVER_LOGIN_ERROR_KEYS[msg]
}
