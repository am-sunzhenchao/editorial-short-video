#!/usr/bin/env python3
"""提取并校验 Markdown 分镜稿；兼容旧 HTML，但新项目默认只写 Markdown。"""
import html
import os
import re


def _clean(value):
    return re.sub(r"\s+", " ", value).strip()


def _md_shots(text):
    section = text.split("<!-- 04 分镜稿 -->", 1)[-1].split("<!-- 05 旁白连读稿 -->", 1)[0]
    blocks = re.split(r"(?m)^###\s+(S\d{2})[｜|\s]+", section)
    shots = []
    for i in range(1, len(blocks), 2):
        sid, body = blocks[i], blocks[i + 1]
        fields = {}
        for key, value in re.findall(
            r"(?m)^-\s+(章节|估时|画面标题|衔接|旁白|分镜内容|动效|素材|可见产物)[：:]\s*(.*?)(?=^\s*-\s+[^：\n]+[：:]|\Z)",
            body, re.S
        ):
            if key in fields:
                raise ValueError("%s 的 %s 字段重复" % (sid, key))
            fields[key] = _clean(value)
        shots.append({"id": sid, **fields})
    return shots


def _html_shots(text):
    """仅为历史项目保留；新分镜不得再生成 HTML。"""
    section = text
    if "<!-- 04 分镜稿 -->" in text:
        section = text.split("<!-- 04 分镜稿 -->", 1)[-1]
    else:
        section = re.split(r'<span class="n">04</span>', text, maxsplit=1)[-1]
    section = section.split("<!-- 05 旁白连读稿 -->", 1)[0]
    section = re.split(r'<span class="n">05</span>', section, maxsplit=1)[0]
    shots = []
    for sid, body in re.findall(r'<article class="shot" id="(s\d+)">(.*?)</article>', section, re.S):
        no = re.search(r'<div class="no">(S\d+)</div>', body).group(1)
        fields = {}
        for key, value in re.findall(r'<div class="k">([^<]+)</div><div class="v(?: hl)?">(.*?)</div>', body, re.S):
            fields[key] = _clean(html.unescape(re.sub(r"<[^>]+>", "", value)))
        shots.append({"id": no, **fields})
    return shots


def extract_story(path=None):
    path = path or os.environ.get("EDITORIAL_STORY", "分镜稿.md")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    shots = _md_shots(text) if path.lower().endswith(".md") else _html_shots(text)
    if not shots:
        raise ValueError("未提取到分镜；Markdown 需保留 04/05 注释标记及 ### S01｜标题 结构")
    ids = [shot["id"] for shot in shots]
    expected = ["S%02d" % n for n in range(1, len(shots) + 1)]
    if ids != expected:
        raise ValueError("镜号必须连续且唯一：期望 %s，实际 %s" % (expected, ids))
    for shot in shots:
        for key in ("旁白", "分镜内容", "动效", "素材"):
            if not shot.get(key):
                raise ValueError("%s 缺少%s" % (shot["id"], key))
    if path.lower().endswith(".md"):
        for shot in shots:
            if not shot.get("衔接"):
                raise ValueError("%s 缺少衔接；必须写明从哪来接、向哪去交" % shot["id"])
    return shots


def validate_story(path=None):
    path = path or os.environ.get("EDITORIAL_STORY", "分镜稿.md")
    shots = extract_story(path)
    errors = []
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if path.lower().endswith(".md"):
        table = text.split("## 03 叙事结构与衔接表", 1)[-1].split("## 04 分镜稿", 1)[0]
        if not all(key in table for key in ("从上一段继承什么", "留给下一段什么", "递进关系")):
            errors.append("§03 必须填写继承物、交给物和递进关系")
        read_section = text.split("<!-- 05 旁白连读稿 -->", 1)[-1].split("## 06", 1)[0]
        read_blocks = re.split(r"(?m)^###\s+(S\d{2})\s*$", read_section)
        reading = {}
        for i in range(1, len(read_blocks), 2):
            reading[read_blocks[i]] = _clean(read_blocks[i + 1])
        if set(reading) != {shot["id"] for shot in shots}:
            errors.append("§05 连读稿镜号与 §04 不一致")
        for shot in shots:
            if shot.get("旁白") != reading.get(shot["id"]):
                errors.append("%s 旁白与连读稿不一致" % shot["id"])
            if re.search(r"待填|TODO|TBD", " ".join(shot.values())):
                errors.append("%s 仍有占位内容" % shot["id"])
    return shots, errors


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="校验分镜稿；默认 Markdown")
    ap.add_argument("path", nargs="?", default=os.environ.get("EDITORIAL_STORY", "分镜稿.md"))
    args = ap.parse_args()
    try:
        shots, errors = validate_story(args.path)
    except Exception as exc:
        raise SystemExit("[error] %s" % exc)
    for error in errors:
        print("[error]", error)
    if errors:
        raise SystemExit(1)
    print("[ok] %d 镜；结构、镜号、旁白同步与衔接校验通过" % len(shots))
