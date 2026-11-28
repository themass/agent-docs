# A7 草稿：隐私政策广告段落 + 商店 Data safety 申报要点

状态：**草稿，未合入任何线上文件**。核对结论：`docs/privacy_navi.html`（英文，`lang="en"`）**已有** §6「Advertising」段落（2026-11-06 版已核对线上，见 `CWS_PURPLE_NICKEL_FIX.md`），但**缺退订/广告设置链接**；中文隐私段落不存在。本草稿给出：① 现有英文 §6 的补强句（可直接替换）；② 中文「广告」段落（若隐私页将来出中文版可直接使用）；③ Data safety 申报清单。

---

## 1. 英文补强（替换 `privacy_navi.html` §6 现有段落，行 279–287）

现有段落已说明 iframe/托管页/Cookie，缺的是**用户退订方式**。补强版（新增部分为 Google 广告设置与 aboutads.info 链接）：

```html
      <h2>6. Advertising</h2>
      <p>
        When enabled, NaviForge may show <strong>Google AdSense</strong> display ads inside
        extension pages (side panel, settings, screenshot studio). Ads load in an iframe from
        pages we host—not inside the extension package. Google and its partners may use cookies
        or similar identifiers to serve, personalize, and measure ads. You can opt out of
        personalized advertising in <a href="https://myadcenter.google.com/" rel="noopener noreferrer">Google Ad Settings</a>
        (formerly adssettings.google.com) or at
        <a href="https://www.aboutads.info/choices/" rel="noopener noreferrer">aboutads.info/choices</a>.
        See also <a href="https://policies.google.com/technologies/ads" rel="noopener noreferrer">Google’s advertising policies</a>.
        Ads remain off until we configure AdSense embed URLs in a release.
      </p>
```

## 2. 中文「广告」段落（草稿）

> **广告**
>
> 本扩展可能展示由 **Google AdSense** 提供的第三方展示广告。广告通过 iframe 加载自我们自行托管的网页；广告脚本不在扩展安装包内运行，扩展安装包也不加载任何广告代码。Google 及其合作伙伴在展示广告时可能使用 Cookie 或类似标识，用于广告投放、频次控制、个性化与效果衡量。此类数据由 Google 按其政策处理，而非由我们收集。
>
> 你可以随时：
>
> - 在 [Google 广告设置](https://myadcenter.google.com/)（原 adssettings.google.com）中查看、管理或关闭个性化广告；
> - 访问 [aboutads.info/choices](https://www.aboutads.info/choices/) 退订第三方广告商的 Cookie；
> - 在扩展设置页关闭对应功能面，或卸载扩展。
>
> 未配置广告嵌入地址的版本**不展示任何广告**。更多说明见 [Google 广告政策](https://policies.google.com/technologies/ads)。

## 3. 商店（Chrome Web Developer Dashboard）Data safety 申报要点

前提：申报须与**送审那一版**的实际行为一致。`AD_EMBED_BASE_URL = ''` 的版本不上报广告；开广告的版本送审时同步以下各项。

- [ ] **收集/分享**：勾选 AdSense 对应的「Ad request information」类数据（Web requests、Cookie 或类似标识等），用途选 **Advertising**（表单类目名以当前后台为准）。分享对象：**Google（AdSense）**。
- [ ] **Advertising or other monetization** 声明：广告开启的版本选「是/展示广告」，与隐私政策 §1「Optional ads」、§2「Ad-related identifiers」行、§5「Google (AdSense)」行一致。
- [ ] 隐私政策 URL 与 `apps/extension/src/lib/compliance.ts` 的 `PRIVACY_POLICY_URL` 完全一致（现值 `http://file.ok123find.top/file/privacy_navi.html`；若换 HTTPS 须三处同步：代码、后台、`LAUNCH_CHECKLIST.md`）。
- [ ] 线上隐私页已更新为含退订链接的段落（第 1 节），且与 Data safety 表述逐条对得上。
- [ ] 如 `third_party_navi.html` 未列 AdSense，评估是否补一行（现该页只讲开源组件，可不改，但被问到要能指出隐私政策 §5）。
- [ ] 商店 listing 文案（`store-assets/LISTING_COPY.md`）不含「无广告」类绝对化表述（现状：无此表述，保持）。

## 4. 合入方式（留给主线）

1. 第 1 节替换 `privacy_navi.html` §6（占位/文案类改动，可直接做）；如要中英双语版隐私页，另行决定。
2. `PRIVACY_POLICY.md` 同步对应英文句（两处是镜像）。
3. 广告未上线前，「Ads remain off until…」句式保持现状——它使首版无广告上架与后续开广告不冲突（见 `AD_SLOTS.md`「上架时是否必须开广告？」）。
