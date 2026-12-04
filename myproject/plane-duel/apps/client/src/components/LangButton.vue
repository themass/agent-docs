<script setup lang="ts">
/**
 * 语言切换：循环 中→EN→日→한（点一下换一个）。
 * 大厅顶条与登录页共用；选择持久化（i18n/locale.ts），切换即时生效。
 * 顶条空间窄：用短标签 + 完整母语名做 aria-label。
 */
import { locale, nextLocale, t } from '../i18n/locale'

const SHORT: Record<string, string> = { zh: '中', en: 'EN', ja: '日', ko: '한' }
</script>

<template>
  <button
    type="button"
    class="lang-btn"
    :aria-label="t('aria.langSwitch')"
    @click="nextLocale()"
  >
    🌐 {{ SHORT[locale] }}
  </button>
</template>

<style scoped>
.lang-btn {
  padding: var(--pd-space-1) var(--pd-space-2);
  border-radius: var(--pd-radius-chip);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-card);
  font-size: 12px;
  line-height: 1.4;
  color: var(--pd-ink);
  cursor: pointer;
  box-shadow: var(--pd-ring);
  white-space: nowrap;
}
</style>
