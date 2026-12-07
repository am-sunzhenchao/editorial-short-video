#!/usr/bin/env python3
"""
build_scenes.py — 唯一构建入口：骨架 + scenes 分片 → index.html。

步骤：
  1. build_align.run()：按实测音轨重建每镜字幕区与 align.json
  2. 从 voice_timings.json 计算镜起点（tailSeconds 无缝衔接）并注入骨架
  3. 拼装 scenes/sNN.html 与 scenes/sNN.js，写入 index.html
  4. 结构不变量校验（标签平衡、每镜 1 个字幕容器、无游离字幕、字幕条数 = 句读数）

任何一步失败都会以非 0 退出，不产出半成品 index.html。
用法：python3 build_scenes.py
"""
import argparse
import json
import os
import re
import sys
from html.parser import HTMLParser

import build_align
import theme as theme_lib

PROD = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.join(PROD, "scenes")
SHELL = os.path.join(PROD, "index.base.tpl")
INDEX = os.path.join(PROD, "index.html")
TIMINGS = os.path.join(PROD, "voice_timings.json")

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}
SCENE_RE = re.compile(r"^s(\d+)\.html$")
SEMANTIC_SEL = re.compile(r"\.gx-rev|\.ask|\.ask-chip|\.fm-|\.learn-|\.node|\.same-cell")
BAD_OPACITY = re.compile(r"opacity\s*:\s*\.(?:0?[1-9]\d*)\b")


class Structure(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.errors, self.ids = [], [], []
        self.audios, self.orphans, self.sections = 0, 0, []
        self.cur = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = set((a.get("class") or "").split())
        if tag == "section":
            self.cur = {"id": a.get("id"), "attrs": a, "captions": 0, "caption": 0}
            self.sections.append(self.cur)
            self.ids.append(a.get("id"))
        elif tag == "audio" and "clip" in cls:
            self.audios += 1
        elif tag == "div" and "captions" in cls and self.cur:
            self.cur["captions"] += 1
        elif tag == "div" and "caption" in cls and self.cur:
            self.cur["caption"] += 1
            if not any("captions" in c for _, c in self.stack):
                self.orphans += 1
        if tag not in VOID:
            self.stack.append((tag, cls))

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1][0] != tag:
            top = self.stack[-1][0] if self.stack else "空栈"
            self.errors.append("结束标签 </%s> 与栈顶 %s 不匹配" % (tag, top))
            return
        self.stack.pop()
        if tag == "section":
            self.cur = None


def scene_keys():
    out = []
    for f in os.listdir(SCENES):
        m = SCENE_RE.match(f)
        if m:
            out.append((int(m.group(1)), "s" + m.group(1).zfill(2)))
    return [k for _, k in sorted(out)]


def inject_block(text, begin, end, body):
    pat = re.compile(re.escape(begin) + r"[\s\S]*?" + re.escape(end))
    new, n = pat.subn(lambda m: body, text, count=1)
    if n != 1:
        raise SystemExit("[error] 骨架缺少唯一标记 %s … %s" % (begin, end))
    return new


def indent(js):
    return "\n".join(("  " + ln) if ln.strip() else ln for ln in js.rstrip().split("\n"))


def build(theme_name=None):
    align = build_align.run()
    tim = json.load(open(TIMINGS, encoding="utf-8"))
    tail = tim.get("tailSeconds", 0.1)
    keys = scene_keys()
    if not keys:
        raise SystemExit("[error] scenes/ 下没有任何分片")
    missing = [k for k in keys if k not in align]
    if missing:
        raise SystemExit("[error] 以下分镜没有可用的音轨/对齐数据：%s" % "、".join(missing))

    starts, acc = {}, 0.0
    for k in keys:
        starts[k] = round(acc, 3)
        acc = round(acc + align[k]["audio"] + tail, 3)
    total = round(acc, 3)

    shell = open(SHELL, encoding="utf-8").read()
    tname, tdata = theme_lib.resolve_theme(theme_name, prod=PROD)
    if theme_name:
        theme_lib.set_theme(theme_name, prod=PROD)
    shell = theme_lib.apply_theme(shell, tname, tdata)
    for token in ("__TOTAL_DURATION__", "<!--SCENES-->", "<!--AUDIO-->"):
        if token not in shell:
            raise SystemExit("[error] 骨架缺少占位 %s" % token)
    shell = shell.replace("__TOTAL_DURATION__", "%.3f" % total, 1)

    consts = "\n".join(
        "  const %s = { start: %.3f, audio: %.3f };" % (k.upper(), starts[k], align[k]["audio"])
        for k in keys)
    sc_map = "  const SC = { %s };" % ", ".join("%s: %s" % (k, k.upper()) for k in keys)
    shell = inject_block(
        shell, "  /*TIMINGS:BEGIN*/", "  /*TIMINGS:END*/",
        "  // 时间轴：由 build_scenes.py 从实测音轨生成，勿手改\n" + consts + "\n" + sc_map)
    # reveal.json 与 sync_expect.json 同源：前者是逐元素语义锚点，后者是校验期望，
    # 这里把同一份数据注入运行时，保证「点亮的时刻」与「校验的期望」不各算各的。
    reveal_path = os.path.join(PROD, "reveal.json")
    reveal_raw = json.load(open(reveal_path, encoding="utf-8")) if os.path.exists(reveal_path) else {}
    reveal = {k: v for k, v in reveal_raw.items() if k in keys and isinstance(v, list)}
    shell = inject_block(
        shell, "  /*ALIGN:BEGIN*/", "  /*ALIGN:END*/",
        "  // 句读边界（相对各镜起点，秒）：由 build_align.py 从 ffprobe + silencedetect 实测生成\n"
        "  const CLAUSE = %s;\n"
        "  // 动效点亮锚点：逐 .gx-rev 元素登记句读索引；缺省镜走线性公式（构建时警告）\n"
        "  const REVEAL = %s;" % (
            json.dumps({k: align[k]["boundaries"] for k in keys}, ensure_ascii=False, separators=(",", ":")),
            json.dumps(reveal, ensure_ascii=False, separators=(",", ":"))))

    sections, audios, scripts = [], [], []
    for k in keys:
        sid = k.upper()
        path = os.path.join(SCENES, k + ".html")
        frag = open(path, encoding="utf-8").read().strip()
        if re.search(r'<section[^>]*data-(?:start|duration|clauses)=', frag):
            raise SystemExit("[error] %s 里出现了应由构建注入的 data-start/duration/clauses" % path)
        if re.search(r"<html|<body", frag):
            raise SystemExit("[error] %s 不应包含 html/body 标签" % path)
        if frag.count("<!--CAPTIONS:BEGIN-->") != 1 or frag.count("<!--CAPTIONS:END-->") != 1:
            raise SystemExit("[error] %s 的 CAPTIONS 标记不唯一" % path)
        n_clause = len(align[k]["clauses"])

        def add_attrs(m, k=k, sid=sid, n_clause=n_clause):
            return (m.group(1) + ' data-start="%.3f" data-duration="%.3f" data-clauses="%d"'
                    % (starts[k], align[k]["audio"] + tail, n_clause))

        pat = re.compile(r'(<section id="%s" class="scene clip[^"]*")' % k)
        frag, n = pat.subn(add_attrs, frag, count=1)
        if n != 1:
            raise SystemExit("[error] %s 的 section 头无法匹配（id/class 必须为 %s scene clip）" % (path, k))
        sections.append(frag)

        audios.append(
            '  <audio id="voice-%s" class="clip" src="./audio/%s.mp3" preload="auto" '
            'data-start="%.3f" data-duration="%.3f" data-media-start="0" data-volume="1" '
            'data-track-index="1"></audio>'
            % (k, sid, starts[k], align[k]["audio"]))

        js = os.path.join(SCENES, k + ".js")
        if os.path.exists(js):
            scripts.append(indent(open(js, encoding="utf-8").read()))

    shell = shell.replace("<!--SCENES-->", "\n\n".join(sections), 1)
    shell = shell.replace("<!--AUDIO-->", "\n".join(audios), 1)
    shell = inject_block(
        shell, "  /*SCENE_SCRIPTS:BEGIN*/", "  /*SCENE_SCRIPTS:END*/",
        "\n\n".join(scripts) if scripts else "")

    for token in ("__TOTAL_DURATION__", "<!--SCENES-->", "<!--AUDIO-->",
                  "/*TIMINGS:BEGIN*/", "/*ALIGN:BEGIN*/", "/*SCENE_SCRIPTS:BEGIN*/"):
        if token in shell:
            raise SystemExit("[error] 占位未替换：%s" % token)

    validate(shell, keys, align, starts, tail, total)
    open(INDEX, "w", encoding="utf-8").write(shell)
    print("镜号  起点     时长    句读  字幕块")
    for k in keys:
        print(" %-4s %7.3fs %6.3fs  %2d    %2d"
              % (k, starts[k], align[k]["audio"] + tail, len(align[k]["clauses"]),
                 len(align[k]["clauses"])))
    print("[ok] index.html：%d 镜 · %d 条音轨 · 总长 %.3fs · 主题 %s" %
          (len(keys), len(audios), total, tname))


def validate(html, keys, align, starts, tail, total):
    s = Structure()
    s.feed(html)
    s.close()
    errs = list(s.errors)
    for m in re.finditer(r"([^{}]+)\{([^}]*)\}", html):
        sel, body = m.group(1), m.group(2)
        if SEMANTIC_SEL.search(sel):
            bad = BAD_OPACITY.search(body)
            if bad:
                errs.append("语义元素仍使用低透明占位：%s %s"
                            % (" ".join(sel.split()), bad.group(0)))
    if s.stack:
        errs.append("未闭合标签：%s" % "、".join(t for t, _ in s.stack))
    if s.orphans:
        errs.append("%d 个 .caption 不在 .captions 容器内" % s.orphans)
    if len(s.sections) != len(keys):
        errs.append("section 数 %d != 分片数 %d" % (len(s.sections), len(keys)))
    if len(set(s.ids)) != len(s.ids):
        errs.append("section id 重复：%s" % s.ids)
    if s.audios != len(keys):
        errs.append("audio 数 %d != 镜数 %d" % (s.audios, len(keys)))
    if re.search(r'data-duration="%s"' % "%.3f" % total, html) is None:
        errs.append("root 总时长未写入")
    for i, k in enumerate(keys):
        if i >= len(s.sections):
            break
        sec = s.sections[i]
        sid = k.upper()
        if sec["id"] != k:
            errs.append("第 %d 个 section 是 %s，应为 %s" % (i + 1, sec["id"], k))
        if sec["captions"] != 1:
            errs.append("%s 的 .captions 容器数 %d != 1" % (k, sec["captions"]))
        n = len(align[k]["clauses"])
        if sec["caption"] != n:
            errs.append("%s 的字幕条数 %d != 句读数 %d" % (k, sec["caption"], n))
        a = sec["attrs"]
        for attr, want in (("data-start", starts[k]), ("data-duration", align[k]["audio"] + tail)):
            got = a.get(attr)
            if got is None or abs(float(got) - want) > 1e-3:
                errs.append("%s %s = %s，应为 %.3f" % (sid, attr, got, want))
        if a.get("data-clauses") != str(n):
            errs.append("%s data-clauses = %s，应为 %d" % (sid, a.get("data-clauses"), n))
    if errs:
        for e in errs:
            print("[fail] " + e)
        raise SystemExit("[error] 结构校验失败，index.html 未写入")
    print("[ok] 结构校验：标签平衡 · 每镜 1 个字幕容器 · 0 游离字幕 · 字幕条数 = 句读数 · 语义元素无低透明占位")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="组装分镜为 index.html（主题可选 warm/dark）")
    ap.add_argument("--theme", choices=list(theme_lib.load_themes()["themes"]),
                    default=None, help="覆盖 theme.json 的主题选择")
    args = ap.parse_args()
    build(args.theme)