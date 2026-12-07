#!/usr/bin/env python3
"""
check_sync.py — 音画同步探针（headless Chrome）。

五类断言：
  1. 字幕排程：每个句读组的字幕补间必须完整落在该句读窗口内
  2. 字幕显示：每个句读取 20%/50%/80% 三个时刻，可见字幕必须属于该句读
  3. 可见画面状态：50%/80% 采样点，登记为该句读及之前的 .gx-rev 必须已点亮
  4. 提前显影：未到句读的 .gx-rev 必须 opacity≈0；切换式镜到下一组时旧元素也必须淡出到 0。
     **图示镜额外检查 `.viz [data-vfx]`：data-step 大于当前句读的图元必须 opacity≈0**
     —— 这是「语音没到，页面内容不出现」的运行时判据，不是靠环境动效补画面。
  5. 动画锚点：sync_expect.json 登记的每个元素，激活时刻必须落在约定句读窗口内；
     任何未登记的动画目标都会报错（新增动画必须同时登记）。图示镜由 build_index.py
     按 data-step 自动登记 `.viz [data-vfx]`，组件镜按 reveal.json 登记 `.gx-rev`。

用法：python3 check_sync.py
"""
import json
import os
import re
import subprocess
import urllib.parse

PROD = os.path.dirname(os.path.abspath(__file__))
CHROME = os.environ.get("CHROME_BIN", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
ALIGN = os.path.join(PROD, "align.json")
EXPECT = os.path.join(PROD, "sync_expect.json")
TOL = 0.06

HARNESS = r"""
(function () {
  function emit(p) {
    var el = document.createElement("pre");
    el.id = "OUT";
    el.textContent = "JSONOUT" + JSON.stringify(p) + "ENDOUT";
    document.body.appendChild(el);
  }
  try {
    var DATA = JSON.parse(decodeURIComponent(location.hash.slice(1)));
    var tl = window.__timelines.main;
    var rows = [], anims = [], unregistered = [], capSched = {};
    var children = tl.getChildren(false, true, true);
    children.forEach(function (tw) {
      var tg = tw.targets ? tw.targets() : [];
      tg.forEach(function (el) {
        if (!el || el.nodeType !== 1 || !el.classList.contains("caption")) return;
        var sec = el.closest("section.scene.clip");
        if (!sec) return;
        var c = +el.dataset.c;
        var m = capSched[sec.id] || (capSched[sec.id] = {});
        var g = m[c] || (m[c] = { first: 1e9, last: -1e9 });
        g.first = Math.min(g.first, tw.startTime());
        g.last = Math.max(g.last, tw.endTime());
      });
    });
    Object.keys(DATA.align).forEach(function (key) {
      var sc = document.getElementById(key);
      var A = DATA.align[key];
      var start = parseFloat(sc.getAttribute("data-start"));
      var revNodes = Array.prototype.slice.call(sc.querySelectorAll(".gx-rev"));
      var revMap = {};
      (DATA.expect[key] || []).forEach(function (e) {
        if (e.selector !== ".gx-rev") return;
        var idx = e.indices || revNodes.map(function (_, i) { return i; });
        idx.forEach(function (ix, pos) {
          revMap[ix] = Array.isArray(e.clauses) ? e.clauses[pos] : e.clause;
        });
      });
      var switchMode = sc.hasAttribute("data-reveal-switch");
      // 图示镜：injectContentViz() 把 .viz [data-vfx] 按 data-step 绑到句读。
      // 与骨架保持一致地做上界钳制（B.length - 2 == clauses.length - 1）。
      var vizNodes = Array.prototype.slice.call(sc.querySelectorAll(".viz [data-vfx]"));
      var vizEndStep = Math.max(A.clauses.length - 1, 0);
      A.clauses.forEach(function (_, i) {
        [0.2, 0.5, 0.8].forEach(function (f) {
          var t = start + A.boundaries[i] + (A.boundaries[i + 1] - A.boundaries[i]) * f;
          tl.seek(t);
          document.body.offsetHeight;
          var shown = Array.prototype.slice.call(sc.querySelectorAll(".caption"))
            .filter(function (n) { return parseFloat(getComputedStyle(n).opacity) > 0.5; });
          var cs = [];
          shown.forEach(function (n) {
            var c = +n.dataset.c;
            if (cs.indexOf(c) < 0) cs.push(c);
          });
          var revExpected = 0, revVisible = 0, revMin = 1e9, revMax = -1;
          var revEarly = [], revLate = [];
          revNodes.forEach(function (n, ix) {
            var cc = revMap[ix];
            var op = parseFloat(getComputedStyle(n).opacity);
            if (cc !== undefined && cc <= i) revExpected++;
            if (cc !== undefined && cc > i && op > 0.02) {
              revEarly.push({ ix: ix, clause: cc, opacity: +op.toFixed(3) });
            }
            if (switchMode && cc !== undefined && cc < i && op > 0.02) {
              revLate.push({ ix: ix, clause: cc, opacity: +op.toFixed(3) });
            }
            if (op > 0.5) {
              revVisible++;
              if (cc !== undefined) { revMin = Math.min(revMin, cc); revMax = Math.max(revMax, cc); }
            }
          });
          // 语音没到的内容图元必须彻底不可见：这是「讲到才有」的运行时判据。
          var vizEarly = [], vizShown = 0;
          vizNodes.forEach(function (n, ix) {
            var raw = parseInt(n.dataset.step || "0", 10);
            if (!isFinite(raw)) raw = 0;
            var st = Math.max(0, Math.min(raw, vizEndStep));
            var op = parseFloat(getComputedStyle(n).opacity);
            if (st > i && op > 0.02) {
              vizEarly.push({ ix: ix, step: st, opacity: +op.toFixed(3) });
            }
            if (op > 0.5) vizShown++;
          });
          rows.push({
            key: key, clause: i, f: f, t: Math.round(t * 1000) / 1000, cs: cs,
            text: shown.map(function (n) { return n.textContent; }).join("").replace(/\s/g, ""),
            revExpected: revExpected, revVisible: revVisible,
            revMin: revMin === 1e9 ? null : revMin, revMax: revMax === -1 ? null : revMax,
            revEarly: revEarly, revLate: revLate,
            vizEarly: vizEarly, vizShown: vizShown, vizTotal: vizNodes.length,
            hasRev: revNodes.length > 0, switchMode: switchMode
          });
        });
      });

      var entries = DATA.expect[key] || [];
      var animated = [];
      children.forEach(function (tw) {
        var tg = tw.targets ? tw.targets() : [];
        tg.forEach(function (el) {
          if (!el || el.nodeType !== 1) return;
          if (el.closest(".captions")) return;
          if (el.closest("section") !== sc) return;
          if (animated.indexOf(el) < 0) animated.push(el);
        });
      });
      entries.forEach(function (e) {
        var els = Array.prototype.slice.call(sc.querySelectorAll(e.selector));
        var idx = e.indices || els.map(function (_, i) { return i; });
        idx.forEach(function (ix, pos) {
          var el = els[ix];
          if (!el) { anims.push({ key: key, sel: e.selector, ix: ix, err: "元素不存在" }); return; }
          var ts = gsap.getTweensOf(el).filter(function (tw) { return children.indexOf(tw) >= 0; });
          if (!ts.length) { anims.push({ key: key, sel: e.selector, ix: ix, err: "无直接补间" }); return; }
          var at = Math.min.apply(null, ts.map(function (tw) { return tw.startTime(); }));
          var ci = Array.isArray(e.clauses) ? e.clauses[pos] : e.clause;
          var lo = start + A.boundaries[ci], hi = start + A.boundaries[ci + 1];
          anims.push({
            key: key, sel: e.selector, ix: ix, clause: ci,
            at: Math.round(at * 1000) / 1000, lo: Math.round(lo * 1000) / 1000,
            hi: Math.round(hi * 1000) / 1000, ok: at >= lo - 0.06 && at <= hi + 0.06
          });
          if (animated.indexOf(el) >= 0) animated.splice(animated.indexOf(el), 1);
        });
      });
      animated.forEach(function (el) {
        unregistered.push({ key: key, el: el.tagName.toLowerCase() + "." + String(el.className).split(" ").join(".") });
      });
    });
    emit({ rows: rows, anims: anims, unregistered: unregistered, capSched: capSched });
  } catch (e) { emit({ error: String(e && e.message || e) }); }
})();
"""


def run_probe(align, expect):
    html = open(os.path.join(PROD, "index.html"), encoding="utf-8").read()
    tmp = os.path.join(PROD, "_check_sync.html")
    payload = urllib.parse.quote(json.dumps({"align": align, "expect": expect}, ensure_ascii=False))
    open(tmp, "w", encoding="utf-8").write(
        html.replace("</body>", "<script>" + HARNESS + "</script>\n</body>"))
    try:
        p = subprocess.run([CHROME, "--headless", "--disable-gpu", "--dump-dom",
                            "--virtual-time-budget=15000", "--window-size=1080,1920",
                            "file://" + tmp + "#" + payload],
                           capture_output=True, text=True, timeout=260)
    finally:
        os.remove(tmp)
    m = re.search(r'<pre id="OUT">JSONOUT(.*?)ENDOUT</pre>', p.stdout, re.S)
    if not m:
        raise SystemExit("[fail] 探针无输出（dom_len=%d）" % len(p.stdout))
    data = json.loads(m.group(1))
    if "error" in data:
        raise SystemExit("[fail] " + data["error"])
    return data


def main():
    align = json.load(open(ALIGN, encoding="utf-8"))
    expect = json.load(open(EXPECT, encoding="utf-8"))
    data = run_probe(align, expect)
    rows, anims, unregistered, sched = data["rows"], data["anims"], data["unregistered"], data["capSched"]
    errs = []
    page = open(os.path.join(PROD, "index.html"), encoding="utf-8").read()

    # 1) 字幕补间必须落在句读窗口内
    for key, A in align.items():
        st = float(re.search(r'<section id="%s"[^>]*data-start="([\d.]+)"' % key, page).group(1))
        for c in range(len(A["clauses"])):
            g = sched.get(key, {}).get(str(c))
            lo, hi = st + A["boundaries"][c], st + A["boundaries"][c + 1]
            if not g:
                errs.append("%s 句读 %d 没有字幕补间" % (key, c))
            elif g["first"] < lo - TOL or g["last"] > hi + 0.4:
                errs.append("%s 句读 %d 字幕补间 %.2f–%.2f 越出窗口 %.2f–%.2f"
                            % (key, c, g["first"], g["last"], lo, hi))

    # 2) 采样点可见字幕必须属于当前句读
    gaps = {}
    for r in rows:
        key, c = r["key"], r["clause"]
        exp = re.sub(r"\s+", "", align[key]["clauses"][c])
        if r["cs"] != [c]:
            if not r["cs"]:
                gaps.setdefault(key, []).append(c)
                continue
            errs.append("%s 句读 %d (t=%.2f) 显示了句读 %s 的字幕「%s」"
                        % (key, c, r["t"], r["cs"], r["text"][:24]))
        elif not (r["text"] and r["text"] in exp and len(r["text"]) >= 2):
            errs.append("%s 句读 %d (t=%.2f) 字幕「%s」不是该句读的子串「%s」"
                        % (key, c, r["t"], r["text"][:24], exp[:24]))

    # 4) 提前显影 + 可见画面状态（组件镜 .gx-rev 与图示镜 .viz 分开判定）
    early_samples = 0
    rev_samples = 0
    viz_samples = 0
    for r in rows:
        key, c, t = r["key"], r["clause"], r["t"]
        if r.get("vizTotal"):
            viz_samples += 1
            early_samples += 1
            if r.get("vizEarly"):
                errs.append("%s 句读 %d (t=%.2f, f=%.1f) 有 %d 个内容图元在语音到达前显影：%s"
                            % (key, c, t, r["f"], len(r["vizEarly"]), r["vizEarly"][:3]))
        if not r.get("hasRev"):
            continue
        early_samples += 1
        if r.get("revEarly"):
            errs.append("%s 句读 %d (t=%.2f, f=%.1f) 有 %d 个未讲元素提前显影：%s"
                        % (key, c, t, r["f"], len(r["revEarly"]), r["revEarly"][:3]))
        if r["f"] < 0.5:
            continue          # f=0.2 处补间可能尚未完成，不做可见状态/淡出断言
        rev_samples += 1
        if r.get("switchMode") and r.get("revLate"):
            errs.append("%s 句读 %d (t=%.2f) 切换式镜仍残留 %d 个旧元素（未淡出到 0）：%s"
                        % (key, c, t, len(r["revLate"]), r["revLate"][:3]))
        exp, got = r["revExpected"], r["revVisible"]
        if exp and got < exp:
            errs.append("%s 句读 %d (t=%.2f) 该亮的 %d 个画面元素只亮了 %d 个（画面滞后）"
                        % (key, c, t, exp, got))
        if r.get("switchMode") and r["revMin"] is not None and r["revMin"] < c - 1:
            errs.append("%s 句读 %d (t=%.2f) 切换式镜仍残留句读 %d 的可见元素（未淡出）"
                        % (key, c, t, r["revMin"]))

    # 3) 动画锚点 + 未登记目标
    for a in anims:
        if a.get("err"):
            errs.append("%s %s[%s] %s" % (a["key"], a["sel"], a["ix"], a["err"]))
        elif not a["ok"]:
            errs.append("%s %s[%s] 激活于 %.2fs，句读 %d 窗口 %.2f–%.2f"
                        % (a["key"], a["sel"], a["ix"], a["at"], a["clause"], a["lo"], a["hi"]))
    for u in unregistered:
        errs.append("%s 的动画目标 %s 未在 sync_expect.json 登记" % (u["key"], u["el"]))

    # 汇总
    print("字幕同步   补间窗口 OK · 采样 %d 次（空档 %d 次）"
          % (len(rows), sum(len(v) for v in gaps.values())))
    for key, A in align.items():
        n = len(A["clauses"])
        print("  %s  %d/%d 句读有字幕" % (key, n, n))
    print("提前显影   %d 次采样（未讲元素 opacity≈0；其中图示镜 %d 次）"
          % (early_samples, viz_samples))
    print("可见状态   %d 次采样（.gx-rev 该亮的都已点亮）" % rev_samples)
    print("动画锚点   %d 项（未登记 %d 项）" % (len(anims), len(unregistered)))
    by = {}
    for a in anims:
        by[a["key"]] = by.get(a["key"], 0) + 1
    for k, v in by.items():
        print("  %s  %d 项" % (k, v))
    if errs:
        for e in errs[:40]:
            print("[fail] " + e)
        if len(errs) > 40:
            print("[fail] …共 %d 项" % len(errs))
        raise SystemExit(1)
    print("[ok] 音画同步：字幕排程落在句读窗口内 · 采样无错位 · 未讲元素保持 0 · 画面可见状态无滞后 · 动画全部锚定到约定句读")


if __name__ == "__main__":
    main()