<script setup lang="ts">
/**
 * 登录页（spec §6.6 屏 1）：微信一键登录为主，兜底账号密码 + 绑定微信（账号互通 §5.4）。
 *
 * 微信一键：uni.login → code → POST /wxlogin（WxAuthController）→ token 写 storage → 进大厅。
 * mock 网关口径：manifest 用 touristappid 时开发者工具的 uni.login 回 code=mock:xxx，
 * 后端 game.wx.mock=true 把 mock: 前缀直接当 openid 换会话——仅 dev；线上走真实
 * code2session。真 AppID 到手只换 manifest，这里零改动。
 *
 * 兜底：login(name,pwd) 成功后 wxbind 把当前微信绑到该账号；绑定失败（该微信已绑
 * 他人 / 网络抖动）不挡进游戏，只 toast——下次档案页还能再绑。
 */
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { wxLogin, login, wxbind } from '../../net/api-mp'
import { getItem } from '../../net/storage-mp'
import { VPN_TOKEN_KEY } from '../../config'
import { t } from '../../i18n/locale'
import LangButton from '../../components/LangButton.vue'

const name = ref('')
const pwd = ref('')
const busy = ref(false)
const error = ref('')
const showFallback = ref(false)

function toLobby() {
  uni.reLaunch({ url: '/pages/lobby/lobby' })
}

/** 已有 token（storage）直接进大厅；WS 层会用它握手，过期由 socket 的 onExpired 弹回。 */
onLoad(() => {
  if (getItem(VPN_TOKEN_KEY)) toLobby()
})

/** wx.login 现取 code（只能消费一次）。touristappid 下回 mock:xxx，见文件头注释。 */
function getWxCode(): Promise<string> {
  return new Promise((resolve, reject) => {
    uni.login({
      success: (r) => (r.code ? resolve(r.code) : reject(new Error(r.errMsg || 'login.wxAuthFail'))),
      fail: (e) => reject(new Error(e.errMsg || 'login.wxAuthFail')),
    })
  })
}

async function oneTap() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    const code = await getWxCode()
    await wxLogin(code)
    toLobby()
  } catch (e) {
    // 一键失败（后端未起/微信侧拒绝）：透出文案并展开兜底表单
    error.value = e instanceof Error ? t(e.message) : t('login.fail')
    showFallback.value = true
  } finally {
    busy.value = false
  }
}

async function fallback() {
  if (busy.value) return
  if (!name.value || !pwd.value) {
    error.value = t('login.fillAccount')
    return
  }
  busy.value = true
  error.value = ''
  try {
    const r = await login(name.value, pwd.value)
    // 登录成功即进；绑定尽力而为，失败只 toast 不挡路
    try {
      await wxbind(r.token, await getWxCode())
    } catch (e) {
      uni.showToast({ title: e instanceof Error ? t(e.message) : t('login.wxBindFail'), icon: 'none' })
    }
    toLobby()
  } catch (e) {
    error.value = e instanceof Error ? t(e.message) : t('login.fail')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <view class="gate">
    <view class="lang-slot">
      <LangButton />
    </view>
    <view class="brand">
      <text class="title">{{ t('app.name') }}</text>
      <text class="sub muted">{{ t('app.taglineMini') }}</text>
    </view>

    <button class="btn primary" :disabled="busy" @click="oneTap">{{ t('login.wxOneTap') }}</button>

    <view v-if="showFallback" class="fallback">
      <text class="divider muted">{{ t('login.orAccountBind') }}</text>
      <input v-model="name" class="field-input" :placeholder="t('login.account')" :disabled="busy" />
      <input v-model="pwd" class="field-input" password :placeholder="t('login.password')" :disabled="busy" />
      <button class="btn ghost" :disabled="busy" @click="fallback">{{ t('login.loginAndBind') }}</button>
    </view>

    <text v-if="error" class="err">{{ error }}</text>
    <text class="hint muted">{{ t('login.wxBindHint') }}</text>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.gate {
  min-height: 100vh;
  padding: 96rpx $pd-space-4 $pd-space-6;
  background: $pd-bg-body;
  display: flex;
  flex-direction: column;
  gap: $pd-space-3;
}
.lang-slot {
  display: flex;
  justify-content: flex-end;
}
.brand {
  display: flex;
  flex-direction: column;
  gap: $pd-space-1;
  margin-bottom: $pd-space-6;
}
.title {
  font-size: $pd-font-display;
  color: $pd-accent;
  letter-spacing: 2px;
}
.sub {
  font-size: $pd-font-caption;
}
.muted {
  color: $pd-ink-soft;
}
.btn {
  border-radius: $pd-radius-button;
  font-size: $pd-font-body;
  line-height: 2.6;
}
.btn.primary {
  background: $pd-accent;
  color: $pd-on-accent;
}
.btn.ghost {
  background: $pd-bg-card;
  color: $pd-ink;
  border: 1px solid $pd-hairline;
}
.btn[disabled] {
  opacity: 0.6;
}
.fallback {
  display: flex;
  flex-direction: column;
  gap: $pd-space-3;
  margin-top: $pd-space-2;
}
.divider {
  text-align: center;
  font-size: $pd-font-caption;
}
.field-input {
  background: $pd-bg-card;
  border: 1px solid $pd-hairline;
  border-radius: $pd-radius-button;
  padding: $pd-space-3 $pd-space-4;
  color: $pd-ink;
  font-size: $pd-font-body;
}
.err {
  color: $pd-kill;
  font-size: $pd-font-caption;
  text-align: center;
}
.hint {
  margin-top: auto;
  font-size: $pd-font-caption;
  text-align: center;
}
</style>
