<!doctype html>
<html lang="zh-CN" data-resolution="portrait" data-theme="__THEME__">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1080, height=1920" />
  <title>动效审阅</title>
  <script src="./vendor/gsap.min.js"></script>
  <style>
    :root {
      /*THEME_VARS:BEGIN*/
      --paper: #F7F5EF;
      --paper-card: #FFFEF9;
      --ink: #22392E;
      --orange: #CC532F;
      --sage: #637962;
      --line: #C5CDBB;
      --line-soft: #DCE0D4;
      --yellow: #D8AA5C;
      /*THEME_VARS:END*/
    }
    .hot { color: var(--orange); font-weight: 700; }
    /* 可选组件：四阶段进度条。需要时在 #root 内加 <div id="phasebar">…</div>，
       四个 .ph 写阶段名，播放中用 gsap 改 .pl 的 width / .ph 的 opacity。 */
    #phasebar { position: absolute; top: 20px; left: 80px; right: 80px; height: 34px; display: flex; align-items: center; gap: 10px; z-index: 30; pointer-events: none; }
    #phasebar .ph { flex: 1; text-align: center; color: var(--sage); font-size: 21px; font-weight: 600; letter-spacing: 5px; opacity: .30; }
    #phasebar .ph::before { content: "● "; font-size: 14px; }
    #phasebar .pl { position: absolute; left: 0; bottom: -4px; height: 3px; width: 0%; background: var(--orange); box-shadow: 0 0 18px var(--orange); }
    * { box-sizing: border-box; }
    html, body { margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: var(--paper); }
    body { font-family: -apple-system, BlinkMacSystemFont, Arial, sans-serif; color: var(--ink); -webkit-font-smoothing: antialiased; }
    #root { position: relative; width: 1080px; height: 1920px; overflow: hidden; background: var(--paper); }
    .scene { position: absolute; inset: 0; overflow: hidden; background: var(--paper); }
    .scene-head { position: absolute; top: 72px; left: 80px; right: 80px; display: flex; justify-content: flex-start; align-items: center; padding-bottom: 22px; border-bottom: 1px solid var(--line); color: var(--sage); font-size: 25px; letter-spacing: 3px; }
    .scene-head b { color: var(--orange); font-weight: 600; }
    h1 { position: absolute; top: 160px; left: 80px; right: 80px; margin: 0; font-size: 88px; line-height: 1.16; letter-spacing: -4px; font-weight: 700; }
    h1 .accent { color: var(--orange); }
    .deck { position: absolute; top: 392px; left: 82px; right: 80px; color: var(--sage); font-size: 31px; line-height: 1.5; }
    .focus { position: absolute; top: 510px; left: 80px; right: 80px; height: 850px; }
    .card { background: var(--paper-card); border: 1px solid var(--line); }
    .card-label { color: var(--sage); font-size: 21px; letter-spacing: 3px; text-transform: uppercase; }
    /* foot-line 由 CSS 初始隐藏，动画只做淡入（tl.set 在暂停时间轴里不可靠） */
    #s01 .foot-line, #s02 .foot-line, #s03 .foot-line { opacity: 0; }
    .foot-line { position: absolute; left: 80px; right: 80px; bottom: 424px; padding-top: 20px; border-top: 1px solid var(--line); color: var(--sage); font-size: 30px; text-align: center; }
    .captions { position: absolute; left: 70px; right: 70px; bottom: 250px; height: 170px; }
    .caption { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center; opacity: 0; color: var(--ink); white-space: nowrap; font-size: 64px; line-height: 1.24; font-weight: 500; letter-spacing: -1.5px; }
    .caption em { color: var(--orange); font-style: normal; }
    .safe-note { position: absolute; bottom: 78px; left: 80px; right: 80px; text-align: center; color: var(--note); font-size: 20px; letter-spacing: 2px; opacity: .55; }

    /* S01 — 场景条 ＋ 三张提问卡（本片目录） */
    #s01 .ask-banner { display: flex; gap: 14px; height: 92px; }
    #s01 .ask-chip { flex: 1; display: flex; align-items: center; justify-content: center; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); color: var(--sage); font-size: 27px; opacity: 0; }
    #s01 .ask-list { display: flex; flex-direction: column; gap: 20px; margin-top: 34px; }
    #s01 .ask { position: relative; display: grid; grid-template-columns: 96px 1fr 176px; align-items: center; min-height: 178px; padding: 26px 30px 26px 0; box-shadow: 14px 18px 0 var(--shadow); opacity: 0; }
    #s01 .ask .idx { color: var(--orange); font: 700 34px ui-monospace, monospace; text-align: center; }
    #s01 .ask .q { font-size: 38px; font-weight: 600; line-height: 1.34; }
    #s01 .ask .q em { color: var(--orange); font-style: normal; }
    #s01 .ask .q small { display: block; margin-top: 8px; color: var(--sage); font-size: 21px; font-weight: 400; }
    #s01 .ask .mark { position: relative; justify-self: end; padding: 12px 20px; border: 2px solid var(--orange); color: var(--orange); background: var(--paper-card); font-size: 26px; font-weight: 700; letter-spacing: 2px; opacity: 0; transform-origin: left center; }
    #s01 .ask .mark::before { content: "章"; position: absolute; left: -1px; top: -22px; color: var(--sage); font-size: 18px; font-weight: 400; letter-spacing: 2px; }

    /* S02 — 文档卡 ＋ 同心包含图 ＋ 三格类比 */
    #s02 .fm-top { display: grid; grid-template-columns: 1fr 330px; gap: 26px; height: 396px; }
    #s02 .fm-doc { padding: 24px 28px; box-shadow: 14px 18px 0 var(--shadow); opacity: 0; }
    #s02 .fm-doc-head { display: flex; justify-content: space-between; align-items: baseline; padding-bottom: 16px; border-bottom: 2px solid var(--ink); font-size: 30px; font-weight: 700; }
    #s02 .fm-doc-head span { color: var(--sage); font: 400 19px ui-monospace, monospace; letter-spacing: 1px; }
    #s02 .fm-note { margin-top: 12px; color: var(--sage); font-size: 21px; }
    #s02 .fm-row { display: grid; grid-template-columns: 62px 1fr; gap: 12px; align-items: start; padding: 15px 2px; border-bottom: 1px solid var(--line-soft); font-size: 26px; line-height: 1.4; opacity: 0; }
    #s02 .fm-row:last-child { border-bottom: 0; }
    #s02 .fm-row .num { color: var(--orange); font: 700 22px ui-monospace, monospace; }
    #s02 .venn { position: relative; height: 100%; background: var(--paper-card); border: 1px solid var(--line); }
    #s02 .venn .ring { position: absolute; left: 50%; top: 50%; border-radius: 50%; border: 2px solid var(--ink); transform: translate(-50%, -50%); }
    #s02 .venn .ring.fm { width: 320px; height: 320px; }
    #s02 .venn .ring.llm { width: 186px; height: 186px; border: 3px solid var(--orange); }
    #s02 .venn .ring b { position: absolute; left: 50%; transform: translateX(-50%); text-align: center; font-size: 22px; white-space: nowrap; }
    #s02 .venn .fm b { top: 14px; color: var(--ink); }
    #s02 .venn .fm b small { display: block; margin-top: 2px; color: var(--sage); font: 400 15px ui-monospace, monospace; letter-spacing: 1px; }
    #s02 .venn .llm b { bottom: 20px; color: var(--orange); font-size: 21px; }
    #s02 .venn .venn-note { position: absolute; left: 10px; right: 10px; bottom: 10px; padding: 6px 0; text-align: center; color: var(--sage); font-size: 20px; }
    #s02 .learn { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; margin-top: 26px; }
    #s02 .learn-cell { padding: 22px 22px 24px; min-height: 236px; border: 2px solid var(--ink); background: var(--paper-card); opacity: 0; }
    #s02 .learn-cell .eyebrow { color: var(--orange); font: 700 20px ui-monospace, monospace; letter-spacing: 1px; }
    #s02 .learn-cell strong { display: block; margin-top: 14px; font-size: 30px; }
    #s02 .learn-cell p { margin: 12px 0 0; color: var(--sage); font-size: 24px; line-height: 1.45; }
    #s02 .learn-cell.self { border-color: var(--orange); }
    #s02 .learn-box { position: absolute; inset: -7px -9px; border: 3px solid var(--orange); opacity: 0; pointer-events: none; }

    /* S03 — 三段路径 ＋ 盖章批注 ＋ 国内同理对照 */
    #s03 .path { position: relative; padding: 8px 0 0; }
    #s03 .path-track { position: absolute; left: 6%; right: 6%; top: 108px; height: 3px; background: var(--orange); transform-origin: left center; }
    #s03 .path-nodes { position: relative; display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 18px; }
    #s03 .node { position: relative; z-index: 1; min-height: 214px; padding: 24px 18px 26px; border: 1px solid var(--line); background: var(--paper-card); opacity: 0; }
    #s03 .node .step { color: var(--sage); font: 700 19px ui-monospace, monospace; letter-spacing: 2px; }
    #s03 .node strong { display: block; margin-top: 14px; font-size: 30px; line-height: 1.28; letter-spacing: -.5px; }
    #s03 .node p { margin: 12px 0 0; color: var(--sage); font-size: 22px; line-height: 1.45; }
    #s03 .node.final { border: 2px solid var(--orange); }
    #s03 .stamp { position: absolute; right: -6px; top: -26px; z-index: 2; padding: 10px 18px; border: 4px solid var(--orange); color: var(--orange); background: var(--stamp); font-size: 25px; font-weight: 700; letter-spacing: 2px; opacity: 0; transform: rotate(-6deg); }
    #s03 .same { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 34px; }
    #s03 .same-cell { padding: 22px 26px; min-height: 176px; border-left: 5px solid var(--orange); background: var(--paper-card); opacity: 0; }
    #s03 .same-cell .lbl { color: var(--orange); font-size: 21px; font-weight: 700; letter-spacing: 2px; }
    #s03 .same-cell .body { margin-top: 12px; font-size: 27px; line-height: 1.5; }
    #s03 .same-cell .body em { color: var(--orange); font-style: normal; }

    /* S04+ — 编辑式通用组件（由 build_index.py 生成分镜时使用） */
    .gx .focus { display: flex; flex-direction: column; gap: 18px; }
    .gx-rev { opacity: 0; }
    .gx-banner { padding: 20px 26px; border: 2px solid var(--orange); background: var(--paper-card); font-size: 31px; line-height: 1.45; font-weight: 600; transform-origin: left center; }
    .gx-banner.soft { border: 1px solid var(--line); font-weight: 500; }
    .gx-banner strong, .gx-banner .accent { color: var(--orange); }
    .gx-doc { padding: 26px 30px; box-shadow: 14px 18px 0 var(--shadow); }
    .gx-head { display: flex; justify-content: space-between; align-items: baseline; padding-bottom: 20px; border-bottom: 2px solid var(--ink); font-size: 30px; font-weight: 700; }
    .gx-head small { color: var(--sage); font-size: 20px; font-weight: 400; }
    .gx-row { padding: 15px 4px; border-bottom: 1px solid var(--line-soft); font-size: 29px; line-height: 1.4; }
    .gx-row.hi { color: var(--orange); font-weight: 700; }
    .gx-row .num { color: var(--orange); font: 700 23px ui-monospace, monospace; margin-right: 18px; }
    .gx-grid { display: grid; gap: 16px; }
    .gx-cell { padding: 22px 24px; min-height: 118px; }
    .gx-cell .eyebrow { color: var(--orange); font: 700 20px ui-monospace, monospace; margin-bottom: 12px; }
    .gx-cell strong { display: block; font-size: 32px; margin-bottom: 10px; }
    .gx-cell p { margin: 0; color: var(--sage); font-size: 24px; line-height: 1.45; }
    .gx-tl { display: grid; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); padding: 18px 0; }
    .gx-tl-cell { padding: 6px 16px; border-right: 1px solid var(--line-soft); }
    .gx-tl-cell:last-child { border-right: 0; }
    .gx-tl-cell b { display: block; color: var(--orange); font: 700 28px ui-monospace, monospace; }
    .gx-tl-cell strong { display: block; margin-top: 10px; font-size: 27px; line-height: 1.3; }
    .gx-tl-cell small { display: block; margin-top: 8px; color: var(--sage); font-size: 20px; line-height: 1.4; }
    .gx-list { padding: 4px 0; }
    .gx-li { display: grid; grid-template-columns: 56px 1fr; align-items: center; gap: 14px; padding: 14px 6px; border-bottom: 1px solid var(--line-soft); font-size: 28px; line-height: 1.4; }
    .gx-li i { color: var(--orange); font: 700 26px ui-monospace, monospace; font-style: normal; }
    .gx-compare { display: grid; grid-template-columns: 1fr 76px 1fr; gap: 12px; align-items: center; }
    .gx-cmp-col { padding: 24px; min-height: 186px; }
    .gx-cmp-col .lbl { color: var(--sage); font-size: 21px; letter-spacing: 2px; margin-bottom: 16px; }
    .gx-cmp-col .line { font-size: 28px; line-height: 1.65; }
    .gx-cmp-col .bad { color: var(--sage); }
    .gx-cmp-col .good { color: var(--orange); font-weight: 700; }
    .gx-arrow { height: 3px; background: var(--orange); transform-origin: left center; }
    .gx-chain { display: flex; gap: 10px; padding: 14px 0; }
    .gx-word { flex: 1; padding: 18px 6px; border: 1px solid var(--line); background: var(--paper-card); text-align: center; font-size: 26px; }
    .gx-chain.parallel .gx-word { border-color: var(--orange); }
    .gx-chart { position: relative; height: 380px; }
    .gx-axis-x, .gx-axis-y { position: absolute; background: var(--line); }
    .gx-axis-x { left: 10%; right: 6%; bottom: 12%; height: 2px; }
    .gx-axis-y { left: 10%; top: 8%; bottom: 12%; width: 2px; }
    .gx-dot { position: absolute; padding: 8px 12px; background: var(--paper-card); border: 2px solid var(--ink); font-size: 24px; }
    .gx-dot b { font-size: 27px; }
    .gx-dot small { display: block; color: var(--sage); font: 19px ui-monospace, monospace; }
    .gx-chart-note { position: absolute; right: 22px; top: 18px; padding: 8px 16px; border: 2px solid var(--orange); color: var(--orange); background: var(--paper-card); font-size: 23px; }
    .gx-img { padding: 18px; text-align: center; }
    .gx-img img { max-height: 430px; max-width: 100%; object-fit: contain; }
    .gx-img-cap { margin-top: 12px; color: var(--sage); font-size: 21px; }
    .gx-callout { padding: 16px 22px; border-left: 5px solid var(--orange); background: var(--paper-card); font-size: 26px; line-height: 1.45; transform-origin: left center; }
    .gx-callout strong, .gx-tag strong { color: var(--orange); }
    .gx-tag { position: absolute; right: 0; top: 0; padding: 8px 18px; border: 2px solid var(--orange); color: var(--orange); background: var(--paper-card); font-size: 24px; }
    .gx-note { color: var(--sage); font-size: 24px; line-height: 1.5; }
    .gx-head small, .gx-cell p, .gx-tl-cell small, .gx-dot small,
    .gx-img-cap, .gx-note, .gx-cmp-col .lbl { font-weight: 700; }

    /* ===VIZ_CSS_START=== 图示分镜：内容图元是视觉主体，文字只做标签 */
    .gx .focus.viz-focus { display: block; top: 430px; height: 950px; }
    .gx.viz-scene h1 { font-size: 68px; line-height: 1.2; }
    .gx.viz-scene .deck, .gx.viz-scene .foot-line { display: none; }
    .viz { position: absolute; inset: 0; }
    .viz svg { width: 100%; height: 100%; display: block; overflow: visible; }
    .viz text { font-family: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; }
    .viz [data-vfx] { opacity: 0; }
    /* ===VIZ_CSS_END=== */
  </style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="__TOTAL_DURATION__" data-width="1080" data-height="1920">

<!--SCENES-->

<!--AUDIO-->
</div>
<script>
(() => {
  "use strict";
  /*TIMINGS:BEGIN*/
  /*TIMINGS:END*/

  /*ALIGN:BEGIN*/
  const CLAUSE = {};
  const REVEAL = {};
  /*ALIGN:END*/

  function T(k, i, f) {
    const B = CLAUSE[k], s = SC[k];
    const a = B[i] || 0, b = B[i + 1] !== undefined ? B[i + 1] : B[B.length - 1];
    return s.start + a + (b - a) * (f || 0);
  }
  const tl = gsap.timeline({ paused: true });
  const ease = "power2.out";

  function splitCaptions() {
    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");
    document.querySelectorAll(".captions").forEach(group => {
      const originals = Array.from(group.querySelectorAll(".caption"));
      if (!originals.length) return;
      const style = getComputedStyle(originals[0]);
      ctx.font = style.fontWeight + " " + style.fontSize + " " + style.fontFamily;
      const maxWidth = group.clientWidth - 84;
      originals.forEach((original, oi) => {
        const text = original.textContent.trim().replace(/\s+/g, " ");
        const accentNode = original.querySelector("em");
        const accent = accentNode ? accentNode.textContent : "";
        const tokens = text.match(/[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*|\s+|./gu) || [];
        const chunks = [];
        let current = "";
        tokens.forEach(token => {
          const candidate = current + token;
          if (current && ctx.measureText(candidate).width > maxWidth) {
            if (/^[，。！？；：、）】》」”]$/.test(token)) {
              chunks.push(candidate.trim());
              current = "";
            } else {
              chunks.push(current.trim());
              current = token.trimStart();
            }
          } else {
            current = candidate;
          }
        });
        if (current.trim()) chunks.push(current.trim());
        chunks.forEach(chunk => {
          const node = document.createElement("div");
          node.className = "caption";
          node.dataset.c = oi;
          const accentAt = accent ? chunk.indexOf(accent) : -1;
          if (accentAt >= 0) {
            node.append(document.createTextNode(chunk.slice(0, accentAt)));
            const em = document.createElement("em");
            em.textContent = accent;
            node.append(em, document.createTextNode(chunk.slice(accentAt + accent.length)));
          } else {
            node.textContent = chunk;
          }
          group.insertBefore(node, original);
        });
        original.remove();
      });
    });
  }

  function captions(scene, selector) {
    const key = selector.slice(1, selector.indexOf(" "));
    const B = CLAUSE[key];
    const nodes = Array.from(document.querySelectorAll(selector));
    const groups = [];
    nodes.forEach(n => {
      const c = n.dataset.c === undefined ? groups.length : +n.dataset.c;
      let g = groups.find(x => x.c === c);
      if (!g) { g = { c: c, nodes: [] }; groups.push(g); }
      g.nodes.push(n);
    });
    groups.forEach(g => {
      const a = B ? (B[g.c] || 0) : 0;
      const b = B ? (B[g.c + 1] !== undefined ? B[g.c + 1] : B[B.length - 1]) : scene.audio;
      const w = g.nodes.map(n => n.textContent.replace(/\s/g, "").length + 1);
      const tot = w.reduce((x, y) => x + y, 0) || 1;
      let acc = 0;
      g.nodes.forEach((node, i) => {
        const begin = scene.start + a + (b - a) * acc / tot;
        acc += w[i];
        const end = scene.start + a + (b - a) * acc / tot;
        tl.to(node, { opacity: 1, duration: .14, ease: "power1.out" }, begin);
        tl.to(node, { opacity: 0, duration: .12, ease: "power1.in" }, Math.max(begin + .15, end - .12));
      });
    });
  }

  splitCaptions();

  /* ===VIZ_JS_START===
     内容图示动效：每个图元按 data-step 绑定到句读，语音没到就 opacity:0。
     严格模式：不留淡色骨架、不用 DOM 顺序均分、不跑环境光晕/粒子/旋转/呼吸。
     draw/grow 必须把 opacity 纳入 fromTo —— 隐藏 SVG 上 getTotalLength() 可能返回 0，
     只靠 strokeDashoffset 会让线条从镜首就提前可见。 */
  function injectContentViz() {
    document.querySelectorAll("section.scene").forEach(sc => {
      const key = sc.id, B = CLAUSE[key];
      if (!B) return;
      const endStep = Math.max(B.length - 2, 0);
      sc.querySelectorAll(".viz [data-vfx]").forEach(el => {
        let step = parseInt(el.dataset.step || "0", 10);
        if (!isFinite(step)) step = 0;
        step = Math.max(0, Math.min(step, endStep));
        const ratio = Math.max(0, Math.min(1, parseFloat(el.dataset.ratio || "0")));
        const at = T(key, step, ratio);
        const fx = el.dataset.vfx;
        const span = Math.max(B[step + 1] - B[step], 0.4);
        const dur = Math.min(1.5, Math.max(.45, span * .65));
        gsap.set(el, { opacity: 0 });
        const outStep = parseInt(el.dataset.outStep || "-1", 10);
        if (isFinite(outStep) && outStep > step && outStep <= endStep) {
          tl.to(el, { opacity: 0, duration: .28, ease: "power2.in" }, T(key, outStep, 0));
        }
        if (fx === "field") {
          // 镜首建立当前主体；不得用于提前显示后续状态。
          tl.set(el, { opacity: 1 }, at);
        } else if (fx === "draw" && el.getTotalLength) {
          const L = el.getTotalLength() || 1200;
          gsap.set(el, { strokeDasharray: L, strokeDashoffset: L });
          tl.fromTo(el, { opacity: 0, strokeDashoffset: L },
            { opacity: 1, strokeDashoffset: 0, duration: dur, ease: "power2.inOut" }, at);
        } else if (fx === "grow") {
          const origin = el.style.transformOrigin || "50% 100%";
          gsap.set(el, { scaleY: 0, transformOrigin: origin });
          tl.fromTo(el, { opacity: 0, scaleY: 0 },
            { opacity: 1, scaleY: 1, duration: dur, ease: "power3.out" }, at);
        } else if (fx === "stamp") {
          gsap.set(el, { opacity: 0, scale: 1.5, rotation: -14, transformOrigin: "50% 50%" });
          tl.to(el, { opacity: 1, scale: 1, rotation: -6, duration: .6, ease: "back.out(2)" }, at);
        } else if (fx === "slide") {
          gsap.set(el, { opacity: 0, x: 140 });
          tl.to(el, { opacity: 1, x: 0, duration: .7, ease: "power3.out" }, at);
        } else if (fx === "pop") {
          gsap.set(el, { opacity: 0, scale: 1, transformOrigin: "50% 50%" });
          tl.fromTo(el, { opacity: 0, scale: .7 },
            { opacity: 1, scale: 1, duration: .55, ease: "back.out(1.8)" }, at);
        } else {
          gsap.set(el, { opacity: 0, y: 0 });
          tl.fromTo(el, { opacity: 0, y: 18 },
            { opacity: 1, y: 0, duration: .6, ease: "power2.out" }, at);
        }
      });
    });
  }
  injectContentViz();
  /* ===VIZ_JS_END=== */

  /*SCENE_SCRIPTS:BEGIN*/
  /*SCENE_SCRIPTS:END*/

  // 通用组件镜（S04+）：每个 .gx-rev 点亮到 reveal.json 登记的句读，字幕按句读排程。
  // 未登记锚点的镜退回线性均分（构建时会警告）——那是「语音到 B、画面仍是 A」的根因。
  // section 带 data-reveal-switch 时启用焦点切换：同句读一组亮、上一组淡出；缺省为累加式点亮。
  document.querySelectorAll("section.scene").forEach(sc => {
    const nodes = Array.from(sc.querySelectorAll(".gx-rev"));
    if (!nodes.length) return;
    const key = sc.id;
    const B = CLAUSE[key];
    const span = Math.max(B.length - 1, 1);
    const rev = REVEAL[key];
    const switchMode = sc.hasAttribute("data-reveal-switch");
    const groups = {};
    nodes.forEach((el, i) => {
      const ci = rev ? rev[i]
        : Math.min(Math.floor(i / Math.max(nodes.length, 1) * span), span - 1);
      (groups[ci] || (groups[ci] = [])).push(el);
    });
    const order = Object.keys(groups).map(Number).sort((a, b) => a - b);
    order.forEach((ci, gi) => {
      const at = T(key, ci);
      groups[ci].forEach(el => {
        const fx = el.dataset.fx;
        if (fx === "slide") tl.fromTo(el, { opacity: 0, x: 900, rotation: 2 }, { opacity: 1, x: 0, rotation: 0, duration: .7, ease: "power3.out" }, at);
        else if (fx === "box") tl.fromTo(el, { scaleX: 0 }, { opacity: 1, scaleX: 1, duration: .45, ease }, at);
        else if (fx === "arrow") tl.fromTo(el, { opacity: 1, scaleX: 0 }, { opacity: 1, scaleX: 1, duration: .5, ease }, at);
        else tl.fromTo(el, { opacity: 0, y: 18 }, { opacity: 1, y: 0, duration: .42, ease }, at);
      });
      if (switchMode && gi > 0) {
        groups[order[gi - 1]].forEach(el =>
          tl.to(el, { opacity: 0, duration: .35, ease }, at));
      }
    });
    captions(SC[key], "#" + sc.id + " .caption");
  });

  window.__timelines = window.__timelines || {};
  window.__timelines.main = tl;
  tl.seek(0);
})();
</script>
</body>
</html>