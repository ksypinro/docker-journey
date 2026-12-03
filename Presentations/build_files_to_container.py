"""Build 'Files to Containers.html'. Run: python3 build_files_to_container.py"""
from deck_kit import *  # noqa: F403

# ---------------------------------------------------------------- slides

MAIN_COUNT = len(SLIDES)  # slides already added when another deck imports this file

P1, P2, P3, P4 = "PART 1 · FILES AND PROCESSES", "PART 2 · IMAGES", "PART 3 · CONTAINERS", "PART 4 · DATA AND CHANGE"

# 1 title
pts = [(110, 110, "files"), (420, 240, "process"), (190, 400, "image"), (520, 510, "container")]
g = "".join(f'<path d="M{a[0]},{a[1]} C{a[0]},{(a[1]+b[1])/2} {b[0]},{(a[1]+b[1])/2} {b[0]},{b[1]}" fill="none" stroke="{AQUA}" stroke-width="4" stroke-dasharray="9 9"/>'
            for a, b in zip(pts, pts[1:]))
for i, (x, y, t) in enumerate(pts):
    last = i == 3
    g += f'<circle cx="{x}" cy="{y}" r="52" fill="{ORANGE if last else "#2a5c66"}" stroke="{AQUA}" stroke-width="{0 if last else 3}"/>'
    g += text(x, y + 9, str(i + 1), NAVY if last else PAPER, 600, 28)
    g += text(x + 74, y + 9, t, MIST, 400, 28, "start")
slide("From files to a running container",
      "SAY: We take one tiny web app and follow it all the way: files on a disk, then a running process, then an image, then a container. Every new word is explained the first time it appears. You do not need to know Docker or Python.",
      div(128, 290, 800, "THE DOCKER JOURNEY · HANDS-ON", 24, MONO, AQUA, 600, "letter-spacing:2px")
      + f'<h1 style="position:absolute;left:128px;top:336px;width:820px;margin:0;font:600 96px/1.05 {SANS};color:{PAPER}">From files to a running container</h1>'
      + div(128, 590, 780, "One tiny web app. Every step from a folder on your laptop to a container you can start, stop and replace.", 36, SANS, MIST)
      + panel(992, 230, 800, 620, DEEP) + svg(992, 230, g), dark=True)

# 2 agenda
cs = cards(290, [("01", "Files and processes", "What changes when you run a program"),
                 ("02", "Why copying fails", "Same file, different computer"),
                 ("03", "Images", "Pack the app with everything it needs"),
                 ("04", "Containers", "Run it, and reach it from your laptop"),
                 ("05", "Data", "What survives, and what disappears"),
                 ("06", "Change", "How to update a running app")], 533, 32, 260)
slide("What you will be able to do",
      "SAY: By the end you can explain each of these and do it yourself. Each idea is followed by a short live demo. BEFORE YOU START: open Docker, open a terminal in Presentations/journey-lab, make sure port 8080 is free, and run docker pull python:3.12-slim.",
      head("BY THE END", "Six things you will be able to explain", True) + "".join(cs[:2]), cs[2:], dark=True)

# 3 the app
fw = 370
files = [("app.py", "the program", MINT), ("greeting.txt", "words it replies", PEACH),
         ("requirements.txt", "libraries needed", MINT), ("Dockerfile", "recipe, for later", GREY)]
groups = [[rect(40, 40, 1584, 520, PAPER, TEAL), text(80, 92, "folder: journey-lab/", TEAL, 600, 28, "start"),
           box(80, 150, fw - 10, 200, files[0][0], files[0][1], files[0][2])]]
for i, (a, b, c) in enumerate(files[1:], 1):
    groups.append([box(80 + i * (fw + 12), 150, fw - 10, 200, a, b, c)])
groups.append([box(80, 410, 1504, 100, "nothing is running yet", None, "none", NAVY, SLATE, True)])
wide("Meet Journey: four files in a folder", P1, "Meet Journey: four files in a folder",
     "SAY: This is our whole app. app.py is the program. greeting.txt holds the words it sends back, so we can change the greeting without touching code. requirements.txt names the library it needs: Flask, pinned to one exact version. The Dockerfile comes later. Right now nothing is answering anyone. (There is also a small .dockerignore file; we meet it with the Dockerfile.)",
     groups, "Files are like a recipe in a drawer. Nothing happens until someone cooks.")

# 4 app.py
rows("What the app does", P1, "Inside app.py: four small jobs",
     "SAY: You do not need to read Python. Just know the four jobs. Point out the last one: by default it only listens on 127.0.0.1, which means this computer only. We will need that detail later. Note: Flask's built-in server is for learning, not for real users.",
     [('@app.get("/")', "*Wait* for someone to visit the page", None),
      ('log.write(datetime.now()...)', "*Note* the visit time in `data/visits.log`", None),
      ('return GREETING.read_text()', "*Reply* with the words in `greeting.txt`", None),
      ('app.run(host=HOST, port=PORT)', "*Listen* on `127.0.0.1:8080` unless told otherwise", None)],
     ("CODE", "WHAT IT DOES"), "Remember `visits.log`. Later it shows us which data a container keeps.")

# 5 process
wide("Running it creates a process", P1, "Running it creates a process",
     "SAY: When you run the app, the operating system starts Python. Python reads app.py. A program that is running is called a process, and it gets a number, the process ID. It waits at port 8080; a port is a numbered door. The kernel is the core of the operating system: it hands out processor time, memory, files and network. All processes share one kernel. Remember that: containers depend on it.",
     [[box(50, 70, 340, 150, "files on disk", "app.py ...", PEACH)],
      [arrow(390, 145, 620, 145, "you run it"), box(620, 70, 380, 150, "Python starts", "reads app.py", GREY)],
      [arrow(1000, 145, 1230, 145, "becomes"), box(1230, 70, 384, 150, "process", "waiting on port 8080", MINT, stroke=TEAL)],
      [box(620, 300, 380, 110, "curl (a visitor)", None, PAPER, stroke=SLATE), arrow(1000, 355, 1400, 224, "asks for the page", dy=32, dx=140),
       text(810, 450, "gets: Hello from Journey", TEAL, 600)],
      [box(50, 490, 1564, 80, "KERNEL · shares out CPU, memory, files, network", None, NAVY, PAPER)]],
     "A *process* is a program that is running. All processes on a computer share one *kernel*.")

# 6 demo 1
rows("Demo 1: run it without Docker", "DEMO 1 · NO DOCKER YET", "Run the app directly",
     "DO: Work in Presentations/journey-lab. Use a second terminal for step 4. IMPORTANT: press Ctrl+C at the end, because the container needs port 8080 later. If the port is busy, find the owner with: lsof -nP -iTCP:8080 -sTCP:LISTEN. Windows: use py -m venv .venv, then .venv\\Scripts\\python.exe, and curl.exe. The 'development server' warning is normal. The process number will be different each time.",
     [("python3 -m venv .venv", "Makes a private Python folder", None),
      (".venv/bin/python -m pip install \\\n  -r requirements.txt", "Installs Flask into that folder", "Successfully installed ... flask-3.1.3"),
      (".venv/bin/python app.py", None, "Journey is process 98024,\nlistening on 127.0.0.1:8080"),
      ("curl http://127.0.0.1:8080/", "In a second terminal", "Hello from Journey"),
      ("Ctrl+C", "Stops the process and frees port 8080", None)],
     ("TYPE THIS", "WHAT HAPPENS"), demo=True)

# 7 copy fails
def machine(x, name, items, result, ok):
    s = rect(x, 30, 660, 540, PAPER, TEAL if ok else BROWN) + text(x + 330, 82, name, TEAL if ok else "#a85a12", 600, 28)
    for i, (t, good) in enumerate(items):
        s += box(x + 40, 112 + i * 100, 580, 82, t, None, MINT if good else PEACH, stroke="none" if good else BROWN, dash=not good, bold=False)
    return s + box(x + 40, 430, 580, 110, *result, TEAL if ok else BROWN, PAPER)
wide("Why copying the file is not enough", "PART 1 · WORKS ON MY MACHINE", "Why copying the file is not enough",
     "SAY: The file is identical. What is around it is not. DO (optional): run python3 app.py outside the private folder. If Flask is not installed there you get exactly this error. It is the missing library that breaks it here, but an old Python version or a missing system file can break an app in the same way.",
     [[machine(40, "your laptop", [("Python 3.12", True), ("Flask installed", True), ("app.py", True)], ("it works", "Hello from Journey"), True)],
      [arrow(716, 300, 948, 300, "copy app.py")],
      [machine(964, "another computer", [("Python, other version", False), ("Flask missing", False), ("app.py (same file)", True)], ("it fails", "No module named 'flask'"), False)]],
     "An app needs more than its own files. An *image* packs the rest with it.")

# 8 image
lay = lambda i, t, s, f, st="none": box(60, 470 - i * 118, 662, 100, t, s, f, stroke=st)
split("An image packs the app with its needs", P2, "An image packs the app with its needs",
      "SAY: Build it up from the bottom. Base: small Linux files and Python. Then Flask. Then our files. On top, the start settings. It is stored data. Nothing is running. It has no kernel of its own; it borrows the kernel of the computer that runs it. A Linux image needs a Linux kernel and a matching processor type, for example arm64 or amd64.",
      [("At the bottom: small *Linux files and Python*", [lay(0, "base", "Linux files + Python 3.12", GREY)]),
       ("Next: the *libraries* the app needs", [lay(1, "libraries", "Flask 3.1.3", MINT)]),
       ("Then *our files*, plus how to start the app", [lay(2, "our files", "app.py, greeting.txt", MINT, TEAL), lay(3, "start settings", "run: python app.py", PEACH)]),
       ("*Not inside:* a kernel, or anything running", [box(60, 22, 662, 70, "no kernel · nothing running", None, "none", "#a85a12", BROWN, True)])],
      "image = files + settings, frozen")

# 9 Dockerfile
rows("The Dockerfile is the recipe", P2, "The Dockerfile is the recipe",
     "SAY: Docker follows this from top to bottom. The order matters: libraries change rarely, so they come early and can be reused. Our own files change often, so they come late. COPY is a snapshot: later edits do not reach an image that is already built. .dockerignore lists files that must never be copied, such as data and .venv. python:3.12-slim is a label that can later point at a newer build; for strict repeat builds, pin the digest. The real file also has EXPOSE 8080, which only documents the port, and opens nothing.",
     [("FROM python:3.12-slim\nWORKDIR /app", "Start from small Linux + Python; work in `/app`", None),
      ("COPY requirements.txt ./\nRUN pip install ... -r requirements.txt", "Install the *libraries*", None),
      ("RUN useradd journey && mkdir data ...\nUSER journey", "Run as a *normal user*, not the all-powerful root", None),
      ("COPY app.py greeting.txt ./", "Take a *snapshot* of our files", None),
      ('ENV HOST=0.0.0.0\nCMD ["python", "app.py"]', "Listen on every address the container has; the *start command*", None)],
     ("RECIPE (MAIN LINES)", "WHAT IT DOES"), "Each line that changes files adds a layer. Lines that did not change are reused, so rebuilding is fast.")

# 10 build
wide("docker build turns the recipe into an image", P2, "docker build turns the recipe into an image",
     "SAY: Input: the recipe plus the folder. Work: docker build runs each line. Output: an image. It gets two names. The tag is a label people can read, and it can be moved to another image. The ID is a fingerprint of the content: change one byte and it changes. After a push, a registry uses a similar fingerprint called a digest.",
     [[box(50, 120, 400, 160, "Dockerfile + files", "the folder", PEACH)],
      [arrow(450, 200, 620, 200, "in"), box(620, 120, 420, 160, "docker build", "runs each line", NAVY, PAPER)],
      [arrow(1040, 200, 1210, 200, "out"), box(1210, 120, 400, 160, "image", "layers + settings", MINT, stroke=TEAL)],
      [arrow(1330, 280, 1120, 390), box(830, 390, 380, 130, "tag: journey:1.0", "label, can move", PAPER, stroke=SLATE)],
      [arrow(1450, 280, 1450, 390), box(1260, 390, 370, 130, "ID: sha256:6ca3...", "fingerprint, fixed", PAPER, stroke=SLATE)]],
     "A *tag* is like a name badge: it can be moved. An *ID* is like a fingerprint: it cannot.")

# 11 demo 2
rows("Demo 2: build and look inside", "DEMO 2 · IMAGES", "Build the image and look inside",
     "DO: First check that Docker is running. The first build downloads things and is slower. Run step 2 again: finished lines say CACHED. Say clearly: nothing is running yet. In image history you will also see lines of size 0B, such as CMD and ENV. They are settings, not files. Image ID and size will differ on your computer. IF IT BREAKS: 'Cannot connect to the Docker daemon' means Docker is not started.",
     [("docker version", "Shows a *Client* and a *Server* part", None),
      ("docker build -t journey:1.0 .", "Six numbered steps. Run it again: `CACHED`", "[1/6] ... [6/6]"),
      ("docker image ls journey", "One row. It is stored, not running", "journey:1.0   223MB"),
      ("docker image history journey:1.0", "The layers, newest at the top", "COPY app.py greeting.txt ./"),
      ("docker image inspect --format \\\n  '{{.Config.Cmd}}' journey:1.0", "The saved start command", "[python app.py]")],
     ("TYPE THIS", "WHAT HAPPENS"), "*If it breaks:* “failed to read dockerfile” means you are in the wrong folder.", demo=True)

# 12 registry
wide("A registry moves images between computers", P2, "A registry moves images between computers",
     "SAY: So far the image is only on this laptop. A registry is an online store for images. Examples: Docker Hub, GitHub Container Registry, Amazon ECR. Upload is called push, download is called pull. Pulling the same digest always gives the same bytes. The registry never runs the image, and visitors never go through it.",
     [[box(60, 220, 360, 160, "your laptop", "has journey:1.0", MINT, stroke=TEAL)],
      [arrow(420, 300, 660, 300, "push (upload)", dy=-22), box(660, 200, 380, 200, "REGISTRY", ["stores images", "does not run them"], NAVY, PAPER)],
      [arrow(1040, 260, 1260, 150, "pull", dy=-18), box(1260, 70, 350, 150, "server A", "same image", PEACH),
       arrow(1040, 340, 1260, 450, "pull", dy=38), box(1260, 380, 350, 150, "server B", "same image", PEACH)]],
     "Every computer that pulls the same image gets the same app and the same surroundings.")

# 13 container start
wide("What happens when a container starts", P3, "What happens when a container starts",
     "SAY: Three things happen, then the app starts. One: Docker stacks the read-only image layers and adds a thin, empty writable layer on top. Two: it gives the process its own view. Linux calls this namespaces. Three: if you ask, it sets limits. Linux calls this cgroups. With no limit set, the app may use whatever is free. The result is still just a process.",
     [[box(40, 230, 290, 140, "image", "read-only", PEACH), arrow(330, 300, 430, 300), box(430, 230, 270, 140, "docker run", None, NAVY, PAPER),
       rect(850, 20, 790, 560, PAPER, TEAL, True), text(1245, 62, "container web1", TEAL, 600)],
      [arrow(700, 270, 890, 150), num(790, 160, 1), box(890, 90, 440, 120, "its own files", "image + writable layer")],
      [arrow(700, 300, 890, 300), num(790, 300, 2), box(890, 240, 440, 120, "its own view", "namespaces")],
      [arrow(700, 330, 890, 450), num(790, 440, 3), box(890, 390, 440, 120, "limits, if you set them", "cgroups", PEACH)],
      [arrow(1330, 150, 1400, 270), arrow(1330, 300, 1400, 300), arrow(1330, 450, 1400, 330),
       box(1400, 235, 220, 130, "app.py", "a process", TEAL, PAPER)]],
     "A container is a normal process with its own files, its own view, and limits if you set them.")

# 14 vm
def stack(x, name, kids, mid, bottom, sub):
    s = text(x + 365, 62, name, TEAL, 600, 28)
    n = len(kids)
    kw = (730 - (n - 1) * 20) / n
    for i, k in enumerate(kids):
        s += box(x + i * (kw + 20), 100, kw, 190, *k, stroke=TEAL)
    s += box(x, 315, 730, 100, mid, sub, NAVY, PAPER)
    return s + box(x, 440, 730, 100, bottom, None, GREY)
wide("A container is not a virtual machine", P3, "A container is not a virtual machine",
     "SAY: Containers on one computer share one kernel. A virtual machine starts a whole operating system with its own kernel. That is why a container starts about as fast as a process. The price: a serious kernel problem can affect every container. On Mac and Windows, Docker Desktop runs one small Linux virtual machine, and all your containers share its kernel.",
     [[stack(50, "Containers", [("web1", "app"), ("web2", "app"), ("other", "app")], "one shared kernel", "computer", None)],
      [stack(884, "Virtual machines", [("VM 1", ["app", "own OS + kernel"]), ("VM 2", ["app", "own OS + kernel"])], "hypervisor", "computer", "pretends to be hardware")]],
     "Containers share one kernel. Each virtual machine brings its own.")

# 15 ports
wide("Two doors: how a visitor gets in", P3, "Two doors: how a visitor gets in",
     "SAY: This trips up almost everyone. A container has its own network, so it has its own 127.0.0.1. Door one is on your laptop; -p connects it to door two on the container. The visitor arrives at the container's own address, not at its private 127.0.0.1. So the app must listen on 0.0.0.0, which means every address the container has. We put 127.0.0.1 in front of -p so only this laptop can reach it. Without it, Docker opens the port on every address of your computer. OPTIONAL PROOF: docker run -d --name broken -e HOST=127.0.0.1 -p 127.0.0.1:8081:8080 journey:1.0, then curl http://127.0.0.1:8081/ gives 'Empty reply from server'. Afterwards: docker rm -f broken.",
     [[rect(30, 30, 1604, 540, PAPER, SLATE), text(70, 80, "your laptop", SLATE, 600, 26, "start"),
       box(70, 220, 240, 120, "visitor", "curl", GREY)],
      [arrow(310, 280, 440, 280), box(440, 200, 320, 160, "door 1", ["127.0.0.1:8080", "on your laptop"], PEACH, stroke=BROWN)],
      [rect(1010, 60, 590, 480, PANEL, TEAL), text(1305, 106, "container web1", TEAL, 600, 26),
       arrow(760, 280, 1050, 280, "-p connects them", color=TEAL, dx=-20), box(1050, 200, 290, 160, "door 2", ["port 8080", "in the container"], MINT, stroke=TEAL)],
      [arrow(1340, 280, 1400, 280), box(1400, 220, 180, 120, "app", "0.0.0.0", TEAL, PAPER)],
      [box(1050, 410, 530, 100, "container's own 127.0.0.1", "visitors never arrive here", "none", "#a85a12", BROWN, True)]],
     "`-p` connects the doors. The app must listen on `0.0.0.0`, or the visitor gets no answer.")

# 16 demo 3
rows("Demo 3: run the container", "DEMO 3 · CONTAINERS", "Run the container",
     "DO: Make sure the app from demo 1 is stopped. Explain step 1: -d runs in the background, --name gives it a name, -p connects the doors. In step 4 the process number is 1, because in its own view it is the first process. In step 5 the user is journey, not root: that is the USER line in the recipe. IF THE NAME IS TAKEN: docker rm -f web1.",
     [("docker run -d --name web1 \\\n  -p 127.0.0.1:8080:8080 journey:1.0", "Starts `web1` in the background", None),
      ("curl http://127.0.0.1:8080/", None, "Hello from Journey"),
      ("docker ps", "Look at the PORTS column", "127.0.0.1:8080->8080/tcp"),
      ("docker logs web1", None, "Journey is process 1,\nlistening on 0.0.0.0:8080"),
      ("docker exec web1 whoami", "Runs one extra command inside", "journey")],
     ("TYPE THIS", "WHAT HAPPENS"), "*If it breaks:* “address already in use” means port 8080 is taken. Stop demo 1, or use `127.0.0.1:8081:8080`.", demo=True)

# 17 writable
wide("The writable layer is temporary", P4, "The writable layer is temporary",
     "SAY: When the app writes visits.log, it goes in the container's own writable layer. It does not change the image. Stop and start: same container, the file is still there. Remove it and start a new one: new, empty layer, so the file is gone.",
     [[box(40, 110, 310, 160, "web1 running", "writes visits.log", MINT, stroke=TEAL)],
      [arrow(350, 165, 520, 165, "stop"), arrow(520, 225, 350, 225, "start", dy=34), box(520, 110, 310, 160, "web1 stopped", "file still there", PEACH)],
      [arrow(830, 190, 980, 190, "rm"), box(980, 110, 270, 160, "web1 removed", "file is gone", "none", "#a85a12", BROWN, True)],
      [arrow(1250, 190, 1380, 190, "run"), box(1380, 110, 250, 160, "web2 (new)", "starts empty", MINT, stroke=TEAL)],
      [box(40, 400, 1590, 110, "image journey:1.0", "read-only: never changes through all of this", NAVY, PAPER)]],
     "Stop and start *keeps* the file. Remove and run again *loses* it.")

# 18 demo 4
rows("Demo 4: lose the file on purpose", "DEMO 4 · DATA", "Lose the file on purpose",
     "DO: In step 1 you see one line per visit, including the visit from demo 3. docker stop can take about 10 seconds; this small app does not react to the polite stop signal, so Docker ends it (Exited 137). That is expected. IMPORTANT in step 5: read the file BEFORE you curl web2. One visit creates the file again and spoils the demo. The error is the lesson.",
     [("curl http://127.0.0.1:8080/\ndocker exec web1 cat data/visits.log", "One line for each visit", "2026-12-03T16:47:12"),
      ("docker stop web1\ndocker ps -a", "Stopped, but still listed", "web1   Exited"),
      ("docker start web1\ndocker exec web1 cat data/visits.log", "*Same container:* the lines are still there", "2026-12-03T16:47:12"),
      ("docker rm -f web1", "Removes the container and its file", None),
      ("docker run -d --name web2 \\\n  -p 127.0.0.1:8080:8080 journey:1.0\ndocker exec web2 cat data/visits.log", "*New container:* the file is gone", "No such file or directory")],
     ("TYPE THIS", "WHAT HAPPENS"), "Read the file *before* you visit web2. A visit would create a new file.", demo=True)

# 19 volume
split("Keep important data in a volume", P4, "Keep important data in a volume",
      "SAY: A volume is storage that Docker keeps outside the container. Remove the container, and the volume stays. OPTIONAL DEMO (uses port 8081 so web2 can stay up): docker run -d --name vol1 -p 127.0.0.1:8081:8080 -v journey-data:/app/data journey:1.0 ; curl http://127.0.0.1:8081/ ; docker rm -f vol1 ; run the same docker run with --name vol2 ; docker exec vol2 cat data/visits.log shows the earlier visit. Clean up: docker rm -f vol2 ; docker volume rm journey-data. A volume is not a backup: it still lives on this computer.",
      [("A container's own layer *goes away* with it", [box(60, 60, 300, 130, "web1", "removed", "none", "#a85a12", BROWN, True)]),
       ("A *volume* lives outside the container", [box(211, 330, 360, 120, "volume", "journey-data", TEAL, PAPER, r=60), arrow(210, 190, 320, 326, None, BROWN, True)]),
       ("A new container can use the *same volume*", [box(422, 60, 300, 130, "web2", "new container", MINT, stroke=TEAL), arrow(572, 190, 462, 326, None, TEAL)]),
       ("Add it with `-v journey-data:/app/data`", [box(60, 500, 662, 80, "visits.log survives", None, PEACH, bold=True)])],
      "a volume is storage, not a backup")

# 20 demo 5
rows("Demo 5: change the greeting", "DEMO 5 · CHANGE", "Change the greeting, then clean up",
     "DO: Edit greeting.txt to: Hello from Journey 1.1. Ask the room what curl will say before you press Enter. In step 2 point at the CACHED lines: only the last COPY runs again. Clean up only what we made. Avoid docker system prune: it deletes other people's work and other projects too. AFTER THE TALK: set greeting.txt back to Hello from Journey. Docker may refuse to remove an image while a container still uses it.",
     [("(edit greeting.txt, then)\ncurl http://127.0.0.1:8080/", "*Unchanged.* The image holds the old copy", "Hello from Journey"),
      ("docker build -t journey:1.1 .", "Steps 2 to 5 are `CACHED`; only the last runs", "[6/6] COPY app.py greeting.txt ./"),
      ("docker rm -f web2\ndocker run -d --name web3 \\\n  -p 127.0.0.1:8080:8080 journey:1.1", "Swap the old container for a *new* one", None),
      ("curl http://127.0.0.1:8080/", None, "Hello from Journey 1.1"),
      ("docker rm -f web3\ndocker image rm journey:1.0 journey:1.1", "Clean up only what we made", None)],
     ("TYPE THIS", "WHAT HAPPENS"), "To change an app: build a *new image*, then start a *new container*.", demo=True)

# 21 check
def qa(y, q, a):
    return (panel(128, y, 1664, 150, DEEP) + div(168, y + 46, 1200, rich(q), 38, SANS, PAPER),
            div(1330, y + 46, 420, e(a), 38, MONO, ORANGE, 600, "text-align:right"))
q = [qa(300, "Stop `web1`, then start it again. Is `visits.log` still there?", "yes"),
     qa(474, "Remove `web1`, then run a new `web2`. Is it there?", "no"),
     qa(648, "Edit `greeting.txt` on the laptop. Does the container change?", "no")]
slide("Check yourself",
      "DO: Give people 20 seconds to think, and take a show of hands. Each click shows one answer. WHY: 1) Yes: same container, so same writable layer. 2) No: a new container starts with an empty layer, and we used no volume. 3) No: the image holds a snapshot taken at build time.",
      head("CHECK YOURSELF", "Yes or no?", True) + "".join(a for a, _ in q),
      [b for _, b in q] + [div(128, 840, 1664, "Same container keeps its file. New container starts empty. An image never changes.", 34, SANS, MIST)], dark=True)

# 22 summary
wide("The whole journey in one picture", "THE WHOLE PICTURE", "The whole journey in one picture",
     "SAY: Walk through it once more. The same files can take two paths. Top: run them directly and get a process. Bottom: build them into an image. The image can go to a registry, and it can be run as a container. An image is built from files and a recipe. (Detail: docker commit can save a container's files as an image, but a recipe is the better habit because others can repeat it.)",
     [[box(40, 220, 280, 150, "files", "app.py ...", PEACH)],
      [arrow(320, 260, 520, 130, "python", dy=-28, dx=-20), box(520, 60, 340, 130, "process", "on your laptop", GREY)],
      [arrow(320, 330, 520, 440, "docker build", dy=48, dx=-60), box(520, 380, 340, 130, "image", "frozen package", MINT, stroke=TEAL)],
      [arrow(860, 420, 1200, 290, "docker run", dy=-32, dx=-10), box(1200, 190, 400, 160, "container", ["a process with", "its own view"], TEAL, PAPER)],
      [arrow(860, 470, 1200, 480, "push / pull", dy=40), box(1200, 420, 400, 120, "registry", "stores and shares", NAVY, PAPER)]],
     "Same files, two paths. The image makes the app run the same way elsewhere.")

# 23 takeaways
tk = cards(300, [("FILES", "Do nothing until they run", "Running them makes a process"),
                 ("IMAGE", "A frozen package", "App + libraries + start settings"),
                 ("CONTAINER", "A process with its own view", "It shares the kernel"),
                 ("DATA", "Use a volume to keep it", "Removing a container loses its layer")], 392, 32, 350)
slide("Four ideas to take home",
      "SAY: If you remember only four things, remember these. NEXT: many containers working together, with Compose, networks and volumes, or on many computers with Kubernetes. For the inner workings, see the Containers Deep Dive deck.",
      head("TAKE HOME", "Four ideas to take home", True) + tk[0],
      tk[1:] + [div(128, 720, 1664, "Next: many containers working together.", 36, SANS, MIST)], dark=True)

if __name__ == "__main__":
    build("Files to Containers")
