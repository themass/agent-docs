<script setup lang="ts">
/**
 * 大厅（§6.5/§6.6 屏 2）：金币条 → 段位卡 → 主按钮"开始对决"（上次档位）→ 四专区卡。
 * 与 H5 Lobby 同语义；上次选择持久化在 uni storage（换设备回 2 人）。
 * 金币明细 / 个人战绩 / 段位榜入口跳 Task 21 的页面。
 */
import { computed, onMounted, ref } from 'vue'
import { sanitizeNickname, starCap, type CheckinView } from '@plane-duel/shared'
import { ensureSession } from '../../net/session'
import { fetchCheckin, postCheckin } from '../../net/api-mp'
import { getItem, setItem } from '../../net/storage-mp'
import { VPN_TOKEN_KEY } from '../../config'
import { useRouteGuard } from '../../use-route-guard'
import { t } from '../../i18n/locale'
import LangButton from '../../components/LangButton.vue'

const { store, socket } = ensureSession()
const s = store.state
useRouteGuard('lobby')

const LAST_KEY = 'plane-duel:lastCapacity'
function readLast(): 2 | 3 | 4 {
  const v = Number(getItem(LAST_KEY))
  return v === 3 || v === 4 ? v : 2
}
const lastCapacity = ref<2 | 3 | 4>(readLast())

const ZONES = [2 as const, 3 as const, 4 as const]
const zoneTitle = (c: 2 | 3 | 4) => (c === 2 ? t('lobby.zone2') : t(`lobby.zone${c}`))
const LAST_TITLE = computed(() => zoneTitle(lastCapacity.value))

function enterZone(c: 2 | 3 | 4) {
  lastCapacity.value = c
  setItem(LAST_KEY, String(c))
  uni.navigateTo({ url: `/pages/zone/zone?c=${c}` })
}

function openCoins() {
  uni.navigateTo({ url: '/pages/coins/coins' })
}
function openMe(tab?: string) {
  uni.navigateTo({ url: '/pages/me/me' + (tab ? `?tab=${tab}` : '') })
}

// 好友房：6 位房号
const code = ref('')
const roomOpen = ref(false)
function onCodeInput(e: { detail: { value: string } }) {
  code.value = e.detail.value.replace(/\D/g, '').slice(0, 6)
}
function joinRoom() {
  if (!/^\d{6}$/.test(code.value)) {
    s.error = 'lobby.roomCodeRule'
    return
  }
  socket.send({ type: 'joinRoom', roomCode: code.value })
}

// 改名（服务端 nickname.set；sanitize 口径同 shared）
const editingNick = ref(false)
const nickDraft = ref('')
function startEditNick() {
  nickDraft.value = s.nickname
  editingNick.value = true
}
function commitNick() {
  editingNick.value = false
  const name = sanitizeNickname(nickDraft.value, '')
  if (!name || name === s.nickname) return
  s.nickname = name
  setItem('plane-duel:nickname', name)
  socket.send({ type: 'setNickname', nickname: name })
}

const tierText = computed(() => (s.profile ? t(`rank.tier.${s.profile.rank.tier}`) : ''))
const starList = computed(() => {
  if (!s.profile) return []
  const cap = starCap(s.profile.rank.tier)
  return Array.from({ length: cap }, (_, i) => i + 1 <= s.profile!.rank.stars)
})

// 打卡条（ops spec §5.1）：与 H5 Lobby 同语义——拉不到整条不渲染，点击即打卡
const checkin = ref<CheckinView | null>(null)
const checkingIn = ref(false)
onMounted(() => {
  fetchCheckin(getItem(VPN_TOKEN_KEY))
    .then((v) => (checkin.value = v))
    .catch(() => (checkin.value = null))
})
async function doCheckin() {
  if (checkingIn.value || checkin.value === null || !checkin.value.canCheckin) return
  checkingIn.value = true
  try {
    const r = await postCheckin(getItem(VPN_TOKEN_KEY))
    s.coins = r.balance
    checkin.value = { streak: r.streak, canCheckin: false, nextReward: r.nextReward }
  } catch {
    // 服务端幂等，再点一次安全
  } finally {
    checkingIn.value = false
  }
}
function openCampaign() {
  uni.navigateTo({ url: '/pages/campaign/campaign' })
}
</script>

<template>
  <view class="lobby">
    <view class="topbar">
      <view v-if="!editingNick" class="nick-btn" @tap="startEditNick">
        <text>{{ s.nickname || '…' }}</text>
        <text class="muted small"> {{ t('lobby.rename') }}</text>
      </view>
      <view v-else class="nick-edit">
        <input v-model="nickDraft" class="field-input" :maxlength="12" :placeholder="t('common.nickname')" @confirm="commitNick" />
        <button class="btn primary nick-ok" @tap="commitNick">{{ t('common.ok') }}</button>
      </view>
      <view class="spacer" />
      <LangButton />
      <view class="coin-bar" @tap="openCoins">
        <text class="coin">◎</text>
        <text class="num">{{ s.coins }}</text>
        <text class="go">›</text>
      </view>
    </view>

    <!-- 打卡条（ops §5.1）：topbar 与段位卡之间；服务端态拿不到就不渲染 -->
    <view
      v-if="checkin !== null"
      class="checkin-bar"
      :class="{ done: !checkin.canCheckin }"
      @tap="doCheckin"
    >
      <text class="ck-mark">{{ checkin.canCheckin ? '📅' : '✅' }}</text>
      <text class="ck-text">{{
        !checkin.canCheckin
          ? t('checkin.doneBar', { streak: checkin.streak, next: checkin.nextReward })
          : checkin.streak <= 0
            ? t('checkin.firstBar', { next: checkin.nextReward })
            : t('checkin.streakBar', { streak: checkin.streak, next: checkin.nextReward })
      }}</text>
    </view>

    <view v-if="s.profile" class="rank-card">
      <view class="card-main" @tap="openMe()">
        <text class="tier">{{ tierText }}</text>
        <view class="stars">
          <text v-for="(on, i) in starList" :key="i" class="star" :class="{ on }" />
        </view>
        <text class="meta muted">{{ t('rank.seasonN', { n: s.profile.season }) }} · {{ t('rank.winsN', { n: s.profile.stats.wins }) }}</text>
        <text class="go">›</text>
      </view>
      <button class="board-btn" @tap="openMe('rank')">{{ t('rank.list') }}</button>
    </view>

    <button class="btn primary hero-go" @tap="enterZone(lastCapacity)">
      <text class="hero-title">{{ t('lobby.heroCta') }}</text>
      <text class="hero-sub">{{ t('lobby.heroSub', { title: LAST_TITLE }) }}</text>
    </button>

    <view class="zones">
      <view v-for="z in ZONES" :key="z.capacity" class="zone-card" @tap="enterZone(z.capacity)">
        <text class="zone-title">{{ zoneTitle(z.capacity) }}</text>
        <text class="zone-sub muted">{{ t(`lobby.zone${z.capacity}Sub`) }}</text>
        <text class="zone-go">›</text>
      </view>
      <view class="zone-card" @tap="roomOpen = !roomOpen">
        <text class="zone-title">{{ t('lobby.friends') }}</text>
        <text class="zone-sub muted">{{ t('lobby.friendsSub') }}</text>
        <text class="zone-go">{{ roomOpen ? '⌄' : '›' }}</text>
      </view>
      <!-- 闯关入口（ops §5.5） -->
      <view class="zone-card" @tap="openCampaign">
        <text class="zone-title">{{ t('lobby.campaign') }}</text>
        <text class="zone-sub muted">{{ t('lobby.campaignSub') }}</text>
        <text class="zone-go">›</text>
      </view>
    </view>

    <view v-if="roomOpen" class="card row">
      <input class="field-input grow" type="number" :maxlength="6" :placeholder="t('lobby.roomCodePlaceholder')" :value="code" @input="onCodeInput" @confirm="joinRoom" />
      <button class="btn" :disabled="code.length !== 6" @tap="joinRoom">{{ t('lobby.joinRoom') }}</button>
    </view>

    <view v-if="s.error" class="toast">{{ t(s.error) }}</view>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.lobby {
  padding: $pd-space-3;
  display: flex;
  flex-direction: column;
  gap: $pd-space-3;
}
.topbar {
  display: flex;
  align-items: center;
  gap: $pd-space-2;
}
.nick-btn {
  padding: $pd-space-1 $pd-space-2;
}
.nick-edit {
  display: flex;
  gap: $pd-space-2;
  flex: 1;
}
.nick-ok {
  width: 96rpx;
  padding: 0;
}
.spacer {
  flex: 1;
}
.coin-bar {
  display: flex;
  align-items: center;
  gap: $pd-space-2;
  padding: $pd-space-2 $pd-space-4;
  border-radius: $pd-radius-chip;
  border: 1px solid $pd-grid-line;
  background: $pd-bg-card;
}
.coin {
  color: $pd-warn;
}
.num {
  color: $pd-ink;
  font-variant-numeric: tabular-nums;
}
.go {
  color: $pd-ink-soft;
}
/* 打卡条（ops §5.1）：扁卡片，可点时 accent 描边 */
.checkin-bar {
  display: flex;
  align-items: center;
  gap: $pd-space-2;
  padding: $pd-space-2 $pd-space-4;
  border-radius: $pd-radius-button;
  border: 1px solid $pd-accent;
  background: $pd-bg-card;
}
.checkin-bar.done {
  border-color: $pd-grid-line;
}
.ck-text {
  font-size: 26rpx;
  color: $pd-ink;
}
.checkin-bar.done .ck-text {
  color: $pd-ink-soft;
}
.rank-card {
  display: flex;
  gap: $pd-space-2;
}
.card-main {
  position: relative;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: $pd-space-1;
  padding: $pd-space-3 $pd-space-6 $pd-space-3 $pd-space-4;
  border-radius: $pd-radius-card;
  background: $pd-bg-card;
  border: 1px solid $pd-grid-line;
}
.tier {
  font-size: $pd-font-title;
  color: $pd-accent;
  letter-spacing: 0.08em;
}
.stars {
  display: flex;
  gap: $pd-space-1;
}
.star {
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
  border: 1px solid $pd-accent;
}
.star.on {
  background: $pd-accent;
}
.meta {
  font-size: $pd-font-caption;
}
.card-main .go {
  position: absolute;
  right: $pd-space-3;
  top: 50%;
}
.board-btn {
  width: 160rpx;
  border-radius: $pd-radius-card;
  background: $pd-bg-card;
  border: 1px solid $pd-grid-line;
  color: $pd-ink-soft;
  font-size: $pd-font-caption;
}
.btn {
  border-radius: $pd-radius-button;
  background: $pd-bg-card;
  color: $pd-ink;
  border: 1px solid $pd-hairline;
  font-size: $pd-font-body;
}
.btn.primary {
  background: $pd-accent;
  color: $pd-on-accent;
  border: none;
}
.btn[disabled] {
  opacity: 0.5;
}
.hero-go {
  padding: $pd-space-4;
  display: flex;
  flex-direction: column;
  gap: $pd-space-1;
  line-height: 1.5;
}
.hero-title {
  font-size: $pd-font-title;
  letter-spacing: 0.12em;
}
.hero-sub {
  font-size: $pd-font-caption;
  opacity: 0.8;
}
.zones {
  display: flex;
  flex-direction: column;
  gap: $pd-space-3;
}
.zone-card {
  display: flex;
  align-items: center;
  gap: $pd-space-2;
  padding: $pd-space-4;
  border-radius: $pd-radius-card;
  background: $pd-bg-card;
  border: 1px solid $pd-grid-line;
}
.zone-title {
  font-size: 17px;
  color: $pd-ink;
}
.zone-sub {
  flex: 1;
  font-size: $pd-font-caption;
}
.card {
  padding: $pd-space-4;
  border-radius: $pd-radius-card;
  background: $pd-bg-card;
  border: 1px solid $pd-grid-line;
}
.card.row {
  display: flex;
  gap: $pd-space-2;
  align-items: center;
}
.grow {
  flex: 1;
}
.field-input {
  background: $pd-bg-raised;
  border: 1px solid $pd-hairline;
  border-radius: $pd-radius-button;
  padding: $pd-space-2 $pd-space-3;
  color: $pd-ink;
  font-size: $pd-font-body;
}
.muted {
  color: $pd-ink-soft;
}
.small {
  font-size: $pd-font-caption;
}
.toast {
  position: fixed;
  left: 50%;
  bottom: 64rpx;
  transform: translateX(-50%);
  padding: $pd-space-2 $pd-space-4;
  border-radius: $pd-radius-chip;
  background: $pd-bg-raised;
  color: $pd-kill;
  font-size: $pd-font-caption;
}
</style>
