#!/usr/bin/env python3
"""主题工具：校验色板、把主题注入 index.base.tpl、解析用户选择。

用法（通常由 build_scenes.py / preview_themes.py / check_theme.py 调用）：
    from theme import load_themes, resolve_theme, apply_theme, THEME_MARK
"""
import json
import os
import re

PROD = os.path.dirname(os.path.abspath(__file__))
THEMES_FILE = os.path.join(PROD, "themes.json")
CHOICE_FILE = os.path.join(PROD, "theme.json")
THEME_MARK = re.compile(r"/\*THEME_VARS:BEGIN\*/[\s\S]*?/\*THEME_VARS:END\*/")
NAME_MARK = "data-theme=\"__THEME__\""
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
REQUIRED = ("--paper", "--paper-card", "--ink", "--orange", "--sage",
            "--line", "--line-soft", "--yellow")
REQUIRED_EXTRA = ("shadow", "stamp", "note", "glow")


def load_themes(path=THEMES_FILE):
    data = json.load(open(path, encoding="utf-8"))
    themes = data.get("themes")
    if not isinstance(themes, dict) or not themes:
        raise ValueError("themes.json 缺少 themes 对象")
    default = data.get("default")
    if default not in themes:
        raise ValueError("themes.json default 不在 themes 中：%s" % default)
    for name, theme in themes.items():
        vars_ = theme.get("vars") or {}
        extra = theme.get("extra") or {}
        miss = [k for k in REQUIRED if k not in vars_]
        miss += ["extra." + k for k in REQUIRED_EXTRA if k not in extra]
        if miss:
            raise ValueError("主题 %s 缺少色板项：%s" % (name, ", ".join(miss)))
        bad = [k for k, v in vars_.items() if k.startswith("--") and not HEX.match(v)]
        if bad:
            raise ValueError("主题 %s 色值必须是 #RRGGBB：%s" % (name, ", ".join(bad)))
        if not theme.get("label"):
            raise ValueError("主题 %s 缺少 label" % name)
    return data


def resolve_theme(explicit=None, prod=PROD, themes_path=THEMES_FILE):
    """选择顺序：命令行 --theme > production/theme.json > themes.json default。"""
    data = load_themes(themes_path)
    themes = data["themes"]
    if explicit:
        name = explicit
    else:
        choice = os.path.join(prod, "theme.json")
        name = None
        if os.path.exists(choice):
            obj = json.load(open(choice, encoding="utf-8"))
            name = obj.get("theme") if isinstance(obj, dict) else None
            if name is None and obj in themes:
                name = obj
        name = name or data["default"]
    if name not in themes:
        raise SystemExit("[error] 未知主题 %s；可选：%s" % (name, ", ".join(themes)))
    return name, themes[name]


def set_theme(name, prod=PROD, themes_path=THEMES_FILE):
    data = load_themes(themes_path)
    if name not in data["themes"]:
        raise SystemExit("[error] 未知主题 %s；可选：%s" % (name, ", ".join(data["themes"])))
    path = os.path.join(prod, "theme.json")
    json.dump({"theme": name}, open(path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return path


def theme_css(theme):
    lines = ["      --theme-label: \"%s\";" % theme["label"]]
    for key in REQUIRED:
        lines.append("      %s: %s;" % (key, theme["vars"][key]))
    for key in REQUIRED_EXTRA:
        lines.append("      --%s: %s;" % (key, theme["extra"][key]))
    return "\n".join(lines)


def apply_theme(tpl, name, theme):
    if not THEME_MARK.search(tpl):
        raise SystemExit("[error] index.base.tpl 缺少 /*THEME_VARS:BEGIN*/…/*THEME_VARS:END*/ 标记")
    if NAME_MARK not in tpl:
        raise SystemExit("[error] index.base.tpl 缺少 data-theme=\"__THEME__\"")
    out = THEME_MARK.sub(lambda _: "/*THEME_VARS:BEGIN*/\n%s\n    /*THEME_VARS:END*/" % theme_css(theme),
                         tpl, count=1)
    out = out.replace(NAME_MARK, 'data-theme="%s"' % name, 1)
    return out
