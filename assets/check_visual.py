#!/usr/bin/env python3
"""
check_visual.py — 图文结构硬门禁（静态解析，不渲染、不启动浏览器、不写任何文件）。

它只回答一件事：每个分镜是不是「靠图讲」，而不是「靠字讲」。
这是 SKILL.md 红线 14 的可执行版本；散文规则无法保证复现，脚本可以。

判定（每项失败即整镜不通过，任一镜不通过则退出码 1）：
  1. 主视觉：.focus 内必须有 <svg> 或 <img>，且 SVG 图元数 >= --min-prim
  2. 图元占比：图元 / (图元 + 文字节点) >= --min-ratio
  3. 文字量：该镜上屏汉字（页眉/标题/图内标签/页脚，不含字幕）<= --max-chars
  4. 完整句：单个文本节点 >= 12 汉字，或含句末标点且 >= 8 汉字 -> 0 处
  5. 纯文字卡：gx-cell / gx-list / gx-doc / gx-note / gx-li / gx-banner /
     gx-callout 不得作为主视觉
  6. 句读绑定：.focus 内必须有 data-step；每个 data-step 至少要带来 1 个
     **带 data-vfx 的图元**（rect/circle/line/path/...）——既不能只弹出文字，
     也不能是一张从镜首就静止在那里的图。图元必须真的随句读被构建出来。

第 6 条同时保证「语音没到，画面内容不出现」——靠内容图元随句读构建，
不依赖光晕呼吸、粒子漂移、节点球旋转等环境动效。

用法：
  python3 check_visual.py                     # 检查脚本所在 production/
  python3 check_visual.py --prod /path/to/production   # 只读检查其它工程
  python3 check_visual.py --json              # 机器可读结果
  python3 check_visual.py --max-chars 80 --min-ratio 0.6
"""
import argparse
import glob
import html
import json
import os
import re
import sys

PRIM_RE = re.compile(r'<(rect|circle|line|path|polyline|polygon|ellipse)\b', re.I)
PRIM_TAG_RE = re.compile(r'<(?:rect|circle|line|path|polyline|polygon|ellipse)\b[^>]*>', re.I)
SVG_RE = re.compile(r'<svg\b.*?</svg>', re.I | re.S)
TEXT_RE = re.compile(r'<text\b[^>]*>(.*?)</text>', re.I | re.S)
TAG_RE = re.compile(r'<[^>]+>')
IMG_RE = re.compile(r'<img\b', re.I)
CJK_RE = re.compile(r'[\u4e00-\u9fff]')
STEP_RE = re.compile(r'data-step\s*=\s*["\']?(\d+)')
PURE_CARD_RE = re.compile(
    r'class\s*=\s*["\'][^"\']*\b(?:gx-cell|gx-list|gx-doc|gx-note|gx-li|gx-banner|gx-callout)\b[^"\']*["\']',
    re.I)
FOCUS_RE = re.compile(
    r'<div class="[^"]*\bfocus\b[^"]*"[^>]*>(.*?)'
    r'<div class="[^"]*\b(?:foot-line|captions|deck)\b[^"]*"', re.I | re.S)
CAPTIONS_RE = re.compile(r'<div class="captions"', re.I)


def cjk(s):
    return len(CJK_RE.findall(s))


def strip_tags(s):
    return html.unescape(TAG_RE.sub('', s)).strip()


def collect_focus(focus):
    """返回图元数、文本节点列表、SVG 数、是否有真实图片。"""
    svgs = SVG_RE.findall(focus)
    prim = sum(len(PRIM_RE.findall(s)) for s in svgs)
    svg_texts = [strip_tags(t) for s in svgs for t in TEXT_RE.findall(s)]
    svg_texts = [t for t in svg_texts if t]
    non_svg = SVG_RE.sub('', focus)
    html_runs = [html.unescape(t).strip() for t in re.findall(r'>([^<>]+)<', non_svg)]
    html_runs = [t for t in html_runs if t]
    return prim, svg_texts + html_runs, len(svgs), bool(IMG_RE.search(focus))


def page_chars(scene):
    """整镜上屏汉字；字幕区整体剔除，标签属性不计。"""
    body = CAPTIONS_RE.split(scene, 1)[0]
    runs = [html.unescape(t).strip() for t in re.findall(r'>([^<>]+)<', body)]
    return sum(cjk(t) for t in runs), [t for t in runs if t]


def step_coverage(focus):
    """哪些句读真的「构建」了图元：必须同时有 data-step 与 data-vfx。

    只有 data-step 没有 data-vfx 的 SVG 是一张静态图，injectContentViz()
    不会给它任何补间 —— 那仍然是 PPT，只是把文字换成了矢量图。
    """
    all_steps = set(STEP_RE.findall(focus))
    animated_prim_steps = set()
    for tag in PRIM_TAG_RE.findall(focus):
        if not re.search(r'data-vfx\s*=', tag, re.I):
            continue
        m = STEP_RE.search(tag)
        if m:
            animated_prim_steps.add(m.group(1))
    text_only = sorted(all_steps - animated_prim_steps, key=lambda x: int(x))
    return all_steps, text_only


def check_scene(sid, scene, args):
    m = FOCUS_RE.search(scene)
    focus = m.group(1) if m else ''
    prim, texts, n_svg, has_img = collect_focus(focus)
    chars, all_texts = page_chars(scene)
    denom = prim + len(texts)
    ratio = prim / denom if denom else 0.0
    longs = [t for t in all_texts
             if cjk(t) >= 12 or (re.search(r'[。！？；]', t) and cjk(t) >= 8)]
    cards = len(PURE_CARD_RE.findall(focus))
    all_steps, text_only_steps = step_coverage(focus)

    reasons = []
    if not n_svg and not has_img:
        reasons.append('无 SVG/真实图作主视觉')
    if prim < args.min_prim:
        reasons.append('主视觉图元 %d < %d' % (prim, args.min_prim))
    if ratio < args.min_ratio:
        reasons.append('图元占比 %.1f%% < %.0f%%' % (ratio * 100, args.min_ratio * 100))
    if chars > args.max_chars:
        reasons.append('上屏文字 %d 字 > %d 字' % (chars, args.max_chars))
    if longs:
        reasons.append('完整句 %d 处（最长 %d 字）' % (len(longs), max(cjk(t) for t in longs)))
    if cards:
        reasons.append('纯文字卡 %d 个作主视觉' % cards)
    if not all_steps:
        reasons.append('缺少 data-step 句读锚点')
    elif text_only_steps:
        reasons.append('无图元构建的句读 %d 个: %s（静态图/纯文字都不算）'
                       % (len(text_only_steps), ','.join(text_only_steps)))

    return {
        'id': sid, 'primitives': prim, 'text_nodes': len(texts), 'chars': chars,
        'ratio': round(ratio * 100), 'long_sentences': len(longs),
        'text_cards': cards, 'text_only_steps': text_only_steps,
        'pass': not reasons, 'reasons': reasons,
    }


def load_scenes(prod):
    files = sorted(glob.glob(os.path.join(prod, 'scenes', 's*.html')))
    if files:
        out = []
        for path in files:
            sid = os.path.splitext(os.path.basename(path))[0]
            out.append((sid, open(path, encoding='utf-8').read()))
        return out
    index = os.path.join(prod, 'index.html')
    if not os.path.exists(index):
        raise SystemExit('[error] 找不到 scenes/s*.html，也没有 index.html：%s' % prod)
    src = open(index, encoding='utf-8').read()
    return [(sid, body) for sid, body in
            re.findall(r'<section\b[^>]*id="(s\d+)"[^>]*>(.*?)</section>', src, re.I | re.S)]


def main():
    ap = argparse.ArgumentParser(description='图文结构硬门禁（只读）')
    ap.add_argument('--prod', default=os.path.dirname(os.path.abspath(__file__)),
                    help='production/ 目录；只读，不写入')
    ap.add_argument('--max-chars', type=int, default=100, help='每镜上屏汉字上限')
    ap.add_argument('--min-prim', type=int, default=12, help='主视觉最少 SVG 图元数')
    ap.add_argument('--min-ratio', type=float, default=0.55, help='图元占比下限')
    ap.add_argument('--json', action='store_true', help='输出 JSON')
    args = ap.parse_args()

    scenes = load_scenes(args.prod)
    if not scenes:
        raise SystemExit('[error] 未找到任何分镜')
    rows = [check_scene(sid, body, args) for sid, body in scenes]

    if args.json:
        print(json.dumps({'thresholds': {
            'max_chars': args.max_chars, 'min_prim': args.min_prim,
            'min_ratio': args.min_ratio}, 'scenes': rows},
            ensure_ascii=False, indent=2))
        raise SystemExit(0 if all(r['pass'] for r in rows) else 1)

    print('图文结构门禁：%s（只读）' % args.prod)
    print('门槛：图元 >=%d，占比 >=%.0f%%，汉字 <=%d，完整句 0，纯文字卡 0，纯文字句读 0'
          % (args.min_prim, args.min_ratio * 100, args.max_chars))
    print('%-6s %6s %8s %7s %9s %6s %9s %10s  %s'
          % ('镜', '图元', '文字节点', '汉字', '图元占比', '长句', '纯文字卡', '纯文字步', '结论'))
    for r in rows:
        ratio_pct = 100.0 * r['primitives'] / max(r['primitives'] + r['text_nodes'], 1)
        print('%-6s %6d %8d %7d %8.1f%% %6d %9d %10d  %s'
              % (r['id'], r['primitives'], r['text_nodes'], r['chars'], ratio_pct,
                 r['long_sentences'], r['text_cards'], len(r['text_only_steps']),
                 'PASS' if r['pass'] else 'FAIL'))
    ok = [r for r in rows if r['pass']]
    bad = [r for r in rows if not r['pass']]
    print('\n合计 %d 镜：达标 %d，待改 %d；上屏汉字 %d，图元 %d，文字节点 %d，完整句 %d 处'
          % (len(rows), len(ok), len(bad), sum(r['chars'] for r in rows),
             sum(r['primitives'] for r in rows), sum(r['text_nodes'] for r in rows),
             sum(r['long_sentences'] for r in rows)))
    if bad:
        print('\n不达标明细：')
        for r in bad:
            print('  %s  %s' % (r['id'], '；'.join(r['reasons'])))
        print('\n[fail] 落实 SKILL.md 红线 14：把整句改为图，把文字卡改为图示组件，'
              '并让每个 data-step 至少构建 1 个带 data-vfx 的图元（静态 SVG 不算动态画面）。')
        raise SystemExit(1)
    print('[ok] 全部达标：分镜主体是图，文字只做标签。')
    raise SystemExit(0)


if __name__ == '__main__':
    main()
