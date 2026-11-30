//  S02 — 文档卡随「第一组最容易混淆的」翻入 → 三行随三个特征 → 同心两圈随「FM ⊃ LLM」句 → 三格类比随监督/无监督/自监督三段 → 自监督格框选落在末句
  tl.fromTo("#s02 .fm-doc", { x: 1080, opacity: 0, rotation: 2 }, { x: 0, opacity: 1, rotation: 0, duration: .8, ease: "power3.out" }, T("s02", 0, .3));
  document.querySelectorAll("#s02 .fm-row").forEach((row, i) => {
    tl.to(row, { opacity: 1, duration: .4, ease }, T("s02", 4 + i * 2));
  });
  tl.fromTo("#s02 .ring.fm", { opacity: 0, scale: .82 }, { opacity: 1, scale: 1, duration: .55, ease }, T("s02", 1));
  tl.fromTo("#s02 .ring.llm", { opacity: 0, scale: .7 }, { opacity: 1, scale: 1, duration: .5, ease }, T("s02", 1, .55));
  tl.fromTo("#s02 .venn-note", { opacity: 0 }, { opacity: 1, duration: .4, ease }, T("s02", 9, .5));
  document.querySelectorAll("#s02 .learn-cell").forEach((cell, i) => {
    tl.to(cell, { opacity: 1, duration: .45, ease }, T("s02", [14, 16, 20][i]));
  });
  tl.fromTo("#s02 .learn-box", { scaleX: 0 }, { opacity: 1, scaleX: 1, duration: .45, ease }, T("s02", 22, .3));
  tl.to("#s02 .foot-line", { opacity: 1, duration: .45, ease }, T("s02", 22, .5));
  captions(S02, "#s02 .caption");