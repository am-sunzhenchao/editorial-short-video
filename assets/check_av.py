#!/usr/bin/env python3
"""check_av.py — 语音基准校验：用音轨自身的 ASR 词级时间戳验证 align.json 句读边界。

为什么需要：check_sync.py 用 align.json 自己的边界去采样字幕，是"自己验自己"；
边界一旦偏了（ASR 不可用走字数估算兜底、或局部识别错配），字幕会滞后于语音而
check_sync 仍全绿。本脚本的基准直接来自 asr_cache.json 的词级时间戳，不经 align.json。

用法：python3 check_av.py
环境变量：EDITORIAL_AV_TOL（默认 0.8 秒，超出即判边界偏移）
"""
import difflib
import hashlib
import json
import os
import re
import sys

# npm 脚本从 production/ 运行；也允许从别处 `cd production && python3 <path>` 调用
PROD = os.getcwd()
if not os.path.exists(os.path.join(PROD, "align.json")):
    PROD = os.path.dirname(os.path.abspath(__file__))
ALIGN = os.path.join(PROD, "align.json")
CACHE = os.path.join(PROD, "asr_cache.json")
TOL = float(os.environ.get("EDITORIAL_AV_TOL", "0.8"))


def clean_chars(s):
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s)


def clause_starts(clauses):
    """每个句读首字在「拼接后的期望文本」里的位置。"""
    out, acc = [], 0
    for c in clauses:
        out.append(acc)
        acc += len(clean_chars(c))
    return out


def asr_chars(words):
    """把词级时间戳展开成「ASR 字符 -> 该字发声时刻」。"""
    chars, starts = [], []
    for w in words:
        text, st = w[0], float(w[1])
        for ch in clean_chars(text):
            chars.append(ch)
            starts.append(st)
    return "".join(chars), starts


def mapping_of(exp, asr):
    m = {}
    for a, b, n in difflib.SequenceMatcher(None, exp, asr, autojunk=False).get_matching_blocks():
        for k in range(n):
            m[a + k] = b + k
    return m


def main():
    if not os.path.exists(ALIGN):
        print("[skip] 无 align.json（尚未构建）")
        return
    align = json.load(open(ALIGN, encoding="utf-8"))
    try:
        cache = json.load(open(CACHE, encoding="utf-8"))
    except Exception:
        cache = {}
    errs, warns, checked = [], [], 0
    for key in sorted(align):
        A = align[key]
        sid = key.upper()
        if A.get("align") != "asr":
            warns.append("%s 对齐=停顿（字重+停顿兜底），边界未经独立语音验证，必须人工试听" % sid)
        audio = os.path.join(PROD, "audio", sid + ".mp3")
        if not os.path.exists(audio):
            warns.append("%s 缺少音轨，跳过" % sid)
            continue
        sha = hashlib.sha256(open(audio, "rb").read()).hexdigest()
        words = cache.get(sha)
        if not words:
            warns.append("%s asr_cache 未命中（音轨变更后需重跑 build_align.py）" % sid)
            continue
        exp = "".join(clean_chars(c) for c in A["clauses"])
        asr, starts = asr_chars(words)
        mapping = mapping_of(exp, asr)
        cstarts = clause_starts(A["clauses"])
        b = A["boundaries"]
        low_cov = 0
        for i in range(1, min(len(cstarts), len(b) - 1)):
            lo = cstarts[i]
            hi = cstarts[i + 1] if i + 1 < len(cstarts) else len(exp)
            # 只用「该句读内部」的 ASR 对应字，绝不跨界往前找 ——
            # 首字被同音误识时往前找会抓到上一句的字，产生假阳性（如「团队」→「坦率」）。
            pos = [mapping[k] for k in range(lo, hi) if k in mapping]
            if len(pos) < max(2, 0.3 * (hi - lo)):
                low_cov += 1
                continue
            t_true, t_align = starts[min(pos)], b[i]
            checked += 1
            if abs(t_true - t_align) > TOL:
                errs.append(
                    "%s 句读 %d：align.json 边界 %.2fs，ASR 实测首字在 %.2fs（差 %+.2fs > %.2fs）→ 字幕会%s于语音"
                    % (sid, i, t_align, t_true, t_true - t_align, TOL,
                       "滞后" if t_true < t_align else "提前"))
        if low_cov:
            warns.append("%s 有 %d 个句读 ASR 覆盖不足（多为同音误识），未做独立校验，需人工试听"
                         % (sid, low_cov))
    print("语音基准   %d 个句读边界与 ASR 实测比对（容差 %.2fs）" % (checked, TOL))
    for w in warns:
        print("[warn] " + w)
    if errs:
        for e in errs[:40]:
            print("[fail] " + e)
        if len(errs) > 40:
            print("[fail] …共 %d 项" % len(errs))
        sys.exit(1)
    print("[ok] 语音基准：句读边界与音轨一致（无 ASR 缓存的镜已列 warn，需人工试听）")


if __name__ == "__main__":
    main()
