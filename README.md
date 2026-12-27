# editorial-short-video

制作「编辑式 / 纸媒批注风」中文竖版科普短视频的完整 Skill，适用于微信视频号、抖音等平台的 1080×1920 知识解释类内容。

它把分镜稿、ChatTTS 配音、HyperFrames 连续动效、单行字幕、音画同步校验和封面生成整合为一条可复用的工作流。默认只产出审阅工程，不自动渲染视频。

另有一条独立可选的[高动效参考片复刻路线](#高动效参考片复刻路线-b独立可选)；两条路线视觉风格不同，不要混用。

## 本次更新要点

- **镜头级连续动效契约**：每镜分镜稿填写「动效主体 / 起始画面 / 状态变化 / 连续动作 / 动效模式 / 镜头收尾」六项；`story_parser.py` 强校验，禁止组件依次 `pop/rise` 充当全片风格。
- **双硬门禁与阶段 4B**：新增 `check_motion.py`（`npm run check:motion`）与 `assets/motion-patterns.json` 六类运动模式；`check_visual.py` 管多图少字，二者全绿才算通过。工作流拆为阶段 4A（全片结构与字幕）与 4B（全片连续动效，必须 review）。
- **首句可见与退出接续**：`index.base.tpl` 支持 `data-ratio` 句内比例、`data-out-step` 退出与 `data-vfx="field"` 镜首落位；`build_index.py` 支持 `custom_fragment=True` 保留自定义分片和 `motion={...}` 场景元数据。
- **省 token 默认验收**：默认不截图、不生成图片、不做逐镜图片化质检，改用代码 / 结构 / 时间 / 锚点 / 首句可见性检查；仅当用户要求或目标镜确有画面问题时做定点视觉检查。
- **高动效复刻路线 B**：新增 `references/text-to-motion.md` 与 `assets/text2motion/`（spec 模板、渲染、抓帧、合成）。
- **历史工程兼容**：旧工程缺动效契约时先补写，或显式设 `EDITORIAL_LEGACY_MOTION=1` 审计，不静默放宽新项目门禁。

## 适用场景

- 把文章、资料或观点整理成中文竖版科普短视频
- 需要暖白纸面、森林绿正文、橙色批注、书单与索引卡式视觉语言
- 需要稳定的 ChatTTS `gentle_female` 配音
- 需要分镜稿、配音、字幕、动效和封面的分阶段 review
- 在视频ready后，可以生成对应的标题、封面、详情等内容，方便直接发布
- 需要自动检查字幕、时间轴、音画同步、图文结构、连续动效和封面规范
- 给定一条高动效参考片，希望复刻观感同类的「文字 → 图示 → 动效」视频（独立路线 B）

## 安装与调用

将本目录放到你使用的agent cli目录下，或者导入到对应的agent app中，比如：

```text
~/.codeflicker/skills/editorial-short-video
```

在支持 Skill 的客户端中调用 `editorial-short-video`，或让系统根据任务自动触发。核心制作指令位于 [SKILL.md](SKILL.md)，详细规程按需读取 `references/`。

## 快速开始

### 1. 初始化新项目

```bash
~/.你的agent/skills/editorial-short-video/scripts/init-project.sh /path/to/新项目
```

初始化会创建：

```text
新项目/
├── 分镜稿.md
└── production/
    ├── audio/
    ├── cover/          # 空目录，封面按需生成
    ├── assets/
    ├── vendor/
    ├── scenes/
    ├── chattts/
    ├── build_voice.py
    ├── build_index.py
    ├── build_scenes.py
    ├── build_align.py
    ├── story_parser.py
    ├── viz_blocks.py         # 5 类图示组件，只提供结构素材
    ├── motion-patterns.json  # 6 类镜头运动模式
    ├── check_structure.py
    ├── check_timing.py
    ├── check_sync.py
    ├── check_av.py
    ├── check_visual.py       # 多图少字硬门禁
    ├── check_motion.py       # 连续动效硬门禁
    ├── check_theme.py
    ├── check_cover.py
    ├── render-cover.mjs      # 封面 PNG 导出薄封装
    └── package.json
```

封面 PNG 渲染依赖集中在 Skill 的 `tools/cover-render/`，项目内无需安装 `@resvg/resvg-js`。

### 2. 准备素材

- 将原始素材写入项目根目录的 `source.txt`
- 将配图放入项目根目录
- 填写 `分镜稿.md` 的 §03 衔接表、§04 每镜内容、动效六项契约和 §05 连读稿；不生成 HTML 分镜稿
- 运行 `python3 production/story_parser.py 分镜稿.md`，校验结构、旁白同步、衔接、图示与动效契约
- 按 `references/motion-design.md` 和 `production/motion-patterns.json` 设计连续运动，再填写 `S = [...]` 或编写 `custom_fragment=True` 的自定义分片

### 3. 生成配音与动效

> 以下构建命令仅适用于未被用户手改的生成型工程。若用户修改过 `index.html`，禁止整页重建；先备份最新文件，再做目标镜定点补丁，并单独运行不触发构建的校验脚本。

```bash
cd /path/to/新项目
arch -arm64 python3 production/build_voice.py
python3 production/build_index.py
python3 production/build_scenes.py
```

局部重生成配音时使用 `--ids`，避免全量覆盖手工修改过的 `jobs.json`：

```bash
arch -arm64 python3 production/build_voice.py --ids S02,S08 --force
```

### 4. 预览与校验

默认直接交付现有 `index.html` / `review.html`，**不启动静态检查服务，不 curl 探测端口**。只有用户明确要求时才运行 `npm run dev`；官方预览受限时直接交付文件，不搭建备用静态服务。

```bash
cd production
# npm run dev                  # 仅用户明确要求时
npm run check
npm run check:visual
npm run check:motion
npm run check:av
npm run check:cover
npm run lint
npm run validate
```

预览地址通常为：

```text
http://localhost:3002/#project/production
```

## 工作流与 review 门禁

| 阶段 | 主要产出 | 门禁 |
|---|---|---|
| 0 素材 | `source.txt`、PNG、固定约束 | — |
| 1 分镜稿 | `分镜稿.md`，含段落衔接、逐镜旁白、画面、动效、素材和连读稿 | 必须 review |
| 2 前三镜试片 | S01–S03 动效、配音、字幕；确认运动风格 | 必须 review |
| 3 全片配音 | 全部 MP3 与 `voice_timings.json` | — |
| 4A 全片结构 | 分片、`index.html`、时间轴与同步锚点 | 自动校验 |
| 4B 全片连续动效 | 镜头级运动、首句画面、状态变化与退出接续 | 必须 review |
| 5 校验 | 结构、时间、音画同步、语音、图文 + 动效双门禁、lint、validate | 必须 review |
| 6 封面 | V1/V2 SVG、`标题.txt`、细节型 `描述.txt` | 仅明确要求时 |
| 7 渲染 | MP4 | 需用户明确批准 |

完整流程见 [references/workflow.md](references/workflow.md)。

## 固定约束

- 画布：1080×1920
- 目标读者：对主题有兴趣的非专业读者
- 配音：ChatTTS `gentle_female`
- `manual_seed = 42`，显式 `prompt = ""`
- `tailSeconds = 0.1`
- 字幕始终单行，不手工插入 `<br>`
- 动画触发使用 `T(镜号, 句读序号, 句内比例)`，禁止手写时间字面量
- 每镜必须设计连续运动与状态变化；禁止全片使用组件依次入场
- 首句必须有可见主视觉；默认不截图、不生成图片、不做逐镜图片化质检
- 连续动效镜可编写 `scenes/sNN.html` 并在 `S` 中设 `custom_fragment=True` 避免重建覆盖，用 `motion={pattern,subject,state_change,continuous,handoff}` 声明场景元数据
- 历史工程缺少动效契约时先补写，或显式设 `EDITORIAL_LEGACY_MOTION=1` 审计，不静默放宽新项目门禁
- 新增动画必须登记到 `reveal.json` / `sync_expect.json`
- 音轨、字幕、画面分别以 ASR 时间戳、句读边界和画面锚点为准
- 分镜稿统一 Markdown；大段落必须连贯，逐镜写明继承物与交给物，禁止无解释跳变
- 多图少字：屏幕只保留字段名、状态词、产物名和关键数字，完整解释交给旁白与字幕
- 不启动静态检查服务、不探测本地端口；直接交付文件，必要时用无头浏览器读取文件路径
- 用户手改的页面是唯一事实源：备份＋定点补丁，禁止整页重建；改后证明无关区域未变化
- 局部配音返工必须整链更新：ASR 句读 → 字幕 → 语义锚点 → 动效 → 时长/后续起点/总长 → 审阅播放器
- 未讲到的画面元素 `opacity:0`，不得提前淡色占位；同句多元素按语义排序，用句内比例延迟；`check_sync.py` 输出必须包含“提前显影 0 项”
- 新闻原图必须实际引用；方法图按当前色板重绘并保留原结构关系，避免 PPT 式文字卡堆叠
- 默认不渲染；导出 PNG 或 MP4 必须获得用户明确许可
- 封面 PNG 渲染依赖集中在 `tools/cover-render/`，所有工程共用；新项目不得重复安装 `@resvg/resvg-js`

## 封面规范

封面只在用户明确要求时生成，输出 V1/V2 两版 SVG，不默认输出 PNG。

- 标题必须是非问句陈述句或判断句，≤16 字
- 按共鸣、悬念、争议、反常识四类方法生成候选并评分
- V1、V2、`标题.txt` 三处标题必须完全一致
- V2 必须读取本项目 `scenes/s01.html`，按首帧结构重绘
- 封面阶段不自动读取 `source.txt`、`source.md` 或 `分镜稿.md §04`
- `描述.txt` 默认生成 600–800 字符的信息型摘要：核心概念写定义与边界，方法路径写适用条件，不能只列主题词
- 默认 `cover/` 只放 SVG；用户明确要求导出 PNG 时另行生成

### 共享 PNG 渲染器

依赖只在 Skill 中安装一次：

```bash
cd ~/.codeflicker/skills/editorial-short-video/tools/cover-render
npm install @resvg/resvg-js
```

任何项目都可以直接调用：

```bash
cd <项目>/production
node cover/render-cover.mjs                 # V1 + V2
node cover/render-cover.mjs --only v1       # 只渲染 V1
node cover/render-cover.mjs --only v2       # 只渲染 V2
```

详见 [references/title-strategy.md](references/title-strategy.md) 和 [references/cover-spec.md](references/cover-spec.md)。

## 高动效参考片复刻（路线 B，独立可选）

当需求是「给定一条高动效参考片，做出观感同类视频」时，走 [references/text-to-motion.md](references/text-to-motion.md)，不与上述编辑式纸媒风主线混用：

1. LLM 读文字产出 `story_spec.json`（照 `assets/text2motion/story_spec_template.json` 填图型、实体与强调项）；这是路线 B 必须由模型创作的部分。
2. `python3 assets/text2motion/render_story.py` 读 spec，确定性渲染出带三层动效的 `_story.html`（纯 JS `seek(t)`，无外部依赖）。
3. `node assets/text2motion/grab_frames.js "$PWD/_story.html" "$PWD/story_frames" <总秒数>` 用 CDP 逐帧抓图。
4. `bash assets/text2motion/assemble.sh "$PWD/story_frames" "$PWD/out.mp4"` 缩放补齐为 1080×1920 MP4。

路线 B 以深蓝黑底、发光描边、光晕呼吸与场景切换为目标；不要把它的发光 / 光晕动效搬进路线 A。

## 目录结构

```text
editorial-short-video/
├── SKILL.md
├── assets/                  # 可复制的工程骨架、脚本、封面版式
├── chattts/                 # 自包含 ChatTTS 脚本、配置与 speaker
├── references/              # 按阶段读取的详细规范
├── scripts/                 # 初始化与 Skill 资产护栏
└── tools/cover-render/      # 所有工程共用的封面 PNG 渲染器与依赖
```

## 常用维护命令

```bash
# 校验 Skill 结构
python3 ~/.agents/skills/.system/skill-creator/scripts/quick_validate.py \
  ~/.codebuddy/skills/editorial-short-video

# 校验封面资产没有混入成品内容
python3 ~/.codeflicker/skills/editorial-short-video/scripts/check-cover-assets.py
```

## references 导航

| 文件 | 用途 |
|---|---|
| [workflow.md](references/workflow.md) | 阶段化工作流与 review 门禁（含 4A / 4B） |
| [visual-language.md](references/visual-language.md) | 色板、字体、字幕与图示语法 |
| [motion-design.md](references/motion-design.md) | 镜头级连续动效契约、运动模式与阶段 4B review |
| [hyperframes-contract.md](references/hyperframes-contract.md) | HyperFrames 工程契约与音画同步 |
| [voice-chattts.md](references/voice-chattts.md) | ChatTTS 配音参数与常见问题 |
| [title-strategy.md](references/title-strategy.md) | 四类非问句标题的生成与评分 |
| [cover-spec.md](references/cover-spec.md) | 封面生成规程、描述策略与自检 |
| [token-economy.md](references/token-economy.md) | 资产复用与省 token 策略 |
| [text-to-motion.md](references/text-to-motion.md) | 路线 B：高动效参考片复刻、三层编译器与 `assets/text2motion/` 脚本 |
