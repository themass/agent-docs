/**
 * uni storage 同步包装（小程序没有 localStorage）。
 * uni.getStorageSync 缺键返回 ''；异常（配额/隐私）返回 ''，调用方按空处理。
 */

export function getItem(key: string): string {
  try {
    const v = uni.getStorageSync(key)
    return typeof v === 'string' ? v : ''
  } catch {
    return ''
  }
}

export function setItem(key: string, value: string): void {
  try {
    uni.setStorageSync(key, value)
  } catch {
    // 存失败不致命：下次冷启动回登录页即可
  }
}

export function delItem(key: string): void {
  try {
    uni.removeStorageSync(key)
  } catch {
    /* 同上 */
  }
}
