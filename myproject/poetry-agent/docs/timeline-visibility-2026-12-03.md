# 时间轴可见性判定：诗不铸造系年，也不借作者的年份（2026-12-03）

## 事实（全部代码/库核实，非推测）

1. 学生端时间轴的读法（`PoetryMapper.timeline`，vvv-poetry）要求作品行自己：
   `time_precision!='UNKNOWN'` 且 `start_year`、`end_year` 都非空。
   前端再过滤一遍（`timeline.js visible()`：`timePrecision!=='UNKNOWN' && startYear!=null`）。
2. 库里 58 首有背景的诗：**只有 1 首**有年份；57 首 `UNKNOWN`。
   时间轴现在全线只有 8 行可见（DYNASTY 1、EVENT 2、EXPERIENCE 1、PERSON 2、THEME 1、WORK 1）。
3. 「作者→诗」关系其实存在：`poetry_work_author` 128 行、覆盖 128 首；
   其中 24 首的作者有生卒年（66 个 PERSON 里 25 个有 span）。
   ——此前我记的「没有 author→poem 关系」是错的，缺的只是作品行自己的年份字段。
4. 前端画法：WORK 画成**点**（`tl-point`，取 `startYear`），PERSON/PERIOD 画条。
   所以若把作者生卒年（如 701—762）抄进作品行，`约 701—762年` 会被画在
   李白一生跨度的起点上——**读者会读成「这首诗写于 701 年」**。这是伪造，
   比不可见更糟。

## 判定

- **维持不铸造系年**（产品底线：每句史实有出处，演绎标明）。
- **不把作者 span 抄进 WORK 行**（同上，画法会撒谎）。
- 放量（publish 通道翻 status）不会改变这一点：年份门与发布门是两个门。

## 可走的路（按改动从小到大，均未动工）

A. **不改代码**：接受时间轴现阶段是「事件+人物」轴，诗靠作品页/搜索到达。
   诚实但时间轴单薄——58 首打磨过的诗在主打页上看不见。
B. **给诗落一个有出处的年代**：仅对能考的诗（选本排序、本事系年有文献的），
   出处立源、locator 齐全后进 APPROXIMATE/RANGE。这是内容线，逐首做工，
   大部分诗做不出（这正是我们不铸造的原因）。
C. **时间轴按作者定位诗（需要改 Java+前端）**：新增一路查询——WORK 经
   `poetry_work_author`→PERSON 的 span 参与时间窗筛选，返回时带
   `positionedBy:'author'` 标记；前端画点时用作者段的某个中立位置
   （如作者 span 中点），aria-label/卡片写「系年不详，按作者年代放置」。
   不写 WORK.start_year（库里仍 UNKNOWN），撒谎风险由文案钉死。
   涉及：PoetryMapper 新查询、PoetryCatalog/ContentService 透传、
   StudentModels 加字段、timeline.js 渲染分支。

推荐 C：它把「不铸造」与「看得见」同时保住，代价是两端各一小组改动 + 一条
必须同步的口径（放置≠写作）。动工前需与审核线确认 `positionedBy` 的措辞。

## 附记：C 案已实施（2026-12-03）

- 后端（testserverV `testjava_springboot`）：`PoetryMapper.authorPositioned` 新查询 —— WORK 经
  `poetry_work_author`（**attribution='ACCEPTED'**）连到已发布 PERSON，作者 span 与时间窗重叠才返回；
  作品的 `time_precision` 仍是 UNKNOWN、年份列仍是 NULL，SQL 里不碰 WORK 行。
  关键发现：线上 ACCEPTED 恰好就是已发布作品的三条，其余 125 条 work_author 是 PENDING——
  **放置自动骑在审核门上**，审核线放量一首，时间轴多一首（现在可放置 24 首）。
- 载荷：`Timeline.authorPositioned`（分页）带 id/title/authorId/authorName/作者生卒/
  `positionedBy:'AUTHOR'`。**故意不传 positionYear**——放哪儿是表现层决定，不是事实。
- 前端：`core/time.js positionedItem()` 把点放在作者 span **中点**（中点本身拒绝选年份），
  `spanText` 强制输出「系年不详，按作者年代放置（杜甫 712—770年）」，轴上画空心斜体点
  （`.tl-placed`），列表/摘要同一文案。浏览器已验证两种模式；点它出摘要卡，不误导为年份。
- 测试：vvv-poetry 116 绿（含门语义：PENDING→不出现、未发布作者/作品→不出现、窗口不重叠→不出现），
  vvv-student 40 绿，前端 30 绿。
