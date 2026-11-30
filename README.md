# editorial-short-video

制作「编辑式 / 纸媒批注风」中文竖版科普短视频的完整 Skill，适用于微信视频号、抖音等平台的 1080×1920 知识解释类内容。

它把分镜稿、ChatTTS 配音、HyperFrames 动效、单行字幕、音画同步校验和封面生成整合为一条可复用的工作流。默认只产出审阅工程，不自动渲染视频。

## 适用场景

- 把文章、资料或观点整理成中文竖版科普短视频
- 需要暖白纸面、森林绿正文、橙色批注、书单与索引卡式视觉语言
- 需要稳定的 ChatTTS `gentle_female` 配音
- 需要分镜稿、配音、字幕、动效和封面的分阶段 review
- 在视频ready后，可以生成对应的标题、封面、详情等内容，方便直接发布
- 需要自动检查字幕、时间轴、音画同步和封面规范

## 安装与调用

将本目录放到你使用的agent cli目录下，或者导入到对应的agent app中，比如：

```text
~/.codebuddy/skills/editorial-short-video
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
├── 分镜稿.html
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
    ├── check_structure.py
    ├── check_timing.py
    ├── check_sync.py
    ├── check_av.py
    ├── check_cover.py
    └── package.json
```

### 2. 准备素材

- 将原始素材写入项目根目录的 `source.txt`
- 将配图放入项目根目录
- 填写 `分镜稿.html` 的 §04 每镜内容和 §05 连读稿
- 按需填写 `production/build_index.py` 的 `S = [...]` 动效数据区

### 3. 生成配音与动效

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

```bash
cd production
npm run dev
npm run check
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
| 1 分镜稿 | `分镜稿.html`，含逐镜旁白、画面、动效、素材和连读稿 | 必须 review |
| 2 前三镜试片 | S01–S03 动效、配音、字幕 | 必须 review |
| 3 全片配音 | 全部 MP3 与 `voice_timings.json` | — |
| 4 全片动效 | S04+ 分片、`index.html`、时间轴与同步锚点 | — |
| 5 校验 | 结构、时间、音画同步、语音基准、lint、validate | 必须 review |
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
- 新增动画必须登记到 `reveal.json` / `sync_expect.json`
- 音轨、字幕、画面分别以 ASR 时间戳、句读边界和画面锚点为准
- 默认不渲染；导出 PNG 或 MP4 必须获得用户明确许可

## 封面规范

封面只在用户明确要求时生成，输出 V1/V2 两版 SVG，不默认输出 PNG。

- 标题必须是非问句陈述句或判断句，≤16 字
- 按共鸣、悬念、争议、反常识四类方法生成候选并评分
- V1、V2、`标题.txt` 三处标题必须完全一致
- V2 必须读取本项目 `scenes/s01.html`，按首帧结构重绘
- 封面阶段不自动读取 `source.txt`、`source.md` 或 `分镜稿.html §04`
- `描述.txt` 默认生成 600–800 字符的信息型摘要：核心概念写定义与边界，方法路径写适用条件，不能只列主题词
- `cover/` 内不得残留 PNG

详见 [references/title-strategy.md](references/title-strategy.md) 和 [references/cover-spec.md](references/cover-spec.md)。

## 目录结构

```text
editorial-short-video/
├── SKILL.md
├── assets/                  # 可复制的工程骨架、脚本、封面版式
├── chattts/                 # 自包含 ChatTTS 脚本、配置与 speaker
├── references/              # 按阶段读取的详细规范
└── scripts/                 # 初始化与 Skill 资产护栏
```

## 常用维护命令

```bash
# 校验 Skill 结构
python3 ~/.agents/skills/.system/skill-creator/scripts/quick_validate.py \
  ~/.codebuddy/skills/editorial-short-video

# 校验封面资产没有混入成品内容
python3 ~/.codebuddy/skills/editorial-short-video/scripts/check-cover-assets.py
```

## references 导航

| 文件 | 用途 |
|---|---|
| [workflow.md](references/workflow.md) | 六阶段工作流与 review 门禁 |
| [visual-language.md](references/visual-language.md) | 色板、字体、字幕与动效语法 |
| [hyperframes-contract.md](references/hyperframes-contract.md) | HyperFrames 工程契约与音画同步 |
| [voice-chattts.md](references/voice-chattts.md) | ChatTTS 配音参数与常见问题 |
| [title-strategy.md](references/title-strategy.md) | 四类非问句标题的生成与评分 |
| [cover-spec.md](references/cover-spec.md) | 封面生成规程、描述策略与自检 |
| [token-economy.md](references/token-economy.md) | 资产复用与省 token 策略 |
