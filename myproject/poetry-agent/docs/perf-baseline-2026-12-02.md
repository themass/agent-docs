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
2. **⚠ 静态源码 no-cache**：`/app/src/*.js` 是带内容哈希需求的静态文件，现在每个都
   `no-cache`（Java StudentStaticResources 现行头）。每次回访都要重新条件拉取全部
   kernel 模块。改进方向（未做）：`src/` 长缓存 + index.html 保持 no-cache；
   改前先确认 sw.js 的 SHELL 缓存策略不会与之打架。
3. **pack 是最慢 API 腿（2.3–3.9s）**：4.7 KB 响应。若真机基线同样突出，先查
   `StudentContentMapper` 的 pack 查询而不是网络。
4. 下一份基线应在**国内线路**测（真机或国内跳板），并加 LCP/开场（openLesson→首帧）
   两端数字；方法沿用本文件。
