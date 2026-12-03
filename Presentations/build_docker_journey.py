"""Build 'Docker Journey Complete.html'. Run: python3 build_docker_journey.py

Joins two decks into one story:
  - 'Docker Journey Foundations.html'  (diagrams are taken from the file itself)
  - build_physical_to_containers.py    (which already includes the hands-on slides)
Neither of those decks is changed.
"""
import html as H

from deck_kit import *  # noqa: F403
import deck_kit
import build_physical_to_containers as main

# show these note labels as separate paragraphs in the presenter window
deck_kit.PRESENTER = deck_kit.PRESENTER.replace("DO|WHY", "DETAIL|NOTE|LIMITS|CAUTION|TRY IT|REAL EXAMPLE|TWO LIMITS|DO|WHY")

talk = {s["label"]: s for s in SLIDES}
talk_order = [s["label"] for s in SLIDES]
SLIDES.clear()
bad, good, table, qa = main.bad, main.good, main.table, main.qa

A1, A2 = "PART 1 · WHY SETUPS BREAK", "PART 2 · FIXES INSIDE ONE MACHINE"
PARTS = {main.P1: "PART 3 · PHYSICAL SERVERS", main.P2: "PART 4 · VIRTUAL SERVERS",
         main.P3: "PART 4 · LIVING WITH VIRTUAL MACHINES", main.P4: "PART 5 · CONTAINERS",
         main.P5: "PART 5 · LIVING WITH CONTAINERS"}
D1, D2, D3 = "PART 9 · INSIDE A VIRTUAL MACHINE", "PART 10 · INSIDE A CONTAINER", "PART 11 · IN REAL USE"
starts = {}


def part(n):
    starts[n] = len(SLIDES) + 1


# ------------------------------------------------ slides from Foundations

SRC_F = (HERE / "Docker Journey Foundations.html").read_text()
FOUND = re.split(r'(?=<section class="deck-slide")', SRC_F[SRC_F.find("<body"):])


def diagram(n, renumber=False):
    """The diagram panel of Foundations slide n, as it was drawn there."""
    s = FOUND[n]
    i = s.index('<div data-node-path="2.1"')
    depth, j = 0, i
    for m in re.finditer(r"<(/?)div\b[^>]*>", s[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            j = i + m.end()
            break
    p = s[i:j].replace("782.4px", "800px").replace("pointer-events: auto;", "")
    p = re.sub(r' data-(?:node-path|text-path|img-path|overlay-layer)="[^"]*"', "", p)
    if renumber:
        p = re.sub(r">(\s*)4\.([1-9])(\s*)<", r">\1\2\3<", p)
        p = re.sub(r"\b4\.([1-9])\b(?![^<]*\")", r"\1", p)
    return p


NOTE_FIX = {
    "The local Flask server is for development; the container examples later use Gunicorn. ": "The local Flask server is for learning and development. ",
    "The book’s model: ": "A useful model: ",
    "The chapter’s full table also lists": "Other examples are",
    "Chapter 4 shows how the two combine": "part 11 shows how they combine",
    "That exact gap is what containers address later.": "That exact gap is what containers close in part 5.",
}


def found(n, eyebrow, title, bullets, say, renumber=False):
    orig = H.unescape(re.search(r'data-speaker-notes="([^"]*)"', FOUND[n]).group(1))
    for a, b in NOTE_FIX.items():
        orig = orig.replace(a, b)
    li = ""
    for k, b in enumerate(bullets):
        step = f' data-step="{k}"' if k else ""
        li += (f'<div{step} style="position:relative;padding-left:40px;margin-bottom:30px">'
               f'<div style="position:absolute;left:4px;top:18px;width:12px;height:12px;border-radius:50%;background:{TEAL}"></div>{rich(b)}</div>')
    base = head(eyebrow, title) + f'<div style="position:absolute;left:992px;top:256px">{diagram(n, renumber)}</div>'
    base += div(128, 264, 800, li, 34)
    slide(title, f"SAY: {say} DETAIL: {orig}", base)
    SLIDES[-1]["inline"] = len(bullets) - 1


# ------------------------------------------------ opening

pts = [(120, 100, "broken setups"), (430, 235, "servers and VMs"), (190, 375, "containers"), (500, 520, "Docker")]
g = "".join(f'<path d="M{a[0]},{a[1]} C{a[0]},{(a[1]+b[1])/2} {b[0]},{(a[1]+b[1])/2} {b[0]},{b[1]}" fill="none" stroke="{AQUA}" stroke-width="4" stroke-dasharray="9 9"/>'
            for a, b in zip(pts, pts[1:]))
for i, (x, y, t) in enumerate(pts):
    g += f'<circle cx="{x}" cy="{y}" r="56" fill="{ORANGE if i == 3 else "#2a5c66"}" stroke="{AQUA}" stroke-width="{0 if i == 3 else 3}"/>'
    g += text(x, y + 9, str(i + 1), NAVY if i == 3 else PAPER, 600, 28) + text(x + 76, y + 9, t, MIST, 400, 26, "start")
slide("The Docker journey",
      "SAY: This is one story. Apps break when they move between machines. We look at the ways people tried to fix that, step by step, until we reach containers and Docker. Then we try it for real. At the end, for those who want it, we look under the hood.",
      div(128, 270, 800, "THE DOCKER JOURNEY · THE COMPLETE STORY", 24, MONO, AQUA, 600, "letter-spacing:2px")
      + f'<h1 style="position:absolute;left:128px;top:316px;width:820px;margin:0;font:600 96px/1.05 {SANS};color:{PAPER}">From your laptop to containers</h1>'
      + div(128, 570, 780, "Why apps break when they move, the ways to fix it, and how Docker makes it simple.", 36, SANS, MIST)
      + panel(992, 230, 800, 620, DEEP) + svg(992, 230, g), dark=True)

NAMES = ["Why setups break", "Fixes inside one machine", "Physical servers", "Virtual machines", "Containers", "Meet Docker",
         "Inside images", "Hands-on: five demos", "Inside a VM", "Inside a container", "In real use"]
ag = ""
for i, n in enumerate(NAMES):
    x, y = 128 + (i % 4) * 424, 270 + (i // 4) * 210
    opt = "optional" if i in (8, 9) else ""
    ag += (f'<a href="#@{i+1}@" style="position:absolute;left:{x}px;top:{y}px;width:392px;height:178px;box-sizing:border-box;padding:26px 30px;'
           f'border-radius:24px;border-top:6px solid {AQUA};background:{DEEP};text-decoration:none;pointer-events:auto;font-family:{SANS}">'
           f'<div style="font:600 30px/1.2 {MONO};color:{AQUA}">{i+1:02d}<span style="float:right;font-size:24px;font-weight:400;color:{ORANGE}">{opt}</span></div>'
           f'<div style="font-size:34px;line-height:1.25;color:{PAPER};margin-top:14px">{e(n)}</div></a>')
ag += div(128, 910, 1664, "Click a part to jump to it. Press Home, then →, to come back here.", 28, SANS, MIST)
slide("Eleven parts",
      "SAY: Here is the road. Parts 1 and 2: the problem, and the first fixes. Parts 3 to 5: servers, virtual machines, containers. Parts 6 to 8: Docker, images, and live demos. Parts 9 and 10 go deep and are optional. Part 11 brings it together. DO: click a part to jump to it. Plan breaks after parts 2, 4, 5, 7 and 8. BEFORE YOU START: for the demos in part 8, open Docker, open a terminal in Presentations/journey-lab, make sure port 8080 is free, and run docker pull python:3.12-slim.",
      head("THE ROAD", "Eleven parts, one story", True) + ag, dark=True)

# ------------------------------------------------ part 1
part(1)
found(3, A1, "The code alone does not run",
      ["You copy an app to another machine. The *code* arrives",
       "But much of what it needs is *not in the code*: Python, libraries, a database, settings",
       "Each missing piece is a chance to *break*",
       "It is the same for Python, Java, Node and others"],
      "Everything starts with this problem. The dashed boxes are things the app needs, but the code folder does not hold.")
found(8, A1, "At first, everything runs on your laptop",
      ["You install the language, the libraries and the *database* yourself",
       "A visit goes from *browser* to *app* to *database*",
       "All of them *share* one system, its files and its ports",
       "Simple and fast, and fine for one project"],
      "Most projects begin like this, and that is fine. No Docker is needed yet. The trouble starts when a second machine, or a second project, arrives.")
found(9, A1, "An app is more than its code",
      ["What an app does depends on code, libraries, settings, data and the *machine*",
       "Git keeps the *code* safe, but usually not the rest",
       "When an app acts differently, ask: *which input changed?*"],
      "The code is only one of many inputs. Teal is what Git usually keeps. Orange is what it usually does not.")
found(10, A1, "Every mystery has a hidden difference",
      ["“It works on my machine” means two machines *differ* somewhere",
       "Find the difference, then *control* it",
       "Own setups are not bad. *Unrecorded* changes are"],
      "Look at each pair. On the left is what people see. On the right is the hidden difference behind it.")
found(11, A1, "Servers drift apart too",
      ["A *snowflake* is a server nobody knows how to build again",
       "Each quick fix by hand makes servers *more different*",
       "Better: make one version, test it, and *replace* the old one",
       "Remember this idea. It comes back with *images*"],
      "The same problem happens on servers. The right side shows the better idea: do not repair old copies, replace them with a tested version.")

# ------------------------------------------------ part 2
part(2)
found(14, A2, "Nine ways to fix it",
      ["Each way controls a *different part* of the setup",
       "Ways *1 to 6* work inside one machine. We look at them now",
       "Ways *7 and 8* put a wall around the app",
       "Way *9* lets someone else run it"],
      "No single way fixes everything. We take 1 to 6 quickly. Then we spend most of our time on 7 and 8, virtual machines and containers. Way 9 comes at the end.", True)
found(15, A2, "1. Write the steps down",
      ["A *README* or a script lists the setup steps",
       "Cheap and clear. Almost every project needs it",
       "But it depends on what is *already* on the machine",
       "It should be safe to *run again* if it stops half way"],
      "The simplest fix. The dashed box is the weak point: nobody wrote down what was already on the machine.")
found(16, A2, "2. Choose the language version",
      ["A tool such as *pyenv* keeps several Python versions",
       "Each project picks *one*",
       "Your editor and your terminal may still pick *different* ones",
       "It controls only the language, *not the rest*"],
      "Now everyone uses the same Python version. But only Python.")
found(17, A2, "3. Give each project its own libraries",
      ["A *venv* is a private folder of libraries for one project",
       "It is light: only files",
       "It is *not a wall*: same system, network and ports",
       "Two apps on port *8080* still clash"],
      "The library problem is solved. But look at the bottom: the port still clashes. Remember this. We come back to it.")
found(18, A2, "4. Lock the exact versions",
      ["You ask for *Flask*. Flask brings other libraries with it",
       "A *lock file* records the exact version of all of them",
       "Everyone then installs the *same set*",
       "It does not cover the system underneath"],
      "The dashed boxes are libraries you did not ask for, but you get them anyway. A lock file records them too.")
found(19, A2, "5. Keep many machines the same",
      ["Describe each machine *as code*, for example with Ansible",
       "Run it again, and it *repairs* a machine that changed",
       "Try it on one machine first",
       "A mistake can reach *many machines* at once"],
      "This fixes the snowflake servers from before. One tool brings all machines to the same state.")
found(20, A2, "6. Describe every tool",
      ["*Nix* describes the whole set: language, libraries, tools",
       "Different versions can live *side by side*",
       "Very exact, but *harder to learn*",
       "It gives you tools. It does not put a wall around the app"],
      "The most exact way inside one machine. But the app still runs on that machine, next to the others.")
br = cards(310, [("ALL SIX HELP", "They record what an app needs", "Versions, libraries, machine setup"),
                 ("BUT ALL SIX SHARE", "One system, its ports and power", "One app can still hurt another")], 816, 32, 300)
slide("What do all six still share?",
      "SAY: All six ways help, and we keep using them. But the apps still share one machine. Remember the port that clashed. So let us stop changing things inside the machine, and change the machine itself. We start with a plain physical server. GOOD PLACE FOR A BREAK.",
      head("THE NEXT QUESTION", "What do all six still share?", True) + br[0],
      [br[1], div(128, 680, 1664, "So now we change the machine itself. We start with a plain server.", 40, SANS, PAPER, 600)], dark=True)

# ------------------------------------------------ parts 3 to 8: the current talk
TAGS = {"HALFWAY CHECK": "CHECK YOURSELF: VIRTUAL MACHINES", "THE LAST QUESTION": "THE NEXT QUESTION"}
EXTRA = {  # facts worth keeping from Foundations slides that were left out
    "Two ways to hand out the power": "DETAIL: inside a VM, waiting for a busy processor shows up as steal time. Eight virtual processors do not reserve eight real ones.",
    "What is inside a container": "TRY IT: run uname -r inside a container and on its host. It shows the same kernel. The kernel is the one thing the container did not bring.",
    "The engine sets up, then steps aside": "DETAIL: lightweight does not mean free. The app still needs its processor time and memory, and a container is not a full shield against hostile code.",
    "Ship the whole working setup": "DETAIL: the clock, name lookup (DNS), outside services and cloud permissions are also not packed. This solves most of the hidden differences from part 1, not all.",
    "docker run: start a container": "DETAIL: the same image with other settings acts differently. The same shop image can run the website, or only its tests.",
    "Where should data live?": "DETAIL: there are two more choices. A bind mount uses a folder of the host. A tmpfs mount lives only in memory.",
    "Behind docker run: three steps": "DETAIL: started does not mean ready. The app may still be loading. When docker run fails, ask which step failed: finding the image, the setup, starting the program, or the app itself.",
    "“Works on my machine”, for real": "This is the problem from part 1, now in front of us.",
}
P_AT = {"Each fix brings a new problem": 3, "The hypervisor is the referee": 4, "Does every app need its own operating system?": 5,
        "Who packs, moves and starts it?": 6, "Do we copy everything again?": 7, "Does it really work like this?": 8}
used = set()
for label in talk_order[1:-1]:  # without its own title and take-home slides
    s = talk[label]
    f0, notes = s["frames"][0], s["notes"]
    for a, b in {**PARTS, **TAGS}.items():
        f0 = f0.replace(f">{e(a)}<", f">{e(b)}<")
    if label in EXTRA:
        notes += " " + EXTRA[label]
        used.add(label)
    notes = notes.replace("Our Virtual Machines Deep Dive deck explains how it works inside.", "Part 9 explains how it works inside.")
    if label == "Halfway check":
        label = "Check yourself: virtual machines"
    if label == "Each fix brings a new problem":
        notes = notes.replace("SAY: This is our map.", "SAY: This is the map for the next parts.")
    if label == "The whole story in one picture":
        notes += " GOOD PLACE TO STOP if people do not need the details. If so, jump to part 11."
    if label in P_AT:
        part(P_AT[label])
    SLIDES.append({**s, "label": label, "notes": notes, "frames": [f0, *s["frames"][1:]]})
assert used == set(EXTRA), set(EXTRA) - used

# ------------------------------------------------ part 9: inside a VM
part(9)
db = cards(310, [("VIRTUAL MACHINE", "A thick wall", "Made by the hardware and the hypervisor"),
                 ("CONTAINER", "A thinner wall", "Made by features of the Linux kernel")], 816, 32, 300)
slide("What really keeps them apart?",
      "SAY: We often said thick walls and thin walls. What are these walls made of? This part is for people who want the details. If you are short of time, jump to part 11.",
      head("FOR THE CURIOUS", "What really keeps them apart?", True) + db[0],
      [db[1], div(128, 680, 1664, "Let us look at both walls, one after the other.", 40, SANS, PAPER, 600)], dark=True)
found(27, D1, "A wall has four jobs",
      ["A wall is *not one thing*. Ask four questions",
       "Strong in one does *not* mean strong in all",
       "Example: private memory, but a *shared folder*",
       "We use these questions for VMs, then for containers"],
      "These four questions guide the whole part: what can it see, what may it change, how much may it use, and who does a crash hit?")
found(28, D1, "Two kinds of hypervisor",
      ["*Type 1* sits right on the hardware",
       "*Type 2* runs like an app on a normal system",
       "Type 2 is handy on a laptop",
       "The line is blurry: Linux with KVM is a bit of both"],
      "We called the hypervisor the referee. There are two places it can stand.")
found(29, D1, "Who does what on Linux",
      ["*libvirt* manages: create, start, stop",
       "*QEMU* plays the machine: devices and start-up",
       "*KVM*, in the kernel, runs the VM's code on the real processor",
       "For the host, a VM is one process with threads"],
      "On Linux the referee is a small team. Each member has one job.")
found(30, D1, "Most code runs at full speed",
      ["Most of the VM's code runs *directly* on the processor",
       "Some actions must stop and ask. This is a *VM exit*",
       "The hypervisor handles it, and the VM goes on",
       "Too many exits make a VM *slower*"],
      "This is why a VM can be fast. It asks the referee only when it has to.")
found(31, D1, "Two maps for memory",
      ["The VM keeps its own *map* of memory",
       "The hypervisor keeps a *second* map, to the real memory",
       "The VM can change only the first one",
       "So the same address in two VMs leads to *different* memory"],
      "This is the heart of the wall. Even the boss inside the VM cannot reach memory that the second map does not give it.")
found(33, D1, "Three ways to give a VM a device",
      ["*Copy a known device:* works widely, but slower",
       "*virtio:* the VM knows it is virtual. Faster",
       "*Hand over the real device:* fast, but hard to move",
       "The *IOMMU* keeps a device out of other memory"],
      "A VM also needs a network card and a disk. There are three ways, from most compatible to fastest.")
found(34, D1, "A visit goes into a VM",
      ["A VM has its *own network*, with a virtual card",
       "A visit must be *forwarded* from the host, or use a bridge",
       "The app must listen on `0.0.0.0`",
       "It is the same lesson as our *two doors*"],
      "Compare this with the two doors of our container. The idea is the same, only the path is longer.")
found(35, D1, "A VM writes a file",
      ["The VM sees a *disk* and puts its own file system on it",
       "On the host, that disk is often just *one file*",
       "Who controls the host can copy that file. So *encrypt* secrets",
       "Shared folders are doors made *on purpose*"],
      "Follow the write from top to bottom. Teal is inside the VM, grey is the host.")
found(36, D1, "Snapshot, clone, backup, move",
      ["*Snapshot:* one moment in time. It may need the old disk",
       "*Clone:* a copy that needs a new name and new keys",
       "*Backup:* a separate copy, kept elsewhere",
       "*Live migration:* move a running VM"],
      "People mix these up. The important one: a snapshot is not a backup.")
found(37, D1, "Special kinds of VM",
      ["*MicroVM:* very small, so it starts fast",
       "*Nested:* a VM inside a VM",
       "*Confidential:* memory is encrypted, also against the host",
       "Each one changes *who you must trust*"],
      "Three special designs, for special needs.")
found(38, D1, "What can still break the wall?",
      ["You must trust *everything below* the VM",
       "The code that *imitates devices* is a common weak point",
       "Shared processor parts can *leak* small bits of data",
       "Make it safer: fewer devices, and regular updates"],
      "Thick walls are not magic. Everything below the dashed line must work correctly.")

# ------------------------------------------------ part 10: inside a container
part(10)
found(43, D2, "Same image, different walls",
      ["An image says *what* is packed, not how strong the wall is",
       "A normal container *shares* the host's kernel",
       "*gVisor* puts a helper kernel in between",
       "*Kata* gives each sandbox a small VM"],
      "Now the other wall. First surprise: the same image can run behind different walls.")
found(44, D2, "Three paths in Docker",
      ["*Build:* from source to image",
       "*Control:* your command travels down to *runc*, which starts the container",
       "*Run:* the app talks straight to the kernel",
       "The Docker *socket* is like a master key. Guard it"],
      "We said the engine sets up, then steps aside. Here are the parts inside the engine. The right column is the app, with no Docker in the way.")
found(46, D2, "Namespaces: what it can see",
      ["Each *namespace* hides one part of the system",
       "Processes, network, files, users and more",
       "That is why our app saw itself as *process 1*",
       "They limit the *view*, not the amount of power"],
      "In the demo, the app said it was process 1. This is the reason.")
found(48, D2, "How container networks connect",
      ["Each container has its own network, also its own `127.0.0.1`",
       "A virtual cable (*veth*) joins it to a *bridge* on the host",
       "`-p` adds a rule that sends visitors to the container",
       "On your own network, containers find each other *by name*"],
      "This is what is behind our two doors. The -p door is a forwarding rule on the host.")
found(49, D2, "Root inside is not always root outside",
      ["*Root* is the all-powerful user",
       "Linux can map root inside to a *weak user* outside",
       "*Rootless* Docker runs all of it as a normal user",
       "This is extra. Our demo used a simpler way: a normal *USER*"],
      "Our recipe used a normal user inside the container. This goes one step further, and changes who root is on the host.")
found(50, D2, "Cgroups: how much it may use",
      ["Cgroups are the *limits* we set for noisy neighbours",
       "They form a tree. A child cannot pass its *parent's* limit",
       "Too much processor: it must *wait*",
       "Too much memory: it can be *stopped*"],
      "Remember the noisy neighbour, and the limit we gave it? The kernel does it with cgroups.")
found(51, D2, "Security layers: what it may do",
      ["Each request to the kernel can pass *several checks*",
       "*Capabilities* split root's power into small pieces",
       "*Seccomp* blocks many risky requests",
       "`--privileged` removes most checks. *Avoid it*"],
      "Seeing less is not enough. These checks decide what the app may do.")
found(53, D2, "What is still open?",
      ["Left: doors we open *on purpose*, such as web and data",
       "Right: doors that give *a lot of power*",
       "Every extra door needs a *good reason*",
       "When something breaks, ask *which wall* failed"],
      "A useful check for any container you run. List its doors, and ask why each one is open.")
table("The two walls, side by side", "COMPARE", "The two walls, side by side",
      "SAY: We asked the same questions for both. Go row by row. The walls are built from different things, but the questions are the same. Nothing here is perfect: a host fault stops all VMs on it, and a kernel fault can stop all containers on it.",
      ("QUESTION", "VIRTUAL MACHINE", "CONTAINER"),
      [("What can it see?", "Its own kernel and devices", "Its namespaces"),
       ("What may it do?", "What the hypervisor allows", "Capabilities, seccomp, policy"),
       ("How much may it use?", "Its processors, memory, disk", "Its cgroup limits"),
       ("What is shared on purpose?", "Folders, tools, networks", "Volumes, networks, sockets"),
       ("Who does a crash hit?", "One, unless the host fails", "One, unless the kernel fails")],
      "A container is not one wall. It is *several kernel features* working together.")

# ------------------------------------------------ part 11: in real use
part(11)
found(23, D3, "9. Let someone else run it",
      ["A *provider* runs the machines for you",
       "You bring the *app*, an *image*, or small *functions*",
       "Copies come and go, so keep data in a *database*",
       "Watch the *cost*, the start-up time and being locked in"],
      "This was way 9 on our list from part 2. Often you bring the same image we learned to build. Serverless does not mean no servers. It means you do not look after them.")
found(24, D3, "The ways work together",
      ["Version, venv and lock: *which* language and libraries",
       "Image: *packs* it all into one thing",
       "Machine tools: *prepare* the hosts",
       "VM or provider: *where* it runs"],
      "We met nine ways. You do not choose one. Each answers a different question. The numbers are the nine ways from part 2.", True)
ch = cards(300, [("LIBRARIES", "Versions clash?", "Version tool, venv, lock file"),
                 ("MACHINES", "Servers drift apart?", "Machine as code, Nix"),
                 ("WALLS", "Apps must be kept apart?", "Virtual machines, containers"),
                 ("WORK", "Too much to look after?", "A provider, serverless")], 392, 32, 350)
slide("Choose what solves your problem",
      "SAY: Start from your problem, not from the tool. Read each card as a question and let people answer before you click. Often a small fix is enough.",
      head("HOW TO CHOOSE", "Choose what solves your problem", True) + ch[0],
      ch[1:] + [div(128, 720, 1664, "Use the smallest fix that solves your problem.", 36, SANS, PAPER, 600)], dark=True)
tk = cards(300, [("SETUP", "Code is not all", "Record what the app needs"),
                 ("VM", "A server in a server", "Thick wall, own system"),
                 ("CONTAINER", "A process with its own space", "Light, shares the kernel"),
                 ("DOCKER", "Pull, build, run, push", "You ask, the daemon works"),
                 ("LAYERS", "Share what is the same", "Write in your own layer")], 307, 32, 370)
slide("Five ideas to take home",
      "SAY: We started with an app that worked on only one machine. Now we can pack it, move it, run it and keep it apart from others. If you remember five things, remember these. NEXT: many containers working together, with Compose.",
      head("TAKE HOME", "Five ideas to take home", True) + tk[0],
      tk[1:] + [div(128, 730, 1664, "Next: many containers working together.", 36, SANS, MIST)], dark=True)

SLIDES[1]["frames"][0] = re.sub(r"#@(\d+)@", lambda m: f"#{starts[int(m.group(1))]}", SLIDES[1]["frames"][0])
if __name__ == "__main__":
    build("Docker Journey Complete")
    print("parts start at:", starts)
