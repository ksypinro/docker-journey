from pathlib import Path
from html import escape as e
import json
import base64
import re
import zipfile
from content import SLIDES
from editorial import enrich
from presenter import DEMOS
enrich(SLIDES)

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent / 'workshop-store'


def diagram(mode, number):
    marker=f'arrow-{number}'
    parts=[f'<svg class="arch" viewBox="0 0 1120 440" role="img" aria-labelledby="diagram-title-{number}"><title id="diagram-title-{number}">{e(mode)} application architecture with client, services and separate databases</title><defs><marker id="{marker}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#87968a"/></marker></defs>']
    def node(x,y,w,title,sub='',db=False):
        parts.append(f'<rect class="node {"db" if db else ""}" x="{x}" y="{y}" width="{w}" height="80" rx="12"/><text class="node-label" text-anchor="middle" x="{x+w/2}" y="{y+34}">{e(title)}</text><text class="sub-label" text-anchor="middle" x="{x+w/2}" y="{y+59}">{e(sub)}</text>')
    def wire(path,label='',x=0,y=0):
        parts.append(f'<path class="wire" d="{path}" marker-end="url(#{marker})"/>')
        if label: parts.append(f'<text class="edge-label" x="{x}" y="{y}">{e(label)}</text>')
    def boundary(x,y,w,h,label):
        parts.append(f'<rect class="boundary" x="{x}" y="{y}" width="{w}" height="{h}" rx="15"/><text class="boundary-label" x="{x+18}" y="{y+25}">{e(label)}</text>')
    if mode=='desktop':
        boundary(0,0,470,430,'NATIVE HOST')
        boundary(560,0,550,430,'DOCKER DESKTOP / LINUX ENVIRONMENT')
        node(45,90,180,'Client',':3000')
        node(45,275,180,'PostgreSQL',':5433',True)
        node(270,180,160,'Backend','Host access')
        node(690,180,250,'Catalog','Linux namespace')
        wire('M 225 130 H 350 V 180')
        wire('M 430 220 H 690','Published :8001',460,202)
        wire('M 690 250 H 485 V 350 H 225','host.docker.internal',430,385)
    elif mode=='databases':
        boundary(0,0,460,430,'NATIVE APPLICATION PROCESSES')
        boundary(570,0,540,430,'DATABASE CONTAINERS')
        node(40,180,155,'Client',':3000')
        node(240,75,180,'Catalog',':8001')
        node(240,295,180,'Orders',':8002')
        node(690,75,230,'Catalog DB',':5432',True)
        node(690,295,230,'Orders DB',':5432',True)
        wire('M 195 220 H 215 V 115 H 240')
        wire('M 215 220 V 335 H 240')
        wire('M 420 115 H 690','Host :5433',480,95)
        wire('M 420 335 H 690','Host :5434',480,315)
        parts.append('<text class="sub-label" x="955" y="120">Volume A</text><text class="sub-label" x="955" y="340">Volume B</text>')
    else:
        if mode=='native': boundary(0,0,1115,435,'ONE HOST / NATIVE PROCESSES')
        if mode=='compose':
            boundary(185,0,560,435,'APP NETWORK')
            boundary(790,0,325,195,'CATALOG DATA NETWORK')
            boundary(790,240,325,195,'ORDERS DATA NETWORK')
        node(15,180,135,'Browser','Host')
        node(205,180,170,'Client',':3000' if mode=='native' else 'Web + proxy')
        node(490,65,220,'Catalog',':8001' if mode=='native' else 'Product API')
        node(490,295,220,'Orders',':8002' if mode=='native' else 'Order API')
        node(835,65,245,'Catalog DB',':5433' if mode=='native' else 'Products',True)
        node(835,295,245,'Orders DB',':5434' if mode=='native' else 'Orders',True)
        wire('M 150 220 H 205')
        wire('M 375 220 H 425 V 105 H 490')
        wire('M 425 220 V 335 H 490')
        wire('M 710 105 H 835')
        wire('M 710 335 H 835')
        wire('M 555 295 V 145','Price',500,225)
        wire('M 655 145 V 295','Activity',665,225)
        if mode=='request':
            for x,y,t in [(165,204,'1'),(440,321,'2'),(565,264,'3'),(770,320,'4')]:
                parts.append(f'<text x="{x}" y="{y}" fill="#476b58" font-size="26" font-weight="700">{t}</text>')
    parts.append('</svg>')
    return ''.join(parts)


def visual(s):
    k,c=s['kind'],s['content']
    if k=='cover': return f'<p class="eyebrow">{e(c[0])}</p><div class="subtitle">{e(c[1])}</div>'
    if k=='phase': return f'<div class="phase-number">{e(c[0])}</div><p class="caption">{e(c[1])}</p>'
    if k in ('bullets','closing'): return '<ul>'+''.join('<li>'+e(x)+'</li>' for x in c)+'</ul>'
    if k in ('demo','check'): return '<div class="demo-list">'+''.join('<div class="demo-row">'+e(x)+'</div>' for x in c)+'</div>'
    if k=='code': return '<pre><code>'+e(c[0])+'</code></pre><p class="caption">'+e(c[1])+'</p>'
    if k=='compare': return '<div class="comparison">'+''.join('<div><h2>'+e(col[0])+'</h2>'+''.join('<p>'+e(x)+'</p>' for x in col[1:])+'</div>' for col in c)+'</div>'
    if k=='table': return '<table><thead><tr>'+''.join('<th scope="col">'+e(x)+'</th>' for x in c[0])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in c[1:])+'</tbody></table>'
    if k in ('flow','roadmap'):
        return '<div class="flow">'+'<div class="flow-line" aria-hidden="true"></div>'.join(f'<div class="flow-item"><div class="step">{i:02}</div><div class="label">{e(x)}</div></div>' for i,x in enumerate(c,1))+'</div>'
    if k=='isolation': return '<div class="isolation-grid">'+''.join('<div>'+e(x)+'</div>' for x in c)+'</div>'
    if k=='architecture': return diagram(c,s['n'])
    if k=='product':
        shot=base64.b64encode((ROOT/'pilot-screenshot.png').read_bytes()).decode()
        return '<div class="product-layout"><ul>'+''.join('<li>'+e(x)+'</li>' for x in c)+'</ul><img alt="Actual Workshop Store interface with three products and purchase controls" src="data:image/png;base64,'+shot+'"></div>'
    raise ValueError(k)


def slide(s, active=False):
    kind=s['kind']
    if 'screenshot' in s:
        shot=base64.b64encode((ROOT/'screenshots'/s['screenshot']).read_bytes()).decode()
        center=f'<figure><img src="data:image/png;base64,{shot}" alt="{e(s["screenshot_caption"])}" tabindex="0" data-zoom><figcaption>{e(s["screenshot_caption"])}. Actual pilot capture; select to enlarge.</figcaption></figure>'
        kind='screenshot'+(' wide-record' if s['n'] in (47,55) else '')
    else:
        center=visual(s)
    return f'''<section class="slide {kind}" id="slide-{s['n']}" role="group" aria-roledescription="slide" aria-label="{s['n']} of 60: {e(s['title'])}"><header class="slide-header"><p class="eyebrow">Workshop Store / {e(s['phase'])}</p><h1>{e(s['title'])}</h1><p class="lead">{e(s['lead'])}</p></header><div class="content"><div class="visual">{center}</div><aside class="evidence"><h2>{e(s['evidence_label'])}</h2><p>{e(s['example'])}</p><p class="interpretation">{e(s['takeaway'])}</p></aside></div><footer class="slide-footer"><span>THE DOCKER JOURNEY / ENGINEERING CASE STUDY</span><span>{s['n']:02} / 60</span></footer></section>'''


def procedure(s):
    d=DEMOS[s['n']]
    steps=''.join(
        '<li><h4>'+e(item['title'])+'</h4><p>'+e(item['action'])+'</p>'
        + ('<pre><code>'+e(item['command'])+'</code></pre>' if item['command'] else '')
        + ('<p class="expected"><strong>Expected observation:</strong> '+e(item['expect'])+'</p>' if item['expect'] else '')
        + '</li>' for item in d['steps'])
    return ('<section class="demo-procedure"><h3>Teaching objective</h3><p>'+e(d['aim'])+'</p>'
        + '<h3>Starting state and terminal</h3><p>'+e(d['state'])+'</p>'
        + '<h3>What to demonstrate, step by step</h3><ol>'+steps+'</ol>'
        + '<h3>What to say while interpreting the result</h3><p>'+e(d['explain'])+'</p>'
        + '<h3>If the result differs / recovery</h3><p>'+e(d['recover'])+'</p>'
        + f'<p class="demo-links"><a href="demo-guide.html#note-{s["n"]}" target="_blank" rel="noreferrer">Open this procedure in the demo guide</a> · <a href="demo-guide.html#session-guide" target="_blank" rel="noreferrer">Preparation and execution map</a></p></section>')


def notes(s):
    refs=''.join(f'<li><a href="{e(url)}" target="_blank" rel="noreferrer">{e(title)}</a></li>' for title,url in s['refs'])
    return f'<p class="time">{e(s["phase"])} / original slide pacing: approximately {s["minutes"]} min; allow extra time for hands-on steps</p><h3>Slide claim and evidence</h3><p>{e(s["lead"])}</p><p>{e(s["takeaway"])}</p><h3>Suggested presenter script</h3><p>{e(s["script"])}</p>'+procedure(s)+f'<h3>Deeper discussion</h3><p>{e(s["expert"])}</p>'+ ('<h3>Sources</h3><ul>'+refs+'</ul>' if refs else '')


def main():
    presenter_css=(ROOT/'presenter.css').read_text()
    css=(ROOT/'deck.css').read_text()+'\n'+presenter_css;js=(ROOT/'deck.js').read_text()
    data=[dict(n=s['n'],title=s['title'],phase=s['phase'],notes=notes(s)) for s in SLIDES]
    library=''.join(f'<template data-slide="{s["n"]-1}">{slide(s)}</template>' for s in SLIDES)
    payload=json.dumps(data).replace('</','<\\/')
    document=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="An editorial 60-slide Docker engineering case study with pilot screenshots, concrete examples and presenter notes."><title>The Docker Journey / Editorial edition</title><style>{css}</style></head><body><div id="shell"><div id="workspace"><div id="viewport"><main id="stage" aria-label="Presentation">{slide(SLIDES[0])}</main></div><aside id="notes-panel" aria-label="Presenter notes"></aside></div><nav id="controls" aria-label="Presentation controls"><div class="group"><button id="prev" aria-label="Previous slide">← Previous</button><span id="counter" aria-live="polite">1 / 60</span><button id="next" aria-label="Next slide">Next →</button><span id="phase-name" class="optional"></span></div><div class="group"><button id="overview-button">Slides</button><button id="presenter-button" aria-pressed="false">Presenter</button><button id="audience-button" class="optional">Audience window</button><button id="fullscreen" class="optional">Full screen</button><a href="presenter-notes.html" class="optional">All notes</a><button id="help-button" aria-label="Keyboard shortcuts">?</button></div></nav></div><div id="progress" aria-hidden="true"></div><section id="overview" aria-label="Slide navigator" hidden><button id="close-overview">Close</button><h2>The Docker journey</h2><p>60 pages / five implementation phases / about 145 minutes with demos</p><div id="overview-grid">{''.join(f'<button data-go="{s["n"]-1}"><span>{s["n"]:02} / {e(s["phase"])}</span>{e(s["title"])}</button>' for s in SLIDES)}</div></section><aside class="help" id="help" hidden>← / → or Space: navigate<br>Home / End: first / last slide<br>G: slide navigator<br>N: presenter notes<br>F: full screen<br>B: black screen<br>Esc: close overlays<br>Select a screenshot to enlarge it.<br><a href="presenter-notes.html">Printable presenter notes</a><br><a href="runbook.html">Participant runbook</a><br><a href="demo-guide.html">Command-by-command demo guide</a><br><a href="workshop-store.zip" download>Download the pilot</a></aside><dialog id="image-viewer"><button id="close-image">Close screenshot</button><img alt="Enlarged pilot screenshot"></dialog><div id="slide-library">{library}</div><div class="print-slides" id="print-slides"></div><script type="application/json" id="slide-data">{payload}</script><script>{js}</script></body></html>'''
    (ROOT/'index.html').write_text(document)
    ncss='''html,body{height:auto;background:#f0f1eb;color:#242b27;font:16px/1.7 -apple-system,BlinkMacSystemFont,Arial,sans-serif}.notes-top{max-width:1250px;margin:auto;padding:45px 35px 25px}.notes-top h1{font:44px/1.2 Georgia,serif;letter-spacing:-1px}.notes-top p{max-width:900px;color:#626d62}.notes-top a{color:#476b58}.notes-top nav{display:flex;gap:22px;flex-wrap:wrap;margin:20px 0}.notes-top input{font:inherit;max-width:480px;width:100%;padding:12px 18px;border:1px solid #bdc7b7;background:#fbfaf7;color:#263a2d}.note{max-width:1250px;margin:30px auto;background:#fbfaf7;padding:36px;border-top:1px solid #c9d1c1}.note>h2{font:28px/1.25 Georgia,serif;margin:0 0 26px}.note>h2 a{color:inherit;text-decoration:none}.note-layout{display:grid;grid-template-columns:420px 1fr;gap:38px}.mini{width:420px;height:236.25px;--u:.328125px;position:sticky;top:25px;border:1px solid #d7dece}.mini .slide{width:100%;height:100%}.mini .content{gap:calc(38 * var(--u))}.note-text h3{font-size:11px;letter-spacing:1px;text-transform:uppercase;color:#476b58;margin-top:22px}.note-text p{margin:0 0 14px;color:#49554a}.note-text .time{font-size:12px;color:#798373}.note-text a{color:#476b58}.note[hidden]{display:none}@media(max-width:1000px){.note-layout{grid-template-columns:1fr}.mini{position:relative;top:0}.note{margin:20px;padding:28px}}@media(max-width:520px){.notes-top{padding:20px}.notes-top h1{font-size:35px}.mini{width:292px;height:164.25px;--u:.228125px}.note{padding:16px;margin:12px}}@media print{@page{size:A4 portrait;margin:12mm}.notes-top{display:none}.note{break-after:page;break-inside:avoid;margin:0;padding:0;border:0;max-width:none}.note:last-child{break-after:auto}.note-layout{display:block}.note>h2{font-size:20px;margin:0 0 14px}.mini{position:relative;margin:0 auto 15px}.note-text{font-size:10.5px;line-height:1.45}.note-text h3{font-size:9px;margin-top:11px}.note-text p{margin-bottom:7px}body{background:white}.slide{print-color-adjust:exact;-webkit-print-color-adjust:exact}}'''
    guide=(ROOT/'presenter-guide.html').read_text()
    notesdoc=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Presenter companion / Editorial edition</title><style>{css}\n{ncss}\n{presenter_css}</style></head><body><header class="notes-top"><h1>The presenter companion</h1><p>60 slide-by-slide teaching scripts with terminal assignments, exact commands, expected results, and recovery procedures. Start with the execution map below. Allow extra time beyond the original 145-minute slide pacing for hands-on work. All commands run from workshop-store unless stated otherwise.</p><nav><a href="index.html">Presentation</a><a href="index.html?presenter=1">Presenter mode</a><a href="demo-guide.html">Command-by-command demo guide</a><a href="runbook.html">Participant runbook</a><a href="workshop-store.zip" download>Pilot source</a><a href="javascript:window.print()">Print notes</a></nav><label for="search-notes">Find a slide or concept</label><br><input id="search-notes" type="search" placeholder="Search content and notes"></header>{guide}{''.join(f'<article class="note" id="note-{s["n"]}"><h2><a href="index.html#slide-{s["n"]}">{s["n"]:02} / {e(s["title"])}</a></h2><div class="note-layout"><div class="mini" aria-hidden="true">{slide(s)}</div><div class="note-text">{notes(s)}</div></div></article>' for s in SLIDES)}<script>document.querySelector('#search-notes').addEventListener('input',e=>{{const q=e.target.value.toLowerCase();document.querySelectorAll('.note').forEach(n=>n.hidden=!n.textContent.toLowerCase().includes(q));}});addEventListener('beforeprint',()=>document.querySelectorAll('.note').forEach(n=>n.hidden=false));</script></body></html>'''
    (ROOT/'presenter-notes.html').write_text(notesdoc)
    guide_articles=''.join(f'<article class="note" id="note-{s["n"]}"><h2><a href="index.html#slide-{s["n"]}">{s["n"]:02} / {e(s["title"])}</a></h2><div class="note-text">{notes(s)}</div></article>' for s in SLIDES)
    guide_css=ncss+'\n'+presenter_css+'\n.note,.notes-top,.session-guide{max-width:980px}.note-text{max-width:850px}.note-text h3{margin-top:30px}'
    (ROOT/'demo-guide.html').write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Command-by-command demo guide / The Docker Journey</title><style>{guide_css}</style></head><body><header class="notes-top"><h1>The live demonstration guide</h1><p>Preparation, phase checkpoints, and complete slide-by-slide procedures. Keep this page alongside the live app and terminals. Commands are shown for deliberate manual execution.</p><nav><a href="index.html">Presentation</a><a href="presenter-notes.html">Notes with slide previews</a><a href="runbook.html">Participant runbook</a><a href="javascript:window.print()">Print guide</a></nav><label for="search-notes">Find a command, slide, or concept</label><br><input id="search-notes" type="search" placeholder="Search procedures"></header>{guide}{guide_articles}<script>document.querySelector("#search-notes").addEventListener("input",e=>{{const q=e.target.value.toLowerCase();document.querySelectorAll(".note").forEach(n=>n.hidden=!n.textContent.toLowerCase().includes(q));}});addEventListener("beforeprint",()=>document.querySelectorAll(".note").forEach(n=>n.hidden=false));</script></body></html>')
    import sys
    sys.path.insert(0,str(ROOT.parent))
    from build_tutorial import markdown
    runbook=re.sub(r'^# (.+)$',r'## \1',(PROJECT/'README.md').read_text(),flags=re.M)
    rcss='body{max-width:920px;margin:50px auto;padding:0 25px;font:17px/1.7 system-ui;background:#fbfaf7;color:#242b27}h1{font:48px Georgia,serif}h3{font:28px Georgia,serif;margin-top:45px}a{color:#476b58}.codebox{padding:20px;background:#edf0e8;color:#2d4434;overflow:auto}.codebar{font-size:12px;color:#7b8774}.codebar button{display:none}pre{font:14px/1.6 ui-monospace,monospace;white-space:pre-wrap}p code{background:#edf0e8;padding:2px 5px}'
    (ROOT/'runbook.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Workshop Store Participant Runbook</title><style>{rcss}</style><body><a href="index.html">← Presentation</a><h1>Participant runbook</h1><p><a href="demo-guide.html">Detailed demonstration steps and commands for all 60 slides</a></p><p><a href="workshop-store.zip" download>Download pilot source</a></p>{markdown(runbook,90)}</body></html>')
    with zipfile.ZipFile(ROOT/'workshop-store.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(PROJECT.rglob('*')):
            if p.is_file() and not any(x.startswith(('.venv','.state','native-export.')) or x in {'__pycache__','backups','tests'} for x in p.relative_to(PROJECT).parts):
                z.write(p,'workshop-store/'+str(p.relative_to(PROJECT)))
    with zipfile.ZipFile(ROOT.parent/'docker-workshop-complete.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name in ['index.html','presenter-notes.html','demo-guide.html','runbook.html','workshop-store.zip']:
            z.write(ROOT/name,'docker-workshop/'+name)
        z.writestr('READ-ME.txt','Extract the archive, then open docker-workshop/index.html. Use Next/Previous or arrow keys; press N for presenter mode. Screenshots enlarge on selection. presenter-notes.html provides searchable scripts, slide previews, and detailed demo steps. demo-guide.html contains the preparation checklist, execution map, and command-by-command procedures. runbook.html contains participant pilot instructions. Extract workshop-store.zip to run the application. HTML assets work offline; initial dependency installs and image pulls need internet.\n')
    print(json.dumps({'slides':len(SLIDES),'screenshots':sum('screenshot' in s for s in SLIDES),'slide_visible_words':sum(len((s['lead']+' '+s['example']+' '+s['takeaway']).split()) for s in SLIDES),'deck_bytes':len(document.encode())}))

if __name__=='__main__': main()
