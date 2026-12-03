#!/usr/bin/env python3
"""
check_timing.py — 动画触发时间禁止字面量。

规则：
  · tl.to / tl.from / tl.fromTo / tl.set 的 position 参数必须显式给出
  · position 不得是数字字面量（必须来自 T(...) 或变量）
  · 禁止 tl.set( 做初始隐藏（暂停时间轴里不可靠）
  · tl.* 动画参数中的 opacity 只能是 0 或 1，禁止 .14/.16/.18 等非零低透明占位

用法：python3 check_timing.py
"""
import os
import re
import sys

PROD = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(PROD, "index.html")
METHODS = {"to": 3, "from": 3, "fromTo": 4, "set": 3}   # 方法 → 含 position 的参数个数
NUM = re.compile(r"^-?(?:\d+(?:\.\d*)?|\.\d+)$")
CALL = re.compile(r"\btl\.(to|from|fromTo|set)\s*\(")
PLACEHOLDER = re.compile(r"opacity\s*:\s*\.(?:0?[1-9]\d*)\b")


def split_top(s):
    args, depth, buf, quote, esc = [], 0, "", None, False
    for ch in s:
        if quote:
            buf += ch
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = None
            continue
        if ch in "\"'`":
            quote = ch
            buf += ch
        elif ch in "([{":
            depth += 1
            buf += ch
        elif ch in ")]}":
            depth -= 1
            buf += ch
        elif ch == "," and depth == 0:
            args.append(buf.strip())
            buf = ""
        else:
            buf += ch
    if buf.strip():
        args.append(buf.strip())
    return args


def scan(src):
    hits, stack = [], []
    for m in CALL.finditer(src):
        i, depth, quote, esc = m.end() - 1, 0, None, False
        j = i
        while j < len(src):
            ch = src[j]
            if quote:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == quote:
                    quote = None
            elif ch in "\"'`":
                quote = ch
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        line = src.count("\n", 0, m.start()) + 1
        hits.append((m.group(1), line, src[i + 1:j]))
    return hits


def main():
    src = open(INDEX, encoding="utf-8").read()
    errs = []
    for name, line, body in scan(src):
        args = split_top(body)
        need = METHODS[name]
        pos = args[need - 1] if len(args) >= need else None
        if pos is None:
            errs.append("第 %d 行 tl.%s 缺少 position 参数（默认排到时间轴末尾）" % (line, name))
        elif NUM.match(pos):
            errs.append("第 %d 行 tl.%s 使用数字字面量 position: %s" % (line, name, pos))
        if name == "set":
            errs.append("第 %d 行使用 tl.set 做初始隐藏（改为 CSS opacity:0 + tl.to 淡入）" % line)
        for m in PLACEHOLDER.finditer(body):
            errs.append("第 %d 行 tl.%s 使用非零低透明 %s（必须 0 或 1）" % (line, name, m.group(0)))
    if errs:
        for e in errs:
            print("[fail] " + e)
        raise SystemExit(1)
    print("[ok] 动画时间全部由 T(...) 或变量给出，无数字字面量、无 tl.set 初始隐藏、无非零低透明占位")


if __name__ == "__main__":
    main()