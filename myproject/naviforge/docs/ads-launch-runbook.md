# 广告接入 Runbook（NVF-ADS-01 … 05）

**日期：2026-11-29。** 目的：把「等 AdSense ID」这段等待期能确定的东西全部固定下来——填 ID 时是**纯填空**，不再有决策。

权威设计文档仍是 [`store-assets/ads/AD_SLOTS.md`](store-assets/ads/AD_SLOTS.md)；上架勾选在 [`LAUNCH_CHECKLIST.md`](LAUNCH_CHECKLIST.md) §F；台账在 `job-come/docs/operations/REMAINING-WORK.md` §五。本文件只补「执行就绪」层，不替代它们。

状态前提（已核对）：`AD_EMBED_BASE_URL = ''`（`apps/extension/src/lib/ads-config.ts:7`）→ **当前不渲染任何广告**；`AD_ENABLED_SURFACES = ['options', 'ocr', 'screenshot']`（同文件 `:58`）；5 个 HTML 的广告块仍在 HTML 注释里，ID 仍是占位。

---

## 0. 2026-11-29 线上只读探测结果（curl，见 §4 命令原文）

| 探测 | 结果 | 含义 |
|---|---|---|
| `GET http(s)://file.ok123find.top/file/ads/{5 个文件}` | **全部 404**（http/https 都是 nginx 默认 404，153 字节） | A5 未做；目录 `/file/ads/` 本身也 404（`/file/` 是 200） |
| `GET https://file.ok123find.top/file/privacy_navi.html` | **200**，`ssl_verify_result=0`（证书有效），带 `Strict-Transport-Security: max-age=31536000` | 该主机 **HTTPS 可用** |
| `GET http://…/file/privacy_navi.html` | **200**，无跳转（`redirect_url` 空） | nginx **没有** http→https 强跳；HSTS 头虽在，但首次访问仍是 http |
| 响应头里 `X-Frame-Options` / `Content-Security-Policy` | **两者都没有**（200 与 404 响应都没有） | A2 的「允许 iframe 嵌入」这一半**当前已满足**，无需改 nginx |
| `GET https://ok123find.top/ads.txt`（apex） | **200**：`google.com, pub-6599725010915516, DIRECT, f08c47fec0942fa0` | apex 已有 ads.txt，说明存在一个 AdSense 发布商账号（**状态仍未确认**，A1 归你） |
| `GET https://file.ok123find.top/ads.txt`（广告页所在主机根） | **404** | **缺**。广告页挂在 `file.ok123find.top`，ads.txt 必须在**这个主机**根路径；见 §3-A3 步骤 6 |
| 线上 privacy 页 §6「Advertising」 | **已存在**（行 279–287），与仓库 `docs/privacy_navi.html` 逐行一致（只差一个行尾空行）；**不含** myadcenter / aboutads 退订链接 | A7 草稿（`privacy-ads-draft.md` §1）的补强句仍是需要的改动，线上与仓库同步上传 |

**结论性选择（写死在这里，填 ID 时不再讨论）：**

1. **base URL 用 HTTPS**：`https://file.ok123find.top/file/ads`。证书有效、HSTS 已在，没理由用 http。（`PRIVACY_POLICY_URL` 仍是 http——那是另一件事，见 §6。）
2. **广告单元选 responsive/horizontal，不选固定 728×90**（§3-A3 步骤 2）。
3. **iframe 高度 72px → 90px：改**（§3-A3 步骤 3）。

---

## 1. 现在就能做的（不需要任何 ID）

| # | 动作 | 位置 / 做法 | 谁 |
|---|---|---|---|
| N1 | 决定 base URL = `https://file.ok123find.top/file/ads` | 已定，见 §0 | 已定 |
| N2 | 把 iframe 高度从 72 改到 90 | `apps/extension/src/styles/global.css:276`（见 §3-A3 步骤 3）——**本轮不改**，等开广告那一版和 `AD_EMBED_BASE_URL` 一起提 | 主线，随 A6 |
| N3 | 在 AdSense 后台按 §3-A3 的步骤建单元、拿 slot ID | 后台操作 | 你 |
| N4 | 在 `file.ok123find.top` 根放 `ads.txt` | §3-A3 步骤 6 | 你（服务器） |
| N5 | 上传前用 §4 的 curl 清单自检 | 命令现成 | 你 |
| N6 | A7 隐私页补强（退订链接）+ Data safety 清单 | 草稿 `privacy-ads-draft.md` §1/§3，可直接合入仓库（纯文案，不依赖 ID） | 主线合入，你上传 |

---

## 2. 等 ID 的：填空表（执行就绪）

### 2.1 你要给的三样东西

| 记号 | 是什么 | 从哪拿 | 出现次数 |
|---|---|---|---|
| `<PUB>` | 发布商 ID 的数字部分（**不含** `ca-pub-` 前缀；填入时保留前缀） | AdSense 后台「设置 → 你的发布商 ID」；apex `ads.txt` 里是 `pub-6599725010915516`，**以后台为准** | 每文件 **2 次**（`data-ad-client` + 脚本 URL 的 `?client=`）→ 5 文件共 10 处 |
| `<SLOT-03>` `<SLOT-04>` `<SLOT-05>` | 第一波 3 个展示单元的 `data-ad-slot` | AdSense → 广告 → 展示广告单元 → 代码里的 `data-ad-slot` | 各 1 次 |
| （可后补）`<SLOT-01>` `<SLOT-02>` | 第二波 / 不建议开 | 同上 | 各 1 次 |

**5 个文件当前 sha256（上传后比对用；填 ID 会变）：**

```
cb26d54a62276c845fa4593921db05e36ec60e36eecc16a514ce94a42fc86998  options.html       (928 B)
c3fb25a7c1e84f2fa8ec5360f199c5a5080fb54d80c0d680f38dc36442368673  ocr.html           (918 B)
a001f2e2888d68a5fbb12b5d38f3b1216433777b5627dab49d8c1408cb316065  screenshot.html    (925 B)
d7321ba9e372da4fd2f85b812a86e79ca729f32f377e36370bf8ebaf805c2a67  agent-feed.html    (946 B)
43816b3c82005ed7fb005318a6bc23c971ddc7568ca008e7aa5fa43c2a406bfb  agent-thinking.html (947 B)
```

### 2.2 第一波 = NVF-ADS-03 / 04 / 05 → 哪三个文件

| 单元 | 文件（全路径） | 挂载点（扩展侧，已在代码里） | 默认开？ |
|---|---|---|---|
| **NVF-ADS-04** | `/Users/gqli/work/deepagents/docs/myproject/naviforge/docs/store-assets/ads/options.html` | `apps/extension/src/entrypoints/options/App.tsx:1028`（`className="options-ad-banner"`） | 开 |
| **NVF-ADS-05** | `…/docs/store-assets/ads/ocr.html` | `apps/extension/src/entrypoints/options/toolkit-panel.tsx:592`（`className="toolkit-ad-slot"`） | 开 |
| **NVF-ADS-03** | `…/docs/store-assets/ads/screenshot.html` | `apps/extension/src/modules/screenshot-studio/editor/ScreenshotEditor.tsx:421`（编辑区 `<header>` 内，`className="mt-2"`） | 开 |

第二波（本轮不动）：`NVF-ADS-01` → `agent-feed.html`，挂 `components/chat/message-list.tsx:106`（**只在空状态**，`size="compact"`），要先把 `'agentFeed'` 加进 `AD_ENABLED_SURFACES`。
不建议开：`NVF-ADS-02` → `agent-thinking.html`，挂 `message-list.tsx:288`。

### 2.3 每文件确切改动（行号 + 当前字符串 → 目标形态）

5 个文件结构完全相同（均 25 行），改动点行号一致。以 `options.html` 为例（NVF-ADS-05/03 只有 slot 记号和 L11 注释文字不同）：

| 行 | 当前字符串（逐字） | 目标形态 |
|---|---|---|
| 9 | `    .wrap { max-width: 728px; margin: 0 auto; padding: 4px; min-height: 50px; }` | **可选**：`min-height: 50px` → `min-height: 90px`（防广告到位时的跳动）。`agent-feed/agent-thinking` 这里是 `padding: 2px`，其它不变 |
| 11 | `  <!-- NVF-ADS-04 · options 控制台顶栏 · 独立 data-ad-slot -->` | **不动**（这是识别标记） |
| 15 | `    <!--` | **删除**（解注释起点） |
| 16 | `    <ins class="adsbygoogle" style="display:block"` | 不动 |
| 17 | `      data-ad-client="ca-pub-XXXXXXXXXXXXXXXX"` | `      data-ad-client="ca-pub-<PUB>"` |
| 18 | `      data-ad-slot="PASTE_SLOT_NVF-ADS-04"` | `      data-ad-slot="<SLOT-04>"` |
| 19 | `      data-ad-format="horizontal" data-full-width-responsive="true"></ins>` | 不动（与 A3 选的 responsive/horizontal 对应） |
| 20 | `    <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-XXXXXXXXXXXXXXXX" crossorigin="anonymous"></script>` | 同一行，只把 `client=ca-pub-XXXXXXXXXXXXXXXX` → `client=ca-pub-<PUB>` |
| 21 | `    <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>` | 不动（**每文件只有 1 个 push**） |
| 22 | `    -->` | **删除**（解注释终点） |

**注意占位出现次数**：`ca-pub-XXXXXXXXXXXXXXXX` 在 L17 与 L20 各一次（2 次/文件），`PASTE_SLOT_NVF-ADS-0x` 只在 L18 一次。**只填 ID 不解注释 = 不会有广告**（这是 A4 的坑）。

### 2.4 一条命令填完 3 个文件（BSD sed；GNU 去掉 `-i ''` 里的空串）

```bash
cd /Users/gqli/work/deepagents/docs/myproject/naviforge/docs/store-assets/ads
PUB=0000000000000000          # ← 换成后台的发布商数字
SLOT03=0000000001; SLOT04=0000000002; SLOT05=0000000003   # ← 换成后台 slot
sed -i '' -e "s/ca-pub-XXXXXXXXXXXXXXXX/ca-pub-$PUB/g" -e "s/PASTE_SLOT_NVF-ADS-03/$SLOT03/" \
        -e '/^    <!--$/d' -e '/^    -->$/d' screenshot.html
sed -i '' -e "s/ca-pub-XXXXXXXXXXXXXXXX/ca-pub-$PUB/g" -e "s/PASTE_SLOT_NVF-ADS-04/$SLOT04/" \
        -e '/^    <!--$/d' -e '/^    -->$/d' options.html
sed -i '' -e "s/ca-pub-XXXXXXXXXXXXXXXX/ca-pub-$PUB/g" -e "s/PASTE_SLOT_NVF-ADS-05/$SLOT05/" \
        -e '/^    <!--$/d' -e '/^    -->$/d' ocr.html
# 自检：下面必须全部输出 0
grep -c 'ca-pub-XXXXXXXXXXXXXXXX\|PASTE_SLOT' options.html ocr.html screenshot.html
grep -c '^    <!--$\|^    -->$' options.html ocr.html screenshot.html
# 自检：每文件应恰有 1 个 <ins>、1 个 push
grep -c '<ins class="adsbygoogle"' options.html ocr.html screenshot.html
```

`/^    <!--$/d` 只匹配 L15（4 空格 + 纯注释符），不会误删 L11 的标记注释（2 空格 + 文字）。

**填 ID 不会挂 `npm run check`**：仓库里没有任何脚本/测试断言这些 HTML 内容（`grep -rn "PASTE_SLOT\|ca-pub" scripts apps/extension/src tests packages` 无命中）。挂 check 的是 `ads-config.ts` 一侧——见 §5。

---

## 3. 用户后台操作（AdSense / 服务器 / 商店）

### A3 · 建展示广告单元：尺寸怎么选（照做）

1. AdSense → **广告（Ads）→ 展示广告单元（Display ad units）→ 新建**。第一波只建 **3 个**，名字直接用 `NVF-ADS-04 options` / `NVF-ADS-05 toolkit-ocr` / `NVF-ADS-03 screenshot`——名字对不上号是后期最大的坑。
2. **格式选「自适应 / 响应式（Responsive）」，方向 horizontal**；不要选固定 `728×90`。理由：HTML 里已经写死 `data-ad-format="horizontal" data-full-width-responsive="true"`（L19），固定尺寸单元和这个组合不匹配，窄窗口下会留白或出横向滚动。
3. **iframe 高度：改，72 → 90。**
   - 现状：`apps/extension/src/styles/global.css:272-278` — `.ad-banner-frame { display:block; width:100%; min-height:50px; height:72px; border:0 }`。
   - 结论：改成 `height: 90px`（`min-height: 50px` 保持）。**一行改动**（`:276`），第一波 3 个面共用这个类，改一次够。
   - 为什么：AdSense 对水平/横幅格式的建议可视高度是 90px；iframe 不会自动长高（`ad-banner.tsx` 不监听 postMessage 调高），72px 会把 90 高素材裁掉约 18px，或直接让 AdSense 不选该格式。
   - 安全性：没有任何 self-check 断言 CSS 高度，改 CSS 不影响 `npm run check`。
   - **compact 变体（`global.css:284-287`，`height: 60px`）本轮不动**——那是第二波 `agentFeed`（`message-list.tsx:106` 用 `size="compact"`）的位；等真要开 01 时按 320×50 或窄横条定，再决定是否同步改高。
   - 挂载容器宽度都够 728：options 页 `.page { width: min(1160px, calc(100% - 68px)) }`（`entrypoints/options/styles.css:59`）、`.control-center:not(.embedded) { min-width: 760px }`（同文件 `:25`）；HTML 内 `.wrap` 自己 `max-width: 728px` 封顶。`toolkit-ad-slot` 在 CSS 里**没有专门规则**（只有 `.options-ad-banner { margin-bottom: 20px }` 在 `styles.css:60`）——宽度继承 `.page`，不需要补样式。
4. **每个单元一个独立 slot ID，绝不复用。** 01/02 现在可以先不建；将来建也必须各自新 slot（`AD_SLOTS.md` 已硬性要求）。
5. 把「单元名 → slot ID」抄进本文件 §2.1 的表，或直接交给我们（填 ID 的输入就是 §2.1 三样）。
6. **补 `ads.txt`（新增，必须）**：AdSense 要求 ads.txt 在**投放广告页所在主机**的根。广告页在 `file.ok123find.top`，而 `https://file.ok123find.top/ads.txt` 现在 **404**。放到 `file.ok123find.top` 站点根，内容与 apex 一致：
   ```
   google.com, pub-<PUB>, DIRECT, f08c47fec0942fa0
   ```
   （apex `https://ok123find.top/ads.txt` 已存在且是 `pub-6599725010915516`。）缺这个不会让页面报错，会让 AdSense 认为发布商未授权 → 不投广告 / 收益归零。

### A2 · 服务器允许 iframe 嵌入 —— 当前已满足，保持即可

`file.ok123find.top` 现在 **既没有 `X-Frame-Options`，也没有 `Content-Security-Policy: frame-ancestors`**（200 与 404 响应都验过），所以扩展 iframe 能加载。上传 5 个文件后**再验一次**（§4 C2）：如果 nginx 加了全局 `add_header X-Frame-Options DENY` 或 CSP，广告会被浏览器挡掉，扩展里表现为「只有灰框没有广告」。

扩展侧不用改：manifest 的 CSP 已允许，`apps/extension/wxt.config.ts:80-83`
`extension_pages: "script-src 'self' 'wasm-unsafe-eval'; object-src 'self'; frame-src http: https:"`——`frame-src http: https:` 覆盖 http/https 两种 base URL。`host_permissions: ['http://*/*', 'https://*/*']`（`:53`）也已覆盖，不需要额外申请主机权限。

### A5 · 上传后自检（§4）+ A8/A9

上传（5 个文件齐全，路径见 §4 C1）→ 跑 §4 → `npm run check` → `npm run zip` → 开发者后台上传新版 → 自测 A9：设置页顶部 / Toolkit 工具列表下方 / 截图工作室编辑区**有** iframe；Agent 对话与 Thinking 条下**没有**。

### A7 · 隐私页与 Data safety

线上隐私页 §6 已有广告段，**缺退订链接**（myadcenter / aboutads.info 计数 0）。改动见 `privacy-ads-draft.md` §1（替换 `privacy_navi.html` L279–287），Data safety 申报清单见同文件 §3。合入与上传节奏跟 A5/A6 同一版。

---

## 4. curl 验证命令清单（只读；已跑过的结果写在旁边）

### C1 · 文件可访问（http 与 https 都验）

```bash
for f in options ocr screenshot agent-feed agent-thinking; do
  printf "%-16s http=" "$f"
  curl -sS -o /dev/null -w "%{http_code}" --max-time 15 "http://file.ok123find.top/file/ads/$f.html"
  printf "  https="
  curl -sS -o /dev/null -w "%{http_code}\n" --max-time 15 "https://file.ok123find.top/file/ads/$f.html"
done
```
期望（上传后）：10 个 `200`。**2026-11-29 实跑：10 个 `404`**（目录 `/file/ads/` 也 404；`/file/` 是 200）→ A5 未做。

### C2 · 没有 X-Frame-Options / frame-ancestors（A2）

```bash
for f in options ocr screenshot; do
  echo "== $f"
  curl -sS -D - -o /dev/null --max-time 15 "https://file.ok123find.top/file/ads/$f.html" \
    | tr -d '\r' | grep -iE 'x-frame-options|content-security-policy'
  echo "(空 = 未设置 = 允许嵌入)"
done
```
**2026-11-29 实跑（对现有 200 页与 404 响应）：无 `X-Frame-Options`，无 `Content-Security-Policy`。** 只有 `Server: nginx/1.24.0`、`Strict-Transport-Security`、`ETag`、`Accept-Ranges`。

### C3 · 服务器上的文件确实是「填了 ID 的版本」（防上传旧文件）

```bash
PUB=0000000000000000   # 你的发布商数字
for f in options ocr screenshot; do
  printf "%-14s placeholders=" "$f"
  curl -sS --max-time 15 "https://file.ok123find.top/file/ads/$f.html" \
    | grep -c 'ca-pub-XXXXXXXXXXXXXXXX\|PASTE_SLOT'
done
# 再看真实 ID 落地
curl -sS --max-time 15 "https://file.ok123find.top/file/ads/options.html" | grep -o 'ca-pub-[0-9]*\|data-ad-slot="[0-9]*"'
```
期望：占位计数 **0**，且出现 `ca-pub-<PUB>` 与 `data-ad-slot="<SLOT-04>"`。占位 >0 = 上传的是未填版本；有注释包裹（解注释失败）时浏览器不报错但**不出广告**——用 C5 抓广告响应确认。

### C4 · ads.txt 在广告页主机根（A3 步骤 6）

```bash
curl -sS -D - --max-time 15 "https://file.ok123find.top/ads.txt" | tr -d '\r' | head -6
```
期望：`200` + `google.com, pub-<PUB>, DIRECT, f08c47fec0942fa0`。**2026-11-29 实跑：404**（apex `https://ok123find.top/ads.txt` 是 200，内容如上，pub `6599725010915516`）。

### C5 · 上传的字节数与本地一致（可选，抓半截上传）

```bash
curl -sS -D - -o /dev/null --max-time 15 "https://file.ok123find.top/file/ads/options.html" \
  | tr -d '\r' | grep -iE 'content-length|etag|last-modified'
```
未填 ID 时本地字节数：`options 928 / ocr 918 / screenshot 925 / agent-feed 946 / agent-thinking 947`（填 ID 后会变大：每文件约 +（PUB 位数×2 + slot 位数）−（占位 16×2 + 22）… 实际以填完本地 `wc -c` 为准；比对 http 与 https 的 `ETag` 是否一致，可确认不是不同副本）。

### C6 · HTTPS 证书与 http 是否强跳（base URL 选择依据）

```bash
curl -sS -o /dev/null -w "ssl_verify_result=%{ssl_verify_result}\n" --max-time 15 "https://file.ok123find.top/file/privacy_navi.html"
curl -sS -o /dev/null -w "http_code=%{http_code} redirect=%{redirect_url}\n" --max-time 15 "http://file.ok123find.top/file/privacy_navi.html"
```
**2026-11-29 实跑：`ssl_verify_result=0`（证书可信）；http 是 `200` 且 `redirect=` 空（不跳 https）。** → base URL 用 https（§0 结论 1）；http 也能工作但没必要。

---

## 5. 开广告那一版必须**同一提交**改的两处（否则 `npm run check` 必挂）

| 文件 | 行 | 现在 | 开广告时 |
|---|---|---|---|
| `apps/extension/src/lib/ads-config.ts` | `:7` | `export const AD_EMBED_BASE_URL = ''` | `= 'https://file.ok123find.top/file/ads'`（结尾不写 `/`；`adEmbedUrl()` 会 `replace(/\/$/, '')`） |
| `apps/extension/src/lib/ads-config.self-check.ts` | `:11` | `assert.equal(AD_EMBED_BASE_URL, '')` | 改成断言新值（如 `assert.equal(AD_EMBED_BASE_URL, 'https://file.ok123find.top/file/ads')`），并同步 `:12` `assert.equal(adEmbedUrl('options'), null)`、`:13` `assert.equal(adsEnabled('options'), false)` 这两条依赖空 base 的断言 |
| `apps/extension/src/styles/global.css` | `:276` | `height: 72px;` | `height: 90px;`（§3-A3 步骤 3） |

`AD_ENABLED_SURFACES`（`ads-config.ts:58`）第一波保持 `['options', 'ocr', 'screenshot']`；self-check `:15` 也断言这个数组，别误动。第二波加 `'agentFeed'` 时两处同步。

**不要**在 content script、popup、登录回调、`apps/host` 加广告；**扩展包内不加载 `adsbygoogle.js`**（只存在于这 5 个托管 HTML 里）。

---

## 6. 顺带记下的相邻事实（不在本轮范围，但会被问到）

- `PRIVACY_POLICY_URL = 'http://file.ok123find.top/file/privacy_navi.html'`（`apps/extension/src/lib/compliance.ts:5`）—— **http**。该主机 HTTPS 可用（§0），若要换 https：代码、Chrome 开发者后台「隐私权政策」字段、`LAUNCH_CHECKLIST.md` 三处必须同时改，且线上文件路径不变。
- 待观察风险（不是已知缺陷）：广告页由 `chrome-extension://` 顶层文档里的 iframe 加载，Referer 不是普通网页来源。AdSense 有可能不投或投受限素材，**扩展里不会报错**，只表现为框子空白。A9 自测时打开 DevTools 看 iframe 内 `adsbygoogle` 是否返回素材（有无 `adsbygoogle.js` 请求 / `googleads.g.doubleclick.net` 响应），别只看「有没有灰框」。
- `LAUNCH_CHECKLIST.md` §F 的勾选项与本 runbook 一一对应；上线时按 §F 走，本文件只补「确切改哪一行」。

---

## 7. 交接：三条线各自的下一步

| 线 | 内容 |
|---|---|
| **等用户给** | ① `ca-pub`（后台的发布商数字）② `data-ad-slot` × 3（NVF-ADS-03/04/05）③ 上传确认（5 个 HTML + `ads.txt` 已放到 `file.ok123find.top`，并跑过 §4 C1/C2/C3/C4） |
| **等 ID 后我们做** | §2.3/§2.4 填 3 个 HTML；§5 三行改动（base URL + self-check 断言 + CSS 90px）同一提交 |
| **现在就能做** | §1 N3（后台建单元）、N4（放 `ads.txt`）、N6（隐私页补强合入）；§3-A3 全部照做即可拿到 ID |

---

## 8. 台账 §五 待主线应用的改动（本 worker 未写入）

本 worker 尝试直接编辑 `/Users/gqli/work/deepagents/docs/myproject/job-come/docs/operations/REMAINING-WORK.md` §五，被 PreToolUse hook 拦下（hook 声称本会话在 worktree `…/job-come/.claude/worktrees/mystifying-shirley-395a1c`，但该路径不存在，`git rev-parse --show-toplevel` = `/Users/gqli/work/deepagents/docs`，分支 `main`）。**未强行绕过**，改动文本留在这里，由主线落地。

只改 §五 的 A2、A3 两行（替换现有两行），A1/A5/A8/A9 的「你」不变：

```markdown
| A2 | 发布商页 HTTPS，允许扩展 iframe 嵌入（不设 `X-Frame-Options: DENY`） | **未完成**（服务器侧）。2026-11-29 只读探测：`file.ok123find.top` 现有响应**既无 `X-Frame-Options` 也无 CSP `frame-ancestors`**，HTTPS 证书有效（带 HSTS）——A2 这一半**当前已满足**；5 个文件上传后按 runbook §4 C2 复验，别被后加的全局 `add_header` 破坏。 | 你 |
| A3 | 为 NVF-ADS-03、04、05 建互不相同的展示广告单元 | **未完成**（5 个 HTML 中 `data-ad-slot` 仍是 `PASTE_SLOT_NVF-ADS-0x`）。2026-11-29 新增子项：**`https://file.ok123find.top/ads.txt` 是 404**（apex `https://ok123find.top/ads.txt` 已存在：`google.com, pub-6599725010915516, DIRECT, f08c47fec0942fa0`）——ads.txt 必须在**投放广告页所在主机**根，缺了 AdSense 视为未授权、不投广告。单元格式选 **responsive/horizontal**，不要固定 728×90。 | 你 |
```

A5 行末可加一句：`2026-11-29 探测：5 个 …/file/ads/*.html 全 404（http/https 均 nginx 默认 404），/file/ads/ 目录也不存在。`

§五 末尾那条「2026-11-28 复核补充」后可再接一行：

```markdown
**2026-11-29 补充（ads 支线，执行就绪）**：填空与解注释的确切行号、curl 自检清单、AdSense 建站步骤（含 ads.txt 必须放 `file.ok123find.top` 根）与「iframe 72→90 改 `global.css:276`」的结论，全在 `myproject/naviforge/docs/ads-launch-runbook.md`。base URL 定 `https://file.ok123find.top/file/ads`。开广告那一版必须**同一提交**改 `ads-config.ts:7` + `ads-config.self-check.ts:11`（并同步该文件 `:12`、`:13` 两条依赖空 base 的断言）。
```

