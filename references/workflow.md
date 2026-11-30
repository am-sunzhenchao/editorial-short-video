# 完整工作流与 review 门禁

从一次完整制作中提炼。核心是**分阶段门禁**：用户每阶段 review 通过后才进入下一阶段，绝不连续做完。

## 阶段 0 · 素材与约束

输入：项目根目录下 `source.txt`（内容依据）+ 对应 PNG（原图素材）+ 视觉语言参考 HTML。

确认并**写进分镜稿 §00/§09**：画布、发布平台、目标读者、音色、seed、tail、每阶段门禁。这些不要在每个会话里重新讨论。

## 阶段 1 · 分镜稿 HTML（必须先 review）

复制 `assets/storyboard.base.html` 为项目根 `分镜稿.html`，填：

- **§04 分镜稿**：每镜一张 `<article class="shot" id="sNN">`，4 行固定结构
  `<div class="k">旁白</div><div class="v hl">…</div>` / 分镜内容 / 动效 / 素材。
  `build_voice.py` **只解析「旁白」行**，其余三行给人看，也是 `build_index.py` 里 `S = [...]` 动效数据的依据。
- **§05 旁白连读稿**：逐字与 §04 的 17 段一致（改文案后必须同步，用户会核对）。
- **§06 配音规范**：音色 / 预设参数 / 随机种子 / 字幕规范表。
- **§07 素材**：原图清单，注明风格冲突与处理方式。
- **§08 工具链与门禁**：试片范围、全片范围、渲染门禁。
- **§09 待确认**：需要用户拍板的问题（如原图风格冲突、片长是否偏长）。

估时口径仅用于文档：**5 字/秒 + 每镜 1s 呼吸**。实际时长一律以音轨为准，不把估时带进工程。

产出后**停下等 review**。用户可能改旁白、删镜、要求重编号 —— 此时同步 `id`、镜号、章节标签、交叉引用、§05 连读稿。

## 阶段 2 · 前三镜试片（必须先 review）

只做 S01–S03：动效、三条配音、字幕同步。**不渲染、不做 S04+**。

- 沿用 `index.base.tpl` 骨架，替换前三镜内容为示例数据。
- 配音用 ChatTTS `gentle_female`；试听后用户可能要求改读法（如「G AI」「二零二二」）→ 改 `jobs.json` 对应条目的 `text`，`display_text` 保留屏幕原文。
- 交付：预览地址 + 时长表 + 校验结论 + 待确认点。

## 阶段 3 · 全片配音（脚本化，无门禁）

```bash
arch -arm64 python3 production/build_voice.py
```

- 从分镜稿 §04 一次提取全部旁白 → `normalize()` → `jobs.json`
- 一次加载 ChatTTS 模型，按句分块（≤110 字/块）批量生成全部 MP3；单块超 27s 自动再切
- 每轨两遍 loudnorm → −16 LUFS
- ffprobe 回读 → `voice_timings.json`（`seed` / `tailSeconds` / `audio` 字典）

局部重生成（用户改了某几条文案）：

```bash
arch -arm64 python3 production/build_voice.py --ids S02,S08,S10,S13 --force
```

**`--ids` 只从 jobs.json 读 `text`，不碰分镜稿**，因此不会覆盖用户手工改的条目。改完重跑 `build_index.py` 即可。

## 阶段 4 · 全片动效与字幕（脚本化，无门禁）

```bash
python3 production/build_index.py     # 生成 S04+ 分片并拼装
python3 production/build_scenes.py    # 只改分片时重拼
npm run check                         # 结构 / 时间 / 音画同步 / 语音基准
```

- `S = [...]` 是**唯一需要模型按新分镜稿填写的数据区**（每镜的块组件与动效）
- 骨架 + `scenes/` 分片 → `index.html`（幂等，可反复跑）；分片结构损坏会在构建时报错
- 时间轴：`场景 = 实测语音 + tailSeconds`，起点累进、镜间缝隙 0，根 `data-duration` = 总长
- 字幕与动画：`build_align.py` 优先用 Whisper 词级时间戳定句读边界（结果缓存到 `asr_cache.json`），无 ASR 时退回 ffprobe 字重＋silencedetect；转写覆盖率 <90% 直接判音轨截断并中止构建
- 字幕按句读排程，动画统一 `T(镜, 句读序号, 比例)` 锚定
- **按分镜稿填 `production/reveal.json`**：逐 `.gx-rev` 元素登记它对应哪句旁白（句读索引）。未登记的镜会退回线性均分并在构建时打印 `[warn]` —— 那是「语音/字幕到 B、画面仍是 A」的根因。需要在某镜启用焦点切换时，在 `S = [...]` 该镜加 `switch=True`。
- `sync_expect.json` 由 `build_index.py` 从 reveal.json 生成，**不要手改**
- `check_sync.py` 按句读采样字幕、校验动画激活窗口，并在 50%/80% 采样点检查画面可见状态（该亮的 `.gx-rev` 是否都已点亮）
- `check_av.py` 用音轨 ASR 词级时间戳**独立**反查句读边界（不经 `align.json` 自证）；`对齐=停顿` 或 asr_cache 未命中的镜列 warn
- 同步输出 `timeline.json` / `README.md`，并把 seed 写回分镜稿 §06（锚点缺失时静默跳过）
- 复制项目根目录所有 PNG 到 `production/assets/`

## 阶段 5 · 校验（必须先 review）

串联一条命令，只报结论：

- `npm run lint` → 0 error；「拆成子合成」的 Studio 建议可忽略
- `npm run validate` → 无控制台错误、资源加载、WCAG AA 对比度
- `npm run check` → 结构 / 时间 / 音画同步（4 类断言）/ 语音基准；`npm run check:av` 可单独跑
- 语音基准：凡输出 `[warn] 对齐=停顿` 或 `asr_cache 未命中` 的镜，**必须人工试听**字幕与语音是否错位
- 画面基准：构建输出若出现 `[warn] 未在 reveal.json 登记语义锚点`，回去补 `reveal.json` 再重跑
- 运行时字幕：Chrome `--dump-dom` 抓 `.caption`，确认 0 处 `<br>`、段数与预期相符
- `hyperframes snapshot --at <边界点> --no-end -o /tmp/...` 抽关键帧，目检无黑帧 / 错镜 / 溢出 / 两行字幕
- `find . -name '*.mp4' -o -name '*.webm'` → **必须为空**

交付时提示用户重点试听：术语发音（n-gram / word2vec / GPT-1/2/3 等易被 ChatTTS 忽略）、音画节奏、字幕匹配。

## 阶段 6 · cover（仅明确要求时）

见 `references/title-strategy.md`（**四类非问句标题的生成与筛选**）和 `references/cover-spec.md`（**生成规程 + 约束**）。默认交付物**不含**封面，用户说「做封面 / 生成 cover」才做，且可在流程任何阶段单独返场。

- `init-project.sh` 只创建空的 `production/cover/`，**不预置任何文件**；若发现其中已有内容且非本项目产出，先清掉再生成。
- 封面输入以当前封面简报与项目元数据为主，**不自动读取** `source.txt` / `source.md` / `分镜稿.html §04`；简报不足时先追问。只有用户明确要求时，才把这些文件作为补充输入。`scenes/s01.html` 仅 V2 需要。
- 顺序：确认封面简报 → 按 `title-strategy.md` 生成并选定非问句标题 → 写「内容清单」→ V1 复制骨架并填掉全部 `{{...}}` → V2 现读 S01 首帧结构重绘 → 直接写出 `标题.txt` / `描述.txt` → `npm run check:cover` → headless 目检。
- V1、V2、`标题.txt` 必须使用同一标题；`check_cover.py` 会校验非问句、长度与三处一致性。
- `描述.txt` 默认写“信息型摘要”：核心概念给定义和边界，方法路径给适用条件，避免只列主题词；详见 `cover-spec.md` 的描述生成策略。
- 只出 SVG，不导出 PNG，不渲染视频；`render-cover.mjs` 交付但不执行。

## 阶段 7 · 渲染（需明确批准）

用户说「渲染 / 出 MP4」才执行 `hyperframes render`。门禁前的任何阶段都不得产出视频文件。

## 门禁状态记忆

每次阶段完成时更新项目记忆：当前停在哪个门禁、哪些镜头已做、是否已渲染。后续会话据此判断能否继续，不要凭印象假设用户已批准。
