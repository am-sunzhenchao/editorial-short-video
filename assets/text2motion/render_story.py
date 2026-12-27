#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""story_spec.json → 带三层动效的 HTML（纯 JS seek(t)，无外部依赖）。

三层动效（对照参考片帧级诊断）：
  1) 场景切换 大幅/低频
  2) 光晕呼吸+漂移 小幅/高频持续（帧差主体）
  3) 元素错落出现 中幅
四种图型：contrast_converge / scatter_cards / triangle / broken_bridge
"""
import os, json, html, sys
OUT = os.path.dirname(os.path.abspath(__file__))
# spec 路径可用命令行覆盖：python3 render_story.py /path/to/story_spec.json [输出html]
SPEC_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT, "story_spec.json")
HTML_PATH = sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUT, "_story.html")
SPEC = json.load(open(SPEC_PATH, encoding="utf-8"))
W, H = 920, 880
BG = "#0E1526"; PANEL_ALT = "#0C1526"; INK = "#E8EEF8"; MUTE = "#93A6C6"
COLORS = {"red":"#FF4D5E","orange":"#FF6B4A","cyan":"#4DE0D0","blue":"#6FA8FF","purple":"#B98CFF"}
HALOS = ["haloRed","haloOrange","haloHalo","haloPurple"]
HALO_C = {"a":"#FF4D5E","b":"#FF6B4A","c":"#4DE0D0","d":"#B98CFF"}

def esc(s): return html.escape(str(s))
def C(sc): return COLORS.get(sc.get("tone"), "#FF6B4A")

def el(order, cx, cy, inner, extra=""):
    """统一元素容器：data-order 用于错落出现，transform-origin 用中心。"""
    return (f'<g class="el" data-order="{order}" data-cx="{cx}" data-cy="{cy}" '
            f'style="transform-origin:{cx}px {cy}px" {extra}>{inner}</g>')

def card(x, y, w, h, label, color, size=34, fill=PANEL_ALT, sub=None, rot=0):
    cx, cy = x+w/2, y+h/2
    o = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{fill}" '
         f'stroke="{color}" stroke-width="3"/>']
    o.append(f'<text x="{cx}" y="{cy+(8 if sub else 12)}" fill="{INK}" font-size="{size}" '
             f'font-weight="700" text-anchor="middle" font-family="PingFang SC, sans-serif">{esc(label)}</text>')
    if sub:
        o.append(f'<text x="{cx}" y="{cy+46}" fill="{color}" font-size="24" font-weight="600" '
                 f'text-anchor="middle" font-family="PingFang SC, sans-serif">{esc(sub)}</text>')
    return "".join(o), cx, cy

def header(sc):
    c = C(sc)
    return (f'<text x="60" y="92" fill="{c}" font-size="30" font-weight="700" '
            f'font-family="PingFang SC, sans-serif">{esc(sc["title"])}</text>'
            f'<text x="860" y="92" fill="{c}" font-size="88" font-weight="700" '
            f'text-anchor="end" opacity=".18" font-family="PingFang SC, sans-serif">{esc(sc["chapter"])}</text>'
            f'<text x="60" y="140" fill="{MUTE}" font-size="24" font-weight="500" '
            f'font-family="PingFang SC, sans-serif">{esc(sc["lead"])}</text>')

def layout(sc):
    t = sc["layout"]; c = C(sc); o = [header(sc)]
    if t == "contrast_converge":
        L, R = sc["left"], sc["right"]
        lc = COLORS.get(L["tone"], c); rc = COLORS.get(R["tone"], c)
        a,cx,cy = card(50,210,380,200,L["label"],lc,36,sub=L["item"]); o.append(el(0,cx,cy,a))
        a,cx,cy = card(490,210,380,200,R["label"],rc,36,sub=R["item"]); o.append(el(1,cx,cy,a))
        o.append(el(2,460,470,f'<path d="M 300 420 L 430 470 L 300 520 M 620 420 L 490 470 L 620 520" '
                    f'fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round"/>'))
        a,cx,cy = card(210,570,500,120,sc["converge"],c,32); o.append(el(3,cx,cy,a))
        o.append(el(4,460,760,f'<text x="460" y="760" fill="{MUTE}" font-size="26" text-anchor="middle" '
                    f'font-family="PingFang SC, sans-serif">{esc(sc["foot"])}</text>'))
    elif t == "scatter_cards":
        # 卡片宽 400，x 控制在 40..480，保证旋转后不越出 920 画幅
        pos = [(40,180),(300,290),(70,410),(330,530),(90,660)]
        for i,(lab,(x,y)) in enumerate(zip(sc["cards"],pos)):
            rot = -4 if i%2==0 else 3
            cx,cy = x+200, y+58
            a,_,_ = card(x,y,400,116,lab,c,32,rot=rot)
            o.append(el(i,cx,cy,a,f'transform="rotate({rot} {cx} {cy})"'))
        a,cx,cy = card(540,660,300,96,sc["stamp"],c,34,fill="none"); o.append(el(5,cx,cy,a))
    elif t == "triangle":
        ch = sc["chain"]; n=len(ch); gap=W//n
        for i,lab in enumerate(ch):
            x=30+i*gap
            a,cx,cy = card(x,190,gap-16,96,lab,c if i in (0,3) else COLORS["blue"],22)
            o.append(el(i,cx,cy,a))
        tri = sc["triangle"]
        pts=[(460,360),(300,600),(620,600)]
        for i,(lab,(px,py)) in enumerate(zip(tri,pts)):
            a,_,_=card(px-96,py-50,192,100,lab,c if i%2==0 else COLORS["blue"],28)
            o.append(el(4+i,px,py,a))
        o.append(el(7,460,520,f'<path d="M 460 410 L 340 550 L 580 550 Z" fill="none" '
                    f'stroke="{MUTE}" stroke-width="2" opacity=".45"/>'))
        o.append(el(8,460,760,f'<text x="460" y="760" fill="{c}" font-size="28" text-anchor="middle" '
                    f'font-family="PingFang SC, sans-serif">{esc(sc["foot"])}</text>'))
    elif t == "broken_bridge":
        for i,lab in enumerate(sc["left"]):
            a,cx,cy=card(50,220+i*130,300,100,lab,COLORS["orange"],28); o.append(el(i,cx,cy,a))
        for i,lab in enumerate(sc["right"]):
            a,cx,cy=card(570,220+i*130,300,100,lab,c,28); o.append(el(2+i,cx,cy,a))
        o.append(el(4,460,380,f'<path d="M 360 380 L 430 380 M 490 380 L 560 380" '
                    f'fill="none" stroke="{c}" stroke-width="5" stroke-dasharray="10 8"/>'
                    f'<text x="460" y="360" fill="{c}" font-size="40" text-anchor="middle" '
                    f'font-family="PingFang SC, sans-serif">×</text>'))
        o.append(el(5,460,760,f'<text x="460" y="760" fill="{MUTE}" font-size="26" text-anchor="middle" '
                    f'font-family="PingFang SC, sans-serif">{esc(sc["foot"])}</text>'))
    return "".join(o)

scenes = "".join(f'<g class="scene" data-scene="{i}" style="display:none">{layout(sc)}</g>'
                 for i,sc in enumerate(SPEC))
defs = "".join(f'<radialGradient id="halo_{sc["id"]}"><stop offset="0%" stop-color="{HALO_C[sc["id"]]}" '
               f'stop-opacity=".5"/><stop offset="100%" stop-color="{BG}" stop-opacity="0"/></radialGradient>'
               for sc in SPEC)
first = SPEC[0]["id"]
PER = 5.5

html_doc = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:{BG};overflow:hidden}}
#stage{{width:{W}px;height:{H}px;position:relative;overflow:hidden}}
svg{{position:absolute;inset:0}}
</style></head><body><div id="stage">
<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{defs}</defs>
<rect width="{W}" height="{H}" fill="{BG}"/>
<circle id="halo" cx="460" cy="440" r="540" fill="url(#halo_{first})"/>{scenes}</svg></div>
<script>
const PER={PER}, TOTAL=PER*{len(SPEC)};
const scenes=[...document.querySelectorAll('.scene')];
const halo=document.getElementById('halo');
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const easeOut=t=>1-Math.pow(1-t,3);
const fills={{{", ".join(f'"{sc["id"]}":"url(#halo_{sc["id"]})"' for sc in SPEC)}}};
const ids={{{", ".join(f'"{i}":"{sc["id"]}"' for i,sc in enumerate(SPEC))}}};
window.seek=function(t){{
  t=clamp(t,0,TOTAL);
  const idx=clamp(Math.floor(t/PER),0,scenes.length-1), local=t-idx*PER;
  scenes.forEach((sc,i)=>sc.style.display=(i===idx)?'block':'none');   // 场景切换
  halo.setAttribute('fill',fills[ids[idx]]);
  const breath=.40+.42*(.5+.5*Math.sin(t*Math.PI));                    // 光晕呼吸
  halo.setAttribute('opacity',breath.toFixed(3));
  const sc2=1+.13*Math.sin(t*Math.PI);
  const dx=85*Math.sin(t*.33), dy=-55*Math.cos(t*.27);                 // 漂移
  halo.setAttribute('transform',`translate(${{dx.toFixed(1)}} ${{dy.toFixed(1)}}) translate(460 440) scale(${{sc2.toFixed(3)}}) translate(-460 -440)`);
  const elsArr=scenes[idx].querySelectorAll('.el');
  const gap=Math.min(.5, 3.0/Math.max(elsArr.length-1,1));            // 自适应间隔：全部元素3秒内出齐
  elsArr.forEach((el,j)=>{{                                             // 元素错落出现
    const p=clamp((local-.2-j*gap)/.55,0,1), e=easeOut(p);
    const s=(.88+.12*e).toFixed(3), ty=(24*(1-e)).toFixed(1);
    const cx=el.getAttribute('data-cx'), cy=el.getAttribute('data-cy');
    const rotm=el.getAttribute('transform');
    const m=rotm&&rotm.match(/rotate\\(([-\\d.]+)/);
    const rot=m?m[1]:0;
    el.setAttribute('opacity',e.toFixed(3));
    el.setAttribute('transform',`translate(0 ${{ty}}) rotate(${{rot}} ${{cx}} ${{cy}}) translate(${{cx}} ${{cy}}) scale(${{s}}) translate(${{-cx}} ${{-cy}})`);
  }});
}};
window.__ready=true; window.seek(0);
</script></body></html>'''
open(HTML_PATH,"w",encoding="utf-8").write(html_doc)
print("story html:", HTML_PATH, "duration:", PER*len(SPEC),"s")
