/**
 * AdSense in a browser extension is prohibited — this file is a policy lock, not a
 * rollout waiting for slot ids. See docs/store-assets/ads/AD_SLOTS.md for the ruling
 * and its sources (2026-11-29). Keep the base empty and the surface list empty.
 */
export const AD_EMBED_BASE_URL = ''

/** One AdSense display unit per row (unique data-ad-slot in the matching HTML file). */
export const AD_SLOT_CATALOG = [
  {
    id: 'NVF-ADS-01',
    surface: 'agentFeed',
    html: 'agent-feed.html',
    label: '侧栏 Agent · 对话流 / 空状态',
  },
  {
    id: 'NVF-ADS-02',
    surface: 'agentThinking',
    html: 'agent-thinking.html',
    label: '侧栏 Agent · Thinking 条下方',
  },
  {
    id: 'NVF-ADS-03',
    surface: 'screenshot',
    html: 'screenshot.html',
    label: '截图工作室',
  },
  {
    id: 'NVF-ADS-04',
    surface: 'options',
    html: 'options.html',
    label: '设置控制台顶栏',
  },
  {
    id: 'NVF-ADS-05',
    surface: 'ocr',
    html: 'ocr.html',
    label: 'ToolKit 工具区（含 OCR 入口）',
  },
] as const

export type AdSurface = (typeof AD_SLOT_CATALOG)[number]['surface']

const SURFACE_HTML: Record<AdSurface, string> = {
  agentFeed: 'agent-feed.html',
  agentThinking: 'agent-thinking.html',
  screenshot: 'screenshot.html',
  options: 'options.html',
  ocr: 'ocr.html',
}

/**
 * Empty by policy: AdSense forbids distributing its ads through browser extensions,
 * and forbids the shape this design used (your page with ads + your app framing it).
 * Do not add surfaces here; the self-check asserts this list stays empty.
 */
export const AD_ENABLED_SURFACES: readonly AdSurface[] = []

export function adEmbedUrl(surface: AdSurface): string | null {
  const base = AD_EMBED_BASE_URL.trim().replace(/\/$/, '')
  if (!base) return null
  return `${base}/${SURFACE_HTML[surface]}`
}

export function surfaceAdsEnabled(
  surface: AdSurface,
  baseUrl: string,
  enabled: readonly AdSurface[]
): boolean {
  if (!baseUrl.trim()) return false
  return enabled.includes(surface)
}

export function adsEnabled(surface: AdSurface): boolean {
  return surfaceAdsEnabled(surface, AD_EMBED_BASE_URL, AD_ENABLED_SURFACES)
}
