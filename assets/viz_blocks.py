#!/usr/bin/env python3
"""
viz_blocks.py — 参数化 SVG 图示组件库（「多用图少用文字」的可复用实现）。

设计契约：
  · 只接受短标签（<= 8 汉字）与数字，拒绝整句、逗号句号、自由段落文本。
  · 每个 data-step 至少构建 1 个图元（rect/circle/line/path），build() 会自检。
  · 所有元素带 data-step + data-vfx，由 index.base.tpl 的 injectContentViz()
    绑定到句读；语音没到就是 opacity:0，不靠环境动效补画面。
  · 颜色全部用工程 CSS 变量，跟随项目色板，不在这里固定色值。
  · 不含光晕、粒子、旋转球、整图呼吸等装饰动效。

5 类图示（覆盖绝大多数知识解释镜）：
  flow       流程 / 步骤 / 路径
  compare    对照 / 前后 / 承诺 vs 实际
  structure  分层 / 架构 / 组成
  quantity   数量 / 比例 / 变化
  state      状态机 / 循环 / 回流

用法（build_index.py 的 S = [...] 数据区）：
  {"type": "compare", "params": {
      "left": "5%", "right": "40%",
      "left_label": "AI 说", "right_label": "实际扣", "stamp": "赔了钱"}}
"""
import html
import re

KINDS = ("flow", "compare", "structure", "quantity", "state")

VIEWBOX = 'viewBox="0 0 920 880" preserveAspectRatio="xMidYMid meet"'
INK = 'var(--ink)'
ORANGE = 'var(--orange)'
SAGE = 'var(--sage)'
LINE = 'var(--line)'
SOFT = 'var(--line-soft)'
CARD = 'var(--paper-card)'
MUTED = 'var(--sage)'
PRIM_TAG = re.compile(r'<(?:rect|circle|line|path|polyline|polygon|ellipse)\b[^>]*>', re.I)
STEP_RE = re.compile(r'data-step\s*=\s*["\']?(\d+)')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')
SENTENCE_PUNCT = re.compile(r'[。！？；，,;]')


def esc(s):
    return html.escape(str(s), quote=False)


def _short(label, where):
    """短标签闸门：完整句子一律拒绝，不让 PPT 借组件库复活。"""
    t = str(label).strip()
    if not t:
        raise ValueError('%s 不能为空' % where)
    if SENTENCE_PUNCT.search(t):
        raise ValueError('%s 不能是句子/短语列表（%s）；改用短标签 + 空间关系' % (where, t))
    if len(CJK_RE.findall(t)) > 8:
        raise ValueError('%s 超过 8 个汉字（%s）；完整解释交给旁白与字幕' % (where, t))
    return esc(t)


def _text(x, y, label, step, vfx='rise', size=26, fill=INK, anchor='middle', weight=700, where='标签'):
    return ('<text x="%s" y="%s" fill="%s" font-size="%s" font-weight="%s" '
            'text-anchor="%s" data-step="%s" data-vfx="%s">%s</text>'
            % (x, y, fill, size, weight, anchor, step, vfx, _short(label, where)))


def _rect(x, y, w, h, step, vfx='rise', rx=12, fill=CARD, stroke=LINE, sw=2):
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" '
            'stroke="%s" stroke-width="%s" data-step="%s" data-vfx="%s"/>'
            % (x, y, w, h, rx, fill, stroke, sw, step, vfx))


def _circle(cx, cy, r, step, vfx='pop', fill=CARD, stroke=ORANGE, sw=3):
    return ('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="%s" '
            'data-step="%s" data-vfx="%s"/>'
            % (cx, cy, r, fill, stroke, sw, step, vfx))


def _line(x1, y1, x2, y2, step, vfx='draw', stroke=LINE, sw=3):
    return ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round" data-step="%s" data-vfx="%s"/>'
            % (x1, y1, x2, y2, stroke, sw, step, vfx))


def _path(d, step, vfx='draw', stroke=ORANGE, sw=5):
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" '
            'stroke-linejoin="round" data-step="%s" data-vfx="%s"/>'
            % (d, stroke, sw, step, vfx))


def _assert_step_primitives(svg):
    steps = set(STEP_RE.findall(svg))
    prim_steps = set()
    for tag in PRIM_TAG.findall(svg):
        m = STEP_RE.search(tag)
        if m:
            prim_steps.add(m.group(1))
    text_only = sorted(steps - prim_steps, key=int)
    if text_only:
        raise ValueError('这些句读只出现文字、没有图元：%s；每个 data-step 必须构建图形'
                         % ','.join(text_only))
    if len(prim_steps) < 2:
        raise ValueError('图示至少需要 2 个句读各自构建图元，当前只有 %d 个' % len(prim_steps))


def _frame(step):
    """版式结构几何（静态规则线与边框），不是环境装饰动效。"""
    return [
        _line(60, 60, 860, 60, step, 'draw', SOFT, 2),
        _line(60, 820, 860, 820, step, 'draw', SOFT, 2),
        _path('M 60 60 L 40 60 L 40 820 L 60 820', step, 'draw', SOFT, 2),
        _path('M 860 60 L 880 60 L 880 820 L 860 820', step, 'draw', SOFT, 2),
    ]


def _wrap(parts, kind, start_step=0):
    svg = '<svg %s data-viz-kind="%s">%s</svg>' % (
        VIEWBOX, kind, ''.join(_frame(start_step) + parts))
    _assert_step_primitives(svg)
    return '<div class="viz">%s</div>' % svg


# ---------------------------------------------------------------- 1. 流程 / 路径
def flow(nodes, start_step=0, caption=None):
    """nodes: 2–5 个短标签，按句读自上而下点亮并连线。"""
    if not (2 <= len(nodes) <= 5):
        raise ValueError('flow.nodes 需要 2–5 个短标签')
    parts = []
    gap = min(170, 640 // len(nodes))
    top = 110
    for i, label in enumerate(nodes):
        step = start_step + i
        y = top + i * gap
        if i:
            ay = y - gap + 96
            parts.append(_path('M 460 %s L 460 %s' % (ay + 8, y - 18), step, 'draw', ORANGE, 4))
            parts.append(_path('M 448 %s L 460 %s L 472 %s' % (y - 30, y - 18, y - 30),
                               step, 'draw', ORANGE, 4))
        parts.append(_rect(110, y, 700, 108, step, 'rise', 16))
        parts.append(_circle(160, y + 54, 26, step, 'pop', CARD, ORANGE, 3))
        parts.append(_text(160, y + 64, str(i + 1), step, 'pop', 26, ORANGE, 'middle', 700, '序号'))
        parts.append(_text(500, y + 65, label, step, 'rise', 36, INK, 'middle', 700, '流程节点'))
    if caption:
        parts.append(_text(460, top + len(nodes) * gap + 30, caption,
                           start_step + len(nodes) - 1, 'rise', 24, MUTED, 'middle', 500, '图注'))
    return _wrap(parts, 'flow', start_step)


# ---------------------------------------------------------------- 2. 对照
def compare(left, right, left_label, right_label, stamp=None, start_step=0):
    """左右两栏对照；数字/状态词用大字，结论用盖章图元而不是整句。"""
    s0, s1, s2 = start_step, start_step + 1, start_step + 2
    parts = [
        _rect(60, 170, 370, 480, s0, 'rise', 18),
        _rect(490, 170, 370, 480, s1, 'rise', 18),
        _rect(60, 170, 370, 18, s0, 'rise', 8, 'none', LINE, 2),
        _rect(490, 170, 370, 18, s1, 'rise', 8, 'none', LINE, 2),
        _line(460, 150, 460, 690, s0, 'draw', LINE, 3),
        _text(245, 250, left_label, s0, 'rise', 28, MUTED, 'middle', 600, '左栏字段名'),
        _text(675, 250, right_label, s1, 'rise', 28, MUTED, 'middle', 600, '右栏字段名'),
        _text(245, 420, left, s0, 'pop', 84, INK, 'middle', 700, '左栏数值'),
        _text(675, 420, right, s1, 'pop', 84, ORANGE, 'middle', 700, '右栏数值'),
        _line(110, 500, 380, 500, s0, 'draw', SOFT, 3),
        _line(540, 500, 810, 500, s1, 'draw', SOFT, 3),
        _text(245, 570, '承诺', s0, 'rise', 26, SAGE, 'middle', 500, '左栏状态'),
        _text(675, 570, '实际', s1, 'rise', 26, ORANGE, 'middle', 500, '右栏状态'),
    ]
    if stamp:
        parts.append(_rect(270, 700, 380, 110, s2, 'stamp', 16, 'none', ORANGE, 4))
        parts.append(_text(460, 775, stamp, s2, 'stamp', 44, ORANGE, 'middle', 700, '结论章'))
    else:
        parts.append(_path('M 400 740 L 520 740', s1, 'draw', ORANGE, 5))
        parts.append(_path('M 505 727 L 520 740 L 505 753', s1, 'draw', ORANGE, 5))
    return _wrap(parts, 'compare', start_step)


# ---------------------------------------------------------------- 3. 分层 / 结构
def structure(layers, start_step=0, chips=None):
    """layers: 2–5 层短标签，自下而上堆叠成塔；chips 是右侧小构件短标签。"""
    if not (2 <= len(layers) <= 5):
        raise ValueError('structure.layers 需要 2–5 个短标签')
    parts = []
    h = min(130, 620 // len(layers))
    base = 740
    for i, label in enumerate(layers):
        step = start_step + i
        y = base - (i + 1) * (h + 12)
        w = 620 - i * 60
        x = 60 + i * 30
        parts.append(_rect(x, y, w, h, step, 'rise', 14))
        parts.append(_rect(x + 18, y + h / 2 - 16, 32, 32, step, 'pop', 8, 'none', ORANGE, 3))
        parts.append(_line(x + 66, y + h / 2, x + 150, y + h / 2, step, 'draw', SOFT, 3))
        parts.append(_text(x + w / 2, y + h / 2 + 12, label, step, 'rise', 34, INK,
                           'middle', 700, '层名'))
        if chips and i < len(chips):
            parts.append(_circle(790, y + h / 2, 34, step, 'pop', CARD, ORANGE, 3))
            parts.append(_text(790, y + h / 2 + 10, chips[i], step, 'pop', 26, ORANGE,
                               'middle', 700, '构件'))
    parts.append(_line(60, base + 30, 860, base + 30, start_step, 'draw', LINE, 4))
    parts.append(_line(48, base - len(layers) * (h + 12), 48, base + 30,
                       start_step, 'draw', LINE, 3))
    return _wrap(parts, 'structure', start_step)


# ---------------------------------------------------------------- 4. 数量 / 比例
def quantity(bars, start_step=0, unit=None):
    """bars: [(短标签, 数值), ...] 2–5 组；柱体按句读生长，数值只留数字。"""
    if not (2 <= len(bars) <= 5):
        raise ValueError('quantity.bars 需要 2–5 组 (短标签, 数值)')
    values = [float(v) for _, v in bars]
    top = max(values) or 1.0
    parts = [_line(90, 760, 860, 760, start_step, 'draw', LINE, 3),
             _line(90, 120, 90, 760, start_step, 'draw', LINE, 3)]
    slot = 740 // len(bars)
    bw = min(110, slot - 40)
    for i, (label, value) in enumerate(bars):
        step = start_step + i
        cx = 150 + i * slot
        bh = int(560 * float(value) / top)
        y = 760 - bh
        parts.append('<rect x="%s" y="%s" width="%s" height="%s" rx="8" fill="%s" '
                     'stroke="%s" stroke-width="2" data-step="%s" data-vfx="grow" '
                     'style="transform-origin:50%% 100%%"/>'
                     % (cx - bw / 2, y, bw, bh, CARD, ORANGE, step))
        parts.append(_circle(cx, y - 34, 26, step, 'pop', CARD, ORANGE, 3))
        parts.append(_text(cx, y - 25, str(value), step, 'pop', 26, ORANGE, 'middle', 700, '数值'))
        parts.append(_text(cx, 810, label, step, 'rise', 26, INK, 'middle', 600, '柱标签'))
        parts.append(_line(cx - bw / 2, 760, cx + bw / 2, 760, step, 'draw', LINE, 4))
    if unit:
        parts.append(_text(820, 90, unit, start_step, 'rise', 24, MUTED, 'end', 500, '单位'))
    return _wrap(parts, 'quantity', start_step)


# ---------------------------------------------------------------- 5. 状态机 / 循环
def state(states, start_step=0, loop_label=None):
    """states: 3–5 个短状态词，环形排布并用箭头回流。"""
    if not (3 <= len(states) <= 5):
        raise ValueError('state.states 需要 3–5 个短标签')
    import math
    parts = []
    cx, cy, r = 460, 430, 280
    pts = []
    for i in range(len(states)):
        a = -math.pi / 2 + 2 * math.pi * i / len(states)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    for i, label in enumerate(states):
        step = start_step + i
        x, y = pts[i]
        nx, ny = pts[(i + 1) % len(states)]
        mx, my = (x + nx) / 2, (y + ny) / 2
        parts.append(_path('M %.1f %.1f Q %.1f %.1f %.1f %.1f'
                           % (x, y, cx + (mx - cx) * 1.16, cy + (my - cy) * 1.16, nx, ny),
                           step, 'draw', LINE, 4))
        parts.append(_circle(x, y, 92, step, 'rise', 'none', SOFT, 2))
        parts.append(_circle(x, y, 78, step, 'pop', CARD, ORANGE, 3))
        parts.append(_text(x, y + 12, label, step, 'pop', 30, INK, 'middle', 700, '状态词'))
    if loop_label:
        parts.append(_text(cx, cy + 12, loop_label, start_step + len(states) - 1,
                           'rise', 30, ORANGE, 'middle', 700, '中心词'))
    return _wrap(parts, 'state', start_step)


def build(kind, **params):
    if kind not in KINDS:
        raise ValueError('未知图示类型 %s；可用：%s' % (kind, '/'.join(KINDS)))
    return {
        'flow': flow, 'compare': compare, 'structure': structure,
        'quantity': quantity, 'state': state,
    }[kind](**params)
