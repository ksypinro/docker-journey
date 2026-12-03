"""Shared drawing and slide helpers for the hand-built decks.

Fonts, page styles and the slide engine come from 'Containers Deep Dive.html'.
"""
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
SRC = (HERE / "Containers Deep Dive.html").read_text()

NAVY, PAPER, TEAL, MINT, PANEL = "#10222b", "#f5f3ee", "#17766a", "#cde6df", "#e6ece8"
PEACH, ORANGE, BROWN, GREY, SLATE = "#f6dcc0", "#e8a45c", "#c9701d", "#c9d0cd", "#44545c"
BODY, AQUA, MIST, DEEP = "#2c3d45", "#7fd3be", "#bfd8d5", "#173039"
MONO = "'JetBrains Mono','Courier New',ui-monospace,Menlo,Consolas,monospace"
SANS = "'IBM Plex Sans',Arial,ui-sans-serif,system-ui,sans-serif"
e = html.escape


def div(x, y, w, body, size=32, font=SANS, color=BODY, weight=400, extra=""):
    return (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;font-family:{font};'
            f'font-size:{size}px;line-height:1.4;color:{color};font-weight:{weight};{extra}">{body}</div>')


def rich(s):
    """`code` and *bold* inside plain text."""
    s = e(s, quote=False)
    s = re.sub(r"`([^`]+)`", rf'<span style="font-family:{MONO};font-size:.88em;color:inherit;white-space:nowrap">\1</span>', s)
    return re.sub(r"\*([^*]+)\*", r'<b style="font-weight:600">\1</b>', s)


def svg(x, y, *shapes):
    return (f'<svg width="1920" height="1080" viewBox="0 0 1920 1080" style="position:absolute;left:0;top:0;'
            f'pointer-events:none"><g transform="translate({x} {y})">{"".join(shapes)}</g></svg>')


def text(x, y, s, fill=NAVY, weight=400, size=24, anchor="middle"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-family="{MONO}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{e(s)}</text>')


def rect(x, y, w, h, fill=MINT, stroke="none", dash=False, r=12, sw=2):
    d = ' stroke-dasharray="7 6"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'


def box(x, y, w, h, title, sub=None, fill=MINT, color=NAVY, stroke="none", dash=False, r=12, bold=True):
    lines = [title] + ([sub] if isinstance(sub, str) else list(sub or []))
    for ln in lines:
        assert len(ln) * 14.4 <= w - 12, f"text too wide for box {w}: {ln}"
    top = y + h / 2 - (len(lines) - 1) * 17 + 8
    out = rect(x, y, w, h, fill, stroke, dash, r)
    for i, ln in enumerate(lines):
        c = color if i == 0 else (MIST if color == PAPER else SLATE)
        out += text(x + w / 2, top + i * 34, ln, c, 600 if i == 0 and bold else 400)
    return out


def arrow(x1, y1, x2, y2, label=None, color=SLATE, dash=False, dy=-14, dx=0, anchor="middle"):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - 16 * math.cos(a), y2 - 16 * math.sin(a)
    px, py = 9 * math.sin(a), -9 * math.cos(a)
    d = ' stroke-dasharray="7 6"' if dash else ""
    out = f'<line x1="{x1}" y1="{y1}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{color}" stroke-width="3"{d}/>'
    out += f'<polygon points="{x2},{y2} {bx+px:.1f},{by+py:.1f} {bx-px:.1f},{by-py:.1f}" fill="{color}"/>'
    if label:
        out += text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, label, color, anchor=anchor)
    return out


def num(x, y, n, fill=TEAL):
    return f'<circle cx="{x}" cy="{y}" r="24" fill="{fill}"/>' + text(x, y + 8, str(n), PAPER, 600)


SLIDES = []


def slide(label, notes, base, steps=(), dark=False):
    SLIDES.append(dict(label=label, notes=notes, frames=[base, *steps], bg=NAVY if dark else PAPER))


def head(eyebrow, title, dark=False, demo=False):
    c = AQUA if dark else ("#a85a12" if demo else TEAL)
    return (div(128, 112, 1664, e(eyebrow), 24, MONO, c, 600, "letter-spacing:2px;line-height:1.2")
            + f'<h2 style="position:absolute;left:128px;top:148px;width:1664px;margin:0;font:600 60px/1.1 {SANS};'
              f'color:{PAPER if dark else NAVY}">{e(title)}</h2>')


def panel(x, y, w, h, fill=PANEL):
    return f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:24px;background:{fill}"></div>'


def split(label, eyebrow, title, notes, pairs, caption=None, base_shapes=()):
    """Bullets on the left, diagram on the right; each click adds one of each."""
    px, py = 1010, 256
    frames = []
    for i, (bullet, shapes) in enumerate(pairs):
        b = ""
        if bullet:
            y = 268 + i * 156
            b = (f'<div style="position:absolute;left:132px;top:{y+17}px;width:12px;height:12px;border-radius:50%;background:{TEAL}"></div>'
                 + div(168, y, 780, rich(bullet), 34))
        frames.append(b + svg(px, py, *shapes))
    base = head(eyebrow, title) + panel(px, py, 782, 660) + svg(px, py, *base_shapes) + frames[0]
    if caption:
        frames.append(div(px, py + 604, 782, e(caption), 24, MONO, SLATE, 400, "text-align:center"))
    slide(label, notes, base, frames[1:])


def wide(label, eyebrow, title, notes, groups, caption, h=600):
    """Full-width diagram, then one plain sentence underneath."""
    px, py = 128, 256
    base = head(eyebrow, title) + panel(px, py, 1664, h) + svg(px, py, *groups[0])
    cap = div(128, py + h + 28, 1664, rich(caption), 34, SANS, NAVY, 600)
    steps = [svg(px, py, *g) for g in groups[1:]] + [cap]
    slide(label, notes, base, steps)


def rows(label, eyebrow, title, notes, items, cols, foot=None, demo=False, shown=1):
    """Dark code panel. Each click adds one row: what you type, what happens."""
    px, py, w = 128, 244, 1664
    n, rh, hh = len(items), 122, 64
    h = hh + n * rh + 16
    base = head(eyebrow, title, demo=demo) + panel(px, py, w, h, NAVY)
    base += div(px + 112, py + 20, 800, cols[0], 24, MONO, AQUA, 600, "letter-spacing:2px;line-height:1.2")
    base += div(px + 990, py + 20, 640, cols[1], 24, MONO, AQUA, 600, "letter-spacing:2px;line-height:1.2")
    frames = []
    for i, (code, says, out) in enumerate(items):
        y = py + hh + i * rh
        for ln in code.split("\n"):
            assert len(ln) * 16.8 <= 870, ln
        mid = f"display:flex;flex-direction:column;justify-content:center;height:{rh}px;line-height:1.35"
        f = f'<div style="position:absolute;left:{px+24}px;top:{y}px;width:{w-48}px;height:2px;background:{DEEP}"></div>'
        f += svg(0, 0, num(px + 64, y + rh / 2, i + 1, BROWN if demo else TEAL))
        f += div(px + 112, y, 870, e(code).replace("\n", "<br>"), 28, MONO, PAPER, 400, "white-space:pre;" + mid)
        right = f'<span style="color:{PAPER}">{rich(says)}</span>' if says else ""
        if out:
            right += f'<span style="font-family:{MONO};font-size:24px;color:{AQUA};white-space:pre">{e(out)}</span>'
        f += div(px + 990, y, 650, right, 28, SANS, PAPER, 400, mid)
        frames.append(f)
    if foot:
        fy = py + h + 24
        frames.append(f'<div style="position:absolute;left:128px;top:{fy}px;width:{w}px;box-sizing:border-box;padding:16px 28px;'
                      f'border-radius:16px;background:{PEACH};font:400 28px/1.35 {SANS};color:{NAVY}">{rich(foot)}</div>')
    slide(label, notes, base + "".join(frames[:shown]), frames[shown:])


def cards(y, items, w, gap, h):
    out = []
    for i, (k, t, d) in enumerate(items):
        col = i % max(1, int((1664 + gap) // (w + gap)))
        row = i // max(1, int((1664 + gap) // (w + gap)))
        x, yy = 128 + col * (w + gap), y + row * (h + gap)
        out.append(f'<div style="position:absolute;left:{x}px;top:{yy}px;width:{w}px;height:{h}px;box-sizing:border-box;'
                   f'padding:36px 36px;border-radius:24px;border-top:6px solid {AQUA};background:{DEEP};font-family:{SANS}">'
                   f'<div style="font:600 34px/1.2 {MONO};color:{AQUA}">{e(k)}</div>'
                   f'<div style="font-size:34px;line-height:1.3;color:{PAPER};margin-top:16px">{rich(t)}</div>'
                   f'<div style="font-size:28px;line-height:1.4;color:{MIST};margin-top:14px">{rich(d)}</div></div>')
    return out



PRESENTER = r"""<script>(function(){
var w=null,t0=0,sl=document.querySelectorAll(".deck-slide");
function cur(){return Math.max(0,(parseInt(location.hash.slice(1),10)||1)-1)}
function el(d,t,s,x){var n=d.createElement(t);n.style.cssText=s;n.textContent=x;return n}
function draw(){if(!w||w.closed)return;var d=w.document,i=cur(),b=d.body;b.textContent="";
var m=Math.floor((Date.now()-t0)/1000),left=sl[i].querySelectorAll("[data-build-hidden]").length;
b.appendChild(el(d,"div","color:#7fd3be;font:600 18px ui-monospace,Menlo,monospace","SLIDE "+(i+1)+" / "+sl.length+"   ·   "+Math.floor(m/60)+":"+("0"+m%60).slice(-2)+"   ·   "+(left?left+" clicks left":"slide complete")));
b.appendChild(el(d,"h1","font:600 34px sans-serif;margin:14px 0 22px",sl[i].dataset.label));
sl[i].dataset.speakerNotes.split(/(?=\b(?:SAY|DO|WHY|NEXT|IMPORTANT|IF [A-Z ]+|OPTIONAL [A-Z]+|BEFORE YOU START|AFTER THE TALK)[^.:]{0,30}: )/).forEach(function(p){if(p.trim())b.appendChild(el(d,"p","margin:0 0 16px",p.trim()))});
b.appendChild(el(d,"div","margin-top:28px;color:#bfd8d5","Next: "+(sl[i+1]?sl[i+1].dataset.label:"end")));}
addEventListener("keydown",function(k){if(k.metaKey||k.ctrlKey||k.altKey)return;if(k.key==="p"||k.key==="P"){
w=window.open("","journeyNotes","width=820,height=720");if(!w)return;if(!t0)t0=Date.now();w.document.title="Presenter notes";
w.document.body.style.cssText="background:#10222b;color:#f5f3ee;font:24px/1.45 sans-serif;padding:24px 32px;margin:0";
w.onkeydown=function(v){var f=["ArrowRight","ArrowLeft","ArrowUp","ArrowDown","PageUp","PageDown"," "];if(f.indexOf(v.key)>=0){v.preventDefault();window.dispatchEvent(new KeyboardEvent("keydown",{key:v.key,shiftKey:v.shiftKey}));setTimeout(draw,60)}};draw()}});
setInterval(draw,400)})();</script>"""


def build(title):
    """Write <title>.html from everything added to SLIDES."""
    out = HERE / f"{title}.html"
    fonts = "\n".join(re.findall(r"@font-face\s*\{.*?\}", SRC[: SRC.find("<body")], re.S))
    licence = re.search(r"<!--\s*The font files embedded.*?-->", SRC, re.S).group(0)
    deck_css = re.findall(r"<style>(.*?)</style>", SRC[: SRC.find("<body")], re.S)[-1]
    links = "\n".join(re.findall(r'<link rel="stylesheet"[^>]*>', SRC))
    csp = re.search(r'<meta http-equiv="Content-Security-Policy"[^>]*>', SRC).group(0)
    engine = re.search(r'<script>\(function \w+\(e\)\{var t=document.*?</script>', SRC, re.S).group(0)
    motion = json.loads(re.search(r'id="deck-motion">(.*?)</script>', SRC, re.S).group(1))

    N = len(SLIDES)
    motion["slides"], body = [], []
    for i, s in enumerate(SLIDES, 1):
        ids = [f"s{i}-{k}" for k in range(len(s["frames"]))]
        frame_ids = list(ids)
        for k in range(1, s.get("inline", 0) + 1):  # list items that appear one by one
            ids.append(f"s{i}-i{k}")
        motion["slides"].append(dict(bg=s["bg"], embeds=[], plays=[], drawn=True, steps=[
            dict(hidden=ids[k + 1:], auto=False, events=[dict(id=ids[k], effect="rise" if k == len(ids) - 1 else "fade", dir="in")] if k else [])
            for k in range(len(ids))]))
        fr = "".join(f'<div data-frame-id="{d}" style="position:absolute;inset:0;pointer-events:none"><div data-node-path="">{f}</div></div>'
                     for d, f in zip(frame_ids, s["frames"]))
        fr = re.sub(r'data-step="(\d+)"', rf'data-frame-id="s{i}-i\1"', fr)
        body.append(f'<section class="deck-slide" id="{i}" aria-roledescription="slide" aria-label="Slide {i} of {N}" data-document-role="page" '
                    f'data-label="{e(s["label"])}" data-speaker-notes="{e(s["notes"])}"><div class="deck-fit"><div class="deck-scaler">'
                    f'<div class="slide" data-canvas-width="1920" data-canvas-height="1080" style="width:1920px;height:1080px;position:relative;'
                    f'background:{s["bg"]};overflow:clip;contain:paint">{fr}</div></div></div></section>')



    out.write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
{csp}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
{links}
<style>{fonts}</style>
{licence}
<style>{deck_css}
main{{font-variant-ligatures:none}}</style>
<script type="application/json" id="deck-motion">{json.dumps(motion, separators=(",", ":"))}</script>
{engine}
</head>
<body>
<main>
{chr(10).join(body)}
</main>
<div class="deck-pager" aria-hidden="true"></div>
{PRESENTER}
</body>
</html>
""")
    print(f"{out.name}: {N} slides, {sum(len(m['steps']) - 1 for m in motion['slides'])} reveals")
