# 省 token 策略：把可复用内容固化成资产

> 本文件是这个 skill 存在的理由。用户在项目里明确反馈过「太费 token 了，给个简单快速的答案就行，后面还有不少分镜没生成」。下面是从那次对话里复盘出的规则。

## 1. token 都花在哪了

复盘实际消耗，大头**不是**写文案，而是：

1. **反复重写同一套代码**：画面 CSS、GSAP 时间轴、字幕切分、分镜稿 HTML 样式、封面 SVG 结构 —— 每次新项目都从头生成一遍。
2. **反复实验与比对**：逐镜试听、比对音色基频、扫描 seed、重生成再回退。曾为「S03 音色不一致」做了编码/响度/F0 测量、8 seed × 3 条共 24 次生成、两轮扫描，最后发现只是探针脚本漏传 `prompt=""`。
3. **手算与手写数字**：估时、场景起点、根总长，写死在 10 处；音轨一变就要全量重算并逐处同步。
4. **把大输出灌进上下文**：lint / validate / dump-dom / 关键帧描述全文进对话。

## 2. 固化后的分工

**模型只创作「内容」**，其余全部复制或脚本化：

| 只由模型创作 | 由资产/脚本提供，不重新生成 |
|---|---|
| 分镜旁白文案 | 分镜稿 HTML 的 CSS 与 §00–§09 章节结构 |
| 每镜「分镜内容 / 动效 / 素材」三行描述 | `index.base.tpl` 的 CSS 变量、版面、GSAP、`splitCaptions()` |
| `build_index.py` 里 `S = [...]` 的每镜动效数据 | `build_voice.py` / `build_index.py` 全部逻辑 |
| 封面非问句标题 / 要点 / 批注 / 描述（来自封面简报与项目元数据） | `references/title-strategy.md` 的四类标题方法、封面 SVG 的**版式骨架（仅几何 / 色板 / 字号，无文案）**、`render-cover.mjs` |
| — | ChatTTS 能力（`chattts/` 整目录） |
| — | `package.json` / `hyperframes.json` / `vendor/gsap.min.js` |
| — | 所有时长数字（ffprobe 回读注入） |

## 3. 新项目的最小操作序列

```bash
# 1) 一条命令，复制全部资产（不产生任何模型生成）
~/.codebuddy/skills/editorial-short-video/scripts/init-project.sh /path/to/新项目

# 2) 模型只填 分镜稿.html 的 §04/§05（用骨架里那张示例卡复制 N 份）
# 3) 模型只写 build_index.py 的 S = [...] 数据区
# 4) 三条命令，出全片工程
arch -arm64 python3 production/build_voice.py
python3 production/build_index.py
cd production && npm run lint && npm run validate
```

对话里只需要报**结果**（几条音轨、总长、校验结论），不需要贴代码、不需要贴日志全文。

## 4. 输出控制规则（每次都遵守）

- 长命令输出一律 `2>&1 | tail -N` 或 `| grep -E '<关键字段>'`，只把结论带进对话。
- 校验类命令串联成一条 Bash，一次返回结果，不要为每一步单独开一轮对话。
- 截图 / 封面目检：只让视觉模型回答「有无缺陷」，不要把整页描述复述一遍。
- 不在对话里 paste 生成好的 HTML / CSS 全文；文件用 `cp` 或 Write 直接落盘。
- 诊断问题先给**结论 + 方案**，不要贴中间实验数据；只有用户追问才展开。

## 5. 反面模式（不要再做）

| ❌ 别这样 | ✅ 改成 |
|---|---|
| 为挑一个「音色对齐」的 seed 扫描 8 个候选 × 3 条音轨 | 固定 `seed=42` + `prompt=""`，一次批量生成，天然一致 |
| 逐镜试听 → 发现不一致 → 只重生成那一镜 | 全片一次生成；局部重生成只用于**用户改了文案**，用 `--ids` |
| 把时长写死在 index.html 的 10 处，音轨变了再逐处改 | ffprobe 回读 → `voice_timings.json` → 脚本注入，重跑两条命令即可 |
| 每改一处就跑一轮 lint/validate/截图并贴全部输出 | 改动集中做完，最后跑一次串联校验，只报结论 |
| 重新读 `vertical-short-video-production` 去找封面规范 / ChatTTS 用法 | 本 skill 的 `references/` 与 `chattts/` 已自包含 |
| 遇到异常先做多轮对照实验 | 先查**已知踩坑清单**（`voice-chattts.md`、`hyperframes-contract.md`），多半已有答案 |
| 把上次成品封面或 skill 里的示例文案 cp 进新项目当封面 | 阶段 6 先用封面简报生成非问句标题，再按内容清单与 `scenes/s01.html` 首帧生成；不自动读取 source / 分镜稿，`init-project.sh` 的 `cover/` 保持为空 |
| 画面元素按 DOM 顺序均分句读、或拿 `align.json` 自己验自己 | `reveal.json` 逐元素语义锚点 + `check_av.py` 独立语音基准，两个自证循环都从外部打断 |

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
