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


# ---------------------------------------------------------------- 14 镜数据
A = 'class="accent"'
S = [
    dict(id="S04", head="一 / 04 · 规则时代", title="几万条规则，<br>还是<span %s>不够</span>。" % A,
         deck="规则越写越多，真实语句却总在规则之外", foot="第一代，就这样被卡住了",
         em=["几万条", "ALPAC"],
         blocks=[
             blk("banner", html="覆盖真实语句的一小部分 → 规则就得写上<strong>几万条</strong>"),
             blk("doc", head="规则清单 / REWRITE RULES", sub="示意", rows=[
                 dict(n="01", html="1,000 条 → <strong>数万条</strong>"),
                 dict(n="02", html="规则之间<span %s>彼此冲突</span>" % A),
                 dict(n="03", html="词义跟着上下文和常识走")]),
             blk("grid", cols=2, cells=[
                 dict(eyebrow="1966 · ALPAC", title="报告", sub="判定机器翻译投入产出不划算，经费骤减"),
                 dict(eyebrow="页边批注", title="常识：列不完", sub="规则写不完，也列不全")]),
             blk("callout", html="一叠纸被轻轻抽出画面 · 交棒给第二章", fx="box")]),

    dict(id="S05", head="二 / 05 · 统计时代", title="不问对错，<br>只问<span %s>概率</span>。" % A,
         deck="从判定合规，改问一句话出现的概率有多大", foot="一句话，出现概率有多大",
         em=["概率", "熵"],
         blocks=[
             blk("banner", html="旧：合不合规矩　→　新：<strong>出现概率有多大</strong>"),
             blk("doc", head="概率表 / CANDIDATES", sub="1948 · 香农 · 字符的概率分布", rows=[
                 dict(n="A", html="候选句 甲 …… 0.12"),
                 dict(n="B", html="候选句 乙 …… <strong>0.61</strong>", hi=True),
                 dict(n="C", html="候选句 丙 …… 0.27")]),
             blk("grid", cols=2, cells=[
                 dict(eyebrow="猜字游戏", title="遮住后面的字", sub="逐个猜，估出英文每字符约 0.6 ~ 1.3 比特"),
                 dict(eyebrow="平均信息量", title="熵", sub="把语言看成字符的概率分布")])]),

    dict(id="S06", head="二 / 06 · 统计时代", title="数出来的规则，<br><span %s>赢了</span>手写的。" % A,
         deck="比较候选序列的概率，取最大的一个", foot="取概率最大的那个",
         em=["取最大", "手写"],
         blocks=[
             blk("banner", html="核心做法：比较候选序列的概率 → <strong>取最大的一个</strong>"),
             blk("timeline", cells=[
                 dict(year="1948", title="香农", sub="语言的概率分布"),
                 dict(year="1970s", title="IBM · 贾里尼克", sub="做进真实语音识别系统"),
                 dict(year="1980s", title="统计机器翻译", sub="从语料里数规律"),
                 dict(year="1990s", title="语料 + 算力", sub="统计规则 <strong>&gt; 手写规则</strong>")]),
             blk("grid", cols=3, cells=[
                 dict(eyebrow="01", title="噪声信道", sub="经典框架"),
                 dict(eyebrow="02", title="隐马尔可夫", sub="序列建模"),
                 dict(eyebrow="03", title="n-gram", sub="词组合概率")]),
             blk("callout", html="从语料中统计得到的规则，已优于语言学家手工总结的规则集合")]),

    dict(id="S07", head="二 / 07 · 统计时代", title="只记得住，<br><span %s>前面几个词</span>。" % A,
         deck="窗口之外的呼应，统计模型够不着", foot="第二代，也撞到了天花板",
         em=["数据稀疏", "天花板"],
         blocks=[
             blk("banner", soft=True, html="「今天　天气　很好　……　所以　昨天　那件事」"),
             blk("doc", head="上下文窗口 / n = 3", sub="实线框内可见 · 虚线框已淡出", rows=[
                 dict(n="①", html="今天 · 天气 · 很好　<span %s>实线框</span>" % A),
                 dict(n="②", html="所以 · 昨天 · 那件事　虚线淡出")]),
             blk("list", items=[
                 dict(n="①", html="只能参考前面几个词，隔得远的呼应抓不住"),
                 dict(n="②", html="只有共现次数，近义词互不相干"),
                 dict(n="③", html="没见过的搭配 → <strong>数据稀疏</strong>、素材覆盖不全")]),
             blk("callout", html="卡片抽出画面 · 交棒给第三章", fx="box")]),

    dict(id="S08", head="三 / 08 · 神经网络", title="每个词，<br>变成<span %s>一组数字</span>。" % A,
         deck="2003 年 Bengio 等人：给每个词一组数字，叫向量", foot="意思相近，向量就挨得近",
         em=["向量", "距离"],
         blocks=[
             blk("banner", html="旧：一个词一个概率　→　新：<strong>一个词一组数字（向量）</strong>"),
             blk("chart", dots=[
                 dict(x=.85, y=.72, label="猫", val="0.85, 0.72"),
                 dict(x=.83, y=.70, label="猫咪", val="0.83, 0.70"),
                 dict(x=.81, y=.20, label="狗", val="0.81, 0.20"),
                 dict(x=.10, y=.05, label="汽车", val="0.10, 0.05")],
                 note="二维向量空间 · 猫 ≈ 猫咪，<span %s>距离≈0</span>" % A),
             blk("grid", cols=2, cells=[
                 dict(eyebrow="相近", title="猫 / 猫咪", sub="坐标几乎贴在一起"),
                 dict(eyebrow="更远", title="狗 / 汽车", sub="意思越远，距离越大")])]),

    dict(id="S09", head="三 / 09 · 神经网络", title="没见过，<br>也能<span %s>推出来</span>。" % A,
         deck="向量知道近义，规律可以迁移", foot="规律，可以借给近义词",
         em=["近义词", "猫咪 吃鱼"],
         blocks=[
             blk("tag", html="数据稀疏，被缓解"),
             blk("compare",
                 left=dict(label="统计模型 · 查表", html="猫 吃鱼　✓<br><span class='bad'>猫咪 吃鱼　✗ 概率≈0</span>"),
                 right=dict(label="向量 · 迁移", html="参考「猫 吃鱼」<br><span class='good'>推断「猫咪 吃鱼」✓ 合理句子</span>")),
             blk("banner", soft=True, html="词，第一次有了「<strong>意思近不近</strong>」这回事"),
             blk("callout", html="没见过的搭配，也能借近义词的规律推出来")]),

    dict(id="S10", head="三 / 10 · 神经网络", title="目标没变，<br><span %s>方法换了</span>。" % A,
         deck="变的只是实现方式，不是要解决的问题", foot="变的只是实现方式",
         em=["猜下一个词", "查表"],
         blocks=[
             blk("timeline", cells=[
                 dict(year="2013", title="word2vec", sub="词向量得以普及"),
                 dict(year="2015", title="注意力机制", sub="解开「整句压成单一向量」的瓶颈")]),
             blk("banner", soft=True, html="预先存储词组合概率、直接查表取值　→　<strong>可学习的神经网络函数</strong>"),
             blk("banner", html="不变目标：<strong>给定前文，猜下一个词</strong>", fx="box"),
             blk("note", html="这一行会在结尾 S17 再次回扣")]),

    dict(id="S11", head="三 / 11 · 神经网络", title="必须排队算，<br>就<span %s>快不起来</span>。" % A,
         deck="RNN 得按词的顺序一个一个算", foot="天花板卡在顺序上",
         em=["顺序", "衰减"],
         blocks=[
             blk("banner", html="RNN · 循环神经网络　<span %s>串行计算</span>" % A),
             blk("chain", words=["今", "天", "天", "气", "很", "好", "…"]),
             blk("grid", cols=2, cells=[
                 dict(eyebrow="旁注", title="数据 / 算力 ↑", sub="仍在涨，却被顺序链条牢牢限制"),
                 dict(eyebrow="信号", title="修正信号衰减", sub="长句里层层衰减，远距离关联学不会")]),
             blk("callout", html="整条链停住 · 抽出画面（交棒）", fx="box")]),

    dict(id="S12", head="四 / 12 · 预训练大模型", title="一句话，<br>可以<span %s>同时算</span>。" % A,
         deck="2017 年，自注意力取代循环", foot="并行一打开，规模就能一直涨",
         em=["并行", "自注意力"],
         blocks=[
             blk("doc", head="Attention Is All You Need", sub="2017 · 谷歌大脑 · 仅示意", rows=[
                 dict(n="01", html="用<strong>自注意力</strong>取代 RNN / LSTM"),
                 dict(n="02", html="一句话里的词可以<span %s>同时算</span>" % A)]),
             blk("chain", parallel=True, words=["今", "天", "天", "气", "很", "好", "…"]),
             blk("grid", cols=2, cells=[
                 dict(eyebrow="取代", title="RNN / LSTM", sub="顺序计算，必须排队"),
                 dict(eyebrow="换成", title="自注意力 → 并行", sub="训练吃得下大规模算力")])]),

    dict(id="S13", head="四 / 13 · 预训练大模型", title="先海量预习，<br>再<span %s>针对任务微调</span>。" % A,
         deck="第一条主线：自监督预训练", foot="参数、数据、算力同步涨，误差按幂律下降",
         em=["预训练", "幂律"],
         blocks=[
             blk("timeline", cells=[
                 dict(year="2018", title="GPT-1 / BERT", sub="海量预习 → 任务微调"),
                 dict(year="2019", title="GPT-2", sub="显出零样本能力"),
                 dict(year="2020", title="GPT-3", sub="上下文学习，对话里现学现用"),
                 dict(year="规模定律", title="幂律", sub="误差稳定下降")]),
             blk("grid", cols=2, cells=[
                 dict(eyebrow="全称", title="GPT", sub="生成式预训练 Transformer"),
                 dict(eyebrow="规模定律", title="同步增长", sub="参数 · 数据 · 算力一起涨")]),
             blk("banner", html="误差按<strong>幂律</strong>稳定下降", fx="box")]),

    dict(id="S14", head="四 / 14 · 预训练大模型", title="对齐之后，<br>才<span %s>走进大众视野</span>。" % A,
         deck="第二条主线：学会听人话", foot="同年 11 月，ChatGPT 上线",
         em=["对齐", "ChatGPT"],
         blocks=[
             blk("timeline", cells=[
                 dict(year="2022", title="InstructGPT", sub="监督微调 + RLHF 人类反馈强化学习"),
                 dict(year="2022.11", title="ChatGPT", sub="生成式 AI 真正走进大众视野")]),
             blk("grid", cols=2, cells=[
                 dict(eyebrow="方法 01", title="监督微调", sub="照指令、贴偏好"),
                 dict(eyebrow="方法 02", title="RLHF", sub="用人类反馈做对齐")]),
             blk("banner", html="实验里：<strong>对齐过的小模型</strong> 评价高过没对齐的大模型", fx="box")]),

    dict(id="S15", head="四 / 15 · 预训练大模型", title="2023，2024，<br><span %s>还在长</span>。" % A,
         deck="四次换思路，到这里收尾", foot="四次换思路，到这里收尾",
         em=["推理模型", "收尾"],
         blocks=[
             blk("timeline", cells=[
                 dict(year="2023", title="多模态 / 工具", sub="多模态输入和工具调用陆续接入"),
                 dict(year="2024", title="推理模型", sub="擅长多步推导")]),
             blk("note", html="末端留一段空白虚线 —— 不填满，不收死"),
             blk("banner", soft=True, html="四次换思路：<strong>人写规则 → 数概率 → 变向量 → 并行架构与预训练</strong>")]),

    dict(id="S16", head="五 / 16 · 澄清", title="常见的层级图，<br>只是<span %s>简化</span>。" % A,
         deck="按技术依赖画的图，不是严格的集合定义", foot="交叉关系，不是包含关系",
         em=["交叉", "Large"],
         blocks=[
             blk("image", src="./assets/AI包含关系.png", alt="AI 包含关系图",
                 cap="原图 · AI 包含关系（740 × 930）"),
             blk("callout", html="橙色批注 → 生成式 AI 被画在深度学习之内：<strong>按技术依赖的简化，不是集合定义</strong>"),
             blk("banner", soft=True, html="生成式 AI 按「能不能生成新内容」界定 · 深度学习按方法界定 → 两者<strong>交叉</strong>"),
             blk("banner", html="LLM 只是处理文本的一支 · <strong>Large 指参数与数据规模</strong>，不是上下文长度")]),

    dict(id="S17", head="五 / 17 · 收束", title="变的很多，<br>不变的<span %s>只有一个</span>。" % A,
         deck="从图灵 1950 到今天，仍没有定论", foot="从图灵 1950 到今天，仍没有定论",
         em=["猜下一个词", "没有定论"],
         blocks=[
             blk("doc", head="四代 · 收拢成一行", sub="回扣 S01 书单页", rows=[
                 dict(n="01", html="人写规则　→　机器数概率"),
                 dict(n="02", html="神经网络把语义变成向量"),
                 dict(n="03", html="能并行的架构 + 预训练，推到极致")]),
             blk("banner", html="不变的只有一件事：<strong>给定前文 → 猜下一个词</strong>", fx="box"),
             blk("list", items=[
                 dict(n="—", html="流畅，却会编造事实"),
                 dict(n="—", html="知识停留在训练那一刻")]),
             blk("callout", html="按概率预测，算不算真的理解？<strong>至今没有定论</strong>")]),
]
assert len(S) >= 1, "S 列表（每镜动效数据）不能为空"


def render_section(d):
    sid = d["id"].lower()
    if d["id"] not in BY:
        raise SystemExit("[error] %s 没有对应音轨，先跑 build_voice.py 再生成分镜" % d["id"])
    # switch=True：该镜启用焦点切换（同句读一组亮、上一组淡出），缺省为累加式点亮
    sw = ' data-reveal-switch="1"' if d.get("switch") else ''
    return """<section id="%s" class="scene clip gx" data-track-index="0"%s>
    <div class="scene-head"><span><b>%s</b></span></div>
    <h1>%s</h1>
    <div class="deck">%s</div>
    <div class="focus">
      %s
    </div>
    <div class="foot-line">%s</div>
    <div class="captions">
      <!--CAPTIONS:BEGIN-->
      <!--CAPTIONS:END-->
    </div>
  </section>""" % (sid, sw, d["head"], d["title"], d["deck"],
                   render_blocks(d["blocks"]), d["foot"])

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
for d in S:
    frag = render_section(d)
    key = d["id"].lower()
    path = os.path.join(PROD, "scenes", key + ".html")
    open(path, "w", encoding="utf-8").write(frag)
    n_rev = frag.count("gx-rev")
    n_clause = len([p for p in re.split(r"(?<=[，。；：！？])", re.sub(r"\s+", "", DISPLAY[d["id"]])) if p.strip()])
    # span 必须与 index.base.tpl 的 Math.max(B.length - 1, 1) 一致：
    # B.length = n_clause + 1，所以两者都等于 n_clause。
    # 早期这里写成 n_clause - 1，使 sync_expect.json 整体比运行时早一位；
    # 又因句读窗口首尾相接、激活时刻恰好落在下一窗口起点（容差 0.06 内），
    # check_sync 断言 3 全绿 —— 这正是「语音/字幕到 B、画面仍是 A」的机制性根因。
    span = max(n_clause, 1)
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
if unanchored:
    print("[warn] %d 镜未在 reveal.json 登记语义锚点，动效走线性均分（易出现「语音到 B、画面仍是 A」）：%s"
          % (len(unanchored), "、".join(unanchored)))

sync_path = os.path.join(PROD, "sync_expect.json")
sync_all = json.load(open(sync_path, encoding="utf-8")) if os.path.exists(sync_path) else {}
sync_all.update(sync_map)
json.dump(sync_all, open(sync_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("[sync] 已登记 %d 镜的通用组件锚点" % len(sync_map))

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
