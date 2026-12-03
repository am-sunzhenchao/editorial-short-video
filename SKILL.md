---
name: editorial-short-video
agent_created: true
description: 制作「编辑式 / 纸媒批注风」中文竖版 1080×1920 科普短视频（微信视频号 / 抖音）。当用户要做同类知识解释 / 科普片，且需复用既有视觉语言（暖白纸面、森林绿正文、橙色批注框选、书单与索引卡、翻页路径点亮）时使用；也用于此类项目的分镜稿、ChatTTS gentle_female 配音、HyperFrames 动效、单行字幕、封面 cover 与分阶段 review 任一环节。本 skill 已自包含 ChatTTS 配音能力与封面规范，**不需要再读取 vertical-short-video-production 或其他视频 skill**。
---

# 编辑式竖版科普短视频制作

## 0. 第一原则：复制优先于生成（省 token）

**这个 skill 存在的最大理由是省 token。** 后续制作新片时，绝大多数代码 / CSS / 配置 / 规范都是**固化的资产**，用 `cp` 复制即可，绝不让模型重新生成一遍。

token 的主要消耗点，按大小排序：

| 消耗点 | 固化后的做法 |
|---|---|
| 重写画面骨架 CSS / GSAP / 字幕机制 | 复制 `assets/index.base.tpl`（骨架）＋ `assets/scenes/` 样例分片，只写每镜内容片段 |
| 重新设计分镜稿格式与校验规则 | 复制 `assets/storyboard.base.md`，只填内容；结构、旁白同步与衔接由 `story_parser.py` 校验 |
| 手写配音脚本、时长计算、时间轴数字 | 跑 `build_voice.py` + `build_index.py`，数字由 ffprobe 回读注入 |
| 逐镜试听、比对音色、反复重生成 | 固定 `seed=42` + `prompt=""`，一次加载模型批量生成全片 |
| 把 lint / validate / 截图的大输出灌进上下文 | 命令后接 `\| tail -N`，只报结论 |
| 重新推导视觉语言 / 踩坑 / 封面规范 | 读本 skill 的 `references/`（已整合，不用读外部 skill） |

**模型只需要创作「内容」**：分镜旁白、每镜的分镜词与动效描述、封面文案。其余一律复制 / 脚本化。

可复制的是**版式 / 代码 / 参数**，不是内容本身：封面文案来自当前封面简报与项目元数据，`assets/` 里没有任何可复用的封面文案；封面阶段不自动读取 `source.txt` / `source.md` / `分镜稿.md §04`（见 `references/cover-spec.md`）。

## 1. 一键初始化

```bash
~/.codeflicker/skills/editorial-short-video/scripts/init-project.sh /path/to/新项目
```

这一条命令完成：复制 `assets/` 到 `production/`、`chattts/` 到 `production/chattts/`、生成 `分镜稿.md` 骨架、建好 `audio/ cover/ assets/ vendor/` 目录。其中 **`cover/` 是空目录**——封面按需交付，不预置任何文件（见 `references/cover-spec.md §1`）。之后把素材（`source.txt` + PNG）放进项目根目录即可开工。

资产清单见 §7；每个文件是否需要改动，见 `references/token-economy.md`。

## 2. 固定约束（不要重新讨论）

- 画布 **1080×1920**，发布 **微信视频号**，目标读者＝对主题有兴趣的非专业读者
- 配音 **ChatTTS `gentle_female`**，`speaker_file = 3_gentle_female_v2.txt`
- **`manual_seed = 42`**、**显式 `prompt = ""`**（缺一会导致音色漂移或语速变慢，见 `references/voice-chattts.md`）
- `tailSeconds = 0.1`：场景时长 = 实测语音时长 + 0.1，语音之间无缝
- 视觉语言以 `references/visual-language.md` 为准（暖白 / 森林绿 / 橙批注 / 鼠尾草 / 书脊黄，禁粒子发光，底部 250px 安全区）
- **封面文案来自当前封面简报与项目元数据**：标题必须是非问句陈述句 / 判断句，生成方法见 `references/title-strategy.md`，版式与约束见 `references/cover-spec.md`；封面阶段不自动读取 `source.txt` / `source.md` / `分镜稿.md §04`
- **音 / 字 / 画三层各有独立基准**：音轨 ASR 词级时间戳 → `align.json` 句读边界 → `reveal.json` 画面锚点；禁止互相自证（见 `references/hyperframes-contract.md §9`）
- **分镜稿只写 Markdown（`.md`）**：新项目不得生成 HTML 分镜稿；HTML 仅用于后续 HyperFrames 工程。旧项目只有用户明确要求时才转换
- **大段落必须连贯**：先写“问题/因果/时间”主线，再写每段继承物与交给物；禁止主题跳变、突然换人物或对象、阶段倒退、重复开场/总结、未回答的问题被丢弃。每镜必须写“衔接”，段落交接不能用“过渡一下”代替
- **多图少字**：先图后字，优先用原图、示意、流程、对照、界面状态、时间轴表达；屏幕默认不超过 24 字，完整解释交给旁白与单行字幕，不把旁白抄成主画面正文
- **画面右上角留空**：每镜页眉只保留左上角阶段标签，右侧不得出现系列名、受众、附注或任何常驻内容；封面页眉规则不受此约束
- **不启动静态检查服务**：不得为预览、截图或校验自行启动 `python -m http.server`、静态站点服务，也不得用 curl 探测本地端口。交付现有 `index.html` / `review.html` 文件或用户明确要求的官方预览命令即可；这不等于省略脚本与无头浏览器校验
- **用户手改内容优先级最高**：用户说“我修改了某文件，基于最新内容改”时，先读取该文件并备份；只做定点补丁，禁止运行 `build_index.py` / `build_scenes.py` 整页重建，禁止用旧模板、旧备份或分片覆盖用户原页。改前确认 S05 之外等无关区域未变化
- **单镜返工必须整链更新**：配音变化后依次更新 ASR 缓存与句读、字幕、`reveal.json`、动效、场景时长、后续起点、root 总长、`timeline.json` 与审阅播放器范围；不得只换 MP3 或只改动画
- **语义出现 = 讲到才出现**：未讲到的元素必须完全不可见（`opacity: 0`），不得用 `.14` 淡色占位提前泄露顺序；同句有多个元素时按语义顺序设置句内比例，必要时独立 `fromTo`，禁止按 DOM 顺序均分
- **原图必须实际进入画面**：新闻截图保留真实性，方法示意图按当前色板重绘；复制到 `assets/` 不等于已使用，必须确认 `index.html` 真正引用且关键帧可见
- **分镜 review 门禁**：分镜交付前必须运行 `story_parser.py`；每阶段产出后停下等用户确认，不擅自进入下一阶段，更不擅自渲染

## 3. 工作流（六阶段 + 门禁）

> 完整细节与每阶段交付物见 `references/workflow.md`。

| 阶段 | 产出 | 门禁 |
|---|---|---|
| **0 素材** | `source.txt` + PNG + 确认固定约束 | — |
| **1 分镜稿** | `分镜稿.md`：§03 段落衔接表；§04 每镜 4 行（旁白 / 分镜内容 / 动效 / 素材）+ 估时 + 衔接；§05 连读稿逐字同步；`story_parser.py` 校验通过 | **必须 review** |
| **2 前三镜试片** | S01–S03 动效 + 配音 + 字幕，不渲染 | **必须 review** |
| **3 全片配音** | `build_voice.py` 一次批量生成全部 MP3 + `voice_timings.json` | — |
| **4 全片动效** | `build_index.py` 生成 S04+ 分片（按 `reveal.json` 锚定画面）→ `build_scenes.py` 拼装 `index.html` | — |
| **5 校验** | `npm run check`（结构 / 时间 / 音画同步 / 语音基准）＋ lint / validate；**无 MP4** | **必须 review** |
| **6 cover（按需）** | 按 `references/title-strategy.md` 选择非问句标题，再按 `references/cover-spec.md` 从封面简报 / 项目元数据产出 `cover/` 下 V1+V2 SVG + 标题.txt + 细节型描述.txt | 仅明确要求时 |
| **7 渲染** | MP4 | **需用户明确批准** |

**典型命令序列（仅适用于未手改的生成型工程）**：

```bash
cd /path/to/新项目
arch -arm64 python3 production/build_voice.py          # 新音轨（已存在跳过）；局部重生成加 --ids S02,S08 --force
python3 production/build_index.py                       # 生成 S04+ 分片 + 句读对齐 + 拼装
python3 production/build_scenes.py                      # 仅重拼（只改分片时）
cd production && npm run check                          # 结构 / 时间 / 音画同步 / 语音基准
cd production && npm run lint && npm run validate
```

**若用户手改过 `index.html`，上面三条构建命令默认禁用。** 先备份最新文件，再写只作用于目标镜、对应字幕/锚点和时间属性的补丁；补丁必须可重复执行且不覆盖无关区域。修改后用归一化 diff 证明“目标镜之外未变化”，再跑现有校验脚本。`npm run check` 若包含构建，必须拆成单独校验命令，不能直接执行。

## 4. 关键红线

1. **绝不手写时长数字**。任何 MP3 变动后，时长一律由 `ffprobe` 回读写入 `voice_timings.json`，再由 `build_index.py` 注入 `index.html` / `timeline.json` / `README.md`。曾因写死值导致「音轨变了、时间轴没跟」的音画不同步。
2. **`jobs.json` 是唯一配音输入**。`text` = 配音读法（数字改中文、术语保护、标点清理），`display_text` = 屏幕字幕原文。屏幕字幕**永远**显示 `display_text`，不得用朗读替代词覆盖。
3. **改单镜文案用 `--ids`，不要跑全量 `--force`**——后者会从分镜稿重新提取并覆盖用户手工改过的 `jobs.json` 条目。
4. **一次加载模型、批量生成全片**。分批 / 逐镜生成会让随机状态不同，音色不一致（实测基频差 19.5Hz）。
5. **字幕始终单行**。`splitCaptions()` 用 canvas 按可用宽度切分，任何时刻只有一行；不要用 `<br>` 手工换行。
6. **不渲染**。默认只出 review 工程；`hyperframes render` / 导出 PNG 需用户明确要求。
7. **保留用户原文**。旁白里的粘贴残留、措辞，未经要求不擅自「顺手修正」，只在交付时提示。
8. **镜内事件时间禁止手写**。动画触发必须是 `T(镜号, 句读序号, 句内比例)`；`check_timing.py` 拦截 `tl.*` 的数字字面量 position 与 `tl.set` 初始隐藏。
9. **新增动画必须登记** `sync_expect.json`（选择器 → 约定句读）。`check_sync.py` 校验激活时刻落在句读窗口内，未登记目标直接报错。
10. **长段落配音必须分块**。ChatTTS 单次生成约 30s 触顶且静默截断（不报错）；`build_voice.py` 自动按句分块，`build_align.py` 用 ASR 转写覆盖率 <90% 硬拦截。
11. **封面文案禁止取用 skill assets 或历史成品**。标题 / 要点 / 批注 / 描述 / 标签来自当前封面简报与项目元数据；封面阶段不自动读取 `source.txt` / `source.md` / `分镜稿.md §04`。标题按 `references/title-strategy.md` 生成非问句陈述句 / 判断句；V2 必须现读本项目 `scenes/s01.html` 首帧结构重绘，不得套用任何示例首帧。骨架里残留 `{{...}}` 或两版标题与 `标题.txt` 不一致时，`npm run check:cover` 会拦截。
12. **画面锚点禁止依赖 DOM 顺序均分**。每个 `.gx-rev` 对应哪句旁白必须写进 `reveal.json`（逐元素句读索引）；未登记的镜退回线性均分并打印警告 —— 这是「语音/字幕到 B、画面仍是 A」的根因。`check_sync.py` 校验运行时可见状态，`check_av.py` 用音轨 ASR 词级时间戳**独立**反查句读边界（不经 `align.json` 自证）。契约见 `references/hyperframes-contract.md §9`。
13. **禁止为凑镜数而拆碎内容，也禁止把大段内容硬塞进一镜**。按“单一动作 + 可见产物”确定粒度；扩写前后都要检查主线是否仍然连贯。交付前运行 `python3 production/story_parser.py 分镜稿.md`（在项目根目录），校验失败不进入 review。
14. **文字不得替代画面**。分镜内容若出现“列出一二三四段文字”“整页文档铺满”，必须改为图、表、流程、界面状态或分步揭示；屏幕完整句子默认清零，只保留短标签、字段名、状态词和关键数字。
15. **禁止启动静态检查服务**。不启动 `http.server`、静态服务器或额外本地服务，不 curl 探测；需要目检时直接用现有文件路径运行无头浏览器，或交付文件让用户查看。
16. **禁止覆盖用户手改**。生成型工程与用户手改工程必须区分；后者只做备份＋定点补丁。任何重建前先问自己“是否会覆盖用户刚刚改的内容”，会则禁止执行。
17. **返工先备份、再补丁、后验证**。备份最新 `index.html`、时间轴、对齐、目标镜分片和音轨；补丁失败时从备份恢复后重做，不得把半成品留在工程里。
18. **句读一变，全链重算**。新增/删减一句后，旧句读索引全部失效；必须重新 ASR 对齐并逐元素确认语义锚点。禁止只把旧索引整体加一后假设仍然正确。
19. **用时间点证明出现顺序**。对用户指出的错位镜，至少抽“出现前 / 出现后”两帧，并读取目标元素 `opacity`；必须从 0 到接近 1，不能只凭截图猜测。`check_sync.py` 输出必须包含“提前显影 0 项”；任何未讲到的 `.gx-rev` 在 20%/50%/80% 采样点都必须 `opacity≈0`。若该句尚未讲到关键词，应使用句内比例延迟入场。
20. **素材引用与视觉重构必须验收**。新闻原图只裁切、加框和批注，不改动事实；方法图可重绘但保留原结构关系。交付前确认素材路径、实际显示、色板统一和无遮挡。

## 5. 校验清单（不渲染）

```bash
python3 production/story_parser.py 分镜稿.md   # Markdown 结构 / 旁白同步 / 衔接
cd production
npm run check                # 构建 + 结构 + 时间字面量 + 音画同步（含游离字幕/句读/可见状态）+ 语音基准
npm run check:av             # 单独跑语音基准：ASR 词级时间戳反查句读边界
npm run check:cover          # 封面自检：残留占位符 / 尺寸 / 非问句标题 / 三处标题一致 / 描述 / PNG（cover/ 为空时跳过）
npm run lint                 # 0 error 即可；「拆子合成」是 Studio 编辑建议，可忽略
npm run validate             # 浏览器运行、资源加载、WCAG AA 对比度
npx --yes hyperframes snapshot --at 0.5,14.4,36.3 --no-end -o /tmp/check   # 边界帧目检
find . -type f \( -iname '*.mp4' -o -iname '*.webm' -o -iname '*.mov' \)  # 必须为空
```

`check_sync.py` 输出必须包含“提前显影 0 项”；任何未讲到的 `.gx-rev` 在 20%/50%/80% 采样点都必须 `opacity≈0`。`check_timing.py` 会拦截动画参数中的 `.14` 等非零低透明占位，`build_scenes.py` 会在写盘前拦截语义元素 CSS 低透明占位。

运行时字幕检查（应 0 处 `<br>`）：用 Chrome `--headless --dump-dom` 抓 `.caption` 节点数。

配音完整性：`build_align.py` 会打印每镜 ASR 转写覆盖率；<90% 视为音轨截断并中止（S02 曾丢失尾部 33 字）。

## 6. 预览

默认直接交付现有 `production/index.html` / `review.html` 文件，**不启动静态检查服务、不探测端口**。只有用户明确要求启动官方预览时才运行：

```bash
cd production && npm run dev     # http://localhost:3002/#project/production
```

若官方预览受环境限制，直接交付工程文件即可，不再自行搭建备用静态服务。无头浏览器校验与关键帧目检不属于静态检查服务，可按校验清单执行。

## 7. 资产清单（全部可直接复制）

| 文件 | 用途 | 新项目是否要改 |
|---|---|---|
| `assets/index.base.tpl` | 骨架：CSS、`<!--SCENES-->` 占位、GSAP 核心、`splitCaptions()`、`captions()`、`T()` | **否**（复制即用） |
| `assets/scenes/s01–s03.html/.js` | 前三镜样例分片（section 标记 + 本镜时间轴） | **替换为你的分镜** |
| `assets/build_align.py` | 句读切分 + ASR 词级对齐（`asr_cache.json` 缓存）/ 停顿兜底 → `align.json` 与字幕区；覆盖率 <90% 判截断 | 否（可读 `em.json` 调强调词） |
| `assets/build_scenes.py` | 骨架 + 分片 → `index.html`；时间轴/CLAUSE/音频注入 + 结构不变量校验 | 否 |
| `assets/check_structure.py` | 运行时几何：镜 rect、字幕容器、游离字幕、字幕区安全位 | 否 |
| `assets/check_timing.py` | 拦截动画时间字面量与 `tl.set` 初始隐藏 | 否 |
| `assets/check_sync.py` | 字幕排程 + 采样 + **画面可见状态** + 动画激活窗口校验 | 否 |
| `assets/check_av.py` | **语音基准**：ASR 词级时间戳独立反查句读边界（不经 align.json） | 否 |
| `assets/reveal.json` | 逐 `.gx-rev` 元素的**语义点亮锚点**（句读索引） | **每镜填写**（按分镜稿） |
| `assets/sync_expect.json` | 选择器 → 约定句读（由 `build_index.py` 从 reveal.json 生成，勿手改） | 否 |
| `assets/em.json` | 每镜字幕强调词（`<em>`） | **每镜填写** |
| `assets/storyboard.base.md` | 唯一新项目分镜模板：§00–§09 + 衔接表 + 逐镜字段 | **只填内容，不另建 HTML** |
| `assets/story_parser.py` | 校验镜号、必备字段、旁白同步、占位符与段落衔接 | 否；交付前必跑 |
| `assets/build_voice.py` | 分镜稿提取旁白 → normalize → 批量 ChatTTS → loudnorm → ffprobe 回读 | 否 |
| `assets/build_index.py` | 生成 S04+ 分镜分片（通用编辑式组件）+ 登记同步锚点 + timeline/README | **只改 `S = [...]` 数据区**；镜数由 `jobs.json` 推导 |
| `assets/package.json` / `hyperframes.json` | 工程配置 | 否 |
| `assets/vendor/gsap.min.js` | 本地 GSAP，预览不依赖 CDN | 否 |
| `assets/封面v1.svg` / `封面v2.svg` | 封面**版式骨架**：仅几何 / 色板 / 字号，文本全为 `{{...}}` 占位符；标题行带 `data-cover-title-line` 供一致性校验 | 否（阶段 6 复制后填占位符） |
| `assets/标题.txt` / `描述.txt` | 纯**格式说明**（非模板，不要复制进 `cover/`） | 否（阶段 6 直接写出） |
| `assets/render-cover.mjs` | 项目内 PNG 导出薄封装（纯工具，无内容），调用 skill 级共享渲染器；项目无需安装依赖 | 否（阶段 6 复制；用户明确要求 PNG 时才执行） |
| `tools/cover-render/` | 唯一一处 `@resvg/resvg-js` 安装位置，含共享 `render-cover.mjs` | 否（全项目共用一次安装） |
| `assets/check_cover.py` | 封面自检（残留占位符 / 尺寸 / 非问句标题 / 三处标题一致 / 描述 / PNG） | 否 |
| `chattts/*` | 自包含 ChatTTS 能力（脚本 / preset / config / speaker） | 否 |

`build_voice.py` / `build_index.py` / `build_scenes.py` / `build_align.py` 的路径全部从 `__file__` 推导，复制到任意 `production/` 目录即可运行。分镜稿路径可用 `EDITORIAL_STORY` 覆盖，项目名用 `EDITORIAL_TITLE`，seed 用 `EDITORIAL_SEED`，tail 用 `EDITORIAL_TAIL`；配音分块用 `EDITORIAL_CHUNK_MAX` / `EDITORIAL_CHUNK_GAP`，ASR 用 `EDITORIAL_ASR`（0 关闭）/ `EDITORIAL_ASR_MODEL` / `EDITORIAL_ASR_STRICT`。

## 8. references（按阶段读，不要一次全量加载）

- 定流程 / 门禁 → `references/workflow.md`
- 定画面 / 色板 / 字幕 / 动效语法 → `references/visual-language.md`
- 搭工程 / 调时间轴 / 修字幕 / 音字画同步 → `references/hyperframes-contract.md §9`
- 配音参数与全部踩坑 → `references/voice-chattts.md`
- 做封面（标题策略 / 生成规程 / 约束 / 自检） → `references/title-strategy.md` ＋ `references/cover-spec.md`
- 维护封面资产（防成品内容回流） → `python3 scripts/check-cover-assets.py`
- **省 token 策略与资产复用细则 → `references/token-economy.md`**
