/**
 * 一节课的应用层用例：把「取数据 → 建状态机 → 建资产解析器 → 装 ViewModel」这一整套编排从视图里
 * 搬出来（架构规则 A2：views/ 不得 import data/）。
 *
 * 视图只调用 `openLesson(app, workId)`，拿到一个 ctx；ctx 里没有任何 fetch、没有 store 读取、
 * 没有降级策略——这些在打开时已经算好。这样视图可以对着一个假 ctx 单独渲染，数据源换了也不用动页面。
 */
import { STEPS } from '../core/vocab.js';
import { indexBundle } from '../data/facts.js';
import { loadUsage, mapNarration } from '../data/narration.js';
import { budgetFrom, createAssets } from '../data/assets.js';
import { createSession } from '../lesson/session.js';

/**
 * 打开一节可渲染的课。返回 { ok: true, ctx } 或 { ok: false, reason: 'not-ready' | 'failed', retry }。
 * `hooks.onPack(pack)` fires the moment the poem pack lands, so the view can paint the text before the
 * bundle/registry hops finish. A throwing hook never takes the lesson down.
 */
export async function openLesson(app, workId, step, hooks = {}) {
  const { repo, store, tracker, platform } = app;
  // 首屏关键路径只有一次远端往返(pack ~2s)。注册表、朗读 sidecar 都不依赖 lesson entry,
  // 与 entry/pack 同时发出;bundle 只等 entry.bundleHash,一跳。以前它们串在 pack 之后,白加两个往返。
  const baseF = assetBaseOf(app);
  const registryF = repo.assets().catch(() => new Map());
  const usageF = baseF.then(assetBase => loadUsage({ assetBase, workId }));
  let pack, entry;
  try {
    pack = await repo.pack(workId);
    try { hooks.onPack?.(pack); } catch { /* painting the text early must never break the lesson */ }
    entry = await repo.lesson(workId);
    if (!entry) return { ok: false, reason: 'not-ready' };
  } catch {
    return { ok: false, reason: 'failed', retry: true };
  }
  let bundle;
  try { bundle = await repo.bundle(entry.bundleHash); }
  catch { return { ok: false, reason: 'failed', retry: true }; }

  const registry = await registryF;
  const assetBase = await baseF;
  const index = indexBundle(bundle);
  const budget = () => budgetFrom({
    mediaOff: store.get('mediaOff'),
    weak: store.get('net').weak,
    lowMemory: platform.env.lowMemory(),
    reducedMotion: platform.env.reducedMotion(),
  });
  const assets = createAssets({ assets: bundle.assets, registry, budget, assetBase });
  // line -> narration asset. Optional: without it every line is simply text (which is also the caption).
  const narration = mapNarration(await usageF, index, bundle.assets);
  warmSceneImages(assets);

  let session;
  try {
    session = createSession({
      bundle, workId, store, track: e => tracker.track(e),
      entry: STEPS.includes(step) ? step : 'read',
    });
  } catch {
    return { ok: false, reason: 'not-ready' };
  }

  return { ok: true, ctx: baseContext({ app, workId, entry, pack, bundle, index, assets, narration, session }) };
}

/**
 * 降级上报：把「为什么降级」翻译成事件词表里的枚举，同一个原因只报一次。
 * 放在应用层而不是视图，因为它是业务规则（哪些降级值得记录），不是画法。
 */
export function createDegradeReporter({ app, workId, session }) {
  const { store, tracker } = app;
  const seen = new Set();
  return why => {
    const mapped = store.get('mediaOff') ? 'user_off'
      : store.get('net').weak ? 'weak_net'
      : app.platform.env.lowMemory() ? 'low_memory'
      : app.platform.env.reducedMotion() ? 'reduced_motion'
      : (why === 'user_off' ? 'user_off' : 'asset_failed');
    if (!seen.has(mapped)) {
      seen.add(mapped);
      tracker.track({ workId, step: session.step, kind: 'media_degraded', ref: mapped });
    }
    return mapped;
  };
}

function baseContext(fields) {
  return fields;
}

/**
 * assetBase is pinned in runtime-config.js on the deployed build, so this resolves immediately.
 * When that file leaves it bare (dev), main.js's config fetch fills it; wait briefly, then serve
 * without it — media just degrades to text, which is the designed behaviour.
 */
async function assetBaseOf(app) {
  const cfg = app.platform.config;
  if (cfg.assetBase) return cfg.assetBase;
  await Promise.race([app.configReady, new Promise(r => setTimeout(r, null))]).catch(() => {});
  return cfg.assetBase || '';
}

/**
 * The scene picture is the thing a learner notices arriving; fetch it now instead of letting a lazy
 * <img> start it after the step renders. The response lands in the HTTP cache that the <img> then reads.
 */
function warmSceneImages(assets) {
  for (const id of assets.ids()) {
    const r = assets.resolve(id);
    if (r.url && r.mode === 'image') fetch(r.url, { credentials: 'omit' }).catch(() => {});
  }
}
