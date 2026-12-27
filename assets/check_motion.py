#!/usr/bin/env python3
"""连续动效静态门禁：首句画面、状态变化、过程动作、退出接续、重复签名。

只检查可执行结构，不替代阶段 4B 的用户 review。默认不截图、不启动浏览器。
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

PATTERNS = {"生成漂移", "边界筛选", "汇流压缩", "路径推进", "状态演化", "证据审计", "自定义"}
ENTRANCE_VFX = {"pop", "rise", "slide", "stamp", "draw"}
PROCESS_VFX = {"field", "drift", "scan", "travel", "morph", "swap", "intercept",
               "feedback", "erase", "grow"}
PROCESS_WORDS = re.compile(r"扫描|流入|汇入|生长|穿行|推进|漂移|切换|改写|拦截|标记|"
                          r"抽取|变形|翻转|接力|回灌|连续|strokeDashoffset|"
                          r"requestAnimationFrame")
MOTION_PROPS = re.compile(r"\b(?:x|y|scale|scaleX|scaleY|rotation|strokeDashoffset|attr)\s*:")


def attrs(tag):
    return {m.group(1): m.group(3) for m in re.finditer(
            r'([\w-]+)\s*=\s*(["\'])(.*?)\2', tag)}


def sections(text):
    return [(attrs(m.group(1)), m.group(2)) for m in re.finditer(
        r'(?ms)<section\b([^>]*)>(.*?)</section>', text)]


def focus(body):
    m = re.search(r'(?ms)<div class="focus[^"]*">(.*?)(?=<div class="captions">)', body)
    return m.group(1) if m else body


def vfx_nodes(fragment):
    rows = []
    for tag in re.findall(r'<[^>]*\bdata-vfx\b[^>]*>', fragment):
        a = attrs(tag)
        if "data-step" not in a:
            continue
        try:
            step = int(a["data-step"])
        except ValueError:
            continue
        rows.append({"step": step, "vfx": a.get("data-vfx", ""), "attrs": a})
    return rows


def load_scenes(prod):
    index = prod / "index.html"
    if index.exists():
        text = index.read_text(encoding="utf-8")
        found = sections(text)
        if found:
            return found, "index.html"
    found = []
    for path in sorted((prod / "scenes").glob("s??.html")):
        for a, body in sections(path.read_text(encoding="utf-8")):
            found.append((a, body))
    return found, "scenes/s??.html"


def scene_script(prod, sid, index_text):
    path = prod / "scenes" / (sid.lower() + ".js")
    script = path.read_text(encoding="utf-8") if path.exists() else ""
    # 自定义场景脚本常内嵌在 index.html；只读取该镜声明之后的脚本片段。
    marker = re.search(r'data-scene-script\s*=\s*["\']%s["\']' % re.escape(sid), index_text)
    if marker:
        tail = index_text[marker.end():]
        m = re.search(r'(?s)<script[^>]*>(.*?)</script>', tail)
        if m:
            script += "\n" + m.group(1)
    return script


def check_one(prod, a, body, sid, index_text):
    errors = []
    warnings = []
    pattern = a.get("data-motion-pattern", "")
    subject = a.get("data-motion-subject", "")
    try:
        changes = int(a.get("data-motion-state-change", "0"))
    except ValueError:
        changes = 0
    continuous = a.get("data-motion-continuous") == "true"
    handoff = a.get("data-motion-handoff", "")

    if pattern not in PATTERNS:
        errors.append("动效模式缺失或非法")
    if not subject or subject in {"各个元素", "所有元素", "元素", "画面", "卡片"}:
        errors.append("动效主体不明确")
    if changes < 1:
        errors.append("未声明真实状态变化")
    if not continuous:
        errors.append("未声明连续动作")
    if not handoff:
        errors.append("缺少镜头收尾/交给物")

    frag = focus(body)
    nodes = vfx_nodes(frag)
    if not nodes:
        errors.append("主视觉没有句读绑定图元")
    opening = [n for n in nodes if n["step"] == 0]
    if not opening:
        errors.append("首句空白：第 0 句没有图元")
    elif not any(n["vfx"] == "field" or n["attrs"].get("data-opening") == "visible"
                 for n in opening):
        errors.append("首句主体未用 field/data-opening 在镜首落位")

    script = scene_script(prod, sid, index_text)
    has_process_vfx = any(n["vfx"] in PROCESS_VFX for n in nodes)
    has_process_script = bool(PROCESS_WORDS.search(script) and MOTION_PROPS.search(script))
    if not has_process_vfx and not has_process_script:
        if nodes and all(n["vfx"] in ENTRANCE_VFX for n in nodes):
            errors.append("纯入场动效：只有 pop/rise/slide/stamp/draw")
        else:
            errors.append("缺少可验证的过程动作")

    outs = [n for n in nodes if "out-step" in n["attrs"]]
    if outs and not handoff:
        errors.append("存在退出但没有接续状态")

    # 动画签名忽略主体文字，只保留句读与动作类型；连续相同且较长即模板化。
    signature = tuple((n["step"], n["vfx"]) for n in nodes)
    if len(nodes) >= 8 and len(set(signature)) <= 2:
        warnings.append("动画签名高度重复，疑似组件依次入场")
    return errors, warnings, signature, len(nodes)


def main():
    ap = argparse.ArgumentParser(description="检查镜头级连续动效；默认不截图")
    ap.add_argument("--prod", default=str(Path(__file__).resolve().parent),
                    help="production 目录；默认脚本所在目录")
    ap.add_argument("--legacy", action="store_true",
                    help="历史工程审计模式：问题只警告，不阻断")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()
    prod = Path(args.prod).resolve()
    if not prod.exists():
        raise SystemExit("[error] production 目录不存在：%s" % prod)
    scenes, source = load_scenes(prod)
    if not scenes:
        raise SystemExit("[error] 未找到 scene 分片或 index.html")
    index_text = (prod / "index.html").read_text(encoding="utf-8") if (prod / "index.html").exists() else ""
    results = []
    all_errors = []
    all_warnings = []
    prev_sig = None
    prev_id = None
    for a, body in scenes:
        sid = a.get("id", "s??").upper()
        errors, warnings, signature, count = check_one(prod, a, body, sid, index_text)
        if prev_sig is not None and signature == prev_sig and count >= 8:
            errors.append("与 %s 连续使用相同动画签名" % prev_id)
        prev_sig, prev_id = signature, sid
        results.append({"id": sid, "errors": errors, "warnings": warnings,
                        "anchors": count, "pattern": a.get("data-motion-pattern", "")})
        all_errors.extend("%s %s" % (sid, e) for e in errors)
        all_warnings.extend("%s %s" % (sid, w) for w in warnings)
    if args.json:
        print(json.dumps({"source": source, "scenes": results,
                          "errors": all_errors, "warnings": all_warnings},
                         ensure_ascii=False, indent=2))
    else:
        print("source=%s scenes=%d" % (source, len(results)))
        for row in results:
            status = "FAIL" if row["errors"] else ("WARN" if row["warnings"] else "PASS")
            print("%s %-4s anchors=%-3d pattern=%s" %
                  (row["id"], status, row["anchors"], row["pattern"] or "-"))
            for msg in row["errors"]:
                print("  [error] %s" % msg)
            for msg in row["warnings"]:
                print("  [warn] %s" % msg)
        print("[summary] 首句空白=%d 纯入场/缺过程动作=%d 错误=%d 警告=%d" %
              (sum("首句空白" in e for e in all_errors),
               sum(("纯入场" in e or "过程动作" in e) for e in all_errors),
               len(all_errors), len(all_warnings)))
    if all_errors and not args.legacy:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
