# 扩展内 Google 广告——**已归档，政策禁止**

**完整设计与归档理由：** [`AD_SLOTS.md`](AD_SLOTS.md)

- AdSense 明文禁止在浏览器扩展内投放（也禁止「自己的广告页 + 自己的 app iframe
  加载」形状）。2026-11-29 决定不接入。
- `AD_EMBED_BASE_URL = ''` 与空 `AD_ENABLED_SURFACES` 由 self-check 钉死。
- `ad-banner.tsx` 组件保留但无任何挂载点；不要重新挂载。
- 广告变现现在在 web 面：见 `docs/myproject/job-come/frontend/web/lib/ads/slots.ts`。
