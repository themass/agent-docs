<script setup lang="ts">
import { onLaunch } from '@dcloudio/uni-app'

onLaunch(() => {
  // 冷启动：token 存 storage（uni.getStorageSync('pd_token')），
  // 有 token 直接进大厅；登录页在 pages.json 首屏兜底未登录态。
})
</script>

<template>
  <view />
</template>

<style lang="scss">
/* 全局：页面底色与文字色取 tokens.scss（§6.1） */
@import './styles/tokens.scss';
page {
  background: $pd-bg-body;
  color: $pd-ink;
  font-size: $pd-font-body;
  line-height: 1.5;
}
</style>
