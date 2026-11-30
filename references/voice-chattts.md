# ChatTTS `gentle_female` 配音（自包含，无需读外部 skill）

能力已整体复制到本 skill 的 `chattts/`，`init-project.sh` 会把它放进新项目的 `production/chattts/`。运行时唯一外部依赖是本机 ChatTTS 安装（路径由 `chattts/config.json` 的 `chatts_root` 指定，默认 `/Users/sunzhenchao/ChatTTS`）。

## 1. 固定参数

`chattts/voice_presets.json` 的 `gentle_female` 共 6 个字段：

| 字段 | 值 |
|---|---|
| `speaker_file` | `3_gentle_female_v2.txt` |
| `temperature` | 0.3 |
| `top_P` | 0.5 |
| `top_K` | 10 |
| `repetition_penalty` | 1.05 |
| `skip_refine` | true |

预设里**没有** `prompt` 和 `manual_seed` 字段。调用时必须：

```python
params_infer_code=ChatTTS.Chat.InferCodeParams(
    spk_emb=spk, temperature=..., top_P=..., top_K=...,
    repetition_penalty=..., 
    prompt=preset.get("prompt", ""),   # → ""，必须显式给
    manual_seed=42)                     # → 固定，必须显式给
```

`build_voice.py` / `chattts/chattts_batch.py` 都已按此实现。

## 2. 三条铁律

### 铁律 1：`prompt=""` 必须显式给

`InferCodeParams` 的默认 `prompt` 是 `"[speed_5]"`。若漏传，ChatTTS 会加语速控制标记，语音**系统性变慢变长 15–18%**，且各 seed 都差不多（因为不是随机波动而是固定偏移）。曾因探针脚本漏这一句，误判为「固定 seed 导致变长」，白做了两轮 seed 扫描。

### 铁律 2：`manual_seed` 必须固定

`spk_emb` 只锁定「大致音色」，不锁定基频与韵律。seed 为 `None` 时走全局随机状态，每次 `infer()` 都是新采样 → 同音色不同镜听起来像换了人。实测：S03 基频 151.4Hz，比 S01 高 19.5Hz（约 2.4 半音）。固定 `seed=42` 后，三条 F0 极差从 19.6Hz 收敛到 2.1Hz。

> 早期试片若用随机版生成过音轨，用 `--ids` 以固定 seed 重生成即可并入统一音色；不必为了「对齐」去挑 seed。

### 铁律 3：一次加载模型、批量生成全片

`chat.infer()` 每次调用推进随机状态；分批生成 / 单独重生成单条会让音色不一致。**同一个 `ChatTTS.Chat()` 实例里连续生成所有镜头**。局部重生成只用于「用户改了某几条文案」，`--ids` 仍在同一实例内批量处理。

## 3. `jobs.json` 契约（唯一配音输入）

```json
{
  "id": "S02",
  "text": "给 ChatTTS 的读法文本",
  "display_text": "屏幕字幕原文（分镜稿旁白）",
  "output": "/abs/path/production/audio/S02.mp3",
  "style": "gentle_female"
}
```

- **`text` 与 `display_text` 必须分离**。`display_text` 是分镜稿原文，屏幕字幕永远显示它，不得用朗读替代词覆盖。
- `output` 必须是**绝对路径**（脚本会 `os.chdir(CHATTS_ROOT)`）。
- 用户手工改过 `text` 的条目要保留 → 用 `--ids`，不要跑全量 `--force`（后者从分镜稿重新提取，会覆盖用户改动）。

## 4. `normalize()` 读法规范（`build_voice.py`）

屏幕原文 → 配音读法的转换，规则固定：

1. **阿拉伯数字 → 中文读法**：`2022` → `二零二二`、`50 年代` → `五十年代`；年份用逐字读，序数用「第 N」。
2. **英文术语整体保护**：用占位符保护 `word2vec` / `GPT-1` / `n-gram` / `seq2seq` 等，避免数字被逐字改写（`word2vec` → `word二vec`）。占位符用字母编码而非 `\x00数字`，否则会被后续正则吃掉。
3. **标点清理**：`：`→`，`、`——`→`，`、去 `「」《》`、`；。`→`。`、合并连续句号、去 `①→↑✓✗` 等符号、折叠空白。
4. **残留检查**：normalize 后不得留 `\x00` 占位符或孤立分号。

> 少量 `found invalid characters` 日志是技术术语里的连字符/数字被 ChatTTS 忽略（如 `n-gram` 的 `-`、`GPT-1/2/3`），属已知现象；交付时提示用户重点试听这几处，不要为此反复重生成。

## 5. 响度

每条音轨两遍 `loudnorm` 到约 **−16 LUFS**（`I=-16:TP=-1.5:LRA=11`），`-ar 48000 -c:a libmp3lame -b:a 128k`。三条以上音轨必须统一，否则听感忽大忽小（实测早期三条平均响度差约 8 dB）。两遍法不改变时长。

## 6. 时长只能回读，不能推算

ChatTTS 是自回归采样，**没有「按文本字数对齐时长」的机制**：句内停顿、语速、尾音、何时输出结束符全由采样决定。所以：

- 分镜稿里的估时只用于文档，不进工程
- 时长一律 `ffprobe -show_entries format=duration` 回读，写 `voice_timings.json`
- `build_index.py` 从该文件注入所有 `data-duration` / `data-start` / `timeline.json`，**不在任何地方手写数字**

### 6.1 长文本会被静默截断（约 30 秒 / 单次）

ChatTTS 的 `infer([text])` 传入 **list** 时不会触达内部分句逻辑；`max_new_token=2048` 是含文本 token 的总预算，约合 **30 秒音频**。超出后模型直接停止，不报错、不警告，表现为「后半段没声音，但字幕还在继续」。

实测：S02 原文 239 字，音轨只念到 182 字（30.4s）就结束，尾部 33 字整段丢失。修复后同一文本分 3 块合成，38.5s 完整。

`build_voice.py` 已内置防护：

- 先按 `。！？` 分句，按 ≤110 字打包成块；逐块合成后以 0.18s 静音拼接
- 任一块生成超过 27s，自动在逗号/句号处再对半切分
- 块内仍用同一 `spk_emb + manual_seed=42`，音色不变；块边界只落在句末，不改朗读内容

完整性校验：`build_align.py` 用 Whisper 词级转写计算覆盖率，**低于 90% 直接判截断并中止构建**（`EDITORIAL_ASR_STRICT=0` 可关）。修复前 S02 覆盖率为 85%，会被这条闸门拦住。

## 7. 踩坑速查

| 现象 | 根因 | 处理 |
|---|---|---|
| 全片语音整体变慢变长 | 漏传 `prompt=""`，用了默认 `[speed_5]` | 显式给 `prompt=preset.get("prompt","")` |
| 某镜音色更尖 / 像换人 | 未固定 seed，或分批生成 | 固定 `manual_seed=42`，一次实例批量生成 |
| 数字没读出来 / 报错 | 阿拉伯数字或标点 | 走 `normalize()` |
| 音轨变了但画面不同步 | 时长写死在 index.html 10 处 | ffprobe 回读 + `build_index.py` 重排 |
| 某镜后半段没声音、字幕却继续 | 长文本单次生成触顶约 30s | `build_voice.py` 自动分块；`build_align.py` 用 ASR 覆盖率闸门拦截 |
| 字幕与语音差约 1 秒 | 句中自然停顿被当成句读边界；或 ASR 不可用退回字重等比例估算 | ASR 词级时间戳优先；**兜底模式（构建输出「对齐=停顿」）必须人工试听**，`npm run check:av` 会把这些镜列为 warn |
| 各镜音量忽大忽小 | 未做响度归一化 | 两遍 loudnorm −16 LUFS |
| 重生成覆盖了用户改的文案 | 跑了全量 `--force` | 用 `--ids S02,S08 --force` |

## 8. 环境

```bash
arch -arm64 python3 -c "import ChatTTS, torch; print('ok')"   # 校验本机依赖
```

`PYTORCH_ENABLE_MPS_FALLBACK=1` 由脚本自动设置。模型加载约需数十秒，用后台任务跑，不要阻塞对话。

### 可选：启用词级 ASR 对齐

```bash
pip3 install mlx-whisper
export HF_ENDPOINT=https://hf-mirror.com          # 首次下载模型用镜像
EDITORIAL_ASR_DOWNLOAD=1 python3 production/build_align.py   # 首次拉取并转写
```

模型缓存后，`build_align.py` 会自动复用 `asr_cache.json`（按音频 SHA 命中），后续构建不联网。未安装 / 未缓存时自动退回字重＋停顿吸附，并在构建输出中标记 `对齐=停顿`。可用 `EDITORIAL_ASR=0` 强制关闭，`EDITORIAL_ASR_MODEL` 换模型。

`check_av.py` 复用同一份 `asr_cache.json` 作为**独立语音基准**：反查每个句读首字的真实发声时刻，与 `align.json` 边界比对，偏差 > `EDITORIAL_AV_TOL`（默认 0.8s）即报「字幕会滞后 / 提前于语音」。音轨重生成后 SHA 变化会 cache miss，需先重跑 `build_align.py` 再校验。契约见 `references/hyperframes-contract.md §9`。
