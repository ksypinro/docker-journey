"""Build 'Physical Servers to Containers.html'. Run: python3 build_physical_to_containers.py"""
from deck_kit import *  # noqa: F403

START = len(SLIDES)  # slides already added when another deck imports this file

P1, P2 = "PART 1 · PHYSICAL SERVERS", "PART 2 · VIRTUAL SERVERS"
P3 = "PART 3 · LIVING WITH VIRTUAL MACHINES"
P4, P5 = "PART 4 · CONTAINERS", "PART 5 · LIVING WITH CONTAINERS"
P6 = "PART 6 · MEET DOCKER"
P7 = "PART 7 · INSIDE IMAGES AND CONTAINERS"
P8 = "PART 8 · HANDS-ON"


def vm(x, y, w, h, name, app="app", fail=False, size=None):
    """One virtual machine: app, libraries and its own operating system."""
    b = (h - 92) / 3
    out = rect(x, y, w, h, PAPER, BROWN if fail else TEAL, fail) + text(x + w / 2, y + 36, name, "#a85a12" if fail else TEAL, 600)
    for i, (t, f) in enumerate([(app, MINT), ("libraries", PANEL), ("own OS", PEACH)]):
        out += box(x + 16, y + 52 + i * (b + 10), w - 32, b, t, None, f, bold=False)
    return out


def bad(x, y, r=26):
    """A red-brown cross: something failed."""
    a = r * .42
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{BROWN}"/>'
            f'<path d="M{x-a},{y-a}L{x+a},{y+a}M{x+a},{y-a}L{x-a},{y+a}" stroke="{PAPER}" stroke-width="5" stroke-linecap="round"/>')


def good(x, y, r=26):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{TEAL}"/>'
            f'<path d="M{x-r*.45},{y}l{r*.32},{r*.36}l{r*.55},{-r*.7}" fill="none" stroke="{PAPER}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')


HOST = box(50, 480, 1564, 90, "HOST · the physical server", None, GREY)
HYPER = box(50, 376, 1564, 84, "HYPERVISOR · shares out the hardware", None, NAVY, PAPER)

# 1 title
pts = [(120, 100, "physical server"), (430, 235, "virtual machine"), (190, 375, "container"), (500, 520, "Docker")]
g = "".join(f'<path d="M{a[0]},{a[1]} C{a[0]},{(a[1]+b[1])/2} {b[0]},{(a[1]+b[1])/2} {b[0]},{b[1]}" fill="none" stroke="{AQUA}" stroke-width="4" stroke-dasharray="9 9"/>'
            for a, b in zip(pts, pts[1:]))
for i, (x, y, t) in enumerate(pts):
    g += f'<circle cx="{x}" cy="{y}" r="56" fill="{ORANGE if i == 3 else "#2a5c66"}" stroke="{AQUA}" stroke-width="{0 if i == 3 else 3}"/>'
    g += text(x, y + 9, str(i + 1), NAVY if i == 3 else PAPER, 600, 28) + text(x + 76, y + 9, t, MIST, 400, 26, "start")
slide("From physical servers to containers",
      "SAY: This talk is about three ways to run apps: straight on a physical server, inside virtual machines, and in containers. Then we meet Docker, the tool that makes containers easy to use, and we try it live. We tell it as a story: each fix solves one problem and brings a new one.",
      div(128, 270, 800, "THE DOCKER JOURNEY · THE BIG PICTURE", 24, MONO, AQUA, 600, "letter-spacing:2px")
      + f'<h1 style="position:absolute;left:128px;top:316px;width:820px;margin:0;font:600 96px/1.05 {SANS};color:{PAPER}">From physical servers to containers</h1>'
      + div(128, 670, 780, "How we learned to use one big computer well and keep its apps apart, and how Docker helps.", 36, SANS, MIST)
      + panel(992, 230, 800, 620, DEEP) + svg(992, 230, g), dark=True)

# 2 story
cs = cards(300, [("1", "One app on a server", "Safe, but most of it sits unused"),
                 ("2", "Many apps on a server", "Well used, but one failure can spread"),
                 ("3", "Virtual machines", "Well used and separate, but with extra copies"),
                 ("4", "Containers", "Light and quick, but with thinner walls")], 392, 32, 350)
slide("Each fix brings a new problem",
      "SAY: This is our map. One app per server wastes money. Many apps on one server is risky. Virtual machines fix both, but they carry extra weight. Containers drop that weight, but their walls are thinner. Keep this map in mind: we walk through it in order.",
      head("THE STORY", "Each fix brings a new problem", True) + cs[0],
      cs[1:] + [div(128, 710, 1664, "Keep asking: is it well used, and what breaks when something fails?", 36, SANS, MIST),
               div(128, 780, 1664, "Then we meet Docker, and try it all for real.", 36, SANS, PAPER, 600)], dark=True)

# 3 physical server
parts = [("motherboard", "joins it all"), ("CPU", "does the work"), ("memory", "fast, short-term"), ("storage", "keeps files"), ("add-on cards", "such as a GPU")]
pg = []
for i, (a, b) in enumerate(parts):
    pg.append([box(80 + i * 304, 120, 284, 170, a, b, MINT if i < 4 else PEACH)])
pg[0] = [rect(40, 30, 1584, 300, PAPER, TEAL), text(80, 84, "one physical server", TEAL, 600, 28, "start")] + pg[0]
pg += [[box(40, 390, 770, 150, "you own 100%", "all of its power is yours", TEAL, PAPER)],
       [box(854, 390, 770, 150, "you fix 100%", "if it breaks, it is your problem", BROWN, PAPER)]]
wide("A physical server: you own all of it", P1, "A physical server: you own all of it",
     "SAY: A server is a computer made of parts: a motherboard, processors, memory, storage, and sometimes extra cards such as a GPU. You usually buy it up front. All of its power is yours. But if a part breaks, everything on it can stop, and you have to repair or replace the part.",
     pg, "Together these parts set the *capacity*: how much work the server can do.")

# 4 stack
lv = lambda i, t, s, f, c=NAVY: box(60, 452 - i * 142, 662, 122, t, s, f, c)
split("What runs on the server", P1, "What runs on the server",
      "SAY: Build it from the bottom. The operating system, such as Linux or Windows, lets programs use the hardware. Apps also need a runtime and libraries: ready-made code they depend on. A Java app needs Java, for example. The app sits on top. Every one of these uses up some capacity, not only the app.",
      [("The *hardware*: the parts you bought", [lv(0, "hardware", "CPU, memory, storage", NAVY, PAPER)]),
       ("The *operating system* lets programs use the hardware", [lv(1, "operating system", "Linux or Windows", PEACH)]),
       ("The *libraries* are ready-made code the app needs", [lv(2, "runtime + libraries", "Java, for example", GREY)]),
       ("The *app* does the job you care about", [lv(3, "app", "the part people use", MINT)])],
      "every floor uses some capacity")

# 5 waste: bars
bars = [("Jan", 28), ("Feb", 26), ("Mar", 31), ("Apr", 30), ("May", 33), ("Jun", 35), ("Jul", 32), ("Aug", 34), ("Sep", 38), ("Oct", 44), ("Nov", 92), ("Dec", 70)]
X0, Y0, BW = 180, 500, 76
def bar(i, n, v, c):
    h = v * 4.2
    return rect(X0 + i * 112, Y0 - h, BW, h, c, r=8) + text(X0 + i * 112 + BW / 2, Y0 + 38, n, SLATE)
line = f'<line x1="150" y1="{Y0-420}" x2="1560" y2="{Y0-420}" stroke="{NAVY}" stroke-width="3" stroke-dasharray="9 7"/>'
wide("Most of the server sits unused", P1, "Most of the server sits unused",
     "SAY: You must choose the size before you know how busy you will be. So people buy for the busiest day, such as a sale in November. The rest of the year, most of the server does nothing. You paid for it all the same. NOTE: the bars are an example to show the idea, not real measurements.",
     [[text(150, 60, "what you paid for (100%)", NAVY, 600, 24, "start"), line],
      ["".join(bar(i, n, v, MINT) for i, (n, v) in enumerate(bars[:10]))],
      ["".join(bar(i + 10, n, v, ORANGE) for i, (n, v) in enumerate(bars[10:])), text(1330, 60, "busy sale season", "#a85a12", 600)],
      [rect(X0 - 12, 104, 1104, 196, "none", BROWN, True) + text(X0 + 540, 212, "paid for, but not used", "#a85a12", 600, 30)],
      [text(1560, 580, "example numbers", SLATE, anchor="end")]],
     "Power you paid for but do not use is wasted money.")

# 6 many apps
def server(x, w, n, fail=None):
    s = box(x, 470, w, 90, "one operating system", None, PEACH) if n else ""
    return s
aw = 290
apps = [("shop", "busy by day"), ("email", "busy at 9 am"), ("reports", "busy at night"), ("backups", "busy at 2 am"), ("website", "busy in evenings")]
shared = box(40, 470, 1584, 90, "one operating system, one server", None, NAVY, PAPER) + box(40, 360, 1584, 90, "shared libraries", None, GREY)
wide("First fix: put more apps on it", P1, "First fix: put more apps on it",
     "SAY: If the space is empty, fill it. Choose apps that are busy at different times, and the server stays busy all day. The money is no longer wasted. So what is the catch? Ask the room before the next slide.",
     [[shared, box(40, 110, aw, 220, *apps[0], MINT, stroke=TEAL)]]
     + [[box(40 + i * 323.5, 110, aw, 220, *a, MINT, stroke=TEAL)] for i, a in enumerate(apps) if i],
     "The server is well used now. But all the apps *share one operating system*.")

# 7 failure spreads
wide("The catch: one failure can spread", P1, "The catch: one failure can spread",
     "SAY: Say the reports app uses up all the memory, or crashes the operating system. The other apps stand on the same floor, so they can go down too. One small problem becomes a big one. It does not happen every time, but it is a real risk. This is how it was often done: pick a server, add some spare room, and hope.",
     [[shared, "".join(box(40 + i * 323.5, 110, aw, 220, a[0], None, MINT, stroke=TEAL) for i, a in enumerate(apps))],
      [box(40 + 2 * 323.5, 110, aw, 220, "reports", "uses all the memory", PEACH, "#a85a12", BROWN), bad(40 + 2 * 323.5 + aw / 2, 110)],
      [box(40, 470, 1584, 90, "one operating system: no memory left", None, BROWN, PAPER), arrow(968, 330, 968, 466, None, BROWN)],
      ["".join(box(40 + i * 323.5, 110, aw, 220, apps[i][0], "stops too", "#eef0ec", SLATE, SLATE) + bad(40 + i * 323.5 + aw / 2, 110) for i in (0, 1, 3, 4))]],
     "One failure can become *five*.")

# 8 want
wn = cards(310, [("WELL USED", "No wasted money", "Many apps on one server"),
                 ("SEPARATE", "No spreading failures", "Each app in its own safe space")], 816, 32, 300)
slide("We want both at once",
      "SAY: One app per server is separate but wasteful. Many apps per server is well used but risky. We want both. How? We split one server into several pretend servers.",
      head("SO FAR, WE CAN ONLY PICK ONE", "We want both at once", True) + wn[0],
      [wn[1], div(128, 680, 1664, "The answer: split one real server into several pretend ones.", 40, SANS, PAPER, 600)], dark=True)

# 9 hypervisor
wide("The hypervisor is the referee", P2, "The hypervisor is the referee",
     "SAY: We still need a real server. We now call it the host. Hardware is normally run by one operating system. If several want to use it at once, something must sit in the middle and decide who gets what. That is the hypervisor. Like a referee, it keeps things in order. Names you may hear: VMware, Hyper-V, KVM, Xen, VirtualBox. The systems on top do not even need to know it is there. Our Virtual Machines Deep Dive deck explains how it works inside.",
     [[HOST],
      [box(50, 60, 380, 110, "system 1", "wants the CPU", MINT), box(642, 60, 380, 110, "system 2", "wants the CPU", MINT), box(1234, 60, 380, 110, "system 3", "wants the CPU", MINT)],
      [HYPER],
      ["".join(arrow(x, 170, x, 370, "asks", dx=24, dy=8, anchor="start") for x in (240, 832, 1424))],
      [box(480, 215, 200, 64, "you first", None, PEACH), box(1010, 215, 200, 64, "then you", None, PEACH)]],
     "The *hypervisor* decides which system uses the hardware, and when.")

# 10 VMs
wide("Each virtual machine is a small server", P2, "Each virtual machine is a small server",
     "SAY: On top of the hypervisor we create virtual machines, or VMs. Each one looks like a full server: its own operating system, its own libraries, its own app. But it is not real hardware. Everything goes through the hypervisor. VMs can be big or small, to fit the job. Often there is one main app in each.",
     [[HOST, HYPER, vm(50, 76, 250, 284, "VM 1", "shop")],
      [vm(330, 76, 250, 284, "VM 2", "email")],
      [vm(610, 76, 250, 284, "VM 3", "reports")],
      [vm(890, 20, 724, 340, "VM 4 (bigger)", "website: needs more room")]],
     "A *VM* has its own operating system. It reaches the hardware only through the hypervisor.")

# 11 one fails
names = [("VM 1", "shop"), ("VM 2", "email"), ("VM 3", "reports"), ("VM 4", "backups"), ("VM 5", "website")]
wide("Now one failure stays in one place", P2, "Now one failure stays in one place",
     "SAY: Same story as before. The reports app uses up all of its memory. This time it only has its own VM's memory. That VM stops. The others keep going. You can restart or update that one VM and leave the rest alone. TWO LIMITS: if the host itself breaks, every VM on it stops. And a security hole in the hypervisor could weaken the walls. The walls are strong, not magic.",
     [[HOST, HYPER, "".join(vm(50 + i * 322, 80, 276, 284, *a) for i, a in enumerate(names))],
      [rect(50 + 2 * 322, 80, 276, 284, PAPER, PAPER), vm(50 + 2 * 322, 80, 276, 284, *names[2], fail=True), bad(50 + 2 * 322 + 262, 86)],
      ["".join(good(50 + i * 322 + 262, 86) for i in (0, 1, 3, 4))],
      [text(782, 48, "restart only VM 3", "#a85a12", 600)]],
     "One VM fails. The other four *keep working*.")

# 12 sharing
def unit(x, y, on): return rect(x, y, 56, 56, MINT if on else "none", TEAL if on else SLATE, not on, 8)
left = text(410, 80, "Plan A: no sharing", TEAL, 600, 28) + "".join(unit(94 + (i % 10) * 64, 150 + 0 * 64, True) for i in range(10))
right = text(1239, 80, "Plan B: share, and hope", "#a85a12", 600, 28) + "".join(unit(923 + (i % 10) * 64, 150 + (i // 10) * 70, True) for i in range(20))
wide("Two ways to hand out the power", P3, "Two ways to hand out the power",
     "SAY: Plan A: every VM has its own reserved share. You never promise more than you have. Plan B: if VMs are busy only half of the time, twice as many may fit. This is called oversubscribing, like an airline selling more tickets than seats. It works only if they are not all busy at the same moment. If they are, they all slow down. If memory runs short, it can be worse.",
     [[rect(40, 30, 770, 540, PAPER, TEAL), left, text(410, 320, "10 VMs, always busy", NAVY, 600), text(410, 358, "each has its own share", SLATE)],
      [box(80, 430, 690, 100, "safe, but some may sit unused", None, TEAL, PAPER)],
      [rect(854, 30, 770, 540, PAPER, BROWN), right, text(1239, 350, "20 VMs, busy half the time", NAVY, 600), text(1239, 388, "they take turns", SLATE)],
      [box(894, 430, 690, 100, "cheaper, but slow if all are busy", None, BROWN, PAPER)]],
     "Sharing works while the VMs are busy at *different times*.")

# 13 many hosts
def hostbox(x, n, down=False):
    return (rect(x, 60, 490, 500, PAPER, BROWN if down else TEAL, down) + text(x + 245, 106, f"host {n}" + (" (broken)" if down else ""), "#a85a12" if down else TEAL, 600, 28)
            + box(x + 30, 400, 430, 64, "hypervisor", None, NAVY, PAPER) + box(x + 30, 474, 430, 64, "hardware", None, GREY))
def small(x, y, n, dash=False): return box(x, y, 196, 80, n, None, "none" if dash else MINT, SLATE if dash else NAVY, SLATE if dash else TEAL, dash)
X = (30, 587, 1144)
wide("Many hosts: a VM can move", P3, "Many hosts: a VM can move",
     "SAY: Companies usually have several hosts, run as one group by one control tool. Each host has its own hypervisor. You can move a running VM to another host with almost no break. This is called live migration. It helps when a host is too busy or needs repair. IMPORTANT: live migration needs both hosts to be working. If a host breaks suddenly, its VMs stop. The control tool can then start them again on a healthy host, if their disks are on storage the other hosts can reach.",
     [["".join(hostbox(x, i + 1) for i, x in enumerate(X)), small(X[0] + 30, 150, "VM 1"), small(X[0] + 264, 150, "VM 2"), small(X[1] + 30, 150, "VM 3"), small(X[1] + 264, 150, "VM 4"), small(X[2] + 30, 280, "VM 5")],
      [rect(X[1] + 258, 144, 208, 92, PAPER), small(X[1] + 264, 150, "VM 4", True), arrow(X[1] + 470, 190, X[2] + 26, 190, None, TEAL), small(X[2] + 30, 150, "VM 4"), text(X[2] + 350, 198, "still running", TEAL, 600)],
      [rect(X[0] - 3, 57, 496, 506, PANEL), hostbox(X[0], 1, True), small(X[0] + 30, 150, "VM 1", True), small(X[0] + 264, 150, "VM 2", True), bad(X[0] + 478, 72)],
      [arrow(X[0] + 470, 320, X[1] + 26, 320, None, BROWN, True), small(X[1] + 30, 280, "VM 1"), small(X[1] + 264, 280, "VM 2"), text(X[1] + 245, 386, "start again here", "#a85a12", 600)]],
     "A working host can *move* a VM. After a crash, VMs must *start again* elsewhere.")

# 14 gains
gs = cards(290, [("USE", "Many VMs on one host", "Less power sits unused"),
                 ("SAFETY", "One VM fails alone", "Others keep working"),
                 ("CARE", "Fix one at a time", "Restart or update one VM only"),
                 ("SIZE", "Make it bigger or smaller", "Often with a quick restart"),
                 ("SPEED", "Starts faster", "No long hardware check"),
                 ("RECOVERY", "Move or restart elsewhere", "Not tied to one machine")], 533, 32, 260)
slide("What virtual machines give you",
      "SAY: Six wins. Speed: a real server tests its hardware at start, which can take minutes. A VM skips that. Size: you can change how much power a VM has. Some systems allow it while running; many need a restart.",
      head("THE WINS", "What virtual machines give you", True) + gs[0], gs[1:], dark=True)

# 16 compare table
def table(label, eyebrow, title, notes, cols, data, foot):
    x0, y0, rh, cw = 128, 250, 108, (520, 560, 584)
    xs = (x0, x0 + cw[0], x0 + cw[0] + cw[1])
    base = head(eyebrow, title) + panel(x0, y0, 1664, 76 + rh * len(data) + 12)
    base += "".join(div(xs[i] + 32, y0 + 22, cw[i] - 40, c, 24, MONO, TEAL, 600, "letter-spacing:2px;line-height:1.2") for i, c in enumerate(cols))
    fr = []
    for r, row in enumerate(data):
        y = y0 + 76 + r * rh
        f = f'<div style="position:absolute;left:{x0+24}px;top:{y}px;width:1616px;height:2px;background:{GREY}"></div>'
        for i, c in enumerate(row):
            f += div(xs[i] + 32, y, cw[i] - 40, f"<span>{rich(c)}</span>", 32, SANS, NAVY if i == 0 else BODY, 600 if i == 0 else 400, f"height:{rh}px;display:flex;align-items:center;line-height:1.25")
        fr.append(f)
    fr.append(div(128, y0 + 76 + rh * len(data) + 34, 1664, rich(foot), 34, SANS, NAVY, 600))
    slide(label, notes, base + fr[0], fr[1:])
table("Side by side", "COMPARE", "Physical and virtual, side by side",
      "SAY: Go row by row and let people guess the right column first. Physical servers are still the right choice at times: when an app needs all the power, special hardware, or very steady speed. A VM adds a small extra cost.",
      ("QUESTION", "PHYSICAL SERVER", "VIRTUAL MACHINE"),
      [("Who uses the hardware?", "One operating system", "Many, through the hypervisor"),
       ("How full is it?", "Often mostly empty", "Can be filled well"),
       ("One app crashes", "May harm other apps on it", "Usually stays in its own VM"),
       ("The machine breaks", "All its apps stop", "VMs stop, but can start elsewhere"),
       ("Extra weight", "One operating system", "One per VM")],
      "Physical servers are still best when one app needs *all* the power.")

# 17 check
def qa(y, q, a):
    return (panel(128, y, 1664, 150, DEEP) + div(168, y + 46, 1240, rich(q), 38, SANS, PAPER),
            div(1330, y + 46, 420, e(a), 38, MONO, ORANGE, 600, "text-align:right"))
q = [qa(300, "One VM crashes. Do the other VMs on that host stop?", "no"),
     qa(474, "The host itself breaks. Do its VMs stop?", "yes"),
     qa(648, "Ten VMs run the same Linux. Do they share one copy?", "no")]
slide("Halfway check",
      "DO: Give people 20 seconds to think, then ask for a show of hands. Each click shows one answer. WHY: 1) No: normally the crash stays in that VM. 2) Yes: they all stand on that hardware; they can start again on another host. 3) No: each VM has its own operating system. Use answer 3 as the bridge to the next slide: those copies have a price.",
      head("HALFWAY CHECK", "Yes or no?", True) + "".join(a for a, _ in q),
      [b for _, b in q] + [div(128, 840, 1664, "Walls between VMs are strong. The host under them is still shared.", 34, SANS, MIST)], dark=True)

# 15 price
def osbox(i):
    return box(80 + (i % 5) * 304, 60 + (i // 5) * 118, 284, 98, f"VM {i+1}", "same Debian", PEACH)
wide("The price: the same thing, many times", P3, "The price: the same thing, many times",
     "SAY: Every VM carries a full operating system. Run 50 VMs with the same Debian Linux, and you hold 50 copies. Each copy uses memory, disk and processor time, and each must be updated. Some systems can share part of this, but much of the cost stays. This is the last problem on our list, and it leads to the next idea. PAUSE here, then click on.",
     [["".join(osbox(i) for i in range(5))],
      ["".join(osbox(i) for i in range(5, 10))],
      ["".join(box(80 + i * 304, 296, 284, 98, "...", None, PEACH, bold=True) for i in range(5))],
      [box(80, 440, 1500, 110, "50 VMs = 50 copies of the same system", "each uses memory, disk and time", BROWN, PAPER)]],
     "VMs solved the waste of hardware, but brought a waste of *copies*.")

# bridge
bd = cards(310, [("KEEP", "The app and its libraries", "The parts each app really needs"),
                 ("DROP", "The extra operating systems", "Ten apps can share one")], 816, 32, 300)
slide("Does every app need its own operating system?",
      "SAY: Before, we asked how to use one server well and keep apps apart. VMs did that, but gave every app a whole operating system. Ask the room: does the shop app really need its own copy of Linux? Mostly it needs its own libraries and a private space. So let us drop the copies and keep the private space. That is the idea of a container.",
      head("THE NEXT QUESTION", "Does every app need its own operating system?", True) + bd[0],
      [bd[1], div(128, 680, 1664, "The answer: share one operating system, but keep a private space for each app.", 40, SANS, PAPER, 600)], dark=True)

# same picture
def ctr(x, y, w, h, name, fill=MINT):
    b = (h - 42) / 2
    return (rect(x, y, w, h, PAPER, TEAL) + box(x + 8, y + 14, w - 16, b, name, None, fill)
            + box(x + 8, y + 24 + b, w - 16, b, "libraries", None, GREY, bold=False))
tri = ("shop", "email", "reports")
wide("The same apps, without the extra copies", P4, "The same apps, without the extra copies",
     "SAY: On the left is the picture we already know: virtual machines. Now build the right side. Same hardware. One operating system. Next to the apps sits the container engine, such as Docker Engine, which creates and manages containers. Then the same three apps with their libraries, but no operating system of their own. Look at the space that is left. Docker is one tool for making containers; there are others.",
     [[text(405, 60, "Virtual machines", TEAL, 600, 28), "".join(vm(40 + i * 250, 88, 230, 312, f"VM {i+1}", n) for i, n in enumerate(tri)),
       box(40, 416, 730, 70, "hypervisor", None, NAVY, PAPER), box(40, 502, 730, 70, "hardware", None, GREY)],
      [text(1259, 60, "Containers", TEAL, 600, 28), box(894, 502, 730, 70, "hardware", None, GREY)],
      [box(894, 416, 730, 70, "one operating system", None, NAVY, PAPER)],
      [box(1459, 228, 165, 172, "engine", ["sets up", "the rest"], PEACH)],
      ["".join(ctr(894 + i * 188, 228, 165, 172, n) for i, n in enumerate(tri))],
      [box(894, 88, 730, 116, "free room", "for more apps, or a smaller server", "none", TEAL, TEAL, True)]],
     "Containers leave out the extra operating systems. That is why they are *lighter*.")

# inside
split("What is inside a container", P4, "What is inside a container",
      "SAY: A container holds the app, the runtime and libraries it needs, and a small set of system files. People often say it has no operating system. To be exact: it has no kernel. The kernel is the core of the operating system, and the container borrows it from the host. Many images do include some Linux files, such as a shell. The host can still set who may use how much.",
      [("The *app* itself", [box(60, 52, 662, 110, "app", "shop", MINT, stroke=TEAL)]),
       ("The *libraries* it needs, in the versions you tested", [box(60, 180, 662, 110, "runtime + libraries", "tested versions", MINT)]),
       ("A few *system files*, but no full system", [box(60, 308, 662, 110, "small system files", "often a few Linux files", GREY)]),
       ("*Borrowed* from the host: the kernel", [f'<line x1="30" y1="440" x2="752" y2="440" stroke="{BROWN}" stroke-width="3" stroke-dasharray="9 7"/>',
                                                box(60, 462, 662, 110, "kernel", "shared, on the host", NAVY, PAPER)])],
      "dashed line = edge of the container")

# process
wide("The engine sets up, then steps aside", P4, "The engine sets up, then steps aside",
     "SAY: A container is a normal process on the host, with a private view. Compare two helpers. The hypervisor is a referee: it stands between every VM and the hardware all the time. The container engine is more like a stage manager: it prepares the stage, starts the show, and keeps an eye on it. When the app works, it talks straight to the kernel. There is no second operating system to start, so a container can start very quickly. How long your app then needs to get ready is up to the app.",
     [[box(40, 80, 300, 120, "you", "docker run ...", GREY)],
      [arrow(340, 140, 470, 140), box(470, 80, 340, 120, "engine", "sets it up", PEACH)],
      [arrow(810, 140, 980, 140, "starts"), box(980, 80, 200, 120, "shop", "process", MINT, stroke=TEAL), box(1200, 80, 200, 120, "email", "process", MINT, stroke=TEAL), box(1420, 80, 204, 120, "reports", "process", MINT, stroke=TEAL)],
      [box(40, 400, 1584, 90, "ONE KERNEL · shared by all containers", None, NAVY, PAPER), box(40, 504, 1584, 70, "hardware", None, GREY)],
      ["".join(arrow(x, 200, x, 396, None, TEAL) for x in (1080, 1300, 1522)), text(890, 310, "straight to the kernel", TEAL, 600, 24, "middle")]],
     "A hypervisor stays in the middle. A container's app talks *straight to the kernel*.")

# fit
five = ("shop", "email", "reports", "backups", "website")
B = 150
vrow = "".join(box(82 + i * 2 * B, 110, B - 6, 110, "own OS", None, PEACH, bold=False) + box(82 + i * 2 * B + B, 110, B - 6, 110, n, None, MINT) for i, n in enumerate(five))
wide("More fits on the same server", P4, "More fits on the same server",
     "SAY: Here are our five apps again, on one server. With VMs, each app brings its own operating system. With containers, one operating system serves all five. The room that is left can hold more apps, or you can use a smaller server. NOTE: the sizes are an example to show the idea, not real measurements. Real savings depend on the apps.",
     [[text(82, 80, "five virtual machines", NAVY, 600, 24, "start"), vrow],
      [text(82, 320, "five containers", NAVY, 600, 24, "start"), box(82, 350, B - 6, 110, "one OS", None, PEACH, bold=False)],
      ["".join(box(82 + (i + 1) * B, 350, B - 6, 110, n, None, MINT) for i, n in enumerate(five))],
      [box(82 + 6 * B, 350, 4 * B - 6, 110, "free room", "more apps, or a smaller server", "none", TEAL, TEAL, True)],
      [text(1576, 560, "example sizes", SLATE, anchor="end")]],
     "Same five apps. One operating system instead of *five*.")

# noisy
def five_boxes(sub, c=MINT, st=TEAL, skip=()):
    return "".join(box(40 + i * 323.5, 60, 290, 130, n, sub, c, stroke=st) for i, n in enumerate(five) if i not in skip)
def power(ws, hot=False):
    out, x = rect(40, 400, 1584, 110, PAPER, SLATE), 40
    for i, (n, w) in enumerate(zip(five, ws)):
        out += rect(x + 3, 403, w - 6, 104, BROWN if hot and i == 2 else MINT, r=8)
        if w > 130: out += text(x + w / 2, 463, n, PAPER if hot and i == 2 else NAVY, 600)
        x += w
    return out
even = (316.8,) * 5
wide("The catch: noisy neighbours", P5, "The catch: noisy neighbours",
     "SAY: Every fix brings a new problem, remember? Here is our reports app again. In a container it shares the host with the others. If it grabs the processor or memory, the others get slow. Think of a neighbour with loud music at 2 am. The fix is a limit, for example: docker run --cpus 1 --memory 512m. The kernel then enforces it. Passing the memory limit can stop that one container. Limits help a lot, but the kernel is still shared: a kernel crash, or a serious kernel security hole, can affect every container. VMs keep a thicker wall.",
     [[five_boxes("working"), box(40, 206, 1584, 70, "one operating system, shared", None, NAVY, PAPER), text(40, 376, "the server's power", SLATE, 600, 24, "start"), power(even)],
      [box(40 + 2 * 323.5, 60, 290, 130, "reports", "wants it all", PEACH, "#a85a12", BROWN), bad(40 + 2 * 323.5 + 276, 66), power((110, 110, 1144, 110, 110), True)],
      [five_boxes("slow", PEACH, BROWN, (2,))],
      [five_boxes("working"), power(even), text(832, 376, "limit for reports: 1 CPU, 512 MB", TEAL, 600),
       "".join(f'<line x1="{x}" y1="392" x2="{x}" y2="518" stroke="{TEAL}" stroke-width="6"/>' for x in (673.6, 990.4)),
       "".join(good(40 + i * 323.5 + 276, 66) for i in range(5))],
      [text(832, 566, "still shared: the kernel", "#a85a12", 600)]],
     "Set *limits*, so one busy container cannot take everything.")

# compare2
table("VM and container, side by side", "COMPARE", "Virtual machine and container, side by side",
      "SAY: Same kind of table as before, one step further. Let people guess the right column. There is no winner. Ask what you need: a thick wall or another kind of operating system, choose a VM. Many light copies of your own apps, choose containers.",
      ("QUESTION", "VIRTUAL MACHINE", "CONTAINER"),
      [("What does it carry?", "App, libraries, full system", "App, libraries, a few files"),
       ("Which kernel?", "Its own", "The host's, shared"),
       ("How fast to start?", "Must start a whole system", "Starts like a process"),
       ("How strong is the wall?", "Thicker", "Thinner: one shared kernel"),
       ("Good for", "Strong walls, mixed systems", "Many light apps, easy to move")],
      "Neither one always wins. Choose by the *wall* you need.")

# together
wide("They work well together", P5, "They work well together",
     "SAY: It is not one or the other. In the cloud, containers often run inside virtual machines. The VM gives a thick wall between teams or customers. The containers make each team's apps light and easy to move. Your laptop does it too: on Mac and Windows, Docker Desktop runs Linux containers inside a small Linux VM.",
     [[box(40, 500, 1584, 74, "hardware", None, GREY), box(40, 412, 1584, 74, "hypervisor", None, NAVY, PAPER)],
      [rect(40, 40, 776, 356, PAPER, TEAL), text(428, 84, "VM: team A", TEAL, 600, 28), box(66, 310, 724, 66, "its own operating system", None, PEACH, bold=False),
       rect(848, 40, 776, 356, PAPER, TEAL), text(1236, 84, "VM: team B", TEAL, 600, 28), box(874, 310, 724, 66, "its own operating system", None, PEACH, bold=False)],
      ["".join(ctr(66 + i * 250, 110, 224, 184, n) for i, n in enumerate(("shop", "email", "reports")))],
      ["".join(ctr(874 + i * 250, 110, 224, 184, n) for i, n in enumerate(("backups", "website", "search")))]],
     "Thick walls between teams. Light containers *inside* each wall.")

# check2
q2 = [qa(300, "Does a container bring its own kernel?", "no"),
      qa(474, "One container has no limit. Can it slow the others?", "yes"),
      qa(648, "Can containers run inside a virtual machine?", "yes")]
slide("Check yourself: containers",
      "DO: Same game as before. Give 20 seconds, then a show of hands. Each click shows one answer. WHY: 1) No: it uses the host's kernel. 2) Yes: they share the same processor and memory, so set limits. 3) Yes: this is very common in the cloud, and on your Mac.",
      head("CHECK YOURSELF: CONTAINERS", "Yes or no?", True) + "".join(a for a, _ in q2),
      [b for _, b in q2] + [div(128, 840, 1664, "VMs copy the system. Containers share it.", 34, SANS, MIST)], dark=True)

# ship
wide("Ship the whole working setup", P5, "Ship the whole working setup",
     "SAY: Containers also solve an old problem: it works on my computer, but not on the live server. The joke answer became real: then we will ship your computer. We pack the app with the exact libraries we tested. That package is called an image. The same image goes to the test server and the live server. LIMITS: the server still needs a matching kind of processor and kernel. Passwords, settings and saved data are normally kept outside the image, so they can still differ. One question is left: who does the packing, the moving and the starting?",
     [[box(40, 90, 330, 150, "your laptop", "it works here", MINT, stroke=TEAL)],
      [arrow(370, 165, 500, 165, "pack"), box(500, 90, 330, 150, "image", "app + libraries", TEAL, PAPER)],
      [arrow(830, 140, 1120, 110, "same image", dy=-24), box(1120, 50, 480, 110, "test server", "works here too", MINT)],
      [arrow(830, 190, 1120, 250, "same image", dy=44), box(1120, 200, 480, 110, "live server", "works here too", MINT)],
      [box(40, 400, 1584, 130, "not packed: kernel, processor, passwords, saved data", "these can still differ", "none", "#a85a12", BROWN, True)]],
     "“It works on my computer.” “Then we will *ship your computer*.”")

# docker bridge
db = cards(310, [("PACK", "Make the image", "App and libraries together"),
                 ("MOVE", "Share the image", "From your laptop to a server"),
                 ("START", "Run the container", "And stop it, and start it again")], 533, 32, 300)
slide("Who packs, moves and starts it?",
      "SAY: We just shipped a whole working setup. But something has to pack it, move it and start it. That something is Docker. Remember the box we called the engine, the one that sets up the stage? We now open that box and look inside. Docker is the best known tool for this, not the only one.",
      head("THE NEXT QUESTION", "Who packs, moves and starts it?", True) + db[0],
      db[1:] + [div(128, 680, 1664, "The answer: Docker. Let us open the box we called the engine.", 40, SANS, PAPER, 600)], dark=True)


# docker map: three places, drawn the same way on every slide
SLOT = (326, 400, 474)
def zone(x, w, name, fill=PAPER, stroke=TEAL):
    return rect(x, 24, w, 552, fill, stroke) + text(x + w / 2, 74, name, TEAL, 600, 28)
def area(x, name):
    return rect(x, 262, 340, 290, "none", TEAL, True) + text(x + 18, 302, name, TEAL, 600, 24, "start")
def item(x, w, slot, name, fill=PEACH, stroke="none"):
    return box(x, SLOT[slot], w, 62, name, None, fill, stroke=stroke)
img = lambda s, n, st="none": item(870, 300, s, n, PEACH, st)
con = lambda s, n: item(490, 300, s, n, MINT, TEAL)
reg = lambda s, n, st="none": item(1290, 314, s, n, PEACH, st)
CLIENT, HOSTZ, REGZ = zone(30, 370, "you"), zone(430, 800, "Docker host"), zone(1260, 374, "registry")
DAEMON = box(470, 110, 720, 100, "Docker daemon", "does the work", NAVY, PAPER)
AREAS = area(470, "containers") + area(850, "images")
BASEMAP = CLIENT + HOSTZ + DAEMON + AREAS + REGZ
ask = lambda a, b: box(56, 110, 318, 100, a, b, GREY) + arrow(374, 160, 466, 160)
def todo(n, s):
    return num(82, 300 + (n - 1) * 92, n) + text(122, 308 + (n - 1) * 92, s, NAVY, 400, 24, "start")

wide("Docker has three places", P6, "Docker has three places",
     "SAY: This is our map for the rest of the talk. Middle: the Docker host, the computer that runs the Docker daemon. A daemon is a program that keeps running in the background. It is the brain. Left: you, with a Docker client. Under the daemon: the images and the containers it looks after. Right: the registry, an online store for images, public or private. Docker Hub is the best known. You and the host can be the same laptop. There is also storage and networking; we leave those out for now.",
     [[HOSTZ, DAEMON], [CLIENT, box(56, 110, 318, 100, "Docker client", "where you ask", GREY), arrow(374, 160, 466, 160)],
      [AREAS], [REGZ, box(1290, 110, 314, 100, "image store", "public or private", PEACH)]],
     "*You* ask. The *host* does the work. The *registry* keeps the images.")

wide("You ask, the daemon works", P6, "You ask, the daemon works",
     "SAY: Think of a restaurant. You do not cook. You order at the window, and the kitchen cooks. The client is you ordering, the API is the order window, the daemon is the kitchen. You can order in three ways: by typing commands, by clicking in Docker Desktop, or from your own program. All use the same window. DETAIL: Docker Desktop is more than a client. On Mac and Windows it also runs the daemon, inside a small Linux VM. CAUTION: whoever can use this window can control the Docker host, so do not open it to everyone.",
     [[box(40, 50, 400, 130, "command line", "docker ...", GREY)],
      [box(40, 230, 400, 130, "Docker Desktop", "click instead of type", GREY)],
      [box(40, 410, 400, 130, "your own program", "written by you", GREY)],
      ["".join(arrow(440, y, 676, t) for y, t in ((115, 250), (295, 295), (475, 340))), box(680, 190, 300, 210, "API", ["the order", "window"], PEACH, stroke=BROWN)],
      [arrow(980, 295, 1176, 295, "passes on"), box(1180, 190, 444, 210, "Docker daemon", ["the kitchen", "runs all the time"], NAVY, PAPER)]],
     "Every order goes through the same window, the *API*, to the same *daemon*.")

wide("docker pull: get an image", P6, "docker pull: get an image",
     "SAY: Our shop app needs Python, so first we get an image that has it. You type docker pull python. The client passes it to the daemon. The daemon fetches the image from the registry and keeps it on the host. Notice: the image goes to the host, not to the client. If you do not name a version, Docker uses the tag called latest, which can change later. For real work, name the version, such as python:3.12-slim.",
     [[BASEMAP, reg(2, "python"), reg(0, "nginx"), ask("docker pull", "python"), todo(1, "you ask")],
      [arrow(1190, 160, 1286, 160), box(1290, 110, 314, 100, "find python", None, GREY, bold=False), todo(2, "daemon finds it")],
      [arrow(1290, 505, 1174, 505, None, TEAL), img(2, "python", TEAL), todo(3, "image arrives")]],
     "*Pull* copies an image from the registry to the host.")

wide("docker build: make an image", P6, "docker build: make an image",
     "SAY: Now we make our own. A Dockerfile is a short recipe: start from the Python image, add the libraries, add our files. docker build sends the recipe and the files it needs, and the daemon's builder follows it step by step. The result is a new image, called shop, on the host. If the base image is missing, the build fetches it first. We do this live later.",
     [[BASEMAP, reg(2, "python"), reg(0, "nginx"), img(2, "python"), ask("docker build", "-t shop .")],
      [box(56, 236, 318, 90, "Dockerfile", "+ app files", PEACH, stroke=BROWN), arrow(374, 281, 466, 204, None, BROWN), num(82, 380, 1), text(122, 388, "you send a recipe", NAVY, 400, 24, "start")],
      [num(82, 456, 2), text(122, 464, "daemon follows it", NAVY, 400, 24, "start")],
      [arrow(1120, 210, 1120, 396, None, TEAL), img(1, "shop", TEAL), num(82, 532, 3), text(122, 540, "new image: shop", NAVY, 400, 24, "start")]],
     "*Build* turns a recipe and your files into an image.")

wide("docker run: start a container", P6, "docker run: start a container",
     "SAY: An image does nothing by itself. docker run asks the daemon to start a container from it. We run it twice, and get two containers from one image. The image is not used up or changed. If the image is not on the host, docker run pulls it first. In real use each container also gets a name and a port, so people can reach it.",
     [[BASEMAP, reg(2, "python"), reg(0, "nginx"), img(2, "python"), img(1, "shop"), ask("docker run", "shop"), todo(1, "you ask")],
      [arrow(740, 210, 740, 396, None, TEAL), arrow(870, 431, 794, 431, None, TEAL), con(1, "shop-1"), todo(2, "container starts")],
      [arrow(870, 446, 794, 500, None, TEAL), con(2, "shop-2"), todo(3, "run it once more")]],
     "One image can start *many* containers.")

wide("docker push: share your image", P6, "docker push: share your image",
     "SAY: Our shop image is only on this host. docker push uploads it to the registry. Then any host that is allowed can pull exactly this image and run it. That is how the test server and the live server got the same setup earlier. DETAIL: before a push, the image needs a name that includes your place in the registry, such as myteam/shop, and you must sign in. You can choose public or private.",
     [[BASEMAP, reg(2, "python"), reg(0, "nginx"), img(2, "python"), img(1, "shop"), con(1, "shop-1"), con(2, "shop-2"), ask("docker push", "myteam/shop"), todo(1, "you ask")],
      [arrow(1170, 431, 1286, 431, None, BROWN), reg(1, "myteam/shop", BROWN), todo(2, "image is uploaded")],
      [box(1290, 110, 314, 100, "other hosts", "can now pull it", MINT, stroke=TEAL), todo(3, "others can use it")]],
     "*Push* copies an image from the host to the registry.")

def tag(x, y, s, c=TEAL):
    return rect(x - len(s) * 7.2 - 8, y - 20, len(s) * 14.4 + 16, 30, PAPER, r=6) + text(x, y + 4, s, c, 600)
wide("Four commands on one map", P6, "Four commands on one map",
     "SAY: Walk through it once more. Pull brings an image in. Build makes one. Run starts containers from it. Push sends it out. Ask someone in the room to tell the story using the map. It can be one host or a hundred, one image or a thousand: the map stays the same.",
     [[BASEMAP, reg(2, "python"), reg(0, "nginx"), box(56, 110, 318, 100, "Docker client", "where you ask", GREY), arrow(374, 160, 466, 160)],
      [arrow(1290, 505, 1174, 505, None, TEAL), img(2, "python"), tag(1230, 488, "pull")],
      [arrow(1120, 210, 1120, 396, None, TEAL), img(1, "shop"), tag(1058, 242, "build")],
      [arrow(870, 431, 794, 431, None, TEAL), con(1, "shop-1"), arrow(870, 446, 794, 500, None, TEAL), con(2, "shop-2"), tag(832, 372, "run")],
      [arrow(1170, 431, 1286, 431, None, BROWN), reg(1, "myteam/shop"), tag(1230, 414, "push", "#a85a12")],
      ["".join(box(56, 250 + i * 76, 318, 62, n, None, MINT) for i, n in enumerate(("pull: bring in", "build: make", "run: start", "push: send out")))]],
     "One host or a hundred: the map *stays the same*.")

# check3
q3 = [qa(290, "I have a Dockerfile and want an image.", "build"),
      qa(450, "I want to copy an image from the registry.", "pull"),
      qa(610, "I have an image and want it running.", "run"),
      qa(770, "I want other servers to get my image.", "push")]
slide("Which command?",
      "DO: A quick game. Let people call out the command before each click. WHY: build makes an image from a recipe. Pull brings an image in. Run starts a container, and pulls the image first if it is missing. Push sends an image out.",
      head("CHECK YOURSELF: DOCKER", "Which command do I need?", True) + "".join(a for a, _ in q3),
      [b for _, b in q3], dark=True)

# layers bridge
lb = cards(310, [("MANY IMAGES", "Shop, email and reports use Python", "Is Python stored three times?"),
                 ("MANY CONTAINERS", "shop-1 and shop-2 use one image", "Is the image copied for each one?")], 816, 32, 300)
slide("Do we copy everything again?",
      "SAY: Remember the problem with virtual machines? The same system, copied fifty times. Now we have many images and many containers. Ask the room: did we just bring the copies back? Let people guess. Then answer: no. Images and containers are built from layers, and layers are shared.",
      head("THE NEXT QUESTION", "Do we copy everything again?", True) + lb[0],
      [lb[1], div(128, 680, 1664, "The answer: no. They share layers. Let us look inside.", 40, SANS, PAPER, 600)], dark=True)


# stack of layers
def layer(x, y, w, name, files, cx, cw, stroke=TEAL):
    out = rect(x, y, w, 140, PAPER, stroke) + text(x + 24, y + 78, name, TEAL, 600, 24, "start")
    for c, n, f in files:
        out += box(cx + c * (cw + 18), y + 32, cw, 76, n, None, f, bold=False)
    return out
F_BASE = [(0, "python", GREY), (1, "tools", GREY), (2, "settings v1", GREY)]
F_LIB = [(0, "flask", MINT), (2, "settings v2", MINT)]
F_APP = [(0, "app.py", PEACH)]
wide("An image is a stack of layers", P7, "An image is a stack of layers",
     "SAY: We drew an image as one box. Inside, it is a stack. The bottom layer has the base files. The next layer does not repeat them. It holds only what is new or changed: Flask is new, and the settings file is changed. The top layer adds our app. Each layer holds only the difference from the layers below. NOTE: the file names here are an example. A container does not start up a whole Linux system from these files; it uses the host's kernel.",
     [[layer(50, 420, 1080, "base", F_BASE, 300, 250), text(1160, 498, "3 files", SLATE, 600, 24, "start")],
      [layer(50, 244, 1080, "libraries", F_LIB, 300, 250), text(1160, 322, "adds 1, changes 1", SLATE, 600, 24, "start")],
      [layer(50, 68, 1080, "app", F_APP, 300, 250), text(1160, 146, "adds 1", SLATE, 600, 24, "start")]],
     "Each layer stores only *what is new or changed*.")

# one view
seen = [("app.py", PEACH), ("flask", MINT), ("settings v2", MINT), ("python", GREY), ("tools", GREY)]
wide("The container sees one folder", P7, "The container sees one folder",
     "SAY: The app does not see layers. It sees one normal folder. Imagine clear plastic sheets on top of each other, and you look down from above. You see a file from the highest sheet that has it. Settings is in two layers, so the upper one, version 2, is seen. Version 1 is still there, but hidden. The part of Linux that does this is called a union file system. Often it is OverlayFS.",
     [[layer(40, 420, 900, "base", F_BASE, 230, 210), layer(40, 244, 900, "libraries", F_LIB, 230, 210), layer(40, 68, 900, "app", F_APP, 230, 210)],
      [arrow(940, 310, 1060, 310, None, TEAL), rect(1064, 24, 560, 552, PAPER, TEAL), text(1344, 74, "what the app sees", TEAL, 600, 28)],
      ["".join(box(1104, 100 + i * 92, 480, 76, n, None, f, bold=False) for i, (n, f) in enumerate(seen))],
      [box(230 + 2 * 228, 452, 210, 76, "settings v1", None, "none", "#a85a12", BROWN, True, bold=False), bad(230 + 2 * 228 + 204, 456), text(230 + 2 * 228 + 105, 552, "hidden", "#a85a12", 600)]],
     "Many layers, *one view*. The highest copy of a file is the one you see.")

# new image
wide("Change an image, get a new image", P7, "Change an image, get a new image",
     "SAY: An image never changes. If you change the greeting in the shop and build again, you get a second image. But it is not a full second copy. The base and the libraries are the same, so both images use the same layers. Only the app layer is new. REAL EXAMPLE: we built two versions of Journey, the small app we run live later. Each has 9 layers, and 8 of them are the same. TRY IT: docker image inspect --format '{{json .RootFS.Layers}}' journey:1.0, then the same for 1.1, and compare the lists.",
     [[text(436, 70, "shop:1.0", TEAL, 600, 28), box(50, 110, 772, 110, "app: Hello", None, PEACH, stroke=BROWN), box(50, 264, 772, 110, "libraries", None, MINT), box(50, 400, 772, 110, "base", None, GREY)],
      [text(1228, 70, "shop:1.1", TEAL, 600, 28), box(842, 110, 772, 110, "app: Hello again", "new layer", PEACH, stroke=BROWN)],
      [rect(44, 258, 1576, 258, PANEL, PANEL), box(50, 264, 1564, 110, "libraries", "stored once, used by both", MINT), box(50, 400, 1564, 110, "base", "stored once, used by both", GREY)],
      [text(832, 566, "real test: 8 of 9 layers were the same", "#a85a12", 600)]],
     "Same layers are stored *once*. Only the changed part is new.")

# pull reuse
Lx, Rx = 40, 864
wide("Pull only what is missing", P7, "Pull only what is missing",
     "SAY: Back to our map. The host already has shop. Now we pull email. It uses the same base. Docker looks at each layer. The base is already here, so it is not downloaded again. Only the missing layers come. docker pull shows this with the words Already exists. Push works in a similar way: layers the registry already has do not need to be sent again. This works only if the layers are truly the same, not just similar.",
     [[rect(Lx, 24, 760, 552, PAPER, TEAL), text(Lx + 380, 74, "Docker host", TEAL, 600, 28), rect(Rx, 24, 760, 552, PAPER, TEAL), text(Rx + 380, 74, "registry", TEAL, 600, 28),
       box(Lx + 30, 110, 320, 110, "shop app", None, PEACH), box(Lx + 30, 250, 320, 110, "shop libraries", None, MINT), box(Lx + 30, 420, 700, 110, "base", "already here", GREY),
       box(Rx + 60, 110, 640, 110, "email app", None, PEACH), box(Rx + 60, 250, 640, 110, "email libraries", None, MINT), box(Rx + 60, 420, 640, 110, "base", "same layer", GREY)],
      [good(Lx + 700, 428), text(832, 400, "skip", TEAL, 600), f'<line x1="{Lx+736}" y1="475" x2="{Rx+54}" y2="475" stroke="{TEAL}" stroke-width="3" stroke-dasharray="9 7"/>'],
      [arrow(Rx + 60, 305, Lx + 734, 305, None, TEAL), box(Lx + 380, 250, 350, 110, "email libraries", "pulled", MINT, stroke=TEAL)],
      [arrow(Rx + 60, 165, Lx + 734, 165, None, TEAL), box(Lx + 380, 110, 350, 110, "email app", "pulled", PEACH, stroke=TEAL)]],
     "Layers you already have are *not downloaded again*.")

# two containers
wide("Each container gets its own writable layer", P7, "Each container gets its own writable layer",
     "SAY: Now the containers. An image is read-only, but apps need to write. So each container gets its own thin layer on top. We start shop-1 and shop-2 from one image. Both read the same image below. Each writes only to its own layer. So shop-1 cannot see the files that shop-2 wrote. That layer is what makes two containers from one image different.",
     [[box(50, 450, 1564, 110, "image shop:1.0", "one copy, read-only, shared", PEACH)],
      [rect(50, 40, 752, 390, PAPER, TEAL), text(426, 92, "shop-1", TEAL, 600, 28), box(90, 130, 672, 100, "running app", None, TEAL, PAPER)],
      [box(90, 270, 672, 120, "own writable layer", "12 orders", MINT, stroke=TEAL)],
      [rect(862, 40, 752, 390, PAPER, TEAL), text(1238, 92, "shop-2", TEAL, 600, 28), box(902, 130, 672, 100, "running app", None, TEAL, PAPER), box(902, 270, 672, 120, "own writable layer", "3 orders", MINT, stroke=TEAL)]],
     "The image is *shared*. The writable layer is *private*.")

# life of the layer
wide("The writable layer lives with its container", P7, "The writable layer lives with its container",
     "SAY: Put it together. Read-only image layers below, one writable layer on top, plus the running app: that is a container. Now follow its life. You can stop it and start it again, and the layer stays. Remove it, and the layer is gone. We come back to where important data should live.",
     [[text(560, 446, "= image", TEAL, 600, 28, "start"), box(50, 300, 480, 80, "app files", "read-only", PEACH), box(50, 396, 480, 80, "libraries", "read-only", PEACH), box(50, 492, 480, 80, "base", "read-only", PEACH)],
      [box(50, 110, 480, 130, "writable layer", "new for each container", MINT, stroke=TEAL), text(290, 278, "+ the running app = container", TEAL, 600)],
      [box(640, 110, 300, 130, "running", "docker run", MINT, stroke=TEAL)],
      [arrow(940, 150, 1290, 150, "docker stop"), arrow(1290, 205, 940, 205, "docker start", dy=34), box(1294, 110, 320, 130, "stopped", "layer stays", PEACH)],
      [arrow(1454, 240, 1454, 396, "docker rm", dx=-84, dy=8), box(1294, 400, 320, 130, "removed", "layer is gone", "none", "#a85a12", BROWN, True)]],
     "Stopping keeps the layer. *Removing* loses it.")

# copy on write
wide("What happens when a container changes a file", P7, "What happens when a container changes a file",
     "SAY: Reading is easy: the container reads straight from the image. But what if it changes a file that came from the image? The image is read-only. So the file is first copied up into the writable layer, and the copy is changed. The image stays as it was. Deleting works in a similar way: the file is hidden, not removed from the image. The first change to a large file can be slower, because the whole file is copied. TRY IT: docker diff with a container name lists what changed. For the app we run live later, it showed A /app/data/visits.log. A means added, C means changed, D means deleted.",
     [[rect(40, 40, 980, 230, PAPER, TEAL), text(70, 92, "writable layer", TEAL, 600, 24, "start"),
       rect(40, 330, 980, 230, PAPER, BROWN), text(70, 382, "image (read-only)", "#a85a12", 600, 24, "start"), box(370, 410, 300, 100, "settings", "original", PEACH)],
      [num(1090, 110, 1), text(1136, 118, "read: from the image", NAVY, 400, 24, "start")],
      [arrow(520, 410, 520, 218, "copy up", dx=74, dy=8, color=TEAL), box(370, 114, 300, 100, "settings", "changed copy", MINT, stroke=TEAL), num(1090, 220, 2), text(1136, 228, "change: copy up first", NAVY, 400, 24, "start")],
      [good(664, 416), num(1090, 330, 3), text(1136, 338, "image stays the same", NAVY, 400, 24, "start")],
      [num(1090, 440, 4), text(1136, 448, "delete: only hidden", NAVY, 400, 24, "start")]],
     "A container never changes its image. It works on *its own copy*.")

# where to keep data
table("Where should data live?", "COMPARE", "Where should data live?",
      "SAY: The writable layer is fine for things you can lose, such as temporary files. For things you must keep, use a volume. A volume lives outside the container. Several containers can use the same volume, but the app must be able to handle that. An ordinary volume is on one host, so it is not a backup. Writing to a volume also avoids the copy-up step.",
      ("QUESTION", "WRITABLE LAYER", "VOLUME"),
      [("Container stopped?", "Data stays", "Data stays"),
       ("Container removed?", "Data is gone", "Data stays"),
       ("Share between containers?", "No", "Yes, if the app allows it"),
       ("Move to another host?", "Not easily", "Copy it, or share storage"),
       ("Good for", "Things you can lose", "Things you must keep")],
      "If you would miss it, do not keep it *only* in the container.")

# check4
q4 = [qa(300, "Can two images share the same layer?", "yes"),
      qa(474, "A container edits a file. Does the image change?", "no"),
      qa(648, "shop-1 writes a file. Can shop-2 see it?", "no")]
slide("Check yourself: layers",
      "DO: Give people 20 seconds, then a show of hands. Each click shows one answer. WHY: 1) Yes: equal layers are stored once and shared. 2) No: the change goes to the container's own layer. 3) No: each container has its own writable layer. They could share files through a volume.",
      head("CHECK YOURSELF: LAYERS", "Yes or no?", True) + "".join(a for a, _ in q4),
      [b for _, b in q4] + [div(128, 840, 1664, "Share what is the same. Keep apart what is different.", 34, SANS, MIST)], dark=True)

# ---------------------------------------------------------------- hands-on
# The slides come from build_files_to_container.py, so there is one source for both decks.
# Slides that repeat earlier parts (image, registry, VM, writable layer, quiz, take home) are left out.
import build_files_to_container as hands  # noqa: E402

main_count = hands.MAIN_COUNT
demo = {s["label"]: s for s in SLIDES[main_count:]}
del SLIDES[main_count:]


def reuse(label, title=None, old_title=None, eyebrow=None, say=None, swap=()):
    """Add a hands-on slide, changing only what it needs to fit this talk."""
    s = demo[label]
    f0, notes = s["frames"][0], s["notes"]
    for old in ("PART 1 · WORKS ON MY MACHINE", hands.P1, hands.P2, hands.P3, hands.P4, "THE WHOLE PICTURE"):
        f0 = f0.replace(f">{old}<", f">{P8}<")
    if title:
        t = f">{e(old_title or label)}</h2>"
        assert f0.count(t) == 1, label
        f0 = f0.replace(t, f">{e(title)}</h2>")
    if say:
        assert notes.startswith(("SAY: ", "DO: ")), label
        notes = f"SAY: {say} " + (notes[5:] if notes.startswith("SAY: ") else notes)
    for a, b in swap:
        assert notes.count(a) == 1, (label, a)
        notes = notes.replace(a, b)
    SLIDES.append(dict(label=title or s["label"], notes=notes, frames=[f0, *s["frames"][1:]], bg=s["bg"]))


hb = cards(300, [("DEMO 1", "Run it without Docker", "Meet a real process"),
                 ("DEMO 2", "Build an image", "See the layers"),
                 ("DEMO 3", "Run a container", "Reach it from outside"),
                 ("DEMO 4", "Lose a file", "See the writable layer"),
                 ("DEMO 5", "Change the app", "New image, new container")], 307, 32, 330)
slide("Does it really work like this?",
      "SAY: So far we drew pictures. The shop was only an example. Now let us take a real, tiny app and see if everything we said is true. Five short demos. Each one proves an idea from before. BEFORE YOU START: open Docker, open a terminal in Presentations/journey-lab, make sure port 8080 is free, and run docker pull python:3.12-slim. This is a good place for a break.",
      head("THE LAST QUESTION", "Does it really work like this?", True) + hb[0],
      hb[1:] + [div(128, 690, 1664, "Let us try it: one real app, five short demos.", 40, SANS, PAPER, 600)], dark=True)

reuse("Meet Journey: four files in a folder", say="Our shop was a drawing. This app is real, and it is small enough to understand completely. It is called Journey.",
      swap=[("This is our whole app. ", "")])
reuse("What the app does", "Inside app.py: four small jobs", "Inside app.py: four small jobs")
reuse("Running it creates a process", say="We said a container is a process. So let us first meet a plain process, with no container at all.",
      swap=[("The kernel is the core of the operating system: it hands out processor time, memory, files and network. All processes share one kernel. Remember that: containers depend on it.",
             "And here is the kernel again, at the bottom: all processes share it.")])
reuse("Demo 1: run it without Docker")
reuse("Why copying the file is not enough", "“Works on my machine”, for real", say="We joked about shipping the whole computer. Here is the problem behind the joke.")
reuse("The Dockerfile is the recipe", "Our recipe: the Dockerfile", say="The map had a box called Dockerfile. This is what is in ours.")
reuse("docker build turns the recipe into an image", "Our image gets a tag and an ID", say="We know build makes an image. The new part here is its two names.")
reuse("Demo 2: build and look inside", say="Watch for the layers we drew.")
reuse("What happens when a container starts", "Behind docker run: three steps", say="Remember the engine, our stage manager? This is how it sets the stage.")
reuse("Two doors: how a visitor gets in", say="One thing is still missing. The container is running, but how do visitors reach it?")
reuse("Demo 3: run the container")
reuse("Demo 4: lose the file on purpose", say="We said: stopping keeps the writable layer, removing loses it. Let us prove it.",
      swap=[("The error is the lesson.", "The error is the lesson. OPTIONAL PROOF: before step 4, docker diff web1 lists what is in the writable layer.")])
reuse("Keep important data in a volume", "The fix: keep the data in a volume", "Keep important data in a volume", say="Our table said: use a volume for things you must keep. This is how you add one.")
reuse("Demo 5: change the greeting", say="We said an image never changes, and a new image reuses layers. Last proof.")

pr = [qa(250, "Demo 1: the app got a process number", "a process"),
      qa(412, "Demo 2: the second build said CACHED", "layers reused"),
      qa(574, "Demo 3: the app said it was process 1", "private view"),
      qa(736, "Demo 4: the new container had no file", "own layer")]
slide("What did we prove?",
      "DO: Read each line and let people say the idea before you click. WHY: 1) A running program is a process. 2) Layers that did not change are reused. 3) Inside its private view, the app is the first process. On the host it has another number. 4) Each container has its own writable layer. Last line, demo 5: to change an app, build a new image and start a new container.",
      head("LOOK BACK", "What did we prove?", True) + "".join(a for a, _ in pr),
      [b for _, b in pr] + [div(128, 910, 1664, "Demo 5: to change an app, make a new image and a new container.", 34, SANS, MIST)], dark=True)
reuse("The whole journey in one picture", "Our app, from files to container", say="This is everything we just did, in one picture.")

# 18 whole picture
def col(x, title, tops, layers, verdict, ok):
    s = text(x + 245, 60, title, TEAL, 600, 28)
    w = (490 - 20 * (len(tops) - 1)) / len(tops)
    h = 400 - 84 * len(layers) - 96 + 96
    for i, t in enumerate(tops):
        s += box(x + i * (w + 20), 96, w, 400 - 84 * len(layers) - 0, t[0], list(t[1:]), MINT, stroke=TEAL)
    for j, (l, f, c) in enumerate(layers):
        s += box(x, 96 + 400 - 84 * len(layers) + 14 + j * 84, 490, 70, l, None, f, c)
    return s + text(x + 245, 560, verdict, "#a85a12" if not ok else TEAL, 600)
wide("The whole story in one picture", "THE WHOLE PICTURE", "The whole story in one picture",
     "SAY: Left: apps share one operating system. It is well used, but failures can spread. Middle: each VM has its own operating system. Separate, but with many copies. Right: containers share one kernel but keep their own files and libraries. Lighter, with a thinner wall than a VM. Each way is still used today. Docker is the tool we used for the right side.",
     [[col(40, "Shared server", [("app",), ("app",), ("app",)], [("one OS", PEACH, NAVY), ("hardware", GREY, NAVY)], "full, but failures spread", False)],
      [col(587, "Virtual machines", [("app", "own OS"), ("app", "own OS"), ("app", "own OS")], [("hypervisor", NAVY, PAPER), ("hardware", GREY, NAVY)], "separate, but many copies", False)],
      [col(1134, "Containers", [("app", "own libs"), ("app", "own libs"), ("app", "own libs")], [("one shared kernel", NAVY, PAPER), ("hardware", GREY, NAVY)], "light, but thinner walls", False)]],
     "Each step tries to use the hardware well *and* keep apps apart.")

# take home
tk = cards(300, [("PHYSICAL", "One server, all yours", "Often mostly unused"),
                 ("VM", "A server in a server", "Strong walls, own system"),
                 ("CONTAINER", "A process with its own space", "Light, shares the kernel"),
                 ("DOCKER", "Pull, build, run, push", "You ask, the daemon works"),
                 ("LAYERS", "Share what is the same", "Write in your own layer")], 307, 32, 370)
slide("Five ideas to take home",
      "SAY: Go back to the question from the start: is it well used, and what breaks when something fails? You can now answer it for servers, VMs and containers. You also know how Docker works, and why images and containers stay light. And you have seen all of it run. NEXT: many containers working together, with Compose. For how things work inside, see the two Deep Dive decks.",
      head("TAKE HOME", "Five ideas to take home", True) + tk[0],
      tk[1:] + [div(128, 730, 1664, "Next: many containers working together.", 36, SANS, MIST)], dark=True)

if __name__ == "__main__":
    build("Physical Servers to Containers")
