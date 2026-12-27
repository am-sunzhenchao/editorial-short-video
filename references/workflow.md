# 完整工作流与 review 门禁

从一次完整制作中提炼。核心是**分阶段门禁**：用户每阶段 review 通过后才进入下一阶段，绝不连续做完。

## 阶段 0 · 素材与约束

输入：项目根目录下 `source.txt`（内容依据）+ 对应 PNG（原图素材）+ 视觉语言参考 HTML。

确认并**写进分镜稿 §00/§09**：画布、发布平台、目标读者、音色、seed、tail、每阶段门禁。这些不要在每个会话里重新讨论。

### 0.2 主题二选一（用户 review）

```bash
python3 preview_themes.py --scenes 3      # 生成暖白 / 深色两份静态分镜预览
python3 preview_themes.py --choose dark   # 或 warm；写 production/theme.json
```

预览不需要配音，也不改 `index.html`；只用来让用户比较配色与版式。主题一旦选定就不再因偏好反复切换；后续所有图示、封面 V2 都跟这个主题走。

### 0.1 动手前预检（每次返工必做）

1. **判断工程是否被用户手改**：用户明确说修改过 `index.html` / `jobs.json` 时，以磁盘最新文件为唯一事实源，立即备份；旧分片、旧备份、旧模板都不能覆盖它。
2. **区分生成型与手改型工程**：生成型可运行完整构建；手改型只用定点补丁。`npm run check` 若会先构建，拆出 `check_structure.py` / `check_timing.py` / `check_sync.py` / `check_av.py` 单独执行。
3. **盘点素材是否真的被引用**：检查最终页面的 `<img src>` / SVG，而非只看 `assets/` 有没有文件。
4. **确认本次变更范围**：只改目标镜、该镜字幕/锚点/动画，以及由真实音轨变化必然导致的后续起点和总长；其他区域必须保持不变。
5. **禁止启动静态检查服务**：不启动 `python -m http.server` 或备用静态站点，不 curl 探测；直接交付现有文件，必要时用无头浏览器读取文件路径。

## 阶段 1 · 分镜稿 Markdown（必须先 review）

复制 `assets/storyboard.base.md` 为项目根 `分镜稿.md`。**不得再生成 HTML 分镜稿**；HTML 只属于后续动画工程。

填写顺序必须是“主线 → 段落交接 → 逐镜 → 连读”，不能对着素材目录逐条拼接：

1. **§01 主线**：先用一句话写清观众的问题和因果/时间递进。
2. **§03 衔接表**：每段填写“从上一段继承什么、留给下一段什么、递进关系”。交接必须是同一物件延续、问题驱动、因果驱动或上一段产物成为下一段输入。
3. **§04 逐镜**：每镜 `### S01｜标题`，固定字段为章节、估时、画面标题、衔接、旁白、**视觉**、分镜内容、动效六项契约、动效、素材、可见产物。六项契约为动效主体/起始画面/状态变化/连续动作/动效模式/镜头收尾；「视觉」必须写成「图示类型 | 空间关系 | 短标签」三段。缺少动效契约、首句空白或只写组件依次入场，直接退回。
4. **§05 连读稿**：与 §04 逐镜旁白逐字一致，不能只写概述。
5. **§06–§09**：配音规范、素材、门禁、待确认。

### 连贯性门禁（出现即打回）

- 主题无因果/时间/问题关系地突然切换；人物、对象、地点、阶段无交代地更换。
- 上一镜提出问题，下一镜直接略过；上一镜产物在后续消失且无解释。
- 新段落重新开场、重复定义、重复总结；已经回答的问题再次铺陈。
- 用“接下来”“过渡一下”代替真实交接；只改镜号，没有同步交叉引用与连读稿。
- 为凑镜数把一个动作切碎，或为压镜数把多个不相关动作塞进一镜。

### 多图少字门禁（唯一核心，出现即打回）

**散文规则不算数，脚本说了算。** 阶段 4 生成分镜后必须跑 `npm run check:visual`，合规表任一镜 FAIL 不得进入阶段 5 review。判据：主视觉图元 ≥12、图元占比 ≥55%、上屏汉字 ≤100、完整句 0 处、纯文字卡 0 个、每个 `data-step` 至少构建 1 个**带 `data-vfx` 的图元**（静态 SVG 不算动态画面）。`init-project.sh` 预置的 s01–s03 与 `S = [...]` 样例数据本身就是合规图示镜，可作为填写范本；把它们改回文字卡会立刻被门禁拦下。

运行时还有第二道：`check_sync.py` 在 20%/50%/80% 采样点检查 `.viz [data-vfx]` 中 `data-step` 大于当前句读的图元必须 `opacity≈0`。静态门禁判「有没有图」，运行时候判「图是不是讲到才构建」——两者都要过。

- 主画面要求铺满段落文字、整页文档、多列长句，或把旁白原样上屏。
- 只有文字没有视觉主体；有装饰图但图与旁白无信息关系。
- 图已经画对，又补一行结论整句；或用 `gx-*` 文字卡堆主视觉。
- 动效只是淡入飘入，没有解释抽取、关系、顺序、状态变化或回灌。
- **不算验收项，不要为此返工**：颜色/色板/profile、光晕呼吸、粒子漂移、节点球旋转、整图呼吸、全局帧差。「语音没到内容不出现」由内容图元的 `data-step` + `injectContentViz()` 保证，不靠环境动效补画面。
- 数值门槛之外，运行 `check_motion.py` 检查首句空白、纯入场动效、状态变化和重复签名；运动风格在阶段 2 与 4B 由用户 review。默认不截图，用户指出问题时才检查目标镜。

估时口径仅用于文档：**5 字/秒 + 每镜 1s 呼吸**。实际时长一律以音轨为准。

交付前运行 `python3 production/story_parser.py 分镜稿.md`；校验失败先修复，不把问题留给用户 review。通过后**停下等 review**。重排镜头时同步镜号、章节标签、§03 交接表、§05 连读稿和素材引用。

## 阶段 2 · 前三镜试片（必须先 review）

只做 S01–S03：动效、三条配音、字幕同步。**不渲染、不做 S04+**。

- 沿用 `index.base.tpl` 骨架，按分镜动效契约制作前三镜；不得用通用组件依次入场代替运动设计。
- 配音用 ChatTTS `gentle_female`；试听后用户可能要求改读法（如「G AI」「二零二二」）→ 改 `jobs.json` 对应条目的 `text`，`display_text` 保留屏幕原文。
- 运行 `check_motion.py`，确认首句画面、连续动作、状态变化与退出接续。
- 交付：预览地址 + 时长表 + 校验结论 + 待确认点。必须明确请用户确认运动风格，避免后续 12 镜批量沿用 PPT 模板。
- 默认不截图、不做图片化质检。

## 阶段 3 · 全片配音（脚本化，无门禁）

```bash
arch -arm64 python3 production/build_voice.py
```

- 从 `分镜稿.md` §04 一次提取全部旁白 → `normalize()` → `jobs.json`
- 一次加载 ChatTTS 模型，按句分块（≤110 字/块）批量生成全部 MP3；单块超 27s 自动再切
- 每轨两遍 loudnorm → −16 LUFS
- ffprobe 回读 → `voice_timings.json`（`seed` / `tailSeconds` / `audio` 字典）

局部重生成（用户改了某几条文案）：

```bash
arch -arm64 python3 production/build_voice.py --ids S02,S08,S10,S13 --force
```

**`--ids` 只从 jobs.json 读 `text`，不碰分镜稿**，因此不会覆盖用户手工改的条目。

局部返工必须按下面整链执行，不能只重生成 MP3：

1. 备份最新页面、`jobs.json`、`align.json`、`voice_timings.json`、`timeline.json`、`reveal.json`、`sync_expect.json`、目标镜分片和原音轨。
2. 只对指定 `--ids` 重生成配音，ffprobe 回读真实时长。
3. 重新生成该镜 ASR 词级时间戳与句读；`display_text` 变则重排字幕，句读数量变则废弃全部旧索引。
4. 逐元素重排 `reveal.json` 和 `sync_expect.json`；新增元素必须登记，不能沿用旧顺序。
5. 重排动效，使元素在对应旁白讲到时才出现；同句多元素用句内比例或独立 `fromTo`。
6. 更新该镜及后续所有镜头起点、root 总长、`timeline.json`、审阅播放器最大时长；其他镜的内容与相对动效不变。
7. 做归一化 diff：除目标镜、必要时间属性和目标镜同步数据外，页面必须与用户最新版一致。
8. 运行不触发重建的校验，并抽目标镜前/中/后关键帧；检查字幕无空档、画面无提前占位。

> 手改型工程不得运行 `build_index.py` / `build_scenes.py`；应写可重复执行的定点补丁或在最新页面精确编辑。补丁失败时从备份恢复，禁止半成品交接。

## 阶段 4A · 全片结构与字幕（脚本化）

```bash
python3 production/build_index.py     # 生成分片、句读对齐并拼装
python3 production/build_scenes.py    # 只改分片时重拼
npm run check:visual                  # 「多图少字」合规表
```

- `S = [...]` 是通用结构的数据区；每镜 `blocks` 可用 `viz_blocks.py` 的 `flow / compare / structure / quantity / state`，不得用 `gx-*` 文字卡堆主视觉。连续动效镜编写 `scenes/sNN.html` 后，在 `S` 对应条目设 `custom_fragment=True`，重复构建不会覆盖；用 `motion={pattern,subject,state_change,continuous,handoff}` 写场景元数据
- 图示镜由 `build_index.py` 自动去掉 `deck` 与 `foot-line` 两层文字，只留页眉 + 短标题 + 图内短标签；完整解释交给旁白与单行字幕
- `index.base.tpl` 的 `injectContentViz()` 把内容图元按 `data-step` 绑到 `T(镜, 句读序号, 比例)`，锚点前 `opacity:0`；`draw/grow` 把 opacity 纳入 `fromTo`，避免隐藏 SVG 上 `getTotalLength()` 返回 0 导致线条提前可见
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

## 阶段 4B · 全片连续动效（必须 review）

按 `references/motion-design.md` 执行：

1. 从 `assets/motion-patterns.json` 选择每镜主模式；模式不足时写自定义契约。
2. 复用 `viz_blocks.py` 的结构素材，但重新设计主体的连续运动，不沿用默认入场。
3. 每镜 `<section>` 声明 `data-motion-pattern / subject / state-change / continuous / handoff`。
4. 开场主体在第 0 句建立；后续状态按 `data-step` 与句内比例出现。
5. 退出必须有后续状态或镜头收尾，不能退出后留白。
6. 运行 `python3 production/check_motion.py` 或 `npm run check:motion`。
7. 交付全片预览并停下等待用户 review 运动风格；未确认不得直接进入最终交付或渲染。

## 阶段 5 · 校验（必须先 review）

串联一条命令，只报结论：

- `npm run lint` → 0 error；「拆成子合成」的 Studio 建议可忽略
- `npm run validate` → 无控制台错误、资源加载、WCAG AA 对比度
- `npm run check` → 结构 / 时间 / 音画同步（4 类断言）/ 语音基准 / **图文结构 + 连续动效双硬门禁** / 主题一致性；`npm run check:av`、`npm run check:visual`、`npm run check:motion`、`npm run check:theme` 可单独跑
- **图文结构**：`check:visual` 输出 16 镜合规表必须全绿；有任何 FAIL，回阶段 4 把整句改成图、把文字卡换成图示组件、给只弹文字的句读补图元，不许放宽门槛蒙混过关
- 语音基准：凡输出 `[warn] 对齐=停顿` 或 `asr_cache 未命中` 的镜，**必须人工试听**字幕与语音是否错位
- 画面基准：构建输出若出现 `[warn] 未在 reveal.json 登记语义锚点`，回去补 `reveal.json` 再重跑
- 运行时字幕：Chrome `--dump-dom` 抓 `.caption`，确认 0 处 `<br>`、段数与预期相符
- `check_motion.py` → 首句空白 0 项、纯入场动效 0 项、无连续重复签名；失败回阶段 4B 重做运动设计
- 默认不截图、不生成图片、不做逐镜图片化质检。对“出现时机不对”的镜头，只读取出现前/后两个时间点的目标元素 `opacity` 与变换属性：出现前必须为 0，出现后必须接近 1；若到句首就出现但关键词在句尾，加句内延迟。只有用户要求或确有必要时才额外抽帧
- 原图验收：确认新闻截图实际可见、裁切未丢关键事实；方法重绘图保留原结构关系并使用当前色板
- `find . -name '*.mp4' -o -name '*.webm'` → **必须为空**

交付时提示用户重点试听：术语发音（n-gram / word2vec / GPT-1/2/3 等易被 ChatTTS 忽略）、音画节奏、字幕匹配。

## 阶段 6 · cover（仅明确要求时）

见 `references/title-strategy.md`（**四类非问句标题的生成与筛选**）和 `references/cover-spec.md`（**生成规程 + 约束**）。默认交付物**不含**封面，用户说「做封面 / 生成 cover」才做，且可在流程任何阶段单独返场。

- `init-project.sh` 只创建空的 `production/cover/`，**不预置任何文件**；若发现其中已有内容且非本项目产出，先清掉再生成。
- 封面输入以当前封面简报与项目元数据为主，**不自动读取** `source.txt` / `source.md` / `分镜稿.md §04`；简报不足时先追问。只有用户明确要求时，才把这些文件作为补充输入。`scenes/s01.html` 仅 V2 需要。
- 顺序：确认封面简报 → 按 `title-strategy.md` 生成并选定非问句标题 → 写「内容清单」→ 按 `theme.json` 复制骨架（dark 用 `封面v1-dark.svg` / `封面v2-dark.svg`）并填掉全部 `{{...}}` → V2 现读 S01 首帧结构重绘且与视频同主题 → 直接写出 `标题.txt` / `描述.txt` → `npm run check:cover` → `npm run check:theme` → headless 目检。
- V1、V2、`标题.txt` 必须使用同一标题；`check_cover.py` 会校验非问句、长度与三处一致性。
- `描述.txt` 默认写“信息型摘要”：核心概念给定义和边界，方法路径给适用条件，避免只列主题词；详见 `cover-spec.md` 的描述生成策略。
- 默认只出 SVG，不导出 PNG，不渲染视频；`render-cover.mjs` 交付但不执行。
- 用户明确要求导出 PNG 时，直接运行项目内薄封装 `node cover/render-cover.mjs [--only v1|v2]`；它调用 skill 级共享渲染器，**不得在每个项目安装 `@resvg/resvg-js`**。共享依赖安装/升级只维护 `~/.codeflicker/skills/editorial-short-video/tools/cover-render/`。

## 阶段 7 · 渲染（需明确批准）

用户说「渲染 / 出 MP4」才执行 `hyperframes render`。门禁前的任何阶段都不得产出视频文件。

## 门禁状态记忆

每次阶段完成时更新项目记忆：当前停在哪个门禁、哪些镜头已做、是否已渲染。后续会话据此判断能否继续，不要凭印象假设用户已批准。
