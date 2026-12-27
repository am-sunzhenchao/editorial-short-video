# 省 token 策略：把可复用内容固化成资产

> 本文件是这个 skill 存在的理由。用户在项目里明确反馈过「太费 token 了，给个简单快速的答案就行，后面还有不少分镜没生成」。下面是从那次对话里复盘出的规则。

## 1. token 都花在哪了

复盘实际消耗，大头**不是**写文案，而是：

1. **反复重写同一套代码**：画面 CSS、GSAP 时间轴、字幕切分、旧项目分镜稿 HTML 样式、封面 SVG 结构 —— 每次新项目都从头生成一遍。
2. **反复实验与比对**：逐镜试听、比对音色基频、扫描 seed、重生成再回退。曾为「S03 音色不一致」做了编码/响度/F0 测量、8 seed × 3 条共 24 次生成、两轮扫描，最后发现只是探针脚本漏传 `prompt=""`。
3. **手算与手写数字**：估时、场景起点、根总长，写死在 10 处；音轨一变就要全量重算并逐处同步。
4. **把大输出灌进上下文**：lint / validate / dump-dom / 关键帧描述全文进对话。

## 2. 固化后的分工

**模型只创作「内容」**，其余全部复制或脚本化：

| 只由模型创作 | 由资产/脚本提供，不重新生成 |
|---|---|
| 分镜旁白、画面、动效、衔接文案 | `storyboard.base.md` 的 §00–§09 结构与 `story_parser.py` 校验 |
| 每镜「分镜内容 / 动效 / 素材」三行描述 | `index.base.tpl` 的 CSS 变量、版面、GSAP、`splitCaptions()` |
| `build_index.py` 里 `S = [...]` 的每镜图示参数（短标签 + 数字） | `build_voice.py` / `build_index.py` 全部逻辑；`viz_blocks.py` 的 5 类 SVG 组件；`check_visual.py` 硬门禁；`injectContentViz()` 句读注入 |
| 封面非问句标题 / 要点 / 批注 / 描述（来自封面简报与项目元数据） | `references/title-strategy.md` 的四类标题方法、封面 SVG 的**版式骨架（仅几何 / 色板 / 字号，无文案）**、`render-cover.mjs` |
| — | ChatTTS 能力（`chattts/` 整目录） |
| — | `package.json` / `hyperframes.json` / `vendor/gsap.min.js` |
| — | 所有时长数字（ffprobe 回读注入） |

## 3. 新项目的最小操作序列

```bash
# 1) 一条命令，复制全部资产（不产生任何模型生成）
~/.codeflicker/skills/editorial-short-video/scripts/init-project.sh /path/to/新项目

# 2) 模型只让用户选一次主题：preview_themes.py 出两份预览 → --choose warm|dark
# 3) 模型只填 分镜稿.md 的 §03 衔接表、§04/§05（含每镜「视觉」三段字段，不写 HTML）
# 4) 模型只写 build_index.py 的 S = [...] 数据区，blocks 用 viz_blocks 五类图示
# 5) 命令，出全片工程；check:visual + check:theme 必须全绿
arch -arm64 python3 production/build_voice.py
python3 production/build_index.py
cd production && npm run check:visual && npm run check:motion && npm run check:theme && npm run lint && npm run validate
```

对话里只需要报**结果**（几条音轨、总长、校验结论），不需要贴代码、不需要贴日志全文。

## 4. 输出控制规则（每次都遵守）

- 长命令输出一律 `2>&1 | tail -N` 或 `| grep -E '<关键字段>'`，只把结论带进对话。
- 校验类命令串联成一条 Bash，一次返回结果，不要为每一步单独开一轮对话。
- 默认不截图、不生成图片、不做逐镜图片化质检；先跑结构、时间、锚点、首句可见性和语法检查。只有用户要求或目标镜确有画面问题时，才对该镜做一次视觉检查，且只回报缺陷结论。
- 不在对话里 paste 生成好的 HTML / CSS 全文；文件用 `cp` 或 Write 直接落盘。
- 诊断问题先给**结论 + 方案**，不要贴中间实验数据；只有用户追问才展开。

## 5. 反面模式（不要再做）

| ❌ 别这样 | ✅ 改成 |
|---|---|
| 为挑一个「音色对齐」的 seed 扫描 8 个候选 × 3 条音轨 | 固定 `seed=42` + `prompt=""`，一次批量生成，天然一致 |
| 逐镜试听 → 发现不一致 → 只重生成那一镜 | 全片一次生成；局部重生成只用于**用户改了文案**，用 `--ids` |
| 把时长写死在 index.html 的 10 处，音轨变了再逐处改 | ffprobe 回读 → `voice_timings.json` → 脚本注入，重跑两条命令即可 |
| 每改一处就跑一轮 lint/validate/截图并贴全部输出 | 改动集中做完，最后跑一次串联校验，只报结论；默认不截图 |
| 用通用组件的依次入场动效充当全片风格 | 先写动效六项契约，选择运动模式，再过 `check_motion.py` 与阶段 4B review |
| 重新读 `vertical-short-video-production` 去找封面规范 / ChatTTS 用法 | 本 skill 的 `references/` 与 `chattts/` 已自包含 |
| 遇到异常先做多轮对照实验 | 先查**已知踩坑清单**（`voice-chattts.md`、`hyperframes-contract.md`），多半已有答案 |
| 把上次成品封面或 skill 里的示例文案 cp 进新项目当封面 | 阶段 6 先用封面简报生成非问句标题，再按内容清单与 `scenes/s01.html` 首帧生成；不自动读取 source / 分镜稿，`init-project.sh` 的 `cover/` 保持为空 |
| 画面元素按 DOM 顺序均分句读、或拿 `align.json` 自己验自己 | `reveal.json` 逐元素语义锚点 + `check_av.py` 独立语音基准，两个自证循环都从外部打断 |
| 按资料目录逐条拼接，段与段突然跳主题；把旁白抄成满屏文字 | 先写主线与段落继承物/交给物，逐镜补衔接；先图后字，完整解释交给旁白与字幕 |
| 新项目继续生成 HTML 分镜稿，或只改文档不改提取脚本 | 统一 `分镜稿.md` + `story_parser.py`，新项目默认 Markdown |
| 用户手改 `index.html` 后仍跑整页构建，或只改动画不改新句读 | 先备份最新页，只做定点补丁；配音→ASR→字幕→锚点→动效→时间轴整链更新，并做无关区域 diff |
| 为截图/预览启动静态服务器、curl 探测端口 | 直接交付现有文件；需要目检就用无头浏览器读文件路径，不启动静态检查服务 |
| 没讲到的元素用 `.14` 占位；同句元素按 DOM 顺序均分 | 未讲到元素 `opacity:0`，逐元素绑定语义句读，句内关键词用比例延迟，并验证出现前/后透明度 |
| 把 PNG 复制到 assets 就宣称“已使用原图” | 检查最终页真实引用与关键帧显示；新闻图保真，方法图按色板重绘 |

## 6. 已经踩过、不必再验证的结论

这些结论固化在文档里，后续**直接采信，不要重新实验**：

- ChatTTS 默认 `prompt="[speed_5]"` 会让语音系统性变慢变长 → 必须显式 `prompt=""`
- 不固定 `manual_seed` 会让不同镜音色漂移（实测 F0 极差 19.6Hz）→ 固定 seed 后收敛到 2.1Hz
- 分批生成 / 单独重生成单条 → 随机状态不同，音色不一致 → 一次加载模型批量生成
- `skip_refine: true` 下时长由采样决定，没有「按字数对齐」机制 → 时长只能实测回读
- 阿拉伯数字、`：`、`「」`、`——` 等需转中文读法，否则 ChatTTS 忽略或报错 `found invalid characters`
- 响度用两遍 `loudnorm` 到 −16 LUFS，三条以上音轨必须统一，否则听感忽大忽小
- 字幕「始终单行」用 canvas `measureText` 按宽度硬切；代价是个别长句会在词中断开，可接受
- 每镜加 `tailSeconds` 会让场景时长 > 语音时长，且误差沿起点向后传导 → 时间轴必须由脚本统一累进
