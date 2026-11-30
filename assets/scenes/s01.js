//  S01 — 场景 chip 随「从咨询问题…到画图…」两句逐个点亮 → 三张提问卡随三个问题翻入 → 章号跟随 → 收尾句落 foot
  document.querySelectorAll("#s01 .ask-chip").forEach((chip, i) => {
    tl.to(chip, { opacity: 1, duration: .3, ease }, T("s01", i < 2 ? 1 : 2, i < 2 ? i * .45 : (i - 2) * .3));
  });
  document.querySelectorAll("#s01 .ask").forEach((card, i) => {
    tl.fromTo(card, { opacity: 0, x: 120 }, { opacity: 1, x: 0, duration: .55, ease: "power3.out" }, T("s01", 6 + i));
  });
  document.querySelectorAll("#s01 .ask .mark").forEach((mark, i) => {
    tl.fromTo(mark, { scaleX: 0 }, { opacity: 1, scaleX: 1, duration: .4, ease }, T("s01", 6 + i, .5));
  });
  tl.to("#s01 .foot-line", { opacity: 1, duration: .45, ease }, T("s01", 9));
  captions(S01, "#s01 .caption");