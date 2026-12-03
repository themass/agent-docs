<script setup lang="ts">
/**
 * 闯关（ops spec §5.5，与 H5 Campaign.vue 同语义）：章 → 关地图，三态。
 *
 * 目录走 shared CAMPAIGN_LEVELS（V005 种子同值）；进度 = store.campaign
 * （页面 onLoad 发 campaign.state 请求，socket 推回）。工具页守卫同款：
 * 不在 routeView 世界观里，落进对局链就被接走（点可打的关即进桌链）。
 */
import { computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { CAMPAIGN_LEVELS, campaignGroups } from '@plane-duel/shared'
import { ensureSession } from '../../net/session'
import { useAwayGuard } from '../../use-route-guard'
import { t } from '../../i18n/locale'

const { store, socket } = ensureSession()
const s = store.state
useAwayGuard()

onLoad(() => socket.send({ type: 'campaignStateRequest' }))

const groups = computed(() => campaignGroups(CAMPAIGN_LEVELS, s.campaign?.levels ?? []))

function startLevel(seq: number) {
  socket.send({ type: 'campaignStart', seq })
}
</script>

<template>
  <view class="campaign">
    <view class="head">
      <text class="title">{{ t('campaign.title') }}</text>
    </view>

    <view v-for="g in groups" :key="g.chapter" class="chapter">
      <text class="chapter-title muted">{{ t('campaign.chapterN', { n: g.chapter }) }}</text>
      <view class="levels">
        <view
          v-for="item in g.items"
          :key="item.level.seq"
          class="level"
          :class="item.state"
          @tap="startLevel(item.level.seq)"
        >
          <text class="lv-name">{{ t('campaign.levelN', { n: item.level.seq }) }}</text>
          <text class="lv-mark">{{ item.state === 'cleared' ? '✓' : item.state === 'locked' ? '🔒' : '▶' }}</text>
        </view>
      </view>
    </view>

    <text class="muted small">{{ t('campaign.strictRule') }}</text>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.campaign {
  padding: $pd-space-3;
  display: flex;
  flex-direction: column;
  gap: $pd-space-4;
}
.title {
  font-size: 40rpx;
  color: $pd-ink;
  font-weight: 700;
}
.chapter-title {
  display: block;
  font-size: 26rpx;
  margin-bottom: $pd-space-2;
}
.levels {
  display: flex;
  flex-wrap: wrap;
  gap: $pd-space-2;
}
.level {
  width: calc((100% - 4 * #{$pd-space-2}) / 5);
  aspect-ratio: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2rpx;
  border-radius: $pd-radius-button;
  border: 1px solid $pd-grid-line;
  background: $pd-bg-card;
}
.level.available {
  border-color: $pd-accent;
}
.lv-name {
  font-size: 20rpx;
  color: $pd-ink;
}
.lv-mark {
  font-size: 28rpx;
  color: $pd-ink-soft;
}
.level.available .lv-mark {
  color: $pd-accent;
}
.level.cleared .lv-mark {
  color: $pd-ok;
}
.level.locked {
  opacity: 0.4;
}
.muted {
  color: $pd-ink-soft;
}
.small {
  font-size: 12px;
}
</style>
