# 诗词学生端线上性能基线（2026-12-02，首份）

**这是第一份基线。** 此前的「首包与开场延迟优化」（deepagents/docs `11eb730a`）没有任何
前后数字——没有基线，之后的每项优化都无法证明有效。本文件就是那条底线，测量方法与
数据都在，任何人可复跑。

## 测法

开发机 curl，目标 `https://studio.sspacee.com`（学生端 /app/ 由 Java :8888 直接服务，
nginx 反代）。每项 3 次取 min/典型值；`-w` 取 curl 计时。复跑：

```bash
B=https://studio.sspacee.com
for p in /app/index.html /app/src/main.js /app/public/runtime-config.js /app/sw.js; do
  curl -s -o /dev/null -H 'Accept-Encoding: gzip' \
    -w "$p ttfb=%{time_starttransfer} tot=%{time_total} b=%{size_download}\n" "$B$p"; done
for a in "api/student/v1/works" "api/student/v1/timeline?fromYear=618&toYear=907&limit=100" \
         "api/student/v1/works/work-chun-wang/pack" "api/student/v1/works/work-chun-wang/lesson"; do
  curl -s -o /dev/null -w "$a ttfb=%{time_starttransfer} tot=%{time_total}\n" "$B/$a"; done
```

## 2026-12-02 实测（开发机 → 应用机，境外链路）

| 项 | TTFB | 说明 |
|---|---|---|
| /app/index.html | 1.08–2.40s（tls 0.52–2.11s） | 2.1 KB，`Cache-Control: no-cache`（预期） |
| /app/src/main.js | 1.81s | 5.9 KB，**no-cache**（见下 ⚠） |
| /app/public/runtime-config.js | 0.81s | 502 B，no-cache |
| /app/sw.js | 0.68s | `no-store`（预期） |
| GET /api/student/v1/works | 1.12–1.73s | 969 B |
| GET timeline(618–907) | 1.37s | 3.5 KB |
| GET works/work-chun-wang/pack | 2.29–3.92s | 最慢的一条腿 |
| GET works/work-chun-wang/lesson | 1.31–2.55s | 只回 bundleHash，14 KB bundle 走 /bundles/ |
| /app/poems/（SEO 落地页） | 0.83s | 4 KB |

## 结论与可动项

1. **RTT 主导，不是服务端慢**：同一条腿三次相差可达 2 倍，tls 握手一项就 0.5–2.1s。
   服务端处理时间从应用机本机看都 <50ms 量级。移动端真机在国内走国内节点才是主路径，
   这份基线的价值是**同链路可比**，不是绝对值达标。
2. **~~⚠ 静态源码 no-cache~~ 判定作废（同日核实）**：这条写的时候只看了响应头。
   实际链条是：Java `StudentStaticResources` 默认对 `/app/**` 发**一年 immutable**，
   nginx（studio-site-https.conf `location ~ ^/app/(src|public)/`）**故意**
   `proxy_hide_header` 后改 `no-cache`，注释写明原因：**build.mjs 不做文件名内容哈希**
   （稳定名 src/main.js 等），一年缓存 = 任何部署对回访者永久不可见——那是此前的
   断站根因，不是现状缺陷。sw.js 按 `VERSION`（xs-v7）换缓存代际，SHELL 六件预缓存，
   更新路径已经是闭的。**要上长缓存，前置条件是 build.mjs 先做文件名哈希**
   （重写全部 import 说明符 + SHELL 清单 + index.html 引用），不是改一行头。
   回访的真实成本是 SHELL 六件各一次 304 条件往返——RTT 主导时这才是可感知的开销，
   对症的是国内节点/CDN，不是缓存头。
3. **pack 是最慢 API 腿（2.3–3.9s）**：4.7 KB 响应。若真机基线同样突出，先查
   `StudentContentMapper` 的 pack 查询而不是网络。
4. 下一份基线应在**国内线路**测（真机或国内跳板），并加 LCP/开场（openLesson→首帧）
   两端数字；方法沿用本文件。
