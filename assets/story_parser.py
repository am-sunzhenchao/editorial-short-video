#!/usr/bin/env python3
"""提取并校验 Markdown 分镜稿；兼容旧 HTML，但新项目默认只写 Markdown。"""
import html
import os
import re

# 图示化契约：每镜必须写明「用哪类图 + 空间关系 + 短标签」，
# 而不是写一段「列出几条文字」的 PPT 描述。
VIZ_KINDS = ("流程", "对照", "结构", "数量", "状态",
             "flow", "compare", "structure", "quantity", "state")
PPT_PHRASES = ("文字卡", "整页文档", "整段文字", "段落文字", "大段文字",
               "多列长句", "把旁白抄", "正文堆", "标题+正文+结论")
MOTION_FIELDS = ("动效主体", "起始画面", "状态变化", "连续动作", "动效模式", "镜头收尾")
MOTION_PATTERNS = ("生成漂移", "边界筛选", "汇流压缩", "路径推进", "状态演化",
                   "证据审计", "自定义")


def _cjk(value):
    return len(re.findall(r"[\u4e00-\u9fff]", value))


def _visual_errors(sid, value):
    errs = []
    parts = [p.strip() for p in value.split("|")]
    if len(parts) < 3:
        errs.append("%s 视觉字段格式不对：应为「图示类型 | 空间关系 | 短标签」三段，用 | 分隔" % sid)
        return errs
    if not any(k in parts[0] for k in VIZ_KINDS):
        errs.append("%s 视觉字段首段必须是流程/对照/结构/数量/状态之一，实际：%s"
                    % (sid, parts[0]))
    if re.search(r"[。！？；]", value):
        errs.append("%s 视觉字段不能出现完整句标点；解释交给旁白与字幕" % sid)
    for phrase in PPT_PHRASES:
        if phrase in value:
            errs.append("%s 视觉字段含 PPT 化描述「%s」，改为图示组件" % (sid, phrase))
            break
    for p in parts:
        if _cjk(p) > 14:
            errs.append("%s 视觉字段某段过长（%d 字）：%s；只写短标签与空间关系"
                        % (sid, _cjk(p), p[:20]))
            break
    return errs


def _motion_errors(sid, shot):
    """新项目必须通过镜头级动效契约；旧工程显式设 env 才允许审计。"""
    if os.environ.get("EDITORIAL_LEGACY_MOTION") == "1":
        return []
    errs = []
    for key in MOTION_FIELDS:
        if not shot.get(key):
            errs.append("%s 缺少「%s」；先写镜头级动效契约，禁止直接套 pop/rise 模板"
                        % (sid, key))
    if errs:
        return errs
    subject = shot.get("动效主体", "")
    if subject in ("各个元素", "所有元素", "元素", "画面", "卡片") or "依次" in subject:
        errs.append("%s 动效主体不明确：必须指定一个持续存在并变化的对象" % sid)
    state = shot.get("状态变化", "")
    has_transition = bool(re.search(r"→|->|变成|变为|切换|转为|从.+到.+(?:，|$)", state))
    if not has_transition:
        errs.append("%s 状态变化未写出前后差异；使用「A→B」或明确的状态切换描述" % sid)
    action = shot.get("连续动作", "")
    if not re.search(r"扫描|流入|汇入|生长|穿行|推进|漂移|切换|改写|拦截|标记|抽取|变形|翻转|接力|回灌|连续", action):
        errs.append("%s 连续动作缺少过程性动词；不能只写出现、弹出或依次入场" % sid)
    if shot.get("动效模式") not in MOTION_PATTERNS:
        errs.append("%s 动效模式必须是 %s 之一" % (sid, "/".join(MOTION_PATTERNS)))
    if re.search(r"^(?:依次|分别)?\s*(?:pop|rise|draw|slide|淡入|飘入|弹出)(?:\s*[、,，/]|\s*$)", shot.get("动效", "")):
        errs.append("%s 动效仍是组件入场清单；补充连续动作与状态变化" % sid)
    return errs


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
            r"(?m)^-\s+(章节|估时|画面标题|衔接|旁白|视觉|分镜内容|动效|动效主体|起始画面|状态变化|连续动作|动效模式|镜头收尾|素材|可见产物)[：:]\s*(.*?)(?=^\s*-\s+[^：\n]+[：:]|\Z)",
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
            if not shot.get("视觉"):
                raise ValueError("%s 缺少视觉；必须写明「图示类型 | 空间关系 | 短标签」，"
                                 "缺了就会退回文字卡 PPT" % shot["id"])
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
            errors.extend(_visual_errors(shot["id"], shot.get("视觉", "")))
            errors.extend(_motion_errors(shot["id"], shot))
            desc = shot.get("分镜内容", "")
            for phrase in PPT_PHRASES:
                if phrase in desc:
                    errors.append("%s 分镜内容含 PPT 化描述「%s」，改为图/表/流程/状态"
                                  % (shot["id"], phrase))
                    break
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
    mode = "历史工程审计模式（未强制动效契约）" if os.environ.get("EDITORIAL_LEGACY_MOTION") == "1" else "动效契约已校验"
    print("[ok] %d 镜；结构、镜号、旁白同步、衔接、图示化与%s通过" % (len(shots), mode))
