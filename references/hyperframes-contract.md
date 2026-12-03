# HyperFrames 工程契约与校验

`assets/index.base.tpl` 是唯一骨架（只含 `<!--SCENES-->` 占位）；`build_scenes.py` 把骨架与 `scenes/` 分片拼成 `index.html`（幂等），`build_index.py` 负责生成 S04+ 分片。以下约定都已固化，不要重新设计。

## 1. 目录结构

```
新项目/
├── 分镜稿.md                ← assets/storyboard.base.md（唯一分镜交付格式）
├── source.txt / *.png       原图素材（build_index.py 会复制到 production/assets/）
└── production/
    ├── index.html           根合成（由 build_scenes.py 从骨架 + 分片拼装）
    ├── index.base.tpl       骨架模板（扩展名必须为 .tpl，避免被识别成第二个根合成）
    ├── scenes/s01.html…     每镜 section 分片（字幕区用 CAPTIONS 标记）
    ├── scenes/s01.js…       每镜时间轴（动画必须用 T(镜,句读,比例) 锚定）
    ├── build_voice.py / build_align.py / build_scenes.py / build_index.py
    ├── check_structure.py / check_timing.py / check_sync.py
    ├── align.json           句读文本 + 边界（字幕与动画唯一时间源）
    ├── sync_expect.json     选择器 → 约定句读（新增动画必须登记）
    ├── jobs.json            配音输入（text / display_text 分离）
    ├── voice_timings.json   ffprobe 回读的真实时长
    ├── timeline.json        镜头边界（真实音轨驱动）
    ├── audio/S01.mp3 …       逐镜配音
    ├── cover/               封面（按需）
    ├── assets/               原图
    ├── vendor/gsap.min.js    本地 GSAP，预览不依赖 CDN
    ├── chattts/              自包含 ChatTTS 能力
    ├── package.json / hyperframes.json
    └── README.md
```

## 2. data-* 契约

| 元素 | 必需属性 |
|---|---|
| `#root` | `data-composition-id="main"` `data-start="0"` `data-duration="<总长>"` `data-width="1080"` `data-height="1920"` |
| 每镜 `<section>` | `id="sNN"` `class="scene clip"` `data-start` `data-duration` `data-track-index="0"` |
| 每轨 `<audio>` | `id="voice-sNN"` `class="clip"` `src` `preload="auto"` `data-start` `data-duration` `data-media-start="0"` `data-volume="1"` `data-track-index="1"` |

`<audio>` **必须有 `id`**，否则 lint 报「缺少渲染 ID」。

## 3. GSAP 契约

```js
const tl = gsap.timeline({ paused: true });
// … tl.to / tl.fromTo …
window.__timelines = window.__timelines || {};
window.__timelines.main = tl;
tl.seek(0);
```

- GSAP 用本地 `vendor/gsap.min.js`，**不引 CDN**
- 动效时间用绝对值：`scene.start + scene.audio * ratio`
- 缩放/展开类必须 `tl.fromTo(el, {scaleX:0}, {scaleX:1, ...}, at)`，不要在 CSS 里写 `transform: scaleX(0)`（会与 GSAP 冲突，lint 报错）
- 伪元素不能被 tween，用真实子元素替代

## 4. 时间轴公式（脚本计算，禁止手写）

```
audio_i    = ffprobe 实测时长（voice_timings.json）
scene_i    = audio_i + tailSeconds(0.1)
start_i    = start_{i-1} + scene_{i-1}      # start_0 = 0
总长        = Σ scene_i
```

起点累进、镜间缝隙 **0**。`index.html` 的 root 总长、section 起止、audio、JS 常量由 `build_scenes.py` 从 `voice_timings.json` + `align.json` 注入；`timeline.json` / `README.md` 由 `build_index.py` 输出 —— 早期手写 10 处导致音轨变更后的音画不同步，不要重演。

> `tailSeconds > 0` 时「场景时长」严格说是「语音 + 尾留」而非完全相等；语音与语音之间仍是无缝衔接。用户要绝对零尾留时置 0。

## 5. 单行字幕机制

骨架里的 `splitCaptions()` 在运行时执行：

1. canvas 取 `.caption` 的 computed font
2. `maxWidth = group.clientWidth - 84`
3. 逐 token 累加 `measureText`，超宽就切成新段（句末标点跟随前段）
4. 保留 `<em>` 强调词并重新挂到切后的段
5. 移除原始节点

`captions()` 按 `align.json` 的句读窗口排时间（窗口内再按字符权重细分），淡入 0.14s / 淡出 0.12s。动画触发统一用 `T(镜, 句读序号, 句内比例)`；字幕与动画都不得出现手写秒数（`check_timing.py` 拦截）。

校验：Chrome `--headless --virtual-time-budget=4000 --dump-dom` 抓 `.caption`，应 **0 处 `<br>`**、段数符合预期、最长段不溢出。

## 6. lint 常见报错与修法

| 报错 | 修法 |
|---|---|
| 音频缺少渲染 ID | 给 `<audio>` 加 `id="voice-sNN"` |
| CSS `transform` 与 GSAP 变换冲突 | 删 CSS 里的 `transform: scaleX(0)`，改用 `tl.fromTo()` 给初值 |
| 字体声明问题 | 简化 `font-family` 为 `-apple-system, BlinkMacSystemFont, Arial, sans-serif` |
| 小字对比度不足 | 加 `font-weight: 700`，**不改色板** |
| 「建议拆成子合成」 | Studio 编辑建议，不影响预览/渲染，可忽略 |
| 出现第二个根合成 | 把骨架改名为 `.tpl`（不要留 `index.base.html`） |
| `overlapping_clips_same_track`（渲染时）：`clip ending at 61.42400000000001s overlaps with clip starting at 61.424s` | `start + sceneDuration` 与下一镜 `start` 的浮点误差，实测 diff 仅 7e-15 / 2.8e-14 秒，远小于 1 帧；忽略即可，不影响画面。根治可在 `build_index.py` 用整数毫秒累进 `start` |
| `font_family_without_font_face`（渲染时）：`-apple-system, blinkmacsystemfont` | 静态检查不认系统字体名，但编译器会 `Injected deterministic @font-face rules`，实际渲染正常；抽帧目检中文无豆腐块、字体为干净 sans 即通过，无需改 CSS |

## 7. 校验命令（串联跑，只报结论）

```bash
cd production
npm run lint                                    # 0 error
npm run validate                                # 无控制台错误 + WCAG AA 对比度
npx --yes hyperframes snapshot --at <边界点> --no-end -o /tmp/snaps
# 边界点取「每镜 start + sceneDuration*0.62」及切镜前后 0.2s
find . -type f \( -iname '*.mp4' -o -iname '*.webm' -o -iname '*.mov' \)   # 必须为空
```

## 8. 预览与渲染（导出）

默认直接交付现有 `index.html` / `review.html`，不启动静态检查服务、不探测端口。只有用户明确要求官方预览时才运行：

```bash
cd production && npm run dev     # http://localhost:3002/#project/production
```

官方预览受限时直接交付文件，不再启动备用静态服务器。关键帧目检使用无头浏览器直接读取文件路径。

`hyperframes render` **仅在用户明确批准「导出 / 渲染 / 出 MP4」后**执行。门禁阶段一律不产出视频文件。

```bash
cd production
npx --yes hyperframes render . --output "renders/<片名>.mp4" \
  --fps 30 --quality standard --resolution portrait
```

5 分钟片长约 9386 帧，本机 12 核 / 4 workers 实测耗时约 6 分钟，建议后台运行。

**导出后必做验证**（不要只看日志的 `completed`）：

```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate -of json "renders/<片名>.mp4"
# 抽 3–6 个时间点拼 contact sheet 目检：字体、单行字幕、黑帧、溢出
ffmpeg -v error -ss 3 -i "renders/<片名>.mp4" -frames:v 1 /tmp/check.png -y
```

### 渲染期两个已知 lint error（无害，不必重渲染）

- `overlapping_clips_same_track`：浮点边界（见上表），diff 远小于 1 帧
- `font_family_without_font_face`：编译器已注入 deterministic `@font-face`，目检通过即可
- `overlapping_gsap_tweens` / `composition_file_too_large` / `timeline_track_too_dense`：warning，未开 `--strict` 时不阻断

> 实测（2026-11-25）：17 镜 / 312.853s 工程导出为 1080×1920 / 30fps / H.264 + AAC 48kHz 双声道 / 312.87s / 22.6 MB；6 帧目检无豆腐块、无黑帧、字幕单行、暖白/森林绿/橙批注色板正确。

导出后同步更新 `timeline.json` 的 `rendered` 字段与 `README.md` 的成片说明；如重跑 `build_index.py`，这两处描述会按模板重建，成片文件本身不受影响。

## 9. 音 / 字 / 画三者一致性契约

「一个分镜有 A/B/C 三部分，语音到 B 时字幕仍是 A」与「语音、字幕到 B 时画面仍是 A」是两类不同的失配，成因不同。三者必须各有**独立基准**，不能互相自证。

### 9.1 三层基准

| 层 | 事实源 | 由谁产出 | 由谁校验 |
|---|---|---|---|
| 音 | `audio/SNN.mp3` + `asr_cache.json` 词级时间戳 | `build_voice.py` / `build_align.py` | `check_av.py` |
| 字 | `align.json` 句读边界 | `build_align.py` → `captions()` | `check_sync.py` 断言 1/2 |
| 画 | `reveal.json` 逐元素语义锚点 | `build_index.py` → `sync_expect.json` → `index.base.tpl` | `check_sync.py` 断言 3/4 |

**为什么必须三个基准**：`check_sync.py` 断言 1/2 用 `align.json` 自己的边界采样字幕 —— 边界一旦偏了（ASR 不可用走字数估算、或局部同音误识），探针会在错误时刻看到「按同样错误边界排的字幕」而判绿。`sync_expect.json` 若由线性公式自动生成，则成了「自己出题自己判卷」。两个自证循环都要从外部打断。

### 9.2 失配一：语音到 B、字幕仍是 A

根因是 `align.json` 边界偏晚。`build_align.py` 有两条路径：

- `align=asr`：Whisper 词级时间戳 + difflib 匹配 → 准确
- `align=pause`：字符权重等比例 + silencedetect 停顿吸附 → **估算**，可能偏 1 秒以上

`check_av.py` 用 `asr_cache.json`（按音频 SHA 命中）反查每个句读首字的真实发声时刻，与 `align.json` 边界比对，偏差 > `EDITORIAL_AV_TOL`（默认 0.8s）即报错，并指出「字幕会滞后 / 提前于语音」。它**不拿 align.json 的边界当基准**，因此能打断自证循环。

ASR 把某个字听成同音字时（如「团队」→「坦率」、「另外」→「然后」），该句读会因「覆盖不足」跳过并列 warn —— 这是 ASR 基准的已知局限，需人工试听，**不要据此放宽容差**；脚本只取该句读内部的匹配字，绝不跨界往前找，否则会产生假阳性。

**兜底模式**：构建输出出现「对齐=停顿」，或 `check_av.py` 报 `asr_cache 未命中` 时，该镜字幕未经独立验证，交付前必须人工试听（见 `voice-chattts.md §7`）。

### 9.3 失配二：语音 / 字幕到 B、画面仍是 A

早期 `build_index.py` 把 N 个 `.gx-rev` 元素按 DOM 顺序线性摊到 M 个句读窗口：

```python
clauses = [min(int(i / n_rev * span), span - 1) for i in range(n_rev)]
```

`index.base.tpl` 用同一公式决定点亮时刻，`sync_expect.json` 又由它生成 —— 约定本身就是错的，校验永远绿。

现在改为：`reveal.json` 逐元素登记「这个画面块在讲哪句旁白」（句读索引），`build_index.py` 优先用它；未登记的镜退回线性公式并打印 `[warn]`。`check_sync.py` 断言 5 校验激活时刻，断言 3/4 在 20/50/80% 采样点读运行时 `opacity`，确认「该亮的都亮了、未讲的仍为 0」。

**填写规程（每镜必做）**：
1. 读分镜稿该镜「旁白」，按与 `build_align.py` 相同的标点规则切成句读，编号 `0..M-1`
2. 打开 `scenes/sNN.html`，按 DOM 顺序列出所有 `class="gx-rev"` 元素
3. 逐个元素判断它对应哪句旁白，填索引（允许重复；**不要把 DOM 顺序当句读顺序**）
4. `build_index.py` 会 assert 数组长度 == 元素数、索引 < 句读数

### 9.4 焦点切换（按镜可选）

默认「累加式点亮」：已讲述元素从 `opacity:0` 淡入到 1 后不淡出；**未讲述元素必须保持 0，不得用 `.14` 提前占位**。提前占位会被用户识别为“动效与语音字幕时机不一致”。

在 `build_index.py` 的 `S = [...]` 该镜加 `switch=True`，section 会带 `data-reveal-switch`：`index.base.tpl` 把同句读的元素并成一组一起亮，切到下一组时上一组淡出到 `0`。`check_sync.py` 断言 4 会额外检查切换式镜不得残留更早句读的可见元素。

### 9.5 校验入口

```bash
cd production
npm run check          # 已含 check_sync.py（4 类断言）+ check_av.py（语音基准）
npm run check:av       # 单独跑语音基准
```

`check_sync.py` 五类断言：① 字幕补间落在句读窗口 ② 20/50/80% 采样点可见字幕属于当前句读 ③ 50/80% 采样点该亮的 `.gx-rev` 均已点亮 ④ **未到句读的 `.gx-rev` 在 20/50/80% 采样点 `opacity≈0`**（切换式镜旧元素也淡出到 0）⑤ 动画激活时刻落在约定窗口。

### 9.6 用户手改页面的定点返工契约

当用户说“我修改了 `index.html`，基于最新内容改，不要覆盖”，生成链立即切换为**手改保护模式**：

- **事实源**：磁盘最新 `index.html`；不是 `index.base.tpl`、`scenes/`、备份或记忆中的旧版本。
- **禁止操作**：`build_index.py`、`build_scenes.py`，以及任何会先构建的 `npm run check`；禁止从备份整页恢复后叠加旧补丁。
- **允许操作**：备份最新文件；精确编辑目标 `<section>`、对应 CSS/JS、句读与同步数据、真实时长相关属性；单独运行四个 `check_*.py`。
- **补丁要求**：只匹配唯一片段；替换前断言命中次数；写入前保留备份；不重排无关 HTML/CSS/JS，不格式化整页。
- **时间更新**：音轨变化必须更新 root/section/audio 的 `data-start`、`data-duration`、JS 场景常量、`timeline.json` 和审阅播放器范围。由 ffprobe 结果计算，不手写估计值。
- **完整性证明**：归一化目标镜与时间属性后做 diff，必须得到“目标镜之外未变化”。只口头说“没覆盖”不算完成。
- **失败恢复**：补丁异常时恢复本次备份，再修正补丁重做；不要把语法损坏或半成品页面作为交付。

### 9.7 出现顺序的逐元素规程

1. 读取真实 ASR 句读，逐句写出“这句话在讲哪个画面元素”。
2. 元素顺序不得按 DOM 均分；同一句出现多个元素时按语义先后设置 `T(sNN, 句读, 比例)`。
3. 句首是铺垫、关键词在中后段时（如“自动化不能替代，定期人工复测”），用句内约 `0.28` 或独立 `fromTo` 延迟，不能一张口就显示关键词。
4. 未点亮元素 `opacity:0`；点亮后接近 1。用浏览器读取计算样式验证，不能只靠静态截图判断。
5. 至少验证“出现前 / 出现后”两个时间点，并记录各自 `opacity`；同时确认目标帧字幕就是对应语句。

### 9.8 素材与图形化验收

- 原图复制进 `assets/` 不等于使用；必须确认最终页面存在实际 `<img>` 引用且关键帧可见。
- 新闻证据图保留原始事实，只裁切、加边框、批注；方法图按色板重绘时保留原结构、层级、箭头和阶段关系。
- 每镜优先一个主动作：流水线、闸门、路径、台账、权限轨道、实验台、闭环；避免标题＋多张文字卡的 PPT 式堆叠。
- 长流程镜必须验证前后语义连续，不能为了图形化删掉观众照做所需的步骤。
