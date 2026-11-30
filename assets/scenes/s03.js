//  S03 — 基座节点随首句点亮 → 路径线随「再用对话数据…强化学习」展开 → 调整节点随该句 → 服务节点随「微调出更适合对话的版本」 → 印章随「名字的由来」 → 两格随国内同理两句
  document.querySelectorAll("#s03 .node").forEach((node, i) => {
    tl.to(node, { opacity: 1, duration: .42, ease }, T("s03", i));
  });
  tl.fromTo("#s03 .path-track", { scaleX: 0 }, { scaleX: 1, duration: 1.1, ease }, T("s03", 1));
  tl.fromTo("#s03 .stamp", { opacity: 0, scale: 1.3, rotation: -6 }, { opacity: 1, scale: 1, rotation: -6, duration: .34, ease: "power3.out" }, T("s03", 3));
  document.querySelectorAll("#s03 .same-cell").forEach((cell, i) => {
    tl.to(cell, { opacity: 1, duration: .45, ease }, T("s03", 4 + i));
  });
  tl.to("#s03 .foot-line", { opacity: 1, duration: .45, ease }, T("s03", 3, .5));
  captions(S03, "#s03 .caption");