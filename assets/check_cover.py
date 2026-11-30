#!/usr/bin/env python3
"""cover 自检：验证已生成的封面符合 references/cover-spec.md §6。

在 production/ 下由 `npm run check:cover` 调用。cover/ 为空时跳过（封面按需交付）。
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path.cwd()
COVER = ROOT / "cover"
if not COVER.is_dir() or not any(COVER.iterdir()):
    print("[skip] cover/ 为空（封面按需生成），跳过")
    sys.exit(0)

errors = []
PLACEHOLDER = re.compile(r"\{\{[A-Z0-9_]+\}\}")
QUESTION_MARK = re.compile(r"[？?]")
QUESTION_PREFIX = re.compile(
    r"^(?:为什么|为何|什么是|是什么|是否|能否|会不会|要不要|该不该|如何|怎么|怎样|难道|凭什么)"
)
QUESTION_ENDING = re.compile(r"(?:吗|呢)$")
TITLE_LINE_ATTR = "data-cover-title-line"


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def extract_title(root: ET.Element, name: str) -> tuple[str, list[str]]:
    lines: dict[str, list[str]] = {"1": [], "2": []}
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1] != "text":
            continue
        line = el.attrib.get(TITLE_LINE_ATTR)
        if line in lines:
            lines[line].append("".join(el.itertext()))

    title_errors = []
    for line in ("1", "2"):
        if len(lines[line]) != 1:
            title_errors.append(f"{name} 需要且只能有一个 {TITLE_LINE_ATTR}=\"{line}\" 的标题节点")
        elif not normalize(lines[line][0]):
            title_errors.append(f"{name} 的标题第 {line} 行为空")
    if title_errors:
        return "", title_errors
    return normalize(lines["1"][0] + lines["2"][0]), []


svg_titles: dict[str, str] = {}
for name in ("封面v1.svg", "封面v2.svg"):
    p = COVER / name
    if not p.exists():
        errors.append(f"缺少 {name}")
        continue
    try:
        root = ET.parse(p).getroot()
    except ET.ParseError as e:
        errors.append(f"{name} XML 非法: {e}")
        continue
    if root.attrib.get("width") != "1080" or root.attrib.get("height") != "1440":
        errors.append(f"{name} 尺寸不是 1080×1440")
    if root.attrib.get("viewBox") != "0 0 1080 1440":
        errors.append(f"{name} viewBox 不是 0 0 1080 1440")
    svg = p.read_text(encoding="utf-8")
    if PLACEHOLDER.search(svg):
        errors.append(f"{name} 仍有未填的占位符")

    title, title_errors = extract_title(root, name)
    errors.extend(title_errors)
    if title:
        svg_titles[name] = title
        if QUESTION_MARK.search(title):
            errors.append(f"{name} 标题不得包含问号")
        if QUESTION_PREFIX.match(title) or QUESTION_ENDING.search(title):
            errors.append(f"{name} 标题不得使用疑问句式")

if len(svg_titles) == 2 and len(set(svg_titles.values())) > 1:
    errors.append("封面v1.svg 与封面v2.svg 的标题不一致")

title_file = COVER / "标题.txt"
if not title_file.exists():
    errors.append("缺少 标题.txt")
else:
    raw_title = title_file.read_text(encoding="utf-8").strip()
    if len(raw_title.splitlines()) != 1:
        errors.append("标题.txt 必须为单行纯文本")
    title_text = normalize(raw_title)
    if not title_text:
        errors.append("标题.txt 为空")
    else:
        if len(title_text) > 16:
            errors.append(f"标题.txt {len(title_text)} 字，超过 16")
        if QUESTION_MARK.search(title_text):
            errors.append("标题.txt 不得包含问号")
        if QUESTION_PREFIX.match(title_text) or QUESTION_ENDING.search(title_text):
            errors.append("标题.txt 不得使用疑问句式")
        for name, svg_title in svg_titles.items():
            if title_text != svg_title:
                errors.append(f"标题.txt 与 {name} 的标题不一致")

desc = COVER / "描述.txt"
if not desc.exists():
    errors.append("缺少 描述.txt")
else:
    d = desc.read_text(encoding="utf-8")
    if len(d) > 1000:
        errors.append(f"描述.txt {len(d)} 字，超过 1000")
    lines = [l.strip() for l in d.splitlines() if l.strip()]
    if not lines or not lines[-1].startswith("#"):
        errors.append("描述.txt 末行不是 # 话题标签")

if list(COVER.glob("*.png")):
    errors.append("cover/ 下有 PNG（规范只出 SVG）")

if errors:
    print("[FAIL] cover 自检未通过：")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("[ok] cover 自检通过：两版 SVG / 非问句标题 / 三处标题一致 / 描述 / 无 PNG")
