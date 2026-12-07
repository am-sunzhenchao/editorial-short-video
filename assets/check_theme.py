#!/usr/bin/env python3
"""主题一致性门禁：index.html 的 data-theme 与 CSS 变量必须匹配 theme.json；封面底色同主题。

用法：python3 check_theme.py [--prod /path/to/production]
"""
import argparse
import os
import re
import sys

import theme as theme_lib

PROD = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(description="检查主题一致性")
    ap.add_argument("--prod", default=PROD)
    args = ap.parse_args()
    data = theme_lib.load_themes()
    name, theme = theme_lib.resolve_theme(prod=args.prod)
    errs = []

    index = os.path.join(args.prod, "index.html")
    if not os.path.exists(index):
        print("[skip] index.html 尚未生成，主题门禁跳过页面检查")
    else:
        html = open(index, encoding="utf-8").read()
        m = re.search(r'<html\b[^>]*\bdata-theme="([^"]+)"', html)
        if not m:
            errs.append("index.html 缺少 data-theme 属性")
        elif m.group(1) != name:
            errs.append("index.html data-theme=%s，与选定主题 %s 不一致" % (m.group(1), name))
        if "__THEME__" in html:
            errs.append("index.html 残留主题占位符")
        root = re.search(r":root\s*\{([\s\S]*?)\}", html)
        if not root:
            errs.append("index.html 缺少 :root 色板块")
        else:
            for key, want in theme["vars"].items():
                got = re.search(r"%s\s*:\s*([^;]+);" % re.escape(key), root.group(1))
                if not got or got.group(1).strip().lower() != want.lower():
                    errs.append("index.html %s = %s，应为 %s" %
                                (key, got.group(1).strip() if got else "缺失", want))

    cover = os.path.join(args.prod, "cover")
    if os.path.isdir(cover):
        # V2 必须与首帧同主题；V1 是另一种版式职责，允许不同底色。
        for fn in ("封面v2.svg",):
            path = os.path.join(cover, fn)
            if not os.path.exists(path):
                continue
            svg = open(path, encoding="utf-8").read()
            bg = re.search(r'<rect[^>]*width="1080"[^>]*height="1440"[^>]*fill="([^"]+)"', svg)
            if not bg:
                bg = re.search(r'<rect[^>]*height="1440"[^>]*width="1080"[^>]*fill="([^"]+)"', svg)
            if bg and bg.group(1).lower() != theme["vars"]["--paper"].lower():
                errs.append("%s 底色 %s 与主题底色 %s 不一致" %
                            (fn, bg.group(1), theme["vars"]["--paper"]))

    if errs:
        for e in errs:
            print("[fail] " + e)
        print("[fail] 主题检查未通过")
        return 1
    print("[ok] 主题 %s（%s）：页面变量 / 封面底色一致" % (name, theme["label"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
