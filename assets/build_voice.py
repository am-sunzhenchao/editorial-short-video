#!/usr/bin/env python3
"""
build_voice.py — 从分镜稿提取全片旁白，一次性加载 ChatTTS 批量生成配音。

固定约束（治本项，避免逐镜实验）：
  - manual_seed = 42（全局统一音色），prompt = ""（与 chattts_batch.py 一致）
  - 其余参数全部读自随项目自包含的 chattts/ 的 gentle_female 预设
  - 两遍 loudnorm 归一化到约 -16 LUFS
  - ffprobe 回读每条真实时长，写入 voice_timings.json 供时间轴使用

用法：arch -arm64 python3 build_voice.py [--force] [--ids S02,S08]
      EDITORIAL_STORY=/path/to/分镜稿.html 可覆盖分镜稿路径
      --force 强制重生成已存在的音频（默认跳过）
"""
import os
import sys
import re
import json
import html
import argparse
import subprocess

# 所有路径从脚本自身位置推导；复制整个 assets/ 到新项目 production/ 后即可直接运行。
PROD = os.path.dirname(os.path.abspath(__file__))
ROOTDIR = os.path.dirname(PROD)
# 分镜稿默认放在项目根目录；可用环境变量覆盖
STORY = os.environ.get("EDITORIAL_STORY", os.path.join(ROOTDIR, "分镜稿.html"))
# ChatTTS 能力随 skill 自包含复制到 production/chattts/，不再依赖外部 skill
SKILL = os.path.join(PROD, "chattts")
ROOT = json.load(open(os.path.join(SKILL, "config.json"), encoding="utf-8"))["chatts_root"]
SEED = int(os.environ.get("EDITORIAL_SEED", "42"))
TAIL = float(os.environ.get("EDITORIAL_TAIL", "0.1"))
# ChatTTS 单次生成约 30s 触顶（max_new_token=2048 含文本 token），超长文本必须按句分块
CHUNK_MAX = int(os.environ.get("EDITORIAL_CHUNK_MAX", "110"))
CHUNK_HARD = 160
CHUNK_GAP = float(os.environ.get("EDITORIAL_CHUNK_GAP", "0.18"))
TTS_SR = 24000
TTS_CAP = 27.0

CN = dict(zip("0123456789", "零一二三四五六七八九"))


def num_cn(n):
    """年份逐字读，两位数按中文读法（11 -> 十一），其余逐字。"""
    if len(n) == 2 and n[0] != "0":
        a, b = int(n[0]), int(n[1])
        if a == 1:
            return "十" + (CN[n[1]] if b else "")
        return CN[n[0]] + "十" + (CN[n[1]] if b else "")
    return "".join(CN[c] for c in n)


def normalize(text):
    """配音读法规范化：只改写法，不改内容；屏幕字幕仍用 display_text 原文。"""
    text = text.replace("\n", "").replace("\r", "")
    # 英文术语（含内嵌数字/连字符）整体保护，避免 word2vec -> word二vec
    # 占位符用字母编码，否则里面的数字会被下面的逐字读规则改掉，导致还原失败
    tokens = []

    def encode(n):
        code = ""
        while n:
            n, r = divmod(n - 1, 26)
            code = chr(65 + r) + code
        return code

    def decode(code):
        n = 0
        for ch in code:
            n = n * 26 + (ord(ch) - 64)
        return n

    def protect(m):
        tokens.append(m.group(0))
        return "\x00%s\x00" % encode(len(tokens))

    text = re.sub(r"[A-Za-z][A-Za-z0-9\-]*", protect, text)
    # 小数：0.85 -> 零点八五
    text = re.sub(r"(\d+)\.(\d+)",
                  lambda m: "".join(CN[c] for c in m.group(1)) + "点" + "".join(CN[c] for c in m.group(2)),
                  text)
    # 其余独立数字（年份逐字、两位数按中文读法）
    text = re.sub(r"\d+", lambda m: num_cn(m.group(0)), text)
    # 标点与残留符号
    text = text.replace("；。", "。")
    for a, b in (("：", "，"), ("；", "，"), ("——", "，"), ("「", ""), ("」", ""),
                 ("《", ""), ("》", "")):
        text = text.replace(a, b)
    text = re.sub(r"。{2,}", "。", text)
    text = re.sub(r"[①②③④⑤⑥⑦⑧→↑✓✗]", "", text)
    text = re.sub(r"\x00([A-Z]+)\x00", lambda m: tokens[decode(m.group(1)) - 1], text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tts_chunks(text):
    """按句切块，保证单次合成时长低于 ChatTTS 约 30s 的生成上限。"""
    sents = [s.strip() for s in re.split(r"(?<=[。！？])", text) if s.strip()]
    chunks, cur = [], ""
    for s in sents:
        if cur and len(cur) + len(s) > CHUNK_MAX:
            chunks.append(cur)
            cur = ""
        cur += s
    if cur:
        chunks.append(cur)
    out = []
    for c in chunks:
        if len(c) <= CHUNK_HARD:
            out.append(c)
            continue
        part = ""
        for p in re.split(r"(?<=[，])", c):
            if part and len(part) + len(p) > CHUNK_MAX:
                out.append(part)
                part = ""
            part += p
        if part:
            out.append(part)
    return out


def extract_story():
    s = open(STORY, encoding="utf-8").read()
    sec = s[s.index("<!-- 04 分镜稿 -->"):s.index("<!-- 05 旁白连读稿 -->")]
    out = []
    for _sid, body in re.findall(r'<article class="shot" id="(s\d+)">(.*?)</article>', sec, re.S):
        no = re.search(r'<div class="no">(S\d+)</div>', body).group(1)
        m = re.search(r'<div class="k">旁白</div><div class="v hl">(.*?)</div>', body, re.S)
        raw = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
        out.append({"id": no, "text": normalize(raw), "display_text": raw,
                    "output": "%s/audio/%s.mp3" % (PROD, no), "style": "gentle_female"})
    return out


def probe(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path], text=True).strip())


def loudnorm(path):
    base = "loudnorm=I=-16:TP=-1.5:LRA=11"
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path,
                        "-af", base + ":print_format=json", "-f", "null", "-"],
                       text=True, capture_output=True, check=True)
    m = json.loads(re.findall(r"\{\s*\"input_i\".*?\}", p.stderr, re.S)[-1])
    af = (base + ":measured_I=%s:measured_TP=%s:measured_LRA=%s"
          ":measured_thresh=%s:offset=%s:linear=true" %
          (m["input_i"], m["input_tp"], m["input_lra"], m["input_thresh"], m["target_offset"]))
    tmp = path.replace(".mp3", ".norm.mp3")
    subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", path, "-af", af,
                    "-ar", "48000", "-c:a", "libmp3lame", "-b:a", "128k", tmp],
                   check=True, capture_output=True)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--ids", help="逗号分隔镜头 id（如 S02,S08）：仅从 jobs.json 读取这些条目的 text 重新生成，不碰分镜稿")
    args = ap.parse_args()

    jobs_path = PROD + "/jobs.json"
    if args.ids:
        ids = [x.strip().upper() for x in args.ids.split(",") if x.strip()]
        full = json.load(open(jobs_path, encoding="utf-8"))
        by_id = {j["id"]: j for j in full}
        missing = [i for i in ids if i not in by_id]
        if missing:
            raise SystemExit("[error] jobs.json 缺少 id: %s" % ",".join(missing))
        todo = [by_id[i] for i in ids]  # 指定即重生成
        print("[regen] ids=%s · 从 jobs.json 读取 text（不碰分镜稿）· seed=%d" %
              (",".join(ids), SEED), flush=True)
    else:
        story = extract_story()
        assert story, "分镜稿 §04 未提取到任何分镜卡"
        # 若已有 jobs.json，按 id 保留用户手工改过的 text/display_text；否则全量从分镜稿生成
        if os.path.exists(jobs_path):
            preserved = {j["id"]: j for j in json.load(open(jobs_path, encoding="utf-8"))}
            full = [preserved.get(j["id"], j) for j in story]
        else:
            full = story
        json.dump(full, open(jobs_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("[jobs] wrote %d jobs" % len(full), flush=True)

        todo = [j for j in full if args.force or not os.path.exists(j["output"])]
        print("[gen] %d to generate, seed=%d" % (len(todo), SEED), flush=True)

    if todo:
        os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"
        sys.path.insert(0, ROOT)
        os.chdir(ROOT)
        import ChatTTS
        from tools.audio import pcm_arr_to_mp3_view
        import numpy as np

        preset = json.load(open(SKILL + "/voice_presets.json", encoding="utf-8"))["gentle_female"]
        spk = open(SKILL + "/speakers/" + preset["speaker_file"]).read().strip()
        chat = ChatTTS.Chat()
        chat.load(source="local", compile=False)
        print("[gen] model loaded", flush=True)

        def synth(text, depth=0):
            wavs = chat.infer([text], skip_refine_text=preset.get("skip_refine", True),
                              params_infer_code=ChatTTS.Chat.InferCodeParams(
                                  spk_emb=spk,
                                  temperature=preset["temperature"],
                                  top_P=preset["top_P"],
                                  top_K=preset["top_K"],
                                  repetition_penalty=preset["repetition_penalty"],
                                  prompt=preset.get("prompt", ""),
                                  manual_seed=SEED))
            arr = np.asarray(wavs[0]).flatten()
            dur = len(arr) / TTS_SR
            if dur > TTS_CAP and depth < 3:
                marks = [m.end() for m in re.finditer(r"[，。！？]", text)
                         if 0 < m.end() < len(text)]
                if marks:
                    mid = len(text) // 2
                    cut = min(marks, key=lambda i: abs(i - mid))
                    left, right = text[:cut], text[cut:]
                    print("[split] %.1fs 触顶，再切：…%s | %s…" % (dur, left[-10:], right[:10]),
                          flush=True)
                    return np.concatenate([
                        synth(left, depth + 1),
                        np.zeros(int(TTS_SR * CHUNK_GAP), np.float32),
                        synth(right, depth + 1)])
            return arr

        for j in todo:
            chunks = tts_chunks(j["text"])
            parts = []
            for ci, c in enumerate(chunks):
                arr = synth(c)
                parts.append(arr)
                print("[chunk] %s %d/%d %6.2fs  %s" %
                      (j["id"], ci + 1, len(chunks), len(arr) / TTS_SR, c[:20]), flush=True)
            gap = np.zeros(int(TTS_SR * CHUNK_GAP), np.float32)
            wav = parts[0]
            for p in parts[1:]:
                wav = np.concatenate([wav, gap, p])
            with open(j["output"], "wb") as f:
                f.write(pcm_arr_to_mp3_view(wav))
            loudnorm(j["output"])
            print("[gen] %s %d块 %.3fs" % (j["id"], len(chunks), probe(j["output"])), flush=True)
    else:
        print("[gen] nothing to do", flush=True)

    audio = {}
    for j in full:
        sid = j.get("id") or os.path.basename(j["output"]).replace(".mp3", "")
        audio[sid] = round(probe(j["output"]), 3)
    out = {"seed": SEED, "tailSeconds": TAIL,
           "loudness": "two-pass loudnorm, approximately -16 LUFS", "audio": audio}
    json.dump(out, open(PROD + "/voice_timings.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("[done] total audio %.3fs + %d x %.1f tail = %.3fs" %
          (sum(audio.values()), len(audio), TAIL, sum(audio.values()) + len(audio) * TAIL), flush=True)


if __name__ == "__main__":
    main()
