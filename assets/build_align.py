#!/usr/bin/env python3
"""
build_align.py — 用实测数据生成句读边界与字幕区，杜绝手写时间点。

三个来源，全部实测：
  1. jobs.json 的 display_text  → 句读切分，决定字幕条数（与音频逐字对应）
  2. ffprobe                    → 每条音频真实时长
  3. Whisper 词级时间戳（优先）/ ffmpeg silencedetect＋字重（兜底）

输出：
  · scenes/sNN.html 的 <!--CAPTIONS:BEGIN-->…<!--CAPTIONS:END--> 区域
  · align.json（每镜：句读文本 + 边界 + 实测时长）

用法：python3 build_align.py [--dry]
      EDITORIAL_ASR=0 可关闭 ASR 对齐（退回停顿吸附）
"""
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys

PROD = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.join(PROD, "scenes")
JOBS = os.path.join(PROD, "jobs.json")
TIMINGS = os.path.join(PROD, "voice_timings.json")
EM_FILE = os.path.join(PROD, "em.json")
ALIGN = os.path.join(PROD, "align.json")
ASR_CACHE = os.path.join(PROD, "asr_cache.json")
ASR_MODEL = os.environ.get("EDITORIAL_ASR_MODEL", "mlx-community/whisper-large-v3-turbo")

PAUSE_ARGS = "silencedetect=noise=-26dB:d=0.10"
SNAP_TOL = 0.9
SPLIT_PUNCT = r"，。；：！？"
CAP_RE = re.compile(r"( *<!--CAPTIONS:BEGIN-->)([\s\S]*?)( *<!--CAPTIONS:END-->)")


def clauses(text):
    t = re.sub(r"\s+", "", text)
    return [p for p in re.split(r"(?<=[%s])" % SPLIT_PUNCT, t) if p.strip()]


def em_wrap(clause, terms):
    out = clause
    for term in terms:
        if term in out:
            out = out.replace(term, "<em>%s</em>" % term, 1)
            break
    return out


def probe(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path], text=True).strip())


def pauses(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", PAUSE_ARGS,
                        "-f", "null", "-"], text=True, capture_output=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return [(a + b) / 2 for a, b in zip(starts, ends)]


def clean_chars(s):
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s)


def char_boundaries(clip, dur):
    w = [len(c) + 3 for c in clip]
    tot = sum(w)
    acc = 0
    b = [0.0]
    for x in w[:-1]:
        acc += x
        b.append(round(dur * acc / tot, 3))
    b.append(round(dur, 3))
    return b


def snapped_boundaries(clip, dur, pause_points):
    """兜底：字符权重推算，再吸附到最近的实测停顿中点。"""
    b = char_boundaries(clip, dur)
    snapped, used = [], set()
    for i, t in enumerate(b):
        if i == 0 or i == len(b) - 1:
            snapped.append(t)
            continue
        cand = [p for p in pause_points if abs(p - t) <= SNAP_TOL and p not in used]
        if cand:
            p = min(cand, key=lambda q: abs(q - t))
            used.add(p)
            snapped.append(round(p, 3))
        else:
            snapped.append(t)
    for i in range(1, len(snapped) - 1):          # 保证单调
        snapped[i] = max(snapped[i], snapped[i - 1] + 0.12)
    return snapped


def asr_words(path):
    """转写并缓存词级时间戳；模型未预下载时返回 None，避免构建期联网。"""
    if os.environ.get("EDITORIAL_ASR", "1") == "0":
        return None
    try:
        import mlx_whisper
    except Exception:
        return None
    hub = os.path.expanduser("~/.cache/huggingface/hub")
    tag = "models--" + ASR_MODEL.replace("/", "--")
    cached = os.path.isdir(os.path.join(hub, tag)) or os.path.isdir(ASR_MODEL)
    if not cached and os.environ.get("EDITORIAL_ASR_DOWNLOAD") != "1":
        return None
    try:
        cache = json.load(open(ASR_CACHE, encoding="utf-8"))
    except Exception:
        cache = {}
    key = hashlib.sha256(open(path, "rb").read()).hexdigest()
    if key in cache:
        return cache[key]
    r = mlx_whisper.transcribe(path, path_or_hf_repo=ASR_MODEL, language="zh",
                               word_timestamps=True, verbose=False, temperature=0)
    words = [[w["word"], round(w["start"], 3), round(w["end"], 3)]
             for s in r["segments"] for w in s.get("words", [])]
    if words:
        cache[key] = words
        json.dump(cache, open(ASR_CACHE, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    return words or None


def asr_coverage(clip, words):
    asr = "".join(clean_chars(w[0]) for w in words)
    exp = "".join(clean_chars(c) for c in clip)
    return len(asr) / max(len(exp), 1), len(asr), len(exp)


def asr_boundaries(clip, dur, words):
    chars, starts = [], []
    for text, st, _en in words:
        for ch in clean_chars(text):
            chars.append(ch)
            starts.append(st)
    asr = "".join(chars)
    exp = "".join(clean_chars(c) for c in clip)
    mapping = {}
    for a, b, n in difflib.SequenceMatcher(None, exp, asr, autojunk=False).get_matching_blocks():
        for k in range(n):
            mapping[a + k] = b + k
    fb = char_boundaries(clip, dur)
    out, pos, miss = [0.0], 0, 0
    for i, c in enumerate(clip):
        width = len(clean_chars(c))
        if i:
            at = None
            for k in range(pos, pos + width):
                if k in mapping:
                    at = starts[mapping[k]]
                    break
            if at is None:
                miss += 1
                out.append(fb[i])
            else:
                out.append(round(max(0.0, at - 0.06), 3))
        pos += width
    out.append(round(dur, 3))
    for i in range(1, len(out) - 1):
        out[i] = max(out[i], out[i - 1] + 0.12)
        out[i] = min(out[i], out[-1] - 0.12 * (len(out) - 1 - i))
    if miss:
        print("[warn] %d 个句读无转写对应字，退回字数估算" % miss)
    return out


def boundaries(clip, dur, pause_points, words=None):
    if words:
        return asr_boundaries(clip, dur, words)
    return snapped_boundaries(clip, dur, pause_points)


def caption_inner(clip, terms):
    return "\n" + "\n".join(
        '      <div class="caption">%s</div>' % em_wrap(c, terms) for c in clip) + "\n      "


def patch_captions(key, inner):
    path = os.path.join(SCENES, key + ".html")
    if not os.path.exists(path):
        return False
    html = open(path, encoding="utf-8").read()
    new, n = CAP_RE.subn(lambda m: m.group(1) + inner + m.group(3), html, count=1)
    if n != 1:
        raise SystemExit("[error] %s 缺少唯一的 CAPTIONS 标记对" % path)
    open(path, "w", encoding="utf-8").write(new)
    return True


def run(dry=False):
    jobs = json.load(open(JOBS, encoding="utf-8"))
    timings = json.load(open(TIMINGS, encoding="utf-8"))
    ems = json.load(open(EM_FILE, encoding="utf-8")) if os.path.exists(EM_FILE) else {}
    aligned, report, skipped = {}, [], []
    for j in jobs:
        sid = j["id"]
        key = sid.lower()
        path = j.get("output") or os.path.join(PROD, "audio", sid + ".mp3")
        if not os.path.exists(os.path.join(SCENES, key + ".html")):
            skipped.append(sid + "（无 scenes 分片）")
            continue
        if not os.path.exists(path):
            skipped.append(sid + "（无音轨）")
            continue
        dur = probe(path)
        expect = timings.get("audio", {}).get(sid)
        if expect is not None and abs(dur - expect) > 0.02:
            raise SystemExit("[error] %s 实测 %.3fs 与 voice_timings.json %.3fs 不一致，先重跑 build_voice.py"
                             % (sid, dur, expect))
        clip = clauses(j["display_text"])
        words = asr_words(path)
        if words:
            cov, got, want = asr_coverage(clip, words)
            print("[asr] %s 转写覆盖 %.0f%%（%d/%d 字）" % (sid, cov * 100, got, want))
            if cov < 0.90 and os.environ.get("EDITORIAL_ASR_STRICT", "1") != "0":
                raise SystemExit("[error] %s 音轨疑似截断：转写只覆盖 %.0f%% 文本；"
                                 "先重跑 python3 build_voice.py --ids %s --force"
                                 % (sid, cov * 100, sid))
        b = boundaries(clip, dur, [] if words else pauses(path), words)
        inner = caption_inner(clip, ems.get(sid, []))
        if not dry:
            patch_captions(key, inner)
        aligned[key] = {"audio": round(dur, 3), "clauses": clip, "boundaries": b,
                        "align": "asr" if words else "pause"}
        report.append((sid, len(clip), dur, b, "ASR" if words else "停顿"))
    if not dry:
        json.dump(aligned, open(ALIGN, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("镜号  句读数  实测时长  对齐  边界(秒)")
    for sid, n, dur, b, src in report:
        print(" %-4s %2d    %6.3fs   %-4s  %s" % (sid, n, dur, src, " ".join("%.2f" % x for x in b)))
    if skipped:
        print("[skip] " + "、".join(skipped))
    if not report:
        raise SystemExit("[error] 没有任何分镜同时具备 scenes 分片与音轨")
    return aligned


if __name__ == "__main__":
    run(dry="--dry" in sys.argv)
    print("[ok] %s 与字幕区已更新" % os.path.basename(ALIGN))