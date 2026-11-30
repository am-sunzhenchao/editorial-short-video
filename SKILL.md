---
name: editorial-short-video
description: 制作「编辑式 / 纸媒批注风」中文竖版 1080×1920 科普短视频（微信视频号 / 抖音）。当用户要做同类知识解释 / 科普片，且需复用既有视觉语言（暖白纸面、森林绿正文、橙色批注框选、书单与索引卡、翻页路径点亮）时使用；也用于此类项目的分镜稿、ChatTTS gentle_female 配音、HyperFrames 动效、单行字幕、封面 cover 与分阶段 review 任一环节。本 skill 已自包含 ChatTTS 配音能力与封面规范，**不需要再读取 vertical-short-video-production 或其他视频 skill**。
---

# 编辑式竖版科普短视频制作

## 0. 第一原则：复制优先于生成（省 token）

**这个 skill 存在的最大理由是省 token。** 后续制作新片时，绝大多数代码 / CSS / 配置 / 规范都是**固化的资产**，用 `cp` 复制即可，绝不让模型重新生成一遍。

token 的主要消耗点，按大小排序：

| 消耗点 | 固化后的做法 |
|---|---|
| 重写画面骨架 CSS / GSAP / 字幕机制 | 复制 `assets/index.base.tpl`（骨架）＋ `assets/scenes/` 样例分片，只写每镜内容片段 |
| 重写分镜稿 HTML 的样式与章节结构 | 复制 `assets/storyboard.base.html`，只填 §04 各镜文本 |
| 手写配音脚本、时长计算、时间轴数字 | 跑 `build_voice.py` + `build_index.py`，数字由 ffprobe 回读注入 |
| 逐镜试听、比对音色、反复重生成 | 固定 `seed=42` + `prompt=""`，一次加载模型批量生成全片 |
| 把 lint / validate / 截图的大输出灌进上下文 | 命令后接 `\| tail -N`，只报结论 |
| 重新推导视觉语言 / 踩坑 / 封面规范 | 读本 skill 的 `references/`（已整合，不用读外部 skill） |

**模型只需要创作「内容」**：分镜旁白、每镜的分镜词与动效描述、封面文案。其余一律复制 / 脚本化。

可复制的是**版式 / 代码 / 参数**，不是内容本身：封面文案来自当前封面简报与项目元数据，`assets/` 里没有任何可复用的封面文案；封面阶段不自动读取 `source.txt` / `source.md` / `分镜稿.html §04`（见 `references/cover-spec.md`）。

## 1. 一键初始化

```bash
~/.codebuddy/skills/editorial-short-video/scripts/init-project.sh /path/to/新项目
```

这一条命令完成：复制 `assets/` 到 `production/`、`chattts/` 到 `production/chattts/`、生成 `分镜稿.html` 骨架、建好 `audio/ cover/ assets/ vendor/` 目录。其中 **`cover/` 是空目录**——封面按需交付，不预置任何文件（见 `references/cover-spec.md §1`）。之后把素材（`source.txt` + PNG）放进项目根目录即可开工。

资产清单见 §7；每个文件是否需要改动，见 `references/token-economy.md`。

## 2. 固定约束（不要重新讨论）

- 画布 **1080×1920**，发布 **微信视频号**，目标读者＝对主题有兴趣的非专业读者
- 配音 **ChatTTS `gentle_female`**，`speaker_file = 3_gentle_female_v2.txt`
- **`manual_seed = 42`**、**显式 `prompt = ""`**（缺一会导致音色漂移或语速变慢，见 `references/voice-chattts.md`）
- `tailSeconds = 0.1`：场景时长 = 实测语音时长 + 0.1，语音之间无缝
- 视觉语言以 `references/visual-language.md` 为准（暖白 / 森林绿 / 橙批注 / 鼠尾草 / 书脊黄，禁粒子发光，底部 250px 安全区）
- **封面文案来自当前封面简报与项目元数据**：标题必须是非问句陈述句 / 判断句，生成方法见 `references/title-strategy.md`，版式与约束见 `references/cover-spec.md`；封面阶段不自动读取 `source.txt` / `source.md` / `分镜稿.html §04`
- **音 / 字 / 画三层各有独立基准**：音轨 ASR 词级时间戳 → `align.json` 句读边界 → `reveal.json` 画面锚点；禁止互相自证（见 `references/hyperframes-contract.md §9`）
- **分阶段 review 门禁**：每阶段产出后停下等用户确认，不擅自进入下一阶段，更不擅自渲染

## 3. 工作流（六阶段 + 门禁）

> 完整细节与每阶段交付物见 `references/workflow.md`。

| 阶段 | 产出 | 门禁 |
|---|---|---|
| **0 素材** | `source.txt` + PNG + 确认固定约束 | — |
| **1 分镜稿** | `分镜稿.html`：§04 每镜 4 行（旁白 / 分镜内容 / 动效 / 素材）+ 估时；§05 连读稿逐字同步 | **必须 review** |
| **2 前三镜试片** | S01–S03 动效 + 配音 + 字幕，不渲染 | **必须 review** |
| **3 全片配音** | `build_voice.py` 一次批量生成全部 MP3 + `voice_timings.json` | — |
| **4 全片动效** | `build_index.py` 生成 S04+ 分片（按 `reveal.json` 锚定画面）→ `build_scenes.py` 拼装 `index.html` | — |
| **5 校验** | `npm run check`（结构 / 时间 / 音画同步 / 语音基准）＋ lint / validate；**无 MP4** | **必须 review** |
| **6 cover（按需）** | 按 `references/title-strategy.md` 选择非问句标题，再按 `references/cover-spec.md` 从封面简报 / 项目元数据产出 `cover/` 下 V1+V2 SVG + 标题.txt + 细节型描述.txt | 仅明确要求时 |
| **7 渲染** | MP4 | **需用户明确批准** |

**典型命令序列**（配音或文案改动后，只需重跑两条）：

```bash
cd /path/to/新项目
arch -arm64 python3 production/build_voice.py          # 新音轨（已存在跳过）；局部重生成加 --ids S02,S08 --force
python3 production/build_index.py                       # 生成 S04+ 分片 + 句读对齐 + 拼装
python3 production/build_scenes.py                      # 仅重拼（只改分片时）
cd production && npm run check                          # 结构 / 时间 / 音画同步 / 语音基准
cd production && npm run lint && npm run validate
```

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
11. **封面文案禁止取用 skill assets 或历史成品**。标题 / 要点 / 批注 / 描述 / 标签来自当前封面简报与项目元数据；封面阶段不自动读取 `source.txt` / `source.md` / `分镜稿.html §04`。标题按 `references/title-strategy.md` 生成非问句陈述句 / 判断句；V2 必须现读本项目 `scenes/s01.html` 首帧结构重绘，不得套用任何示例首帧。骨架里残留 `{{...}}` 或两版标题与 `标题.txt` 不一致时，`npm run check:cover` 会拦截。
12. **画面锚点禁止依赖 DOM 顺序均分**。每个 `.gx-rev` 对应哪句旁白必须写进 `reveal.json`（逐元素句读索引）；未登记的镜退回线性均分并打印警告 —— 这是「语音/字幕到 B、画面仍是 A」的根因。`check_sync.py` 校验运行时可见状态，`check_av.py` 用音轨 ASR 词级时间戳**独立**反查句读边界（不经 `align.json` 自证）。契约见 `references/hyperframes-contract.md §9`。

## 5. 校验清单（不渲染）

```bash
cd production
npm run check                # 构建 + 结构 + 时间字面量 + 音画同步（含游离字幕/句读/可见状态）+ 语音基准
npm run check:av             # 单独跑语音基准：ASR 词级时间戳反查句读边界
npm run check:cover          # 封面自检：残留占位符 / 尺寸 / 非问句标题 / 三处标题一致 / 描述 / PNG（cover/ 为空时跳过）
npm run lint                 # 0 error 即可；「拆子合成」是 Studio 编辑建议，可忽略
npm run validate             # 浏览器运行、资源加载、WCAG AA 对比度
npx --yes hyperframes snapshot --at 0.5,14.4,36.3 --no-end -o /tmp/check   # 边界帧目检
find . -type f \( -iname '*.mp4' -o -iname '*.webm' -o -iname '*.mov' \)  # 必须为空
```

运行时字幕检查（应 0 处 `<br>`）：用 Chrome `--headless --dump-dom` 抓 `.caption` 节点数。

配音完整性：`build_align.py` 会打印每镜 ASR 转写覆盖率；<90% 视为音轨截断并中止（S02 曾丢失尾部 33 字）。

## 6. 预览

```bash
cd production && npm run dev     # http://localhost:3002/#project/production
```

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
| `assets/storyboard.base.html` | 分镜稿 HTML 骨架：CSS + §00–§09 章节 + §04 示例分镜卡 + §06 配音规范表 | **只填 §04/§05 内容** |
| `assets/build_voice.py` | 分镜稿提取旁白 → normalize → 批量 ChatTTS → loudnorm → ffprobe 回读 | 否 |
| `assets/build_index.py` | 生成 S04+ 分镜分片（通用编辑式组件）+ 登记同步锚点 + timeline/README | **只改 `S = [...]` 数据区**；镜数由 `jobs.json` 推导 |
| `assets/package.json` / `hyperframes.json` | 工程配置 | 否 |
| `assets/vendor/gsap.min.js` | 本地 GSAP，预览不依赖 CDN | 否 |
| `assets/封面v1.svg` / `封面v2.svg` | 封面**版式骨架**：仅几何 / 色板 / 字号，文本全为 `{{...}}` 占位符；标题行带 `data-cover-title-line` 供一致性校验 | 否（阶段 6 复制后填占位符） |
| `assets/标题.txt` / `描述.txt` | 纯**格式说明**（非模板，不要复制进 `cover/`） | 否（阶段 6 直接写出） |
| `assets/render-cover.mjs` | PNG 导出工具（纯工具，无内容） | 否（阶段 6 复制，交付但不执行） |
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
