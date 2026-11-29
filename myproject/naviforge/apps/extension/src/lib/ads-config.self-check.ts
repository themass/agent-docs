import assert from 'node:assert/strict'

import {
  AD_EMBED_BASE_URL,
  AD_ENABLED_SURFACES,
  adEmbedUrl,
  adsEnabled,
  surfaceAdsEnabled,
} from './ads-config.js'

// AdSense in a browser extension is prohibited — this pins the decision, not a
// rollout state. See docs/store-assets/ads/AD_SLOTS.md (policy note, 2026-11-29).
assert.equal(AD_EMBED_BASE_URL, '')
assert.deepEqual([...AD_ENABLED_SURFACES], [])
assert.equal(adEmbedUrl('options'), null)
assert.equal(adEmbedUrl('agentFeed'), null)
assert.equal(adsEnabled('options'), false)
assert.equal(adsEnabled('ocr'), false)

// Even handed a base URL, nothing enables: the enabled-surface list is empty by
// policy, and no call site can turn an ad on without editing this file's contract.
const base = 'https://example.test/ads/'
for (const surface of ['options', 'ocr', 'screenshot', 'agentFeed', 'agentThinking']) {
  assert.equal(surfaceAdsEnabled(surface, base, AD_ENABLED_SURFACES), false)
  assert.equal(adsEnabled(surface), false)
}

console.log('ads-config.self-check ok')
