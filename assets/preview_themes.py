#!/usr/bin/env python3
"""生成暖白 / 深色两份静态分镜预览，供用户选主题。不改动 index.html。

用法：
    python3 preview_themes.py                 # 生成 previews/theme-warm.html + theme-dark.html
    python3 preview_themes.py --scenes 6      # 预览前 6 镜
    python3 preview_themes.py --choose dark   # 选定主题，写 production/theme.json
"""
import argparse
import os
import re
import sys

import theme as theme_lib

PROD = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(PROD, "previews")
SECTION_RE = re.compile(r"<section\b[^>]*\bid=\"(s\d+)\"[\s\S]*?</section>")
AUDIO_RE = re.compile(r"<audio\b[^>]*>[\s\S]*?</audio>|<audio\b[^>]*/>", re.I)

PREVIEW_CSS = """
    /* 静态预览覆盖：不分镜播放、不排句读，只用来比较主题 */
    html, body, #root { width: auto; height: auto; overflow: visible; }
    html { background: #101522; }
    body { margin: 0; padding: 28px; background: transparent; color: #E8ECF5; }
    #root { display: flex; flex-wrap: wrap; gap: 26px; align-items: flex-start; background: transparent; }
    .preview-head { width: 100%; color: #E8ECF5; font: 600 20px/1.5 -apple-system, BlinkMacSystemFont, sans-serif; }
    .preview-head b { color: #FF6B4A; }
    .preview-cell { flex: 0 0 432px; width: 432px; height: 768px; position: relative; overflow: hidden;
                    box-shadow: 0 8px 30px rgba(0,0,0,.35); }
    .preview-cell > .scene, .preview-cell > section { position: absolute; top: 0; left: 0;
                    width: 1080px; height: 1920px; inset: auto; transform: scale(.4);
                    transform-origin: top left; }
    .preview-cell .captions { display: none !important; }
    .preview-cell * { opacity: 1 !important; visibility: visible !important; }
    .preview-cell .foot-line, .preview-cell .gx-doc { opacity: .72 !important; }
"""


def read_sections(prod, count):
    scenes = os.path.join(prod, "scenes")
    names = sorted(f for f in os.listdir(scenes) if re.match(r"^s\d+\.html$", f))
    picked = []
    for name in names[:count]:
        raw = open(os.path.join(scenes, name), encoding="utf-8").read()
        found = SECTION_RE.findall(raw)
        if not found:
            raise SystemExit("[error] %s 没有 <section id=\"sNN\">" % name)
        for frag in re.findall(r"<section\b[^>]*\bid=\"s\d+\"[\s\S]*?</section>", raw):
            picked.append((name[:-5], AUDIO_RE.sub("", frag)))
    if not picked:
        raise SystemExit("[error] scenes/ 下没有可预览的分镜")
    return picked


def build_one(tpl, sections, name, theme):
    html = theme_lib.apply_theme(tpl, name, theme)
    head = ('<div class="preview-head">主题预览 · <b>%s</b> · %s'
            '　（静态全量显示，仅比较配色与版式；字幕与逐句动效不预览）</div>' %
            (theme["label"], name))
    cells = []
    for key, frag in sections:
        cells.append('<div class="preview-cell" data-scene="%s">%s</div>' % (key, frag))
    # 预览页不加载 GSAP 排程脚本；只抽出 <style> + 静态分镜，保留主题变量。
    style = re.search(r"<style>([\s\S]*?)</style>", html)
    if not style:
        raise SystemExit("[error] 骨架缺少 <style>")
    body = '<div id="root">%s%s</div>' % (head, "".join(cells))
    return ('<!doctype html>\n<html lang="zh-CN" data-theme="%s">\n<head>\n'
            '<meta charset="UTF-8" />\n<title>主题预览 · %s</title>\n'
            '<style>%s\n%s</style>\n</head>\n<body>%s</body>\n</html>\n' %
            (name, theme["label"], style.group(1), PREVIEW_CSS, body))


def main():
    ap = argparse.ArgumentParser(description="生成暖白/深色两份分镜预览")
    ap.add_argument("--prod", default=PROD)
    ap.add_argument("--scenes", type=int, default=3, help="预览前 N 镜，默认 3")
    ap.add_argument("--choose", help="选定主题 warm/dark，写入 theme.json")
    args = ap.parse_args()
    data = theme_lib.load_themes()
    if args.choose:
        path = theme_lib.set_theme(args.choose, prod=args.prod)
        print("[ok] 已选定主题 %s → %s；下一步跑 build_scenes.py" % (args.choose, path))
        return
    sections = read_sections(args.prod, args.scenes)
    tpl = open(os.path.join(args.prod, "index.base.tpl"), encoding="utf-8").read()
    os.makedirs(OUT, exist_ok=True)
    for name, theme in data["themes"].items():
        path = os.path.join(OUT, "theme-%s.html" % name)
        open(path, "w", encoding="utf-8").write(build_one(tpl, sections, name, theme))
        print("[ok] %s · %d 镜" % (path, len(sections)))
    print("[next] 用户选定后跑：python3 preview_themes.py --choose warm|dark")


if __name__ == "__main__":
    main()
