"""Build the self-contained Docker tutorial using only Python's standard library."""
import base64
import html
import io
import json
import re
import zipfile
from pathlib import Path
from urllib.parse import urlsplit
from vm_diagrams import VM_DIAGRAMS
from container_diagrams import CT_DIAGRAMS
from docker_diagrams import DK_DIAGRAMS
from image_diagrams import IM_DIAGRAMS
from network_storage_diagrams import NET_DIAGRAMS, ST_DIAGRAMS

ROOT = Path(__file__).parent
LAB = ROOT / "docker-lab"
esc = html.escape


def inline(value):
    tokens = []

    def hold(value):
        tokens.append(value)
        return f"\x00{len(tokens)-1}\x00"

    value = re.sub(r"`([^`]+)`", lambda m: hold(f"<code>{esc(m[1])}</code>"), value)
    def link(match):
        label, href = match[1], match[2]
        parsed = urlsplit(href)
        if parsed.scheme not in ('', 'http', 'https') or href.startswith('//'):
            return match[0]
        external = ' target="_blank" rel="noopener noreferrer"' if parsed.scheme else ''
        return hold(f'<a href="{esc(href, quote=True)}"{external}>{esc(label)}</a>')

    value = re.sub(r"\[([^\]]+)\]\(([^\s)]+)\)", link, value)
    value = esc(value)
    value = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", value)
    return re.sub(r"\x00(\d+)\x00", lambda m: tokens[int(m[1])], value)


def code_block(code, label):
    return f'<div class="codebox"><div class="codehead"><span>{esc(label or "text")}</span><button class="copy" type="button" aria-label="Copy {esc(label or "code", quote=True)} block">Copy</button></div><pre tabindex="0"><code>{esc(code.rstrip())}</code></pre></div>'


def flow(items, caption):
    return '<figure class="diagram"><div class="flow">' + ''.join(
        f'<div class="flow-node"><b>{esc(a)}</b><small>{esc(b)}</small></div>' for a, b in items
    ) + f'</div><figcaption>{esc(caption)}</figcaption></figure>'


DIAGRAMS = {
    "ENGINE": flow([("CLI / Compose", "Choose an Engine context"), ("Engine API", "Manage desired objects"), ("containerd + runtime", "Establish process isolation"), ("Application", "Execute on a host kernel")], "Runtime path, simplified. Buildx → BuildKit is a separate build path; the registry supplies image artifacts."),
    "LIFECYCLE": flow([("Created", "Configuration exists"), ("Running", "Main process is alive"), ("Exited", "Process has stopped"), ("Removed", "Container state is deleted")], "Start can return an exited container to running. Run creates a new container. Pause/resume temporarily suspends execution without ending the process."),
    "PIPELINE": flow([("Source", "Reviewed revision"), ("Build + test", "Recorded inputs"), ("Registry", "Approved digest"), ("Deploy", "Readiness + traffic"), ("Observe", "Accept or recover")], "Promote the same tested artifact. Runtime configuration, credentials, and database migrations have their own controlled lifecycle."),
    "NETWORK": '''<figure class="diagram network"><div class="net-host"><span class="eyebrow">YOUR COMPUTER</span><div class="flow-node"><b>Browser / curl</b><small>127.0.0.1:8080</small></div><div class="wire">↓ published host port</div><div class="net-boundary"><span class="eyebrow">COMPOSE NETWORK · service-name DNS</span><div class="net-pair"><div class="flow-node"><b>web</b><small>listens on 0.0.0.0:8080</small></div><span class="net-arrow">→ db:5432 →</span><div class="flow-node"><b>db</b><small>PostgreSQL on 5432</small></div></div><div class="wire">↓ durable data mount</div><div class="volume-chip">pgdata · named volume</div></div></div><figcaption>Only the web port is published. The database has no host port mapping. Each container has its own loopback interface.</figcaption></figure>''',
    "LAYERS": '''<figure class="diagram"><div class="layer-stack"><div class="layer writable">Container writable layer <small>unique to this container</small></div><div class="layer app-layer">Application files <small>read-only image data</small></div><div class="layer">Runtime dependencies <small>read-only image data</small></div><div class="layer">Base userspace <small>read-only image data</small></div><div class="kernel-strip">Shared host kernel · outside the image</div></div><figcaption>A conceptual filesystem view. A mount can replace the visible contents of a path; the precise storage backend may use graph drivers or snapshotters.</figcaption></figure>''',
    "STACKS": '''<figure class="diagram"><div class="stacks"><div class="stack"><h4>Local processes</h4><div>App A + dependencies</div><div>App B + dependencies</div><div class="shared">One shared userspace</div><div class="kernel-strip">Host kernel</div></div><div class="stack"><h4>Virtual machines</h4><div class="twin"><span>App A<br>Guest userspace<br><b>Guest kernel</b></span><span>App B<br>Guest userspace<br><b>Guest kernel</b></span></div><div class="shared">Hypervisor / virtualization</div><div class="kernel-strip">Host / hardware</div></div><div class="stack"><h4>Containers</h4><div class="twin"><span>App A<br>Image userspace</span><span>App B<br>Image userspace</span></div><div class="shared">Runtime + isolation</div><div class="kernel-strip">Shared host kernel</div></div></div><figcaption>Compare the boundary: shared host environment, a guest kernel per VM, or isolated processes sharing a kernel. Containers can also run inside VMs.</figcaption></figure>''',
    "CACHE": '''<figure class="diagram cache-demo"><label for="cache-change"><strong>Explore the build cache</strong> · Change one input</label><select id="cache-change"><option value="app">Application source changes</option><option value="deps">requirements.txt changes</option><option value="base">Base image digest changes</option></select><ol id="cache-steps"><li>Base image <span>Reuse</span></li><li>Copy dependency manifest <span>Reuse</span></li><li>Build and install dependencies <span>Reuse</span></li><li>Copy application source <span>Rebuild</span></li></ol><p id="cache-explanation" aria-live="polite">A source-only edit leaves the dependency inputs unchanged. Only the application copy needs new output in this simplified graph.</p><figcaption>Conceptual dependency model, not a live Docker build. Actual BuildKit decisions depend on the graph, cache availability, and build settings.</figcaption></figure>''',
}

QUIZ = [
    ("What does a normal Linux container share with its Linux host?", ["Its writable root filesystem", "The kernel", "Every process's network namespace"], 1, "Containers isolate selected resource views while using the execution host's Linux kernel. On Desktop that kernel is normally inside a Linux backend."),
    ("The web container needs PostgreSQL in the Compose db service. Which destination fits this lab?", ["localhost:5432", "127.0.0.1:8080", "db:5432"], 2, "Service-name DNS identifies the database on the shared Compose network. Localhost would refer to the web container itself."),
    ("What happens to this lab's named volume after docker compose down?", ["It normally remains", "It is always deleted", "It becomes part of the image"], 0, "Named volume lifecycle is separate. Adding -v deliberately removes the project's declared named volumes."),
    ("What does EXPOSE 8080 do?", ["Publishes host port 8080", "Records the intended container port", "Makes the app listen on 0.0.0.0"], 1, "The application controls its listener. Runtime port-publishing configuration creates the host mapping."),
    ("An unhealthy standalone Docker container is still running. Is that possible?", ["No, unhealthy always means exited", "No, Docker immediately replaces it", "Yes, health state alone does not trigger an Engine restart"], 2, "A healthcheck reports status. A restart policy and an external controller have distinct action semantics."),
    ("Which identifies the exact approved image content?", ["A digest", "The tag latest", "The image's repository name alone"], 0, "A digest identifies content. Tags are mutable pointers. Record whether the digest identifies an index or a platform manifest."),
    ("You COPY a secret, then delete it in a later Dockerfile step. What is the risk?", ["The secret may remain in an earlier retained layer", "No risk because the final file is absent", "Only the container hostname can expose it"], 0, "Layers preserve earlier filesystem data. Avoid copying secrets into the image and rotate credentials after exposure."),
    ("What does a CPU quota of 1.5 primarily describe?", ["Exactly 1.5 CPUs permanently assigned", "An aggregate CPU-time budget", "The number of allowed processes"], 1, "Quota controls scheduled time under the relevant mechanism. CPU affinity and process-count limits are different controls."),
    ("Why can rolling back an image fail after a schema change?", ["Docker never allows old images", "A digest changes whenever you deploy", "The old application may no longer understand the database schema"], 2, "Image rollback does not undo a migration. Design backward-compatible schema transitions and test rollback assumptions."),
    ("What is the strongest evidence that a backup is useful?", ["The backup filename ends in .dump", "The dump is nonempty", "A verified restore meets your recovery requirements"], 2, "Check backup success, restore into an independent target, verify data and application behavior, and measure the recovery path."),
]


def quiz_html():
    out = ['<div id="quiz"><div class="quiz-intro"><span>10 concept checks</span><button id="quiz-reset" type="button">Reset answers</button></div>']
    for i, (question, options, answer, explanation) in enumerate(QUIZ):
        out.append(f'<fieldset class="question" data-answer="{answer}"><legend><span>{i+1:02}</span> {esc(question)}</legend>')
        for j, option in enumerate(options):
            out.append(f'<label><input type="radio" name="q{i}" value="{j}"> {esc(option)}</label>')
        out.append(f'<button type="button" class="check-answer">Check answer</button><p class="feedback" aria-live="polite"></p><details class="answer"><summary>Reveal explanation</summary><p><strong>Answer: {esc(options[answer])}.</strong> {esc(explanation)}</p></details></fieldset>')
    out.append('<p id="quiz-score" role="status">0 of 10 checked · 0 correct</p></div>')
    return ''.join(out)


def placeholder(name):
    for prefix, filename, chapter in [('NET', 'networking.md', 11), ('ST', 'storage.md', 12)]:
        if name == prefix + '_CHAPTER':
            return markdown((ROOT / filename).read_text(), chapter)
        if name == prefix + '_OUTLINE':
            headings = re.findall(r'^## (.+)$', (ROOT / filename).read_text(), re.M)
            return f'<nav class="page-outline vm-outline {prefix.lower()}-outline" aria-label="Chapter {chapter} sections"><p class="eyebrow">EXPLORE THE ARCHITECTURE · {len(headings)} SECTIONS</p>' + ''.join(f'<a href="#c{chapter:02}-s{i}">{esc(title)}</a>' for i,title in enumerate(headings,1)) + '</nav>'
    if name in NET_DIAGRAMS:
        return NET_DIAGRAMS[name]
    if name in ST_DIAGRAMS:
        return ST_DIAGRAMS[name]
    if name == "IM_CHAPTER":
        return markdown((ROOT / 'images.md').read_text(), 9)
    if name == "IM_OUTLINE":
        headings = re.findall(r'^## (.+)$', (ROOT / 'images.md').read_text(), re.M)
        return '<nav class="page-outline vm-outline im-outline" aria-label="Chapter 9 sections"><p class="eyebrow">EXPLORE IMAGE ARCHITECTURE · 34 SECTIONS</p>' + ''.join(f'<a href="#c09-s{i}">{esc(title)}</a>' for i,title in enumerate(headings,1)) + '</nav>'
    if name == "IM_LAB_DOWNLOAD":
        data = base64.b64encode((ROOT / 'docker-image-lab.zip').read_bytes()).decode()
        return '<div class="vm-reading-link"><a class="image-lab-download" download="docker-image-lab.zip" href="data:application/zip;base64,' + data + '">Download the offline OCI image lab ↓</a><span>Python 3.9+ · standard library only · no Docker or network required · non-runnable teaching artifact</span></div>'
    if name in IM_DIAGRAMS:
        return IM_DIAGRAMS[name]
    if name == "DK_CHAPTER":
        return markdown((ROOT / 'docker-architecture.md').read_text(), 7)
    if name == "DK_OUTLINE":
        headings = re.findall(r'^## (.+)$', (ROOT / 'docker-architecture.md').read_text(), re.M)
        return '<nav class="page-outline vm-outline dk-outline" aria-label="Chapter 7 sections"><p class="eyebrow">EXPLORE DOCKER ARCHITECTURE · 34 SECTIONS</p>' + ''.join(f'<a href="#c07-s{i}">{esc(title)}</a>' for i,title in enumerate(headings,1)) + '</nav>'
    if name in DK_DIAGRAMS:
        return DK_DIAGRAMS[name]
    if name == "CT_CHAPTER":
        return markdown((ROOT / 'containers.md').read_text(), 6)
    if name == "CT_OUTLINE":
        headings = re.findall(r'^## (.+)$', (ROOT / 'containers.md').read_text(), re.M)
        return '<nav class="page-outline vm-outline ct-outline" aria-label="Chapter 6 sections"><p class="eyebrow">EXPLORE CONTAINER ISOLATION · 36 SECTIONS</p>' + ''.join(f'<a href="#c06-s{i}">{esc(title)}</a>' for i,title in enumerate(headings,1)) + '</nav>'
    if name in CT_DIAGRAMS:
        return CT_DIAGRAMS[name]
    if name == "VM_CHAPTER":
        return markdown((ROOT / 'virtual-machines.md').read_text(), 5)
    if name == "VM_OUTLINE":
        headings = re.findall(r'^## (.+)$', (ROOT / 'virtual-machines.md').read_text(), re.M)
        return '<nav class="page-outline vm-outline" aria-label="Chapter 5 sections"><p class="eyebrow">EXPLORE THE ARCHITECTURE · 28 SECTIONS</p>' + ''.join(f'<a href="#c05-s{i}">{esc(title)}</a>' for i,title in enumerate(headings,1)) + '</nav>'
    if name in VM_DIAGRAMS:
        return VM_DIAGRAMS[name]
    if name == "APPROACHES":
        return approach_cards()
    if name.startswith("FILE:"):
        filename = name[5:]
        return code_block((LAB / filename).read_text(), filename)
    if name == "QUIZ":
        return quiz_html()
    if name == "VERIFICATION":
        return '<div class="note"><strong>Validation record</strong><p>' + esc((ROOT / "verification.txt").read_text().strip()) + '</p></div>'
    return DIAGRAMS[name]


def markdown(text, chapter):
    lines = text.splitlines()
    out = []
    i = 0
    heading = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            label = line[3:]
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i += 1
            out.append(code_block('\n'.join(code), label)); i += 1
        elif re.fullmatch(r"\{\{[^}]+\}\}", line):
            out.append(placeholder(line[2:-2])); i += 1
        elif line.startswith("## "):
            heading += 1
            out.append(f'<h3 id="c{chapter:02}-s{heading}">{inline(line[3:])}</h3>'); i += 1
        elif line.startswith("| "):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([cell.strip() for cell in lines[i].strip().strip('|').split('|')]); i += 1
            out.append('<div class="table-wrap" tabindex="0" role="region" aria-label="Comparison table"><table><thead><tr>' + ''.join('<th scope="col">'+inline(v)+'</th>' for v in rows[0]) + '</tr></thead><tbody>')
            for row in rows[2:]:
                out.append('<tr>' + ''.join('<td>'+inline(v)+'</td>' for v in row) + '</tr>')
            out.append('</tbody></table></div>')
        elif re.match(r"^(?:- |\d+\. )", line):
            ordered = bool(re.match(r"^\d+\. ", line))
            tag = 'ol' if ordered else 'ul'
            pattern = r"^\d+\. " if ordered else r"^- "
            out.append(f'<{tag}>')
            while i < len(lines) and re.match(pattern, lines[i]):
                out.append('<li>'+inline(re.sub(pattern, '', lines[i]))+'</li>'); i += 1
            out.append(f'</{tag}>')
        else:
            p = [line]; i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^(## |```|\{\{|\| |\d+\. |- )", lines[i]):
                p.append(lines[i]); i += 1
            out.append('<p>'+inline(' '.join(p))+'</p>')
    return '\n'.join(out)


APPROACH_SUMMARIES = [
    "Make onboarding explicit. Understand preconditions, reruns, partial failure, and host drift.",
    "Choose the interpreter deliberately. Understand PATH, shims, project pins, and IDE/CI mismatches.",
    "Separate package sets. Learn what venv isolates—and which host dependencies it leaves shared.",
    "Record the dependency graph. Explore transitive packages, integrity, frozen installs, and updates.",
    "Converge machine state. Examine idempotence, inventories, fleet changes, and operational risk.",
    "Declare the toolchain. Explore Nix, explicit inputs, caches, pinning, and reproducibility limits.",
    "Reproduce the guest system. Examine virtual hardware, networking, provisioning, and OS maintenance.",
    "Package userspace and run isolated processes. Evaluate image delivery, storage, and runtime tradeoffs.",
    "Delegate infrastructure work. Compare PaaS, managed containers, event functions, constraints, and cost.",
]


def load_approaches():
    parts = re.split(r"^# (\d+) \| ([a-z-]+) \| (.+)$", (ROOT / 'approaches.md').read_text(), flags=re.M)
    return [dict(number=int(parts[i]), slug=parts[i+1], title=parts[i+2], body=parts[i+3],
                 filename=f'04-{int(parts[i]):02}-{parts[i+1]}.html') for i in range(1, len(parts), 4)]


def approach_cards():
    cards = ['<div class="approach-cards" aria-label="Chapter 4 detailed subchapters">']
    for page, description in zip(load_approaches(), APPROACH_SUMMARIES):
        cards.append(f'<a class="approach-card" href="foundations/{page["filename"]}"><span class="eyebrow">SUBCHAPTER 4.{page["number"]} · SEPARATE PAGE</span><strong>{esc(page["title"])}</strong><p>{esc(description)}</p><span class="read-page">Read the detailed explanation →</span></a>')
    cards.append('</div><p class="bundle-note">Keep the <code>foundations</code> folder beside this HTML. The supplied <code>docker-tutorial-complete.zip</code> contains the main tutorial, all nine approach pages, and the lab archive for sharing offline.</p>')
    return ''.join(cards)


def build_approach_pages(css):
    pages = load_approaches()
    directory = ROOT / 'foundations'
    directory.mkdir(exist_ok=True)
    js = (ROOT / 'approaches.js').read_text()
    for index, page in enumerate(pages):
        number = page['number']
        nav = ''.join(f'<a href="{p["filename"]}"'+(' class="active" aria-current="page"' if p['number'] == number else '')+f'><span>4.{p["number"]}</span>{esc(p["title"])}</a>' for p in pages)
        headings = re.findall(r'^## (.+)$', page['body'], re.M)
        outline = '<nav class="page-outline" aria-label="On this page"><p class="eyebrow">ON THIS PAGE</p>' + ''.join(f'<a href="#c{number:02}-s{i}">{esc(title)}</a>' for i, title in enumerate(headings, 1)) + '</nav>'
        previous = pages[index-1] if index else None
        next_page = pages[index+1] if index+1 < len(pages) else None
        previous_link = f'<a href="{previous["filename"]}" rel="prev">← 4.{previous["number"]} {esc(previous["title"])}</a>' if previous else '<a href="../docker-tutorial.html#chapter-04">← Chapter 4 overview</a>'
        next_link = f'<a href="{next_page["filename"]}" rel="next">4.{next_page["number"]} {esc(next_page["title"])} →</a>' if next_page else '<a href="../docker-tutorial.html#chapter-05" rel="next">Continue to Chapter 5 →</a>'
        body = markdown(page['body'], number).replace('<h3 ', '<h2 ').replace('</h3>', '</h2>')
        words = len(re.findall(r'\b[\w-]+\b', page['body']))
        output = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="description" content="Detailed explanation of {esc(page['title'], quote=True)}, with practical examples, advantages, disadvantages, failure analysis, and Docker comparisons."><title>4.{number} · {esc(page['title'])} | The Docker Journey</title><style>{css}</style></head>
<body class="approach-page"><a class="skip-link" href="#main">Skip to subchapter</a><div id="reading-progress" aria-hidden="true"></div>
<aside class="sidebar" aria-label="Chapter 4 navigation"><a href="../docker-tutorial.html" class="brand"><span class="brand-icon" aria-hidden="true">▦</span><span>THE DOCKER<br><b>JOURNEY</b></span></a><p class="sidebar-caption">Foundations · Chapter 4</p><button class="mobile-menu" id="menu" aria-expanded="false" aria-controls="nav-content">Browse 9 approaches ↓</button><div id="nav-content"><a class="back-overview" href="../docker-tutorial.html#chapter-04">← Chapter 4 overview</a><p class="nav-group">THE NINE APPROACHES</p><nav id="toc">{nav}</nav><div class="subpage-resources"><p>Each approach has its own complete page.</p><a href="../docker-tutorial.html">Open the full tutorial and lab ↓</a></div></div></aside>
<div class="workspace"><div class="toolbar"><a href="../docker-tutorial.html#chapter-04">← Foundations / Chapter 4</a><div><button id="theme" type="button" aria-label="Switch to dark theme">Dark mode</button><button id="print" type="button">Print / PDF</button></div></div><main id="main"><header class="approach-hero" id="top"><p class="eyebrow">FOUNDATIONS / SUBCHAPTER 4.{number:02}</p><h1>{esc(page['title'])}</h1><p>{esc(APPROACH_SUMMARIES[index])}</p><div class="approach-meta"><span>{words:,} words</span><span>Mechanisms · Example · Pros & cons · Decisions</span></div></header>{outline}<article class="chapter approach-content">{body}<div class="note"><strong>Example scope</strong><p>Commands describe an educational workflow and may require installed tools, compatible platforms, or explicit placeholders. The new approach examples have been reviewed against primary documentation; they have not all been executed on this computer. Opening this page performs no installation or deployment.</p></div><nav class="chapter-footer page-turns" aria-label="Adjacent subchapters">{previous_link}{next_link}</nav></article><footer class="book-footer"><span>THE DOCKER JOURNEY · 4.{number:02}</span><p>Choose the boundary that solves your actual problem.</p><a href="../docker-tutorial.html#chapter-04">Return to the approach comparison</a></footer></main></div><div id="toast" role="status" aria-live="polite"></div><script>{js}</script></body></html>'''
        (directory / page['filename']).write_text(output)
    return pages


def build_vm_page(css):
    source = (ROOT / 'virtual-machines.md').read_text()
    headings = re.findall(r'^## (.+)$', source, re.M)
    nav = ''.join(f'<a href="#c05-s{i}"><span>5.{i}</span>{esc(title.split(" · ", 1)[-1])}</a>' for i,title in enumerate(headings,1))
    body = markdown(source, 5).replace('<h3 ', '<h2 ').replace('</h3>', '</h2>')
    js = (ROOT / 'approaches.js').read_text() + '\n' + (ROOT / 'vm.js').read_text()
    words = len(re.findall(r'\b[\w-]+\b', source))
    document = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="description" content="A deep technical chapter on virtual-machine architectures, components, CPU and memory virtualization, network and filesystem isolation, devices, microVMs, and security boundaries."><title>Chapter 5 · Virtual machines: architecture and isolation | The Docker Journey</title><style>{css}</style></head>
<body class="approach-page vm-page"><a class="skip-link" href="#main">Skip to Chapter 5</a><div id="reading-progress" aria-hidden="true"></div><aside class="sidebar" aria-label="Chapter 5 navigation"><a href="../docker-tutorial.html" class="brand"><span class="brand-icon" aria-hidden="true">▦</span><span>THE DOCKER<br><b>JOURNEY</b></span></a><p class="sidebar-caption">Foundations · Inside the virtual machine</p><button class="mobile-menu" id="menu" aria-expanded="false" aria-controls="nav-content">Browse 28 sections ↓</button><div id="nav-content"><a class="back-overview" href="../docker-tutorial.html#chapter-05">← Full tutorial / Chapter 5</a><p class="nav-group">ARCHITECTURE & ISOLATION</p><nav id="toc">{nav}</nav></div></aside><div class="workspace"><div class="toolbar"><a href="../docker-tutorial.html#chapter-05">← Foundations / Chapter 5</a><div><button id="theme" type="button" aria-label="Switch to dark theme">Dark mode</button><button id="print" type="button">Print / PDF</button></div></div><main id="main"><header class="approach-hero" id="top"><p class="eyebrow">FOUNDATIONS / CHAPTER 05 / DEEP DIVE</p><h1>Virtual machines:<br>architecture and isolation.</h1><p>From virtual hardware to the real boundary. Follow instructions, memory addresses, network packets, and filesystem writes through the components that control them.</p><div class="approach-meta"><span>{words:,} words</span><span>28 sections · 7 architecture diagrams · 4 inspection labs</span></div></header><article class="chapter approach-content" style="margin-top:25px">{body}<nav class="chapter-footer page-turns" aria-label="Adjacent chapters"><a href="../docker-tutorial.html#chapter-04" rel="prev">← Chapter 4: the approaches</a><a href="06-containers-deep-dive.html" rel="next">Chapter 6: containers →</a></nav></article><footer class="book-footer"><span>THE DOCKER JOURNEY · CHAPTER 05</span><p>Identify the resource. Find its owner. Trace the boundary.</p><a href="#top">Back to the beginning ↑</a></footer></main></div><div id="toast" role="status" aria-live="polite"></div><script>{js}</script></body></html>'''
    filename = '05-virtual-machines-deep-dive.html'
    (ROOT / 'foundations' / filename).write_text(document)
    return filename, words


def build_container_page(css):
    source = (ROOT / 'containers.md').read_text()
    headings = re.findall(r'^## (.+)$', source, re.M)
    nav = ''.join(f'<a href="#c06-s{i}"><span>6.{i}</span>{esc(title.split(" · ", 1)[-1])}</a>' for i,title in enumerate(headings,1))
    body = markdown(source, 6).replace('<h3 ', '<h2 ').replace('</h3>', '</h2>')
    js = (ROOT / 'approaches.js').read_text() + '\n' + (ROOT / 'vm.js').read_text()
    words = len(re.findall(r'\b[\w-]+\b', source))
    document = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="description" content="A deep technical chapter on container architecture, Docker and OCI components, Linux namespaces, cgroups, filesystem and network isolation, security policies, and sandbox designs."><title>Chapter 6 · Containers: architecture and isolation | The Docker Journey</title><style>{css}</style></head>
<body class="approach-page vm-page ct-page"><a class="skip-link" href="#main">Skip to Chapter 6</a><div id="reading-progress" aria-hidden="true"></div><aside class="sidebar" aria-label="Chapter 6 navigation"><a href="../docker-tutorial.html" class="brand"><span class="brand-icon" aria-hidden="true">▦</span><span>THE DOCKER<br><b>JOURNEY</b></span></a><p class="sidebar-caption">Foundations · Inside the container</p><button class="mobile-menu" id="menu" aria-expanded="false" aria-controls="nav-content">Browse 36 sections ↓</button><div id="nav-content"><a class="back-overview" href="../docker-tutorial.html#chapter-06">← Full tutorial / Chapter 6</a><p class="nav-group">ARCHITECTURE & ISOLATION</p><nav id="toc">{nav}</nav></div></aside><div class="workspace"><div class="toolbar"><a href="../docker-tutorial.html#chapter-06">← Foundations / Chapter 6</a><div><button id="theme" type="button" aria-label="Switch to dark theme">Dark mode</button><button id="print" type="button">Print / PDF</button></div></div><main id="main"><header class="approach-hero" id="top"><p class="eyebrow">FOUNDATIONS / CHAPTER 06 / DEEP DIVE</p><h1>Containers:<br>architecture and isolation.</h1><p>From an image to an isolated process. Trace namespaces, filesystem mounts, network packets, resource limits, and security checks through the components that enforce the boundary.</p><div class="approach-meta"><span>{words:,} words</span><span>36 sections · 10 architecture diagrams · 6 inspection labs</span></div></header><article class="chapter approach-content" style="margin-top:25px">{body}<nav class="chapter-footer page-turns" aria-label="Adjacent chapters"><a href="05-virtual-machines-deep-dive.html" rel="prev">← Chapter 5: virtual machines</a><a href="../core/07-docker-architecture.html" rel="next">Chapter 7: Docker architecture →</a></nav></article><footer class="book-footer"><span>THE DOCKER JOURNEY · CHAPTER 06</span><p>Identify the view. Limit the resources. Explain the authority.</p><a href="#top">Back to the beginning ↑</a></footer></main></div><div id="toast" role="status" aria-live="polite"></div><script>{js}</script></body></html>'''
    filename = '06-containers-deep-dive.html'
    (ROOT / 'foundations' / filename).write_text(document)
    return filename, words


def build_docker_page(css):
    source = (ROOT / 'docker-architecture.md').read_text()
    headings = re.findall(r'^## (.+)$', source, re.M)
    nav = ''.join(f'<a href="#c07-s{i}"><span>7.{i}</span>{esc(title.split(" · ", 1)[-1])}</a>' for i,title in enumerate(headings,1))
    body = markdown(source, 7).replace('<h3 ', '<h2 ').replace('</h3>', '</h2>')
    js = (ROOT / 'approaches.js').read_text() + '\n' + (ROOT / 'vm.js').read_text()
    words = len(re.findall(r'\b[\w-]+\b', source))
    document = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="description" content="A detailed technical chapter on Docker Engine architecture, API requests, containerd, shims, OCI runtimes, BuildKit, registries, storage, networking, isolation ownership, and failure recovery."><title>Chapter 7 · Docker: architecture and component internals | The Docker Journey</title><style>{css}</style></head>
<body class="approach-page vm-page ct-page dk-page"><a class="skip-link" href="#main">Skip to Chapter 7</a><div id="reading-progress" aria-hidden="true"></div><aside class="sidebar" aria-label="Chapter 7 navigation"><a href="../docker-tutorial.html" class="brand"><span class="brand-icon" aria-hidden="true">▦</span><span>THE DOCKER<br><b>JOURNEY</b></span></a><p class="sidebar-caption">Core Docker · Inside Docker</p><button class="mobile-menu" id="menu" aria-expanded="false" aria-controls="nav-content">Browse 34 sections ↓</button><div id="nav-content"><a class="back-overview" href="../docker-tutorial.html#chapter-07">← Full tutorial / Chapter 7</a><p class="nav-group">ARCHITECTURE & ISOLATION</p><nav id="toc">{nav}</nav></div></aside><div class="workspace"><div class="toolbar"><a href="../docker-tutorial.html#chapter-07">← Core Docker / Chapter 7</a><div><button id="theme" type="button" aria-label="Switch to dark theme">Dark mode</button><button id="print" type="button">Print / PDF</button></div></div><main id="main"><header class="approach-hero" id="top"><p class="eyebrow">CORE DOCKER / CHAPTER 07 / DEEP DIVE</p><h1>Docker architecture:<br>from request to runtime.</h1><p>Follow each request through the CLI, Engine, containerd, runtime, build system, and registry. Understand who owns the state, configures isolation, enforces policy, and carries application traffic.</p><div class="approach-meta"><span>{words:,} words</span><span>34 sections · 12 architecture diagrams · 7 inspection labs</span></div></header><article class="chapter approach-content" style="margin-top:25px">{body}<nav class="chapter-footer page-turns" aria-label="Adjacent chapters"><a href="../foundations/06-containers-deep-dive.html" rel="prev">← Chapter 6: container isolation</a><a href="../docker-tutorial.html#chapter-08" rel="next">Chapter 8: installation and lifecycle →</a></nav></article><footer class="book-footer"><span>THE DOCKER JOURNEY · CHAPTER 07</span><p>Trace the request. Find the owner. Verify the result.</p><a href="#top">Back to the beginning ↑</a></footer></main></div><div id="toast" role="status" aria-live="polite"></div><script>{js}</script></body></html>'''
    filename = '07-docker-architecture.html'
    (ROOT / 'core').mkdir(exist_ok=True)
    (ROOT / 'core' / filename).write_text(document)
    return filename, words


def build_image_page(css):
    source = (ROOT / 'images.md').read_text()
    headings = re.findall(r'^## (.+)$', source, re.M)
    nav = ''.join(f'<a href="#c09-s{i}"><span>9.{i}</span>{esc(title.split(" · ", 1)[-1])}</a>' for i,title in enumerate(headings,1))
    body = markdown(source, 9).replace('<h3 ', '<h2 ').replace('</h3>', '</h2>')
    js = (ROOT / 'approaches.js').read_text() + '\n' + (ROOT / 'vm.js').read_text()
    words = len(re.findall(r'\b[\w-]+\b', source))
    document = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="description" content="A technical deep dive into Docker images, OCI descriptors and manifests, platform indexes, filesystem layers, whiteouts, digests, snapshotters, copy-on-write, runtime isolation boundaries, and artifact verification."><title>Chapter 9 · Images: layers, identity, and architecture | The Docker Journey</title><style>{css}</style></head>
<body class="approach-page vm-page ct-page im-page"><a class="skip-link" href="#main">Skip to Chapter 9</a><div id="reading-progress" aria-hidden="true"></div><aside class="sidebar" aria-label="Chapter 9 navigation"><a href="../docker-tutorial.html" class="brand"><span class="brand-icon" aria-hidden="true">▦</span><span>THE DOCKER<br><b>JOURNEY</b></span></a><p class="sidebar-caption">Core Docker · Inside the image</p><button class="mobile-menu" id="menu" aria-expanded="false" aria-controls="nav-content">Browse 34 sections ↓</button><div id="nav-content"><a class="back-overview" href="../docker-tutorial.html#chapter-09">← Full tutorial / Chapter 9</a><p class="nav-group">ARCHITECTURE & ISOLATION</p><nav id="toc">{nav}</nav></div></aside><div class="workspace"><div class="toolbar"><a href="../docker-tutorial.html#chapter-09">← Core Docker / Chapter 9</a><div><button id="theme" type="button" aria-label="Switch to dark theme">Dark mode</button><button id="print" type="button">Print / PDF</button></div></div><main id="main"><header class="approach-hero" id="top"><p class="eyebrow">CORE DOCKER / CHAPTER 09 / DEEP DIVE</p><h1>Docker images:<br>layers, identity, and isolation.</h1><p>Follow image content from its OCI object graph to a running filesystem. Understand descriptors, digests, platforms, copy-on-write, and the boundary between packaged files and runtime isolation.</p><div class="approach-meta"><span>{words:,} words</span><span>34 sections · 12 architecture diagrams · 7 inspection labs</span></div></header><article class="chapter approach-content" style="margin-top:25px">{body}<nav class="chapter-footer page-turns" aria-label="Adjacent chapters"><a href="../docker-tutorial.html#chapter-08" rel="prev">← Chapter 8: installation and lifecycle</a><a href="../docker-tutorial.html#chapter-10" rel="next">Chapter 10: Dockerfiles →</a></nav></article><footer class="book-footer"><span>THE DOCKER JOURNEY · CHAPTER 09</span><p>Name the object. Verify the bytes. Understand the boundary.</p><a href="#top">Back to the beginning ↑</a></footer></main></div><div id="toast" role="status" aria-live="polite"></div><script>{js}</script></body></html>'''
    filename = '09-images-layers-digests.html'
    (ROOT / 'core').mkdir(exist_ok=True)
    (ROOT / 'core' / filename).write_text(document)
    return filename, words


def build_io_page(css, chapter, source_name, filename, title, deck, next_label, previous_label):
    source = (ROOT / source_name).read_text()
    headings = re.findall(r'^## (.+)$', source, re.M)
    nav = ''.join(f'<a href="#c{chapter:02}-s{i}"><span>{chapter}.{i}</span>{esc(heading.split(" · ", 1)[-1])}</a>' for i,heading in enumerate(headings,1))
    body = markdown(source, chapter).replace('<h3 ', '<h2 ').replace('</h3>', '</h2>')
    js = (ROOT / 'approaches.js').read_text() + '\n' + (ROOT / 'vm.js').read_text()
    words = len(re.findall(r'\b[\w-]+\b', source))
    kind = 'net' if chapter == 11 else 'st'
    previous = '../docker-tutorial.html#chapter-10' if chapter == 11 else '11-networking-deep-dive.html'
    following = '12-storage-deep-dive.html' if chapter == 11 else '../docker-tutorial.html#chapter-13'
    document = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="description" content="{esc(deck)}"><title>Chapter {chapter} · {esc(title)} | The Docker Journey</title><style>{css}</style></head>
<body class="approach-page vm-page ct-page {kind}-page"><a class="skip-link" href="#main">Skip to Chapter {chapter}</a><div id="reading-progress" aria-hidden="true"></div><aside class="sidebar" aria-label="Chapter {chapter} navigation"><a href="../docker-tutorial.html" class="brand"><span class="brand-icon" aria-hidden="true">▦</span><span>THE DOCKER<br><b>JOURNEY</b></span></a><p class="sidebar-caption">Core Docker · Architecture and isolation</p><button class="mobile-menu" id="menu" aria-expanded="false" aria-controls="nav-content">Browse {len(headings)} sections ↓</button><div id="nav-content"><a class="back-overview" href="../docker-tutorial.html#chapter-{chapter:02}">← Full tutorial / Chapter {chapter}</a><p class="nav-group">ARCHITECTURE & ISOLATION</p><nav id="toc">{nav}</nav></div></aside><div class="workspace"><div class="toolbar"><a href="../docker-tutorial.html#chapter-{chapter:02}">← Core Docker / Chapter {chapter}</a><div><button id="theme" type="button" aria-label="Switch to dark theme">Dark mode</button><button id="print" type="button">Print / PDF</button></div></div><main id="main"><header class="approach-hero" id="top"><p class="eyebrow">CORE DOCKER / CHAPTER {chapter} / DEEP DIVE</p><h1>{esc(title)}</h1><p>{esc(deck)}</p><div class="approach-meta"><span>{words:,} words</span><span>{len(headings)} sections · 12 architecture diagrams · 7 guided labs</span></div></header><article class="chapter approach-content" style="margin-top:25px">{body}<nav class="chapter-footer page-turns" aria-label="Adjacent chapters"><a href="{previous}" rel="prev">← {esc(previous_label)}</a><a href="{following}" rel="next">{esc(next_label)} →</a></nav></article><footer class="book-footer"><span>THE DOCKER JOURNEY · CHAPTER {chapter}</span><p>Follow the operation. Locate the boundary. Verify the contract.</p><a href="#top">Back to the beginning ↑</a></footer></main></div><div id="toast" role="status" aria-live="polite"></div><script>{js}</script></body></html>'''
    (ROOT / 'core').mkdir(exist_ok=True)
    (ROOT / 'core' / filename).write_text(document)
    return filename, words


def main():
    with zipfile.ZipFile(ROOT / 'docker-image-lab.zip', 'w', zipfile.ZIP_DEFLATED) as image_archive:
        for path in sorted((ROOT / 'image-lab').iterdir()):
            if path.is_file():
                image_archive.write(path, 'image-lab/' + path.name)
    source = (ROOT / "tutorial.md").read_text()
    pieces = re.split(r"^# (\d+) \| ([^\n|]+) \| (.+)$", source, flags=re.M)
    chapters = []
    for i in range(1, len(pieces), 4):
        n, group, title, body = pieces[i:i+4]
        chapters.append((int(n), group.strip(), title, body))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(LAB.iterdir()):
            if path.is_file():
                archive.writestr('docker-lab/' + path.name, path.read_bytes())
    (ROOT / 'docker-lab.zip').write_bytes(buf.getvalue())
    zip64 = base64.b64encode(buf.getvalue()).decode()
    nav = []
    sections = []
    previous_group = None
    for n, group, title, body in chapters:
        if group != previous_group:
            nav.append(f'<p class="nav-group">{esc(group)}</p>')
            previous_group = group
        nav.append(f'<a href="#chapter-{n:02}" data-chapter="{n:02}"><span>{n:02}</span>{esc(title)}<i aria-hidden="true"></i></a>')
        sections.append(f'<section class="chapter" id="chapter-{n:02}" data-num="{n:02}"><header class="chapter-header"><p class="eyebrow">{esc(group)} <span>/ {n:02}</span></p><h2>{esc(title)}</h2></header>{markdown(body,n)}<footer class="chapter-footer"><button type="button" class="complete" data-num="{n:02}" aria-pressed="false">Mark chapter complete</button><a href="'+ (f'#chapter-{n+1:02}' if n < 28 else '#top') +'">'+('Next chapter →' if n < 28 else 'Back to the beginning ↑')+'</a></footer></section>')
    word_count = len(re.findall(r"\b[\w-]+\b", source + (ROOT / 'virtual-machines.md').read_text() + (ROOT / 'containers.md').read_text() + (ROOT / 'docker-architecture.md').read_text() + (ROOT / 'images.md').read_text() + (ROOT / 'networking.md').read_text() + (ROOT / 'storage.md').read_text()))
    css = '\n'.join((ROOT / filename).read_text() for filename in ['tutorial.css', 'approaches.css', 'vm.css', 'containers.css'])
    js = (ROOT / 'tutorial.js').read_text()
    document = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="description" content="A complete technical Docker tutorial: local development, VMs, containers, practical labs, Linux internals, security and production operations."><title>The Docker Journey · From localhost to production</title><style>{css}</style></head>
<body><a class="skip-link" href="#main">Skip to tutorial</a><div id="reading-progress" aria-hidden="true"></div>
<aside class="sidebar" aria-label="Tutorial navigation"><a href="#top" class="brand"><span class="brand-icon" aria-hidden="true">▦</span><span>THE DOCKER<br><b>JOURNEY</b></span></a><p class="sidebar-caption">A technical field guide</p><button class="mobile-menu" id="menu" aria-expanded="false" aria-controls="nav-content">Browse 28 chapters ↓</button><div id="nav-content"><label class="search-label" for="search">Search chapters & concepts</label><div class="search-wrap"><input id="search" type="search" placeholder="Try “volume” or “kernel”…" autocomplete="off"><button id="clear-search" type="button" aria-label="Clear search">×</button></div><p id="search-status" role="status"></p><nav id="toc">{''.join(nav)}</nav><div class="completion"><span id="completion-label">0 / 28 completed</span><progress id="completion-progress" value="0" max="28">0 of 28</progress><button id="reset-progress" type="button">Reset reading progress</button></div></div></aside>
<div class="workspace"><div class="toolbar"><span>LEARN / BUILD / UNDERSTAND</span><div><button id="theme" type="button" aria-label="Switch to dark theme">Dark mode</button><button id="print" type="button">Print / PDF</button></div></div><main id="main"><header class="hero" id="top"><div class="hero-grid" aria-hidden="true"></div><p class="eyebrow">FROM FIRST PRINCIPLES TO PRODUCTION</p><h1>The Docker<br><em>journey.</em></h1><p class="hero-deck">From “it works on my machine” to an environment you can build, explain, ship, and recover.</p><div class="hero-tags"><span>28 chapters</span><span>Beginner → Expert</span><span>Hands-on Python + PostgreSQL</span></div><div class="hero-route" aria-label="Learning journey"><span>LOCALHOST</span><b>→</b><span>VIRTUAL MACHINES</span><b>→</b><span>CONTAINERS</span><b>→</b><span>PRODUCTION</span></div></header>
<div class="intro-panel"><div><span class="eyebrow">YOUR OFFLINE LEARNING KIT</span><h2>Read the idea. Run the experiment.</h2><p>Original explanations, architecture diagrams, a complete two-service lab, failure drills, and 10 interactive concept checks. Explore nine Chapter 4 companion pages and full architecture deep dives for Chapters 5, 6, 7, 9, 11, and 12, including an offline OCI image lab and detailed networking and storage labs.</p><p class="edition">Core research: 15 Nov 2026 · Chapters 6, 7, 9, 11, 12 expanded: 16 Nov 2026 · Main tutorial: approximately {word_count//1000:,},000 words plus source listings · Dedicated approach, VM, container, Docker, image, networking, and storage architecture pages</p></div><a class="download" download="docker-lab.zip" href="data:application/zip;base64,{zip64}"><span aria-hidden="true">↓</span> Download the lab<small>Python · Dockerfiles · Compose · SQL</small></a></div>
<div class="learning-path"><a href="#chapter-01"><b>01—06</b><span>Understand the journey</span></a><a href="#chapter-07"><b>07—15</b><span>Build your foundation</span></a><a href="#chapter-16"><b>16—24</b><span>Engineer for production</span></a><a href="#chapter-25"><b>25—28</b><span>Practice & reference</span></a></div>
<noscript><div class="note">All tutorial text, source code, diagrams, and the lab download work without JavaScript. Search, copy buttons, themes, progress tracking, and quiz scoring require JavaScript. Answers remain available under each explanation.</div></noscript>
{''.join(sections)}<footer class="book-footer"><span>THE DOCKER JOURNEY</span><p>Understand the boundary. Make the inputs explicit. Test the recovery.</p><a href="#top">Back to top ↑</a></footer></main></div><div id="toast" role="status" aria-live="polite"></div><script>{js}</script></body></html>'''
    (ROOT / 'docker-tutorial.html').write_text(document)
    pages = build_approach_pages(css)
    vm_filename, vm_words = build_vm_page(css)
    ct_filename, ct_words = build_container_page(css)
    dk_filename, dk_words = build_docker_page(css)
    im_filename, im_words = build_image_page(css)
    net_filename, net_words = build_io_page(css, 11, 'networking.md', '11-networking-deep-dive.html', 'Docker networking: namespaces, packets, and service boundaries.', 'Trace a request through DNS, sockets, veth pairs, bridges, routing, firewalls, NAT, overlays, and platform backends. Understand what each component isolates and what remains shared.', 'Chapter 12: storage and persistence', 'Chapter 10: Dockerfiles')
    st_filename, st_words = build_io_page(css, 12, 'storage.md', '12-storage-deep-dive.html', 'Docker storage: filesystems, persistence, and recovery.', 'Follow files through mount namespaces, writable layers, bind mounts, volumes, identity checks, page cache, durable writes, and tested recovery. Separate private views from shared data.', 'Chapter 13: Compose', 'Chapter 11: networking')
    with zipfile.ZipFile(ROOT / 'docker-tutorial-complete.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.write(ROOT / 'docker-tutorial.html', 'docker-tutorial.html')
        archive.write(ROOT / 'docker-lab.zip', 'docker-lab.zip')
        for page in pages:
            archive.write(ROOT / 'foundations' / page['filename'], 'foundations/' + page['filename'])
        archive.write(ROOT / 'foundations' / vm_filename, 'foundations/' + vm_filename)
        archive.write(ROOT / 'foundations' / ct_filename, 'foundations/' + ct_filename)
        archive.write(ROOT / 'core' / dk_filename, 'core/' + dk_filename)
        archive.write(ROOT / 'core' / im_filename, 'core/' + im_filename)
        archive.write(ROOT / 'core' / net_filename, 'core/' + net_filename)
        archive.write(ROOT / 'core' / st_filename, 'core/' + st_filename)
        archive.write(ROOT / 'docker-image-lab.zip', 'docker-image-lab.zip')
        archive.writestr('READ-ME.txt', 'Extract the whole archive, then open docker-tutorial.html in a browser. Keep both the foundations and core folders beside it so all Chapter 4 companion pages and the Chapter 5, 6, 7, 9, 11, and 12 deep dives remain linked. Chapters 5, 6, 7, 9, 11, and 12 are also included in full in the main document. Each page includes its own styles and scripts. External reference links and terminal package downloads require internet access. The web-app lab archive is embedded in the main HTML. The separate docker-image-lab.zip contains the Python-only OCI teaching lab and is also embedded in Chapter 9.\n')
    print(json.dumps({'chapters': len(chapters), 'approach_pages': len(pages), 'vm_sections': 28, 'vm_words': vm_words, 'container_sections': 36, 'container_words': ct_words, 'docker_sections': 34, 'docker_words': dk_words, 'image_sections': 34, 'image_words': im_words, 'network_sections': 34, 'network_words': net_words, 'storage_sections': 36, 'storage_words': st_words, 'source_words': word_count, 'approach_words': len(re.findall(r'\b[\w-]+\b', (ROOT / 'approaches.md').read_text())), 'html_bytes': len(document.encode()), 'lab_zip_bytes': len(buf.getvalue())}))


if __name__ == '__main__':
    main()
