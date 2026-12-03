<script setup lang="ts">
/**
 * 大厅（spec §6.5 信息架构）：顶部金币条 → 段位卡 → 主按钮"开始对决"（上次档位）
 * → 四专区卡（2/3/4 人 + 好友房展开房号输入）。token 全走 styles.css 的 --pd-*。
 * 上次选择持久化在 localStorage（换设备/清缓存回 2 人）。
 */
import { onMounted, ref } from 'vue'
import { checkinBarText, sanitizeNickname, type CheckinView } from '@plane-duel/shared'
import type { GameStore } from '../net/store'
import type { SocketHandle } from '../net/socket'
import { getVpnToken, saveNickname } from '../net/socket'
import { fetchCheckin, postCheckin } from '../net/http'
import RankCard from '../components/RankCard.vue'
import CoinBar from '../components/CoinBar.vue'
import ZoneThumb from '../components/ZoneThumb.vue'
import { fx } from '../fx/fx'

const props = defineProps<{ store: GameStore; socket: SocketHandle }>()
const s = props.store.state

const LAST_KEY = 'plane-duel:lastCapacity'
function readLast(): 2 | 3 | 4 {
  const v = Number(localStorage.getItem(LAST_KEY))
  return v === 3 || v === 4 ? v : 2
}
const lastCapacity = ref<2 | 3 | 4>(readLast())

const code = ref('')
const roomOpen = ref(false)
const editingNick = ref(false)
const nickDraft = ref('')
// P6：大厅的静音开关（全局持久化在 fx 单例里）
const muted = ref(fx.muted)

const emit = defineEmits<{
  zone: [capacity: 2 | 3 | 4]
  campaign: []
  profile: []
  rankList: []
  coin: []
}>()

// 打卡条（ops spec §5.1）：拉不到（旧 jar 无 /coins/checkin、网络错、无 token）就整条隐藏，
// 大厅与改动前一致；点击即打卡，成功后余额进 store（金币条跟着走）。
const checkin = ref<CheckinView | null>(null)
const checkingIn = ref(false)
onMounted(() => {
  fetchCheckin(getVpnToken())
    .then((v) => (checkin.value = v))
    .catch(() => (checkin.value = null))
})
async function doCheckin() {
  if (checkingIn.value || checkin.value === null || !checkin.value.canCheckin) return
  checkingIn.value = true
  try {
    const r = await postCheckin(getVpnToken())
    s.coins = r.balance
    checkin.value = { streak: r.streak, canCheckin: false, nextReward: r.nextReward }
    fx.play('tap')
  } catch {
    // 打卡失败不动条（服务端幂等，重再点安全）
  } finally {
    checkingIn.value = false
  }
}

function enterZone(c: 2 | 3 | 4) {
  fx.play('tap')
  lastCapacity.value = c
  localStorage.setItem(LAST_KEY, String(c))
  emit('zone', c)
}

function joinRoom() {
  const c = code.value.trim()
  if (!/^\d{6}$/.test(c)) {
    s.error = '请输入 6 位数字房间号'
    return
  }
  fx.play('tap')
  props.socket.send({ type: 'joinRoom', roomCode: c })
}

function onCodeInput(e: Event) {
  code.value = (e.target as HTMLInputElement).value.replace(/\D/g, '').slice(0, 6)
}

function startEditNick() {
  nickDraft.value = s.nickname
  editingNick.value = true
}

function commitNick() {
  editingNick.value = false
  const name = sanitizeNickname(nickDraft.value, '')
  if (!name || name === s.nickname) return
  s.nickname = name
  saveNickname(name)
  props.socket.send({ type: 'setNickname', nickname: name })
}

const ZONES = [
  { capacity: 2 as const, title: '2 人对决', sub: '轮流开炮 · 先击落对方机头者胜' },
  { capacity: 3 as const, title: '3 人混战', sub: '同时开炮 · 一炮打所有人' },
  { capacity: 4 as const, title: '4 人混战', sub: '同时开炮 · 最后存活者胜' },
]
const LAST_TITLE = ZONES.find(z => z.capacity === lastCapacity.value)?.title ?? '2 人对决'
</script>

<template>
  <section class="lobby">
    <!-- 顶部条：昵称改名 + 金币条 + 静音（§6.5 金币条在顶） -->
    <div class="topbar">
      <button v-if="!editingNick" type="button" class="nick-btn" @click="startEditNick">
        {{ s.nickname || '…' }} <span class="muted small">改名</span>
      </button>
      <div v-else class="nick-edit">
        <input
          v-model="nickDraft"
          class="nick-input"
          maxlength="12"
          aria-label="昵称"
          @keyup.enter="commitNick"
        />
        <button type="button" class="btn primary nick-ok" @click="commitNick">好</button>
      </div>
      <div class="spacer" />
      <CoinBar :store="props.store" @open="emit('coin')" />
      <button
        type="button"
        class="sound-btn"
        :aria-label="muted ? '开启音效' : '静音'"
        :aria-pressed="muted"
        @click="muted = !muted; fx.setMuted(muted)"
      >
        {{ muted ? '🔇' : '🔊' }}
      </button>
    </div>

    <!-- 打卡条（ops §5.1）：topbar 与段位卡之间；服务端态拿不到就整条不渲染 -->
    <button
      v-if="checkin !== null"
      type="button"
      class="checkin-bar"
      :class="{ done: !checkin.canCheckin }"
      :disabled="checkingIn || !checkin.canCheckin"
      @click="doCheckin"
    >
      <span class="ck-mark" aria-hidden="true">{{ checkin.canCheckin ? '📅' : '✅' }}</span>
      <span class="ck-text">{{ checkinBarText(checkin) }}</span>
    </button>

    <RankCard :store="props.store" @open="emit('profile')" @rank-list="emit('rankList')" />

    <!-- 主按钮：上次档位一键开局（§6.4 按压 0.97 + 光泽扫过在 .btn.primary） -->
    <button type="button" class="btn primary hero-go" @click="enterZone(lastCapacity)">
      <span class="hero-title">开始对决</span>
      <span class="hero-sub">上次：{{ LAST_TITLE }}</span>
    </button>

    <!-- 四专区卡（§6.5）：三模式 + 好友房（展开房号输入） -->
    <div class="zones">
      <button
        v-for="z in ZONES"
        :key="z.capacity"
        type="button"
        class="zone-card"
        @click="enterZone(z.capacity)"
      >
        <!-- 微型棋盘预览：装饰用（标准棋盘底，机位标记 = 对手数），参数在专区页选档位时给全 -->
        <ZoneThumb :size="10" :planes="z.capacity - 1" />
        <span class="zone-title">{{ z.title }}</span>
        <span class="zone-sub muted">{{ z.sub }}</span>
        <span class="zone-go" aria-hidden="true">›</span>
      </button>

      <button
        type="button"
        class="zone-card"
        :aria-expanded="roomOpen"
        @click="roomOpen = !roomOpen"
      >
        <span class="zone-title">好友房</span>
        <span class="zone-sub muted">6 位房号 · 和朋友开黑</span>
        <span class="zone-go" aria-hidden="true">{{ roomOpen ? '⌄' : '›' }}</span>
      </button>

      <!-- 闯关入口（ops §5.5）：单人 PvE 打电脑，章→关递进解锁 -->
      <button type="button" class="zone-card" @click="emit('campaign')">
        <span class="zone-title">闯关</span>
        <span class="zone-sub muted">打电脑 · 一关一关解锁</span>
        <span class="zone-go" aria-hidden="true">›</span>
      </button>
    </div>

    <div v-if="roomOpen" class="card">
      <label class="sr-only" for="room-code">房间号</label>
      <input
        id="room-code"
        class="input"
        inputmode="numeric"
        maxlength="6"
        placeholder="6 位房间号"
        :value="code"
        aria-label="房间号"
        @input="onCodeInput"
        @keyup.enter="joinRoom"
      />
      <button type="button" class="btn" :disabled="code.length !== 6" @click="joinRoom">加入好友房</button>
    </div>
  </section>
</template>

<style scoped>
.lobby {
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-3);
}
/* 打卡条（ops §5.1）：一条扁卡片，可点时 accent 描边 */
.checkin-bar {
  display: flex;
  align-items: center;
  gap: var(--pd-space-2);
  padding: 10px var(--pd-space-4);
  border: 1px solid var(--pd-accent);
  border-radius: var(--pd-radius-btn);
  background: var(--pd-card);
  color: var(--pd-ink);
  font: inherit;
  font-size: 14px;
  text-align: left;
  cursor: pointer;
  box-shadow: var(--pd-ring);
  transition: transform 80ms ease;
}
.checkin-bar:active:not(:disabled) {
  transform: scale(0.98);
}
.checkin-bar.done {
  border-color: var(--pd-grid-line);
  color: var(--pd-ink-soft);
  cursor: default;
}
.topbar {
  display: flex;
  align-items: center;
  gap: var(--pd-space-2);
  padding: var(--pd-space-1) 0;
}
.nick-btn {
  background: none;
  border: 0;
  padding: var(--pd-space-1) var(--pd-space-2);
  font-size: 14px;
  color: var(--pd-ink);
  cursor: pointer;
}
.small {
  font-size: 12px;
}
.nick-edit {
  display: flex;
  gap: var(--pd-space-2);
  max-width: 280px;
}
.nick-input {
  flex: 1;
  min-width: 0;
  padding: var(--pd-space-2) var(--pd-space-3);
  border-radius: var(--pd-radius-btn);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-sea-bottom);
  color: var(--pd-ink);
  font-size: 15px;
}
.nick-ok {
  width: auto;
  padding: var(--pd-space-2) var(--pd-space-4);
  font-size: 14px;
}
.spacer {
  flex: 1;
}
.sound-btn {
  width: 34px;
  height: 34px;
  padding: 0;
  border-radius: var(--pd-radius-chip);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-card);
  font-size: 15px;
  line-height: 1;
  cursor: pointer;
  box-shadow: var(--pd-ring);
}

/* 主按钮：display 字大号 + 副行"上次档位"（§6.4 光泽扫过在 .btn.primary 全局态） */
.hero-go {
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-1);
  padding: var(--pd-space-4);
}
.hero-title {
  font-family: var(--font-display);
  font-size: 26px;
  font-weight: 700;
  letter-spacing: 0.14em;
}
.hero-sub {
  font-size: 12px;
  opacity: 0.75;
  font-variant-numeric: tabular-nums;
}

.zones {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--pd-space-3);
}
.zone-card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-1);
  align-items: flex-start;
  width: 100%;
  padding: var(--pd-space-4) 36px var(--pd-space-4) var(--pd-space-4);
  border-radius: var(--pd-radius-card);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-card);
  color: var(--pd-ink);
  text-align: left;
  cursor: pointer;
  box-shadow: var(--pd-shadow);
  transition: border-color 120ms ease, background-color 120ms ease, transform 80ms ease;
}
.zone-card:active {
  transform: scale(0.97);
}
@media (hover: hover) {
  .zone-card:hover {
    border-color: var(--pd-accent);
    background: var(--pd-raised);
  }
}
.zone-title {
  font-family: var(--font-display);
  font-size: 18px;
  letter-spacing: 0.08em;
}
.zone-sub {
  font-size: 12px;
  line-height: 1.45;
}
.zone-go {
  position: absolute;
  right: var(--pd-space-4);
  top: 50%;
  transform: translateY(-50%);
  font-size: 20px;
  color: var(--pd-ink-soft);
}
.card {
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-3);
}
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
  border: 0;
}
</style>
