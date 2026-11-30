# 编辑式 / 纸媒批注风视觉语言

来源：`design-review-a-combined.html`（「01 视觉语言」+「A 编辑部的阅读桌」）。已固化在 `assets/index.base.tpl` 的 CSS 里，**直接复制，不要重新设计**。

## 1. 色板（CSS 变量，照抄）

| 变量 | 色值 | 用途 |
|---|---|---|
| `--paper` | `#F7F5EF` | 暖白纸面，页面底色 |
| `--paper-card` | `#FFFEF9` | 卡片/书页，比底色亮一档 |
| `--ink` | `#22392E` | 森林绿，正文与主标题 |
| `--orange` | `#CC532F` | 批注橙，强调与框选 |
| `--sage` | `#637962` | 鼠尾草，辅助文字、页眉、图注 |
| `--line` | `#C5CDBB` | 分隔线 |
| `--line-soft` | `#DCE0D4` | 行内浅分隔 |
| `--yellow` | `#D8AA5C` | 书脊黄，点缀 |

字体：`-apple-system, BlinkMacSystemFont, Arial, sans-serif`（HyperFrames lint 对字体声明敏感，勿改回 PingFang 列表）；序号/代码用 `ui-monospace, monospace`。

## 2. 三原则（沿用「01 视觉语言」）

1. **一个主焦点**：每屏只有一个视觉中心，其余元素降到低透明度（常 `.14–.22`）依次点亮。
2. **精确文字优先**：靠排印、编号、索引、批注传递信息，不靠装饰性图形。
3. **动作服务解释**：动效只在「翻页、框选、路径点亮、盖章、填入」这类语义动作上出现。

## 3. 版面（1080×1920，骨架已写死）

```
scene-head   top:72   left/right:80   页眉「序章 / 01 · 开场」+ 系列名，底部分隔线
h1           top:160  left/right:80   font-size:88，两行，橙色强调词
deck         top:392                 副标题，sage 31px
focus        top:510  height:850      主视觉区（卡片/书单/索引/时间轴）
foot-line    bottom:424               一行结论，上方分隔线
captions     bottom:250 height:170    字幕带，64px，单行
safe-note    bottom:78                安全区提示（可选，低透明度）
```

**底部 250px 为平台安全区**，字幕与任何内容不得进入。原 `vertical-short-video-production` 的通用约束是「1700–1920 禁止任何内容」，本工程用 `captions bottom:250` 实现，两者等价。

## 4. 画面语法（A / 编辑部的阅读桌）

可复用组件，全部在 `index.base.tpl` 与 `build_index.py` 的 `render_section()` 里：

- **书单页 / 索引卡**：`CURATED READING` 页眉 + 编号行（`01–04`）+ 每行副标题 + 箭头，逐行淡入
- **页边类比批注**：左侧 5px 橙色竖线 + 两栏对照（「早期造飞机 / 早期研究 AI」）
- **两件事对照卡**：句法分析 / 语义分析，橙色序号，依次点亮
- **规则链 / 路径点亮**：节点 + 橙色 `chain-track` 用 `scaleX` 从左展开
- **模板填空**：句子里留橙色下划线槽位，候选词填入
- **页签**：检索 / 填空 / 匹配，底部橙线依次展开
- **盖章**：橙色描边印章（「非生成」），`scale 1.35→1` + 轻微旋转
- **框选**：橙色矩形 `scaleX 0→1`，围住关键词
- **年表 / 时间轴**：年份 + 事件，逐条点亮
- **原图批注**：保留原图并叠橙色批注框，纠正图中不准确处

## 5. 动效实现约定

- 用 GSAP timeline，绝对时间（`scene.start + scene.audio * ratio`），不用百分比
- 淡入用 `ease: "power2.out"`，翻入用 `power3.out`
- **容器与内容共用同一 opacity 入场**：背景色块和子元素必须一起淡入，不能先出现空色块
- 缩放/展开类动效**必须用 `tl.fromTo()` 显式给初值**（如 `{scaleX:0} → {scaleX:1}`）。CSS 里写 `transform: scaleX(0)` 会与 GSAP 变换冲突，HyperFrames lint 会报错
- **伪元素 `::after` 不能被 GSAP tween** → 用真实 `<i class="tab-line">` 元素代替
- 禁用 3D `rotateY` 翻页（竖屏透视变形），用 2D 平移/缩放/淡入

## 6. 字幕

- **始终单行**，任何时刻只有一条；旧行淡出 → 新行淡入
- `splitCaptions()`：运行时用 canvas `measureText` 按 `group.clientWidth - 84` 切分，超宽内容自动拆成后续段，保留 `<em>` 强调
- 字号 64px、`white-space: nowrap`、字重 500
- 代价：个别长句会在词中间断开（如「机器翻 / 译」），这是「始终单行」的必然结果，可接受
- 不要用 `<br>` 手工换行

## 7. 禁用（AI slop 红线）

禁 **蓝紫渐变、玻璃拟态、漂浮粒子、无意义光晕、赛博霓虹堆砌**。若需生图，负向约束固定：`flat design, solid color blocks, no gradient, no glow, no particles, no glassmorphism`。

原项目里 4 张「时代」图是深蓝粒子风 3:1 宽横条，与暖白编辑式冲突、放进 9:16 只能占中间一条带 → 当时的决策是**只作内容依据、画面全部重绘**，仅保留 `AI包含关系.png`（竖幅）并加橙色批注。遇到同类风格冲突照此处理。

## 8. 封面视觉

封面与视频共用同一套色板；V2 还需与**本项目**首帧结构一致（每片不同，必须现读 `scenes/s01.html`，不套用任何示例）。

生成规程与约束见 `references/cover-spec.md`；skill 的 `assets/封面v1.svg` / `封面v2.svg` 只提供**无文案的版式骨架**（几何 / 色板 / 字号 + `{{...}}` 占位符）。
