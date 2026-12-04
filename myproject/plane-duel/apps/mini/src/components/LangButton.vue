<script setup lang="ts">
/**
 * 语言切换（小程序）：循环 中→EN→日→한。大厅顶条与登录页共用；
 * 选择持久化在 uni storage（i18n/locale.ts），切换即时生效。
 */
import { locale, nextLocale, t } from '../i18n/locale'

const SHORT: Record<string, string> = { zh: '中', en: 'EN', ja: '日', ko: '한' }
</script>

<template>
  <view class="lang-btn" @tap="nextLocale()">
    <text>🌐 {{ SHORT[locale] }}</text>
  </view>
</template>

<style lang="scss" scoped>
@import '../styles/tokens.scss';
.lang-btn {
  padding: $pd-space-1 $pd-space-2;
  border-radius: $pd-radius-chip;
  border: 1px solid $pd-hairline;
  background: $pd-bg-card;
  font-size: 24rpx;
  color: $pd-ink;
  white-space: nowrap;
}
</style>
