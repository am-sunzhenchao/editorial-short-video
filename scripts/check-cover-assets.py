#!/usr/bin/env python3
"""封面资产护栏：确保 skill 的封面部分只有「方法 + 约束」，没有成品内容。

检查 6 件事：
  1. assets/封面v1.svg / 封面v2.svg 的每个文本片段都必须是 {{...}} 占位符
  2. 两版骨架都有可提取的非问句标题行，且不再使用旧的问句占位符
  3. assets/标题.txt / 描述.txt 只能是占位符行与 （说明） 行
  4. references/cover-spec.md 与 title-strategy.md 包含新生成规程、描述策略，且不含旧问句规则
  5. assets/check_cover.py 已接入非问句、长度与三处标题一致性校验
  6. scripts/init-project.sh 不把任何封面文件预置进 cover/

用法：python3 scripts/check-cover-assets.py
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ASSETS = SKILL / "assets"
SPEC = SKILL / "references" / "cover-spec.md"
TITLE_STRATEGY = SKILL / "references" / "title-strategy.md"
CHECKER = ASSETS / "check_cover.py"
INIT = SKILL / "scripts" / "init-project.sh"
PLACEHOLDER = re.compile(r"^\{\{[A-Z0-9_]+\}\}$")
TITLE_PLACEHOLDERS = (
    "{{TITLE_LINE1}}",
    "{{TITLE_LINE2_A}}",
    "{{TITLE_EM}}",
    "{{TITLE_LINE2_B}}",
)

errors = []

# 1) 骨架 SVG：所有文本片段必须是 {{...}} 占位符
for name in ("封面v1.svg", "封面v2.svg"):
    p = ASSETS / name
    if not p.exists():
        errors.append(f"[骨架] 缺少 {name}")
        continue
    try:
        root = ET.parse(p).getroot()
    except ET.ParseError as e:
        errors.append(f"[骨架] {name} XML 非法: {e}")
        continue
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag not in ("text", "tspan"):
            continue
        for frag in (el.text, el.tail):
            s = (frag or "").strip()
            if s and not PLACEHOLDER.match(s):
                errors.append(f"[骨架] {name} 出现成品文案 {s!r}（文本必须全部是占位符）")

    # 2) 标题行必须可被 check_cover.py 提取，且只能使用新占位符
    title_lines = [
        el.attrib.get("data-cover-title-line")
        for el in root.iter()
        if el.tag.rsplit("}", 1)[-1] == "text"
    ]
    if sorted(line for line in title_lines if line) != ["1", "2"]:
        errors.append(f"[骨架] {name} 必须各有一个 data-cover-title-line=\"1\" / \"2\" 的标题节点")
    raw = p.read_text(encoding="utf-8")
    for need in TITLE_PLACEHOLDERS:
        if need not in raw:
            errors.append(f"[骨架] {name} 缺少标题占位符 {need}")
    if "{{Q_" in raw:
        errors.append(f"[骨架] {name} 仍使用旧的问句标题占位符 {{Q_...}}")

# 3) 纯内容文件的格式说明：只能有占位符行与 （说明） 行
for name in ("标题.txt", "描述.txt"):
    p = ASSETS / name
    if not p.exists():
        errors.append(f"[格式说明] 缺少 {name}")
        continue
    lines = [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not any(PLACEHOLDER.match(l) for l in lines):
        errors.append(f"[格式说明] {name} 没有占位符，疑似混入成品内容")
    for l in lines:
        if not PLACEHOLDER.match(l) and not l.startswith("（"):
            errors.append(f"[格式说明] {name} 出现非说明/非占位符行: {l!r}")

title_format = ASSETS / "标题.txt"
if title_format.exists():
    title_raw = title_format.read_text(encoding="utf-8")
    if "{{TITLE_STATEMENT}}" not in title_raw:
        errors.append("[格式说明] 标题.txt 缺少 {{TITLE_STATEMENT}}")
    if "{{TITLE_QUESTION}}" in title_raw:
        errors.append("[格式说明] 标题.txt 仍使用 {{TITLE_QUESTION}}")

desc_format = ASSETS / "描述.txt"
if desc_format.exists():
    desc_raw = desc_format.read_text(encoding="utf-8")
    for need in ("{{DESC_HOOK}}", "{{CORE_CONCEPTS}}", "{{METHODS_AND_FIT}}", "{{HASHTAGS}}"):
        if need not in desc_raw:
            errors.append(f"[格式说明] 描述.txt 缺少 {need}")
    if "信息型摘要" not in desc_raw:
        errors.append("[格式说明] 描述.txt 未要求信息型摘要")

# 4) 规范与标题方法：不得含旧问句规则；必须含新生成规程
if SPEC.exists():
    spec = SPEC.read_text(encoding="utf-8")
    for bad in (
        "参考实现",
        "复制后只换文案",
        "1950s",
        "CURATED READING",
        "四次换思路",
        "GAI 简史",
        "必须是问句",
        "问句结尾",
        "标题写成陈述句",
        "输入只读本项目",
    ):
        if bad in spec:
            errors.append(f"[规范] 出现旧规则/历史内容标记 {bad!r}")
    for need in (
        "生成规程",
        "scenes/s01.html",
        "内容清单",
        "占位符",
        "title-strategy.md",
        "非问句",
        "不自动读取",
        "source.txt",
        "描述生成策略",
        "核心概念",
        "适用条件",
    ):
        if need not in spec:
            errors.append(f"[规范] 缺少生成规程要素 {need!r}")
else:
    errors.append("[规范] 缺少 references/cover-spec.md")

if TITLE_STRATEGY.exists():
    strategy = TITLE_STRATEGY.read_text(encoding="utf-8")
    for need in ("共鸣型", "悬念型", "争议型", "反常识型", "非问句", "评分", "反馈"):
        if need not in strategy:
            errors.append(f"[标题策略] 缺少要素 {need!r}")
else:
    errors.append("[标题策略] 缺少 references/title-strategy.md")

# 5) 校验器必须实现新规则，不能保留旧问句判断
if CHECKER.exists():
    checker = CHECKER.read_text(encoding="utf-8")
    for bad in ("没有问句大标题", "不是问句结尾"):
        if bad in checker:
            errors.append(f"[校验器] 仍保留旧判断 {bad!r}")
    for need in ("data-cover-title-line", "QUESTION_MARK", "标题.txt 与", "viewBox", "必须为单行纯文本"):
        if need not in checker:
            errors.append(f"[校验器] 缺少新校验 {need!r}")
else:
    errors.append("[校验器] 缺少 assets/check_cover.py")

# 6) 初始化：不得把封面文件复制进 cover/
if INIT.exists():
    init = INIT.read_text(encoding="utf-8")
    for i, line in enumerate(init.splitlines(), 1):
        if "cp " in line and "cover/" in line:
            errors.append(f"[初始化] 第 {i} 行仍在预置封面内容: {line.strip()!r}")
    if '"$DEST/production"/cover' not in init:
        errors.append("[初始化] 未创建空的 cover/ 目录")
else:
    errors.append("[初始化] 缺少 scripts/init-project.sh")

if errors:
    print("[FAIL] 封面资产护栏未通过：")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("[ok] 封面资产护栏通过：骨架纯净 / 四类标题方法 / 非问句校验 / 初始化不预置内容")
