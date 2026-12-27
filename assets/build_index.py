#!/usr/bin/env python3
"""
build_index.py — 按实测音轨重排全片时间轴，生成各镜动效与单行字幕。

输入：voice_timings.json（build_voice.py 产出）、jobs.json（字幕原文）、分镜稿（章节/标题）
输出：index.html / timeline.json / README.md，并把 seed 写入分镜稿 §06

前三镜的 HTML/CSS/GSAP 原文保留，只更新其时间轴数值。
用法：python3 production/build_index.py
"""
import os
import re
import json
import html
import shutil

import viz_blocks  # 参数化 SVG 图示组件库（多图少字的唯一实现入口）

# 所有路径从脚本自身位置推导；复制整个 assets/ 到新项目 production/ 后即可直接运行。
PROD = os.path.dirname(os.path.abspath(__file__))
ROOTDIR = os.path.dirname(PROD)
STORY = os.environ.get("EDITORIAL_STORY", os.path.join(ROOTDIR, "分镜稿.md"))
INDEX = PROD + "/index.html"
PROJECT = os.environ.get("EDITORIAL_TITLE", os.path.splitext(os.path.basename(STORY))[0])

T = json.load(open(PROD + "/voice_timings.json", encoding="utf-8"))
AUDIO, TAIL, SEED = T["audio"], T["tailSeconds"], T["seed"]
JOBS = json.load(open(PROD + "/jobs.json", encoding="utf-8"))
DISPLAY = {j["id"]: j["display_text"] for j in JOBS}

# ---------------------------------------------------------------- 时间轴
# 镜数从 jobs.json 推导（配音是唯一事实源），不再硬编码 range(1, 18)
SCENE_IDS = [j["id"] for j in sorted(JOBS, key=lambda x: int(re.sub(r"\D", "", x["id"])))]
SCENES = []
acc = 0.0
for sid in SCENE_IDS:
    a = AUDIO[sid]
    sc = round(a + TAIL, 3)
    SCENES.append({"id": sid, "start": round(acc, 3), "audio": a, "scene": sc})
    acc = round(acc + sc, 3)
TOTAL = round(acc, 3)
BY = {s["id"]: s for s in SCENES}


def esc(t):
    return html.escape(str(t), quote=False)


# ---------------------------------------------------------------- 组件
def blk(kind, **kw):
    return dict(type=kind, **kw)


def render_block(b):
    t = b["type"]
    rev = " gx-rev" if b.get("rev", True) else ""
    fx = ' data-fx="%s"' % b["fx"] if b.get("fx") else ""
    # 图示组件：新项目默认走这条路径。只接受短标签与数字，长句在 viz_blocks 里直接报错。
    # 旧的 gx-* 文字卡只为历史工程保留，新分镜不得再用。
    if t in viz_blocks.KINDS:
        return viz_blocks.build(t, **b.get("params", {}))
    if t == "banner":
        cls = "gx-banner" + (" soft" if b.get("soft") else "")
        return '<div class="%s%s"%s>%s</div>' % (cls, rev, fx, b["html"])
    if t == "doc":
        rows = "".join(
            '<div class="gx-row gx-rev%s"><span class="num">%s</span>%s</div>' %
            (" hi" if r.get("hi") else "", esc(r["n"]), r["html"])
            for r in b["rows"])
        return '<div class="gx-doc card"%s%s><div class="gx-head">%s<small>%s</small></div>%s</div>' % (
            rev, fx, esc(b["head"]), esc(b.get("sub", "")), rows)
    if t == "grid":
        cells = "".join(
            '<div class="gx-cell card gx-rev"><div class="eyebrow">%s</div><strong>%s</strong><p>%s</p></div>' %
            (esc(c["eyebrow"]), esc(c["title"]), c["sub"])
            for c in b["cells"])
        return '<div class="gx-grid" style="grid-template-columns:repeat(%d,1fr)">%s</div>' % (b["cols"], cells)
    if t == "timeline":
        cells = "".join(
            '<div class="gx-tl-cell gx-rev"><b>%s</b><strong>%s</strong><small>%s</small></div>' %
            (esc(c["year"]), esc(c["title"]), c["sub"])
            for c in b["cells"])
        return '<div class="gx-tl" style="grid-template-columns:repeat(%d,1fr)">%s</div>' % (len(b["cells"]), cells)
    if t == "list":
        items = "".join(
            '<div class="gx-li gx-rev"><i>%s</i><span>%s</span></div>' % (esc(it["n"]), it["html"])
            for it in b["items"])
        return '<div class="gx-list">%s</div>' % items
    if t == "compare":
        def col(c):
            return '<div class="gx-cmp-col card gx-rev"><div class="lbl">%s</div><div class="line">%s</div></div>' % (
                esc(c["label"]), c["html"])
        return '<div class="gx-compare">%s<div class="gx-arrow gx-rev" data-fx="arrow"></div>%s</div>' % (
            col(b["left"]), col(b["right"]))
    if t == "chain":
        words = "".join('<div class="gx-word gx-rev">%s</div>' % esc(w) for w in b["words"])
        return '<div class="gx-chain%s">%s</div>' % (" parallel" if b.get("parallel") else "", words)
    if t == "chart":
        dots = "".join(
            '<div class="gx-dot gx-rev" style="left:%.1f%%;bottom:%.1f%%"><b>%s</b><small>%s</small></div>' %
            (12 + d["x"] * 76, 12 + d["y"] * 72, esc(d["label"]), esc(d["val"]))
            for d in b["dots"])
        return '<div class="gx-chart card"><div class="gx-axis-x"></div><div class="gx-axis-y"></div>%s' \
               '<div class="gx-chart-note gx-rev">%s</div></div>' % (dots, b["note"])
    if t == "image":
        return '<div class="gx-img card gx-rev" data-fx="slide"><img src="%s" alt="%s"/>' \
               '<div class="gx-img-cap">%s</div></div>' % (b["src"], esc(b["alt"]), b["cap"])
    if t == "callout":
        return '<div class="gx-callout gx-rev"%s>%s</div>' % (fx, b["html"])
    if t == "tag":
        return '<div class="gx-tag gx-rev"%s>%s</div>' % (fx, b["html"])
    if t == "note":
        return '<div class="gx-note gx-rev">%s</div>' % b["html"]
    raise ValueError(t)


def render_blocks(blocks):
    return "\n      ".join(render_block(b) for b in blocks)


# ---------------------------------------------------------------- 分镜数据
# 新项目请优先使用图示组件（viz_blocks），不要用 gx-* 文字卡堆成 PPT。
# 每镜 blocks 只放 1 个主视觉图示，例如：
#   dict(id="S04", head="一 / 04 · 价格幻觉", title="5% 与 40%",
#        em=["5%", "40%"], blocks=[
#          dict(type="compare", params=dict(
#              left="5%", right="40%", left_label="AI 说", right_label="实际扣",
#              stamp="赔了钱"))])
# 可用类型：flow / compare / structure / quantity / state；
# 参数只收短标签（<=8 汉字）与数字，整句会在 viz_blocks.build() 直接报错。
# 生成后必须跑 `python3 check_visual.py`，不达标不得进入 review。
# ---------------------------------------------------------------- 历史示例数据
# ---------------------------------------------------------------- 图示示例数据
# 这是「多图少字」的可运行范例，不是可直接交付的成片内容。
# 新项目请按分镜稿 §04「视觉」字段替换 S = [...]，每镜只放 1 个主视觉图示。
# 参数只收短标签（<=8 汉字）与数字，整句会被 viz_blocks.build() 直接拒绝。
# ----------------------------------------------------------------
A = 'class="accent"'
S = [
    dict(id="S04", head="一 / 04 · 规则时代", title="规则<span %s>写不完</span>" % A,
         em=["几万条", "ALPAC"], blocks=[dict(type="compare", params=dict(
             left="几万条", right="仍会漏", left_label="手写规则", right_label="真实语句",
             stamp="列不完"))]),

    dict(id="S05", head="二 / 05 · 统计时代", title="不问对错<span %s>问概率</span>" % A,
         em=["概率", "熵"], blocks=[dict(type="compare", params=dict(
             left="对错", right="概率", left_label="旧问法", right_label="新问法",
             stamp="香农"))]),

    dict(id="S06", head="二 / 06 · 统计时代", title="数出来的<span %s>赢了</span>" % A,
         em=["取最大", "手写"], blocks=[dict(type="quantity", params=dict(
             bars=[("手写", 35), ("统计", 85)], unit="胜出"))]),

    dict(id="S07", head="二 / 07 · 统计时代", title="只记得<span %s>几个词</span>" % A,
         em=["数据稀疏", "天花板"], blocks=[dict(type="structure", params=dict(
             layers=["可见窗口", "远处呼应"], chips=["n=3", "够不着"]))]),

    dict(id="S08", head="三 / 08 · 神经网络", title="每个词<span %s>一组数字</span>" % A,
         em=["向量", "距离"], blocks=[dict(type="state", params=dict(
             states=["猫", "猫咪", "狗", "汽车"], loop_label="距离"))]),

    dict(id="S09", head="三 / 09 · 神经网络", title="没见过<span %s>也能推</span>" % A,
         em=["近义词", "迁移"], blocks=[dict(type="compare", params=dict(
             left="查表", right="迁移", left_label="统计模型", right_label="向量",
             stamp="能推"))]),

    dict(id="S10", head="三 / 10 · 神经网络", title="目标没变<span %s>方法换了</span>" % A,
         em=["猜下个词", "查表"], blocks=[dict(type="flow", params=dict(
             nodes=["查表", "n-gram", "神经网", "猜下个词"], caption="目标不变"))]),

    dict(id="S11", head="三 / 11 · 神经网络", title="必须排队<span %s>快不起来</span>" % A,
         em=["排队", "天花板"], blocks=[dict(type="flow", params=dict(
             nodes=["词一", "词二", "词三", "词四"], caption="必须排队"))]),

    dict(id="S12", head="四 / 12 · 预训练大模型", title="一句话<span %s>同时算</span>" % A,
         em=["注意力", "并行"], blocks=[dict(type="state", params=dict(
             states=["词一", "词二", "词三", "并行"], loop_label="注意力"))]),

    dict(id="S13", head="四 / 13 · 预训练大模型", title="先预习<span %s>再微调</span>" % A,
         em=["预训练", "微调"], blocks=[dict(type="structure", params=dict(
             layers=["海量预习", "任务微调"], chips=["预训练", "微调"]))]),

    dict(id="S14", head="四 / 14 · 预训练大模型", title="对齐之后<span %s>才上线</span>" % A,
         em=["对齐", "RLHF"], blocks=[dict(type="flow", params=dict(
             nodes=["预训练", "对齐", "RLHF", "上线"]))]),

    dict(id="S15", head="四 / 15 · 预训练大模型", title="规模<span %s>还在长</span>" % A,
         em=["2023", "2024"], blocks=[dict(type="quantity", params=dict(
             bars=[("2022", 20), ("2023", 60), ("2024", 95)], unit="规模"))]),

    dict(id="S16", head="五 / 16 · 澄清", title="层级图<span %s>只是简化</span>" % A,
         em=["简化", "层级"], blocks=[dict(type="compare", params=dict(
             left="三层", right="多层", left_label="常见图", right_label="实际",
             stamp="简化"))]),

    dict(id="S17", head="五 / 17 · 收束", title="变的很多<span %s>一个不变</span>" % A,
         em=["猜下个词", "不变"], blocks=[dict(type="state", params=dict(
             states=["规则", "统计", "神经", "大模型"], loop_label="猜下个词"))]),
]


def render_section(d):
    sid = d["id"].lower()
    if d["id"] not in BY:
        raise SystemExit("[error] %s 没有对应音轨，先跑 build_voice.py 再生成分镜" % d["id"])
    if d.get("custom_fragment"):
        # 镜头级连续动效使用自定义分片；重复构建时保留，禁止模板覆盖。
        custom = os.path.join(PROD, "scenes", sid + ".html")
        if not os.path.exists(custom):
            raise SystemExit("[error] %s 标记 custom_fragment，但缺少 %s" % (d["id"], custom))
        return open(custom, encoding="utf-8").read()
    # switch=True：该镜启用焦点切换（同句读一组亮、上一组淡出），缺省为累加式点亮
    sw = ' data-reveal-switch="1"' if d.get("switch") else ''
    motion = d.get("motion") or {}
    motion_attrs = ""
    if motion:
        motion_attrs = (' data-motion-pattern="%s" data-motion-subject="%s" '
                        'data-motion-state-change="%s" data-motion-continuous="%s" '
                        'data-motion-handoff="%s"') % (
                            html.escape(str(motion.get("pattern", "")), quote=True),
                            html.escape(str(motion.get("subject", "")), quote=True),
                            motion.get("state_change", 0), str(bool(motion.get("continuous"))).lower(),
                            html.escape(str(motion.get("handoff", "")), quote=True))
    # 图示镜：去掉 deck 与 foot-line 两层文字，只留页眉 + 短标题 + 图内短标签。
    # 完整解释交给旁白与单行字幕；这是「文字从 4 层压到 2 层」的落地点。
    is_viz = any(b["type"] in viz_blocks.KINDS for b in d["blocks"])
    cls = "scene clip gx" + (" viz-scene" if is_viz else "")
    focus_cls = "focus viz-focus" if is_viz else "focus"
    deck = "" if is_viz else '    <div class="deck">%s</div>\n' % d.get("deck", "")
    foot = "" if is_viz else '    <div class="foot-line">%s</div>\n' % d.get("foot", "")
    return """<section id="%s" class="%s" data-track-index="0"%s%s>
    <div class="scene-head"><span><b>%s</b></span></div>
    <h1>%s</h1>
%s    <div class="%s">
      %s
    </div>
%s    <div class="captions">
      <!--CAPTIONS:BEGIN-->
      <!--CAPTIONS:END-->
    </div>
  </section>""" % (sid, cls, sw, motion_attrs, d["head"], d["title"], deck, focus_cls,
                   render_blocks(d["blocks"]), foot)


# ---------------------------------------------------------------- 生成分镜分片
# 每个 S 条目写成 scenes/sNN.html；时间轴、CLAUSE、字幕与拼装统一由 build_scenes.py 完成
os.makedirs(os.path.join(PROD, "scenes"), exist_ok=True)
# reveal.json 是「语义事实」：逐 .gx-rev 元素登记它对应哪句旁白（按分镜稿填写）。
# sync_expect.json 由本脚本从它生成，check_sync.py 再拿去校验 —— 若锚点由线性公式
# 自动推得，就成了「自己出题自己判卷」，永远发现不了画面与旁白错配。
reveal_path = os.path.join(PROD, "reveal.json")
REVEAL_RAW = json.load(open(reveal_path, encoding="utf-8")) if os.path.exists(reveal_path) else {}
REVEAL = {k: v for k, v in REVEAL_RAW.items()
          if re.fullmatch(r"s\d{2}", k) and isinstance(v, list)}
sync_map = {}
unanchored = []
viz_keys = []
for d in S:
    frag = render_section(d)
    key = d["id"].lower()
    path = os.path.join(PROD, "scenes", key + ".html")
    open(path, "w", encoding="utf-8").write(frag)
    is_viz = 'class="viz"' in frag
    n_rev = frag.count("gx-rev")
    n_clause = len([p for p in re.split(r"(?<=[，。；：！？])", re.sub(r"\s+", "", DISPLAY[d["id"]])) if p.strip()])
    # span 必须与 index.base.tpl 的 Math.max(B.length - 1, 1) 一致：
    # B.length = n_clause + 1，所以两者都等于 n_clause。
    # 早期这里写成 n_clause - 1，使 sync_expect.json 整体比运行时早一位；
    # 又因句读窗口首尾相接、激活时刻恰好落在下一窗口起点（容差 0.06 内），
    # check_sync 断言 3 全绿 —— 这正是「语音/字幕到 B、画面仍是 A」的机制性根因。
    span = max(n_clause, 1)

    if is_viz:
        # 图示镜不走 .gx-rev / reveal.json：内容图元按 data-step 由
        # index.base.tpl 的 injectContentViz() 绑定到句读。这里把同一组
        # (元素, 句读) 登记进 sync_expect.json，交给 check_sync.py 在运行时
        # 验证「语音没到，图元 opacity 必须为 0」，杜绝自己出题自己判卷。
        steps = []
        for tag in re.findall(r'<[^>]*\bdata-vfx\b[^>]*>', frag):
            m = re.search(r'data-step\s*=\s*["\']?(\d+)', tag)
            steps.append(min(int(m.group(1)) if m else 0, span - 1))
        if not steps:
            raise SystemExit("[error] %s 是图示镜，但没有任何 [data-vfx] 图元" % key)
        sync_map[key] = [{"selector": ".viz [data-vfx]", "clauses": steps}]
        viz_keys.append(key)
        if REVEAL.get(key) is not None:
            print("[warn] %s 是图示镜，忽略 reveal.json 的 .gx-rev 锚点（改用 data-step）" % key)
        # 通用循环只给含 .gx-rev 的镜排字幕；图示镜必须补一份最小脚本，
        # 否则整镜字幕没有补间，check_sync 断言 1 会直接失败。
        js_path = os.path.join(PROD, "scenes", key + ".js")
        if not os.path.exists(js_path):
            open(js_path, "w", encoding="utf-8").write(
                '// 图示镜：内容图元由 injectContentViz() 按 data-step 排程；这里只排字幕。\n'
                'captions(%s, "#%s .caption");\n' % (d["id"], key))
        continue

    custom = REVEAL.get(key)
    if custom is not None:
        assert len(custom) == n_rev, "%s reveal.json %d 条 != .gx-rev %d 个" % (key, len(custom), n_rev)
        assert all(0 <= c < n_clause for c in custom), "%s reveal.json 句读越界（共 %d 句）" % (key, n_clause)
        clauses = list(custom)
    else:
        clauses = [min(int(i / max(n_rev, 1) * span), span - 1) for i in range(n_rev)]
        unanchored.append(key)
    sync_map[key] = [{
        "selector": ".gx-rev",
        "clauses": clauses,
    }]
print("[scenes] 已生成 %d 个分片：%s" % (len(S), "、".join(d["id"] for d in S)))
print("[scenes] 图示镜 %d 个（data-step 锚定，无文字卡）：%s"
      % (len(viz_keys), "、".join(viz_keys) if viz_keys else "无"))
if unanchored:
    print("[warn] %d 镜未在 reveal.json 登记语义锚点，动效走线性均分（易出现「语音到 B、画面仍是 A」）：%s"
          % (len(unanchored), "、".join(unanchored)))

sync_path = os.path.join(PROD, "sync_expect.json")
sync_all = json.load(open(sync_path, encoding="utf-8")) if os.path.exists(sync_path) else {}
sync_all.update(sync_map)
json.dump(sync_all, open(sync_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("[sync] 已登记 %d 镜锚点（图示镜按 data-step，组件镜按 reveal.json）" % len(sync_map))

# 强调词表交给 build_align.py（字幕唯一来源）
em_path = os.path.join(PROD, "em.json")
ems = json.load(open(em_path, encoding="utf-8")) if os.path.exists(em_path) else {}
for d in S:
    ems[d["id"]] = d["em"]
json.dump(ems, open(em_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 拼装 index.html（同时重建字幕区与 align.json）
import build_scenes
build_scenes.build()

# ---------------------------------------------------------------- timeline.json
timeline = {
    "title": PROJECT + " · 全 %d 镜" % len(SCENES),
    "resolution": [1080, 1920], "fps": 30,
    "voice": {"engine": "ChatTTS", "style": "gentle_female",
              "speaker_file": "3_gentle_female_v2.txt",
              "manual_seed": SEED, "prompt": "",
              "loudness": "two-pass loudnorm, approximately -16 LUFS"},
    "rendered": False, "tailSeconds": TAIL, "totalDuration": TOTAL,
    "scenes": [{"id": x["id"], "start": x["start"], "audioDuration": x["audio"],
                "sceneDuration": x["scene"], "audio": "audio/%s.mp3" % x["id"]}
               for x in SCENES],
}
json.dump(timeline, open(PROD + "/timeline.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

# ---------------------------------------------------------------- README.md
starts = "、".join("%s（%.3fs）" % (x["id"], x["start"]) for x in SCENES)
open(PROD + "/README.md", "w", encoding="utf-8").write(
    "# " + PROJECT + " · 动效审阅\n\n"
    "全 %d 镜动效、逐镜配音和句级单行字幕已制作，**没有渲染 MP4**。\n\n" % len(SCENES) +
    "## Review\n\n```bash\ncd %s\nnpm run dev\n```\n\n" % PROD +
    "在 HyperFrames Studio 中播放、暂停、拖动时间轴。镜头起点：%s；全片 %.3fs。\n\n" % (starts, TOTAL) +
    "## 配音（固定 seed）\n\n"
    "- 音色：ChatTTS `gentle_female`，speaker `3_gentle_female_v2.txt`\n"
    "- **`manual_seed = %d`**（全局统一）；显式 `prompt=\"\"`；其余参数读自 skill 预设\n" % SEED +
    "- 全片统一 ChatTTS `gentle_female`；固定 seed=%d，音色一致\n" % SEED +
    "- 全部音轨两遍 loudnorm 归一化至约 −16 LUFS\n"
    "- `jobs.json` 里 `text` 是配音读法（数字改中文、标点清理），`display_text` 是屏幕字幕原文\n\n"
    "## 时间轴\n\n"
    "- `tailSeconds = %s`：场景时长 = 实测语音时长 + %s，语音之间无缝衔接\n" % (TAIL, TAIL) +
    "- 时长由 `voice_timings.json` 从 MP3 回读，不手写；重生成配音后跑 `build_voice.py` → `build_index.py` 即可自动对齐\n\n"
    "## 脚本\n\n"
    "```bash\narch -arm64 python3 production/build_voice.py   # 生成/回读音轨（已存在则跳过）\n"
    "python3 production/build_index.py                # 生成 S04+ 分片，再拼装全片\n"
    "python3 production/build_scenes.py               # 仅重拼（分片改动后）\n"
    "npm run check                                    # 结构 / 时间 / 同步三项探针\n"
    "npm run lint && npm run validate\n```\n\n"
    "`build_voice.py` 只使用随项目自包含的 `chattts/` 能力；不引入其他 TTS。\n"
    "GSAP 已本地化（`vendor/gsap.min.js`），预览不依赖 CDN。**本轮不执行 `hyperframes render`。**\n")

# ---------------------------------------------------------------- 分镜稿 §06 写入 seed（Markdown 优先；兼容旧 HTML）
if os.path.exists(STORY):
    st = open(STORY, encoding="utf-8").read()
    changed = False
    if STORY.lower().endswith(".md"):
        updated = re.sub(r"manual_seed\s*=\s*\d+", "manual_seed = %d" % SEED, st, count=1)
        changed = updated != st
        st = updated
    old = "  <p><strong>音色固定</strong>：ChatTTS <code>gentle_female</code>，全片一致，不换 speaker、不叠加额外降速参数。</p>"
    new = ("  <p><strong>音色固定</strong>：ChatTTS <code>gentle_female</code>，全片一致，不换 speaker、不叠加额外降速参数。"
           "制作阶段确定<strong>固定随机种子 <code>manual_seed = %d</code></strong>，全片批量生成，"
           "以消除「每次 infer 随机采样」导致的音色漂移。</p>" % SEED)
    if "manual_seed = 42" not in st and old in st:
        st = st.replace(old, new, 1); changed = True
    row = "    <tr><td>预设参数</td><td>speaker_file <code>3_gentle_female_v2.txt</code> · temperature 0.3 · top_P 0.5 · top_K 10 · repetition_penalty 1.05 · skip_refine true</td></tr>"
    row_new = row + "\n    <tr><td>随机种子</td><td><code>manual_seed = %d</code>（固定，全片统一）；显式 <code>prompt = \"\"</code>，避免误用默认 <code>[speed_5]</code> 语速标记</td></tr>" % SEED
    if "随机种子</td>" not in st and row in st:
        st = st.replace(row, row_new, 1); changed = True
    if changed:
        open(STORY, "w", encoding="utf-8").write(st)
        print("[story] §06 seed written")

# ---------------------------------------------------------------- 原图资产
os.makedirs(PROD + "/assets", exist_ok=True)
for _f in sorted(os.listdir(ROOTDIR)):
    if _f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        shutil.copy2(os.path.join(ROOTDIR, _f), os.path.join(PROD, "assets", _f))
        print("[assets] copied", _f)
print("[done]")
