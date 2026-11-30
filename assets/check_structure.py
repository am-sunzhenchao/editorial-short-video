#!/usr/bin/env python3
"""
check_structure.py — 运行时结构不变量（headless Chrome）。

断言：
  · #root 直接子节点 = 镜数 section + 镜数 audio
  · 每镜 rect 恰为 1080×1920 且贴在 (0,0)
  · 每镜恰好 1 个 .captions；全页 0 个游离 .caption
  · 每镜字幕句读组数 = data-clauses = align.json 句读数
  · .captions 落在底部安全区（y 1400–1700）；.focus 不压字幕

用法：python3 check_structure.py
"""
import json
import os
import re
import subprocess
import sys

PROD = os.path.dirname(os.path.abspath(__file__))
CHROME = os.environ.get("CHROME_BIN", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
ALIGN = os.path.join(PROD, "align.json")

HARNESS = r"""
(function () {
  function emit(p) {
    var el = document.createElement("pre");
    el.id = "OUT";
    el.textContent = "JSONOUT" + JSON.stringify(p) + "ENDOUT";
    document.body.appendChild(el);
  }
  function rect(el) {
    var r = el.getBoundingClientRect();
    return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)];
  }
  try {
    var root = document.getElementById("root");
    var tl = window.__timelines && window.__timelines.main;
    var out = { timeline: !!tl, audios: document.querySelectorAll("audio.clip").length,
                orphan: 0, scenes: [], rootChildren: [], bodyH: document.body.scrollHeight };
    if (!root) throw new Error("缺少 #root");
    out.rootRect = rect(root);
    Array.prototype.forEach.call(root.children, function (c) {
      out.rootChildren.push(c.tagName.toLowerCase() + (c.id ? "#" + c.id : ""));
    });
    document.querySelectorAll(".caption").forEach(function (n) {
      if (!n.closest(".captions")) out.orphan++;
    });
    document.querySelectorAll("section.scene.clip").forEach(function (sc) {
      var caps = Array.prototype.slice.call(sc.querySelectorAll(".caption"));
      var groups = [];
      caps.forEach(function (n) {
        var c = +n.dataset.c;
        if (groups.indexOf(c) < 0) groups.push(c);
      });
      var box = sc.querySelector(".captions");
      var focus = sc.querySelector(".focus");
      out.scenes.push({
        id: sc.id,
        parent: sc.parentElement ? sc.parentElement.id : null,
        rect: rect(sc),
        captions: sc.querySelectorAll(".captions").length,
        captionNodes: caps.length,
        groups: groups.length,
        dataClauses: sc.getAttribute("data-clauses"),
        capTop: box ? Math.round(box.getBoundingClientRect().top) : null,
        capBottom: box ? Math.round(box.getBoundingClientRect().bottom) : null,
        focusBottom: focus ? Math.round(focus.getBoundingClientRect().bottom) : null
      });
    });
    emit(out);
  } catch (e) { emit({ error: String(e && e.message || e) }); }
})();
"""


def main():
    align = json.load(open(ALIGN, encoding="utf-8"))
    html = open(os.path.join(PROD, "index.html"), encoding="utf-8").read()
    tmp = os.path.join(PROD, "_check_structure.html")
    open(tmp, "w", encoding="utf-8").write(
        html.replace("</body>", "<script>" + HARNESS + "</script>\n</body>"))
    try:
        p = subprocess.run([CHROME, "--headless", "--disable-gpu", "--dump-dom",
                            "--virtual-time-budget=9000", "--window-size=1080,1920",
                            "file://" + tmp], capture_output=True, text=True, timeout=220)
    finally:
        os.remove(tmp)
    m = re.search(r'<pre id="OUT">JSONOUT(.*?)ENDOUT</pre>', p.stdout, re.S)
    if not m:
        raise SystemExit("[fail] 探针无输出（dom_len=%d）" % len(p.stdout))
    data = json.loads(m.group(1))
    if "error" in data:
        raise SystemExit("[fail] " + data["error"])

    errs = []
    n = len(align)
    if not data["timeline"]:
        errs.append("window.__timelines.main 不存在")
    if data["audios"] != n:
        errs.append("audio 数 %d != 镜数 %d" % (data["audios"], n))
    if data["orphan"]:
        errs.append("%d 个游离 .caption（不在 .captions 内）" % data["orphan"])
    if data["bodyH"] > 1920:
        errs.append("body 高 %d > 1920（页面被撑开）" % data["bodyH"])
    if data["rootRect"] != [0, 0, 1080, 1920]:
        errs.append("#root rect %s != [0,0,1080,1920]" % data["rootRect"])
    want_children = sorted(["section#" + k for k in align] + ["audio#voice-" + k for k in align])
    if sorted(data["rootChildren"]) != want_children:
        errs.append("#root 直接子节点异常：%s" % data["rootChildren"])
    if len(data["scenes"]) != n:
        errs.append("运行时 section 数 %d != 镜数 %d" % (len(data["scenes"]), n))

    print("镜头  rect                字幕容器  句读组/声明  字幕块  y区间         focus底")
    for sc in data["scenes"]:
        print(" %-4s %-18s %d         %s/%s      %2d     %s-%s   %s"
              % (sc["id"], str(sc["rect"]), sc["captions"], sc["groups"], sc["dataClauses"],
                 sc["captionNodes"], sc["capTop"], sc["capBottom"], sc["focusBottom"]))
        if sc["parent"] != "root":
            errs.append("%s 的父节点是 %s，应为 root" % (sc["id"], sc["parent"]))
        if sc["rect"] != [0, 0, 1080, 1920]:
            errs.append("%s rect %s != [0,0,1080,1920]" % (sc["id"], sc["rect"]))
        if sc["captions"] != 1:
            errs.append("%s 的 .captions 容器数 %d != 1" % (sc["id"], sc["captions"]))
        want = len(align[sc["id"]]["clauses"])
        if sc["groups"] != want or sc["dataClauses"] != str(want):
            errs.append("%s 句读组 %s / data-clauses %s != %d"
                        % (sc["id"], sc["groups"], sc["dataClauses"], want))
        if sc["capTop"] is None or not (1400 <= sc["capTop"] and sc["capBottom"] <= 1700):
            errs.append("%s 字幕区 y %s-%s 不在底部安全区" % (sc["id"], sc["capTop"], sc["capBottom"]))
        if sc["focusBottom"] is not None and sc["capTop"] is not None and sc["focusBottom"] > sc["capTop"] + 2:
            errs.append("%s .focus 底部 %d 压到字幕区顶部 %d" % (sc["id"], sc["focusBottom"], sc["capTop"]))

    if errs:
        for e in errs:
            print("[fail] " + e)
        raise SystemExit(1)
    print("[ok] 结构不变量全部通过（%d 镜）" % n)


if __name__ == "__main__":
    main()