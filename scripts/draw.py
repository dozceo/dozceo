"""Draws every moving picture on the profile. Standard library only.

  python scripts/draw.py               redraw everything
  python scripts/draw.py paint blue    repaint the house first
"""
import json, math, os, re, sys, urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets")
STATE = os.path.join(HERE, "wall.json")
YEAR = os.path.join(HERE, "year.json")
LETTERS = json.load(open(os.path.join(HERE, "letters.json"), encoding="utf-8"))
RED, YELLOW, BLUE, PINK, GREEN, GREY, INK = "#e0262d", "#ffc531", "#2a5bd7", "#ff4f8b", "#1e8f62", "#ecebe6", "#17141f"
WOOD, WOOD2 = "#d49a5b", "#a86f38"
# wall colour: (wall, letters, writing on the wall)
WALLS = {"yellow": (YELLOW, RED, INK), "red": (RED, GREY, GREY), "blue": (BLUE, YELLOW, GREY),
         "green": (GREEN, YELLOW, GREY), "pink": (PINK, INK, INK)}
CALM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def width(font, s, size):
    return sum(LETTERS[font][c][0] for c in s) * size / 1000


def text(font, s, x, y, size, fill, anchor="start"):
    """Text as outlines, because GitHub pictures can't load fonts."""
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * width(font, s, size)
    k, out = size / 1000, []
    for c in s:
        w, d = LETTERS[font][c]
        if d:
            out.append(f'<path transform="translate({x:.1f} {y}) scale({k:.4f})" d="{d}"/>')
        x += w * k
    return f'<g fill="{fill}">{"".join(out)}</g>'


def svg(name, w, h, title, css, body, corners=""):
    """corners: "top" or "bottom" rounds that end of the house."""
    y, more = {"top": (0, 40), "bottom": (-40, 40)}.get(corners, (0, 0))
    clip = f'<rect y="{y}" width="{w}" height="{h+more}" rx="{28 if corners else 0}"/>'
    page = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">'
            f'<title>{title}</title><style>{css}{CALM}</style><clipPath id="page">{clip}</clipPath><g clip-path="url(#page)">{body}</g></svg>')
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)


def state():
    return json.load(open(STATE, encoding="utf-8"))


def ball(r):
    pent = lambda cx, cy, s, a: "M" + "L".join(f"{cx+s*math.cos(a+i*math.tau/5):.1f} {cy+s*math.sin(a+i*math.tau/5):.1f}" for i in range(5)) + "Z"
    d = pent(0, 0, r * .36, -math.pi / 2)
    seams = ""
    for i in range(5):
        a = -math.pi / 2 + i * math.tau / 5
        d += pent(r * .95 * math.cos(a), r * .95 * math.sin(a), r * .33, a + math.pi)
        seams += f"M{r*.36*math.cos(a):.1f} {r*.36*math.sin(a):.1f}L{r*.65*math.cos(a):.1f} {r*.65*math.sin(a):.1f}"
    return (f'<clipPath id="b"><circle r="{r}"/></clipPath><circle r="{r}" fill="#fff"/><g clip-path="url(#b)"><path d="{d}" fill="{INK}"/>'
            f'<path d="{seams}" stroke="{INK}" stroke-width="{r*.09:.1f}"/></g><circle r="{r-1}" fill="none" stroke="{INK}" stroke-width="2.5"/>')


def hop(points, beat, height, sink):
    """Ball that hops over points and back. Returns css, and the time of each landing."""
    route = list(range(len(points))) + list(range(len(points) - 2, 0, -1))
    n, total = len(route), len(route) * beat
    kx = "".join(f"{i*100/n:.3f}%{{transform:translate({points[p][0]:.1f}px,{points[p][1]:.1f}px)}}" for i, p in enumerate(route + [route[0]]))
    css = (f"@keyframes go{{{kx}}}@keyframes up{{0%,100%{{transform:translateY({sink}px);animation-timing-function:cubic-bezier(.2,.6,.4,1)}}"
           f"50%{{transform:translateY({-height}px);animation-timing-function:cubic-bezier(.6,0,.8,.4)}}}}@keyframes spin{{to{{transform:rotate(360deg)}}}}"
           f".go{{animation:go {total:.2f}s linear infinite}}.up{{animation:up {beat}s infinite}}.spin{{animation:spin {beat*4}s linear infinite}}")
    return css, route, total


def hero():
    """The roof: a name in lights against the sky, and the freshly painted front."""
    st = state()
    wall, _, pen = WALLS[st["wall"]]
    before = WALLS[st["before"]][0]
    name, W, H, roof, left = "HARISANKAR", 1200, 530, 330, 76
    size = (W - 2 * left) / width("wall", name, 1)
    cap = size * .69
    x, spots, letters = left, [], ""
    for i, c in enumerate(name):
        w = width("wall", c, size)
        spots.append((x + w / 2, roof - cap - 27))
        letters += f'<path d="M{x+w/2:.0f} {roof-20}V{roof}" stroke="#6b6780" stroke-width="7"/><g class="l l{i}">{text("wall", c, x, roof-9, size, YELLOW)}</g>'
        x += w
    spots = [(a, b - 9) for a, b in spots]
    css, route, total = hop(spots, .6, 104, 13)
    for i in range(len(name)):
        hits = sorted({round(k * 100 / len(route), 3) for k, p in enumerate(route + [route[0]]) if p == i})
        press, rest, fr = "transform:scale(1.03,.88);fill:#fff", "transform:none", {}
        for t in hits:
            for dt, v in ((-.7, rest), (0, press), (1.6, "transform:scale(.985,1.05)"), (3.2, rest)):
                if 0 <= t + dt <= 100:
                    fr[t + dt] = v
        fr.setdefault(0, rest); fr.setdefault(100, rest)
        css += f"@keyframes s{i}{{" + "".join(f"{t:.2f}%{{{v}}}" for t, v in sorted(fr.items())) + f"}}.l{i}{{animation:s{i} {total:.2f}s linear infinite}}"
    css += (".l{transform-box:fill-box;transform-origin:50% 100%}"
            "@keyframes paint{from{transform:translateX(-1290px)}to{transform:none}}.paint{animation:paint 2.6s cubic-bezier(.5,0,.3,1) both}"
            "@keyframes swing{from{transform:rotate(-4deg)}to{transform:rotate(4deg)}}.sign{transform-origin:1010px 352px;animation:swing 2.4s ease-in-out infinite alternate}"
            "@keyframes sway{from{transform:rotate(-3deg)}to{transform:rotate(4deg)}}.vine{transform-origin:120px 352px;animation:sway 3.6s ease-in-out infinite alternate}"
            "@keyframes tw{from{opacity:.25}to{opacity:1}}.t{animation:tw 1.8s ease-in-out infinite alternate}")
    stars = "".join(f'<circle class="t" style="animation-delay:-{i*.43%1.8:.2f}s" cx="{20+(i*.618034%1)*1160:.0f}" cy="{14+(i*.7548777%1)*190:.0f}" r="{1.6+i%3*.8}" fill="#fff"/>' for i in range(34))
    leaf = "#8fd6a8" if st["wall"] == "green" else GREEN
    vine = f'<path d="M120 0C104 38 138 64 116 128" fill="none" stroke="{INK if st["wall"]=="green" else "#146b48"}" stroke-width="5" stroke-linecap="round"/>'
    for lx, ly, a in ((114, 22, 200), (118, 40, -20), (124, 60, 200), (121, 82, -15), (116, 102, 195), (116, 124, 80)):
        vine += f'<path transform="translate({lx} {ly}) rotate({a})" d="M0 0C10-16 30-16 42 0C30 14 10 14 0 0Z" fill="{leaf}" stroke="{wall}" stroke-width="2.5"/>'
    by = re.sub(r"[^A-Za-z0-9-]", "", st.get("by", ""))[:39]
    sign_size = min(32, 190 / max(width("hand", by, 1), 1))
    body = (f'<rect width="{W}" height="{H}" fill="#1d1840"/>{stars}<circle cx="1090" cy="78" r="38" fill="{GREY}"/><circle cx="1074" cy="68" r="34" fill="#1d1840"/>'
            f'<clipPath id="front"><rect y="{roof+22}" width="{W}" height="{H}"/></clipPath><g clip-path="url(#front)"><rect y="{roof}" width="{W}" height="{H-roof}" fill="{before}"/>'
            f'<g class="paint"><rect x="-20" y="{roof}" width="{W+30}" height="{H-roof}" fill="{wall}"/><rect x="{W+4}" y="{roof+22}" width="58" height="{H-roof-22}" rx="20" fill="#fff"/><rect x="{W+2}" y="{roof}" width="24" height="{H-roof}" fill="{wall}"/></g></g>'
            f'<g class="vine"><g transform="translate(0 352)">{vine}</g></g>'
            f'<g class="sign"><path d="M930 350V384M1090 350V384" stroke="{INK}" stroke-width="3"/><rect x="900" y="382" width="220" height="92" rx="8" fill="#fff" stroke="{INK}" stroke-width="3"/>'
            f'{text("small","HOUSE PAINTED BY",1010,412,18,INK,"middle")}{text("hand",by,1010,454,sign_size,RED,"middle")}</g>'
            f'{letters}<rect y="{roof}" width="{W}" height="22" fill="{WOOD}"/><rect y="{roof+15}" width="{W}" height="7" fill="{WOOD2}"/>'
            f'{text("wall","Come in. Every room",212,412,39,pen)}{text("wall","is something I made.",212,458,39,pen)}{text("small","Tap a bucket to repaint the house.",212,506,24,pen)}'
            f'<g class="go"><g class="up"><g class="spin">{ball(27)}</g></g></g>')
    svg("hero.svg", W, H, "Harisankar. Come in. Every room is something I made.", css, body, "top")


def shell(H, inside):
    """Walls left and right in the house colour, and the floor under the room."""
    wall = WALLS[state()["wall"]][0]
    return (f'<rect width="1200" height="{H}" fill="{inside}"/>',
            f'<path d="M0 0H38V{H}H0ZM1162 0H1200V{H}H1162Z" fill="{wall}"/><path d="M38 0V{H}M1162 0V{H}" stroke="{INK}" stroke-width="3" opacity=".35"/>'
            f'<rect y="{H-20}" width="1200" height="20" fill="{WOOD}"/><rect y="{H-7}" width="1200" height="7" fill="{WOOD2}"/>')


def room(name, inside, fg, number, title, lines, tech, css, art, plate=True):
    H = 360
    back, front = shell(H, inside)
    words = ""
    if plate:
        words += text("wall", title, 78, 176, 54 if width("wall", title, 54) < 430 else 430 / width("wall", title, 1), fg)
    for i, l in enumerate(lines):
        words += text("small", l, 78, 220 + i * 33, 27, fg)
    words += text("small", tech, 78, 306, 20, fg)
    badge = f'<circle cx="102" cy="82" r="25" fill="{fg}"/>{text("wall",str(number),102,92,28,inside,"middle")}' if plate else ""
    svg(f"room-{name}.svg", 1200, H, f"{title}: {' '.join(lines)}", css, back + art + words + badge + front)


def window(x, y, w, h, colour, cls=""):
    return (f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#fff" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M{x} {y+22}V{y+9}a9 9 0 0 1 9-9H{x+w-9}a9 9 0 0 1 9 9V{y+22}Z" fill="{colour}" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M{x+16} {y+42}H{x+w-30}M{x+16} {y+58}H{x+w-52}" stroke="{INK}" stroke-width="5" stroke-linecap="round" opacity=".25"/></g>')


def rooms():
    # 5. Muri: open windows come up out of their box, under the lamp
    logo = open(os.path.join(HERE, "muri-logo.svg"), encoding="utf-8").read()
    logo = re.sub(r"<svg [^>]*?viewBox=\"([^\"]+)\"[^>]*>", r'<svg x="66" y="4" width="292" height="188" viewBox="\1">', logo, count=1)
    css = "".join(f"@keyframes w{i}{{0%,{8+i*5}%{{transform:translateY(200px)}}{20+i*5}%,{74+i*3}%{{transform:none}}{88+i*3}%,100%{{transform:translateY(200px)}}}}.w{i}{{animation:w{i} 6s cubic-bezier(.3,1.3,.5,1) infinite}}" for i in range(4))
    css += "@keyframes lamp{from{transform:rotate(-7deg)}to{transform:rotate(7deg)}}.lamp{transform-origin:640px 0;animation:lamp 2.2s ease-in-out infinite alternate}@keyframes blob{from{transform:translateY(26px)}to{transform:translateY(-26px)}}.blob{animation:blob 3s ease-in-out infinite alternate}"
    art = (f'<path d="M520 340V130C520 60 580 0 660 0H1162V340Z" fill="{RED}"/>'
           f'<g class="lamp"><path d="M640 0V62" stroke="{INK}" stroke-width="4"/><path d="M602 100L540 262H740L678 100Z" fill="{YELLOW}" opacity=".3"/><path d="M598 102C602 74 620 60 640 60S678 74 682 102Z" fill="{BLUE}" stroke="{INK}" stroke-width="3"/></g>'
           f'<clipPath id="box"><path d="M700 0H1160V206H700Z"/></clipPath><g clip-path="url(#box)">{window(742,58,140,104,BLUE,"w0")}{window(960,66,140,104,PINK,"w3")}{window(858,30,140,104,GREEN,"w1")}{window(836,112,150,104,YELLOW,"w2")}</g>'
           f'<path d="M728 204H1112L1096 260H744Z" fill="{YELLOW}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><rect x="866" y="220" width="108" height="26" rx="4" fill="{GREY}"/>{text("small","WINDOWS",920,239,16,INK,"middle")}'
           f'<path d="M586 252L594 180H626L634 252Z" fill="#4a2a8a" stroke="{INK}" stroke-width="3"/><g class="blob"><circle cx="608" cy="222" r="8" fill="{PINK}"/></g><g class="blob" style="animation-delay:-1.7s"><circle cx="613" cy="214" r="6" fill="{YELLOW}"/></g><rect x="580" y="248" width="60" height="13" rx="4" fill="{INK}"/>'
           f'<rect x="548" y="260" width="590" height="16" rx="3" fill="{WOOD}" stroke="{INK}" stroke-width="3"/><path d="M576 276V342M1110 276V342" stroke="{INK}" stroke-width="10"/>')
    room("muri", GREY, INK, 5, "Muri", ["Your computer's desktop,", "as a 3D room."], "three.js + Electron  ·  open source", css, logo + art, plate=False)

    # 4. HandPilot: a tracked hand pinches a window and carries it across the room
    open_, pinch = {}, {}
    base = {0: (0, 0), 1: (-34, -14), 2: (-60, -44), 5: (-26, -92), 9: (0, -98), 13: (24, -90), 17: (44, -74)}
    open_.update(base); pinch.update(base)
    open_.update({3: (-84, -70), 4: (-104, -94), 6: (-34, -128), 7: (-38, -152), 8: (-42, -174)})
    pinch.update({3: (-78, -76), 4: (-74, -108), 6: (-48, -128), 7: (-66, -130), 8: (-74, -112)})
    for k, dx in ((10, 0), (14, 8), (18, 13)):
        b = base[k - 1]
        for j, s in enumerate((36, 62, 84) if k != 18 else (26, 44, 60)):
            open_[k + j] = pinch[k + j] = (b[0] + dx * (j + 1) * .6, b[1] - s)
    bones = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),(13,17),(17,18),(18,19),(19,20),(0,17)]
    def hand(p):
        return (f'<path d="{"".join(f"M{p[a][0]:.0f} {p[a][1]:.0f}L{p[b][0]:.0f} {p[b][1]:.0f}" for a,b in bones)}" stroke="{GREY}" stroke-width="7" stroke-linecap="round"/>'
                + "".join(f'<circle cx="{q[0]:.0f}" cy="{q[1]:.0f}" r="{9 if i in (4,8) else 6.5}" fill="{YELLOW if i in (4,8) else RED}" stroke="{INK}" stroke-width="2"/>' for i, q in p.items()))
    css = ("@keyframes hx{0%,14%{transform:translate(0,0)}26%,34%{transform:translate(-46px,14px)}60%,72%{transform:translate(182px,-16px)}92%,100%{transform:translate(0,0)}}"
           "@keyframes wx{0%,34%{transform:translate(0,0)}60%,86%{transform:translate(228px,-30px)}96%,100%{transform:translate(0,0)}}"
           "@keyframes a{0%,28%{opacity:1}29%,66%{opacity:0}67%,100%{opacity:1}}@keyframes z{0%,28%{opacity:0}29%,66%{opacity:1}67%,100%{opacity:0}}"
           "@keyframes rec{50%{opacity:.15}}.rec{animation:rec 1.4s infinite}"
           ".hx{animation:hx 6s ease-in-out infinite}.wx{animation:wx 6s ease-in-out infinite}.a{animation:a 6s infinite}.z{opacity:0;animation:z 6s infinite}")
    art = (f'<rect x="560" y="28" width="566" height="286" rx="16" fill="#1d459f" stroke="{INK}" stroke-width="4"/><circle cx="843" cy="28" r="11" fill="{INK}"/><circle class="rec" cx="843" cy="28" r="5" fill="{RED}"/>'
           f'<g transform="translate(430 -2) scale(1.18)"><g>{window(140,56,150,104,YELLOW,"wx")}<g class="hx"><g transform="translate(330 238)"><g class="a">{hand(open_)}</g><g class="z">{hand(pinch)}</g></g></g></g></g>')
    room("handpilot", BLUE, GREY, 4, "HandPilot", ["Run Windows with your", "hands and a webcam."], "Python  ·  fully offline", css, art)

    # 3. FlowBlocks: a plan draws itself, then the work runs through it
    n = {"Idea": (590, 142, YELLOW, 0), "Design": (764, 62, PINK, 1), "Build": (764, 222, GREEN, 1), "Test": (938, 142, RED, 2)}
    css = ""
    for k in range(3):
        a = 4 + k * 9
        css += (f"@keyframes p{k}{{0%,{a}%{{transform:scale(0)}}{a+5}%,92%{{transform:none}}97%,100%{{transform:scale(0)}}}}.p{k}{{transform-box:fill-box;transform-origin:50% 50%;animation:p{k} 8s cubic-bezier(.3,1.5,.5,1) infinite}}"
                f"@keyframes q{k}{{0%,{a+4}%{{stroke-dashoffset:200;opacity:1}}{a+10}%,91%{{stroke-dashoffset:0;opacity:1}}94%,100%{{stroke-dashoffset:0;opacity:0}}}}.q{k}{{stroke-dasharray:200;animation:q{k} 8s linear infinite}}")
    ways = (("M718 160C742 160 740 90 764 90", 0), ("M718 180C742 180 740 250 764 250", 0), ("M892 90C916 90 914 160 938 160", 1), ("M892 250C916 250 914 180 938 180", 1))
    css += "@keyframes run{0%,36%{offset-distance:0%;opacity:0}37%{opacity:1}50%,62%{offset-distance:100%;opacity:1}63%,100%{offset-distance:100%;opacity:0}}@keyframes run2{0%,52%{offset-distance:0%;opacity:0}53%{opacity:1}67%,80%{offset-distance:100%;opacity:1}81%,100%{offset-distance:100%;opacity:0}}.r0{opacity:0;animation:run 8s ease-in-out infinite}.r1{opacity:0;animation:run2 8s ease-in-out infinite}"
    art = f'<rect x="556" y="30" width="556" height="284" fill="#1b429f" stroke="{INK}" stroke-width="4"/><path d="' + "".join(f"M{580+i*28} 32V312" for i in range(19)) + "".join(f"M558 {58+i*28}H1110" for i in range(9)) + '" stroke="#fff" opacity=".12"/>'
    art += f'<rect x="540" y="18" width="588" height="20" rx="10" fill="{WOOD}" stroke="{INK}" stroke-width="3"/><rect x="540" y="306" width="588" height="20" rx="10" fill="{WOOD}" stroke="{INK}" stroke-width="3"/>'
    art += "".join(f'<path class="q{k}" d="{d}" fill="none" stroke="{GREY}" stroke-width="5"/>' for d, k in ways)
    art += "".join(f'<g class="p{k}"><rect x="{x}" y="{y}" width="128" height="56" rx="10" fill="{c}" stroke="{INK}" stroke-width="3"/>{text("wall",t,x+64,y+36,24,GREY if c in (GREEN,RED) else INK,"middle")}</g>' for t, (x, y, c, k) in n.items())
    for d, k in ways:
        art += f'<circle class="r{k}" r="9" fill="#fff" stroke="{INK}" stroke-width="3" style="offset-path:path(&quot;{d}&quot;)"/>'
    room("flowblocks", YELLOW, INK, 3, "FlowBlocks", ["Draw how a system works,", "and plan it with AI."], "React  ·  Firebase  ·  public beta", css, art)

    # 2. Carousel Maker: blank slides go in, finished posts come out
    css = "@keyframes belt{to{transform:translateX(130px)}}.belt{animation:belt 1.6s linear infinite}@keyframes thump{0%,70%,100%{transform:none}82%{transform:translateY(9px)}}.thump{animation:thump 1.6s infinite}@keyframes roll{to{transform:rotate(360deg)}}.roll{transform-box:fill-box;transform-origin:50% 50%;animation:roll 1.6s linear infinite}"
    # the pattern of finished slides repeats every slide, so the loop has no jump
    done = lambda x: (f'<rect x="{x}" y="126" width="104" height="130" rx="6" fill="{YELLOW}" stroke="{INK}" stroke-width="3"/><circle cx="{x+72}" cy="162" r="20" fill="{RED}"/><path d="M{x+3} 218L{x+38} 178L{x+64} 206L{x+80} 194L{x+101} 216V224H{x+3}Z" fill="{BLUE}"/>'
                      f'<path d="M{x+14} 236H{x+72}M{x+14} 246H{x+50}" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    blank = lambda x: f'<rect x="{x}" y="126" width="104" height="130" rx="6" fill="#fff" stroke="{INK}" stroke-width="3"/><path d="M{x+26} 191H{x+78}M{x+52} 165V217" stroke="{INK}" stroke-width="4" opacity=".18"/>'
    art = (f'<clipPath id="in"><rect x="540" width="250" height="360"/></clipPath><clipPath id="out"><rect x="790" width="372" height="360"/></clipPath>'
           f'<g clip-path="url(#in)"><g class="belt">{"".join(blank(400+i*130) for i in range(4))}</g></g><g clip-path="url(#out)"><g class="belt">{"".join(done(660+i*130) for i in range(5))}</g></g>'
           f'<rect x="540" y="256" width="622" height="26" fill="{INK}"/>' + "".join(f'<g class="roll"><circle cx="{566+i*62}" cy="269" r="9" fill="{GREY}"/><path d="M{559+i*62} 269h14" stroke="{INK}" stroke-width="3"/></g>' for i in range(10))
           + f'<rect x="522" y="100" width="24" height="196" rx="6" fill="{GREY}" stroke="{INK}" stroke-width="4"/><path d="M580 282V342M1120 282V342" stroke="{INK}" stroke-width="10"/><g class="thump"><rect x="722" y="58" width="138" height="150" rx="16" fill="{RED}" stroke="{INK}" stroke-width="4"/><path d="M791 58V0" stroke="{INK}" stroke-width="18"/><rect x="742" y="80" width="98" height="46" rx="8" fill="{GREY}" stroke="{INK}" stroke-width="3"/><path d="M756 103h22l8-14 10 26 8-12h22" fill="none" stroke="{GREEN}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/><circle cx="764" cy="160" r="11" fill="{YELLOW}"/><circle cx="791" cy="160" r="11" fill="{BLUE}"/><circle cx="818" cy="160" r="11" fill="{GREEN}"/></g>'
           f'<rect x="714" y="206" width="154" height="80" rx="8" fill="{RED}" stroke="{INK}" stroke-width="4"/>{text("wall","PRESS",791,256,30,GREY,"middle")}')
    room("carousel", PINK, INK, 2, "Carousel Maker", ["An idea goes in,", "a finished post comes out."], "React  ·  TypeScript  ·  Gemini", css, art)

    # 1. Recursive Mentor: notes go in, the mentor answers
    css = "".join(f"@keyframes n{i}{{0%,{i*9}%{{transform:none;opacity:1}}{24+i*9}%{{transform:translate({230-i*8}px,{40-i*42}px) rotate({20-i*14}deg) scale(.3);opacity:1}}{25+i*9}%,92%{{transform:translate({230-i*8}px,{40-i*42}px) scale(.3);opacity:0}}93%{{transform:none;opacity:0}}100%{{transform:none;opacity:1}}}}.n{i}{{animation:n{i} 7s ease-in infinite}}" for i in range(3))
    css += "@keyframes say{0%,52%{transform:scale(0)}60%,90%{transform:none}96%,100%{transform:scale(0)}}.say{transform-origin:392px 214px;animation:say 7s cubic-bezier(.3,1.5,.5,1) infinite}@keyframes blink{0%,94%,100%{transform:none}97%{transform:scaleY(.1)}}.eye{transform-box:fill-box;transform-origin:50% 50%;animation:blink 3.5s infinite}"
    art = (f'<path d="M330 120V96" stroke="{INK}" stroke-width="5"/><circle cx="330" cy="90" r="9" fill="{RED}"/><rect x="270" y="118" width="120" height="104" rx="26" fill="{GREY}" stroke="{INK}" stroke-width="4"/>'
           f'<rect class="eye" x="300" y="148" width="14" height="24" rx="7" fill="{INK}"/><rect class="eye" x="346" y="148" width="14" height="24" rx="7" fill="{INK}"/><path d="M308 194H352" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
           f'<path d="M286 256C286 232 300 224 330 224S374 232 374 256Z" fill="{BLUE}" stroke="{INK}" stroke-width="4"/>')
    for i, (c, y) in enumerate(((YELLOW, 40), (PINK, 104), ("#ffffff", 168))):
        art += f'<g class="n{i}" style="transform-origin:{80+i*20}px {y+36}px"><rect x="{40+i*20}" y="{y}" width="92" height="74" rx="4" fill="{c}"/><path d="M{54+i*20} {y+22}h62M{54+i*20} {y+38}h54M{54+i*20} {y+54}h34" stroke="{INK}" stroke-width="4" stroke-linecap="round" opacity=".55"/></g>'
    art += f'<g class="say"><path d="M418 60H566a14 14 0 0 1 14 14V158a14 14 0 0 1-14 14H436L404 196L410 160V74a14 14 0 0 1 8-14Z" fill="#fff"/>{text("hand","You keep",492,104,32,INK,"middle")}{text("hand","avoiding this.",492,140,30,RED,"middle")}</g>'
    art = f'<g transform="translate(530 6)">{art}</g><rect x="560" y="262" width="560" height="16" rx="3" fill="{WOOD}" stroke="{INK}" stroke-width="3"/><path d="M590 278V342M1090 278V342" stroke="{INK}" stroke-width="10"/>'
    room("mentor", GREEN, GREY, 1, "Recursive Mentor", ["A Telegram mentor that", "learns from my notes."], "Python  ·  Gemini + Google Docs", css, art)


def street():
    """The front door and the letterbox."""
    wall, _, pen = WALLS[state()["wall"]]
    H = 300
    css = ("@keyframes post{0%,20%{transform:translate(150px,-70px) rotate(14deg)}45%,100%{transform:none}}@keyframes gone{0%,45%{opacity:1}50%,100%{opacity:0}}.post{animation:post 4s ease-in infinite,gone 4s infinite}"
           "@keyframes flag{0%,46%{transform:rotate(90deg)}54%,94%{transform:none}100%{transform:rotate(90deg)}}.flag{transform-origin:838px 160px;animation:flag 4s infinite}"
           "@keyframes sw{from{transform:rotate(-5deg)}to{transform:rotate(5deg)}}.g{transform-box:fill-box;transform-origin:50% 100%;animation:sw 2.6s ease-in-out infinite alternate}")
    body = (f'<rect width="1200" height="{H}" fill="{wall}"/><path d="M98 250V112a68 68 0 0 1 136 0V250Z" fill="{INK}"/><path d="M110 250V112a56 56 0 0 1 112 0V250Z" fill="{RED if wall!=RED else BLUE}"/><circle cx="202" cy="172" r="7" fill="{YELLOW}"/><rect x="138" y="90" width="56" height="44" rx="22" fill="{YELLOW}"/><rect x="78" y="246" width="176" height="14" fill="{GREY}"/>'
            f'{text("wall","Knock, or leave a letter.",300,150,39,pen)}{text("small","Say hello on LinkedIn",300,194,27,pen)}'
            f'<g class="post"><rect x="978" y="128" width="62" height="42" rx="3" fill="#fff" stroke="{INK}" stroke-width="3"/><path d="M978 130L1009 152L1040 130" fill="none" stroke="{INK}" stroke-width="3"/></g>'
            f'<rect x="934" y="190" width="16" height="70" fill="{WOOD2}"/><path d="M850 196V146a34 34 0 0 1 34-34H1000a34 34 0 0 1 34 34V196Z" fill="{GREY}" stroke="{INK}" stroke-width="4"/><path d="M966 196V146a34 34 0 0 1 68 0V196Z" fill="{INK}"/>'
            f'<g class="flag"><path d="M838 160V112H806V132H838" fill="{PINK if wall==RED else RED}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/></g>'
            f'<rect y="258" width="1200" height="42" fill="#1c7a52"/>')
    for i in range(46):
        x = 12 + i * 26
        body += f'<path class="g" style="animation-delay:-{i*.31%2.6:.2f}s" d="M{x} 264Q{x+3} {246-i*7%12} {x+9} {240-i*5%14}Q{x+10} 252 {x+12} 264Z" fill="{("#1c7a52","#2aa06d")[i%2]}"/>'
    svg("street.svg", 1200, H, "The front door. Say hello on LinkedIn", css, body, "bottom")


def pots():
    """The five buttons that repaint the wall."""
    for name, (c, _, _) in WALLS.items():
        body = (f'<rect width="240" height="164" fill="{WALLS[state()["wall"]][0]}"/><rect y="144" width="240" height="20" fill="{WOOD}"/><rect y="157" width="240" height="7" fill="{WOOD2}"/><g class="pot" transform="translate(50 20)"><path d="M34 34a36 30 0 0 1 72 0" fill="none" stroke="{INK}" stroke-width="5"/><path d="M26 36H114L107 116a8 8 0 0 1-8 7H41a8 8 0 0 1-8-7Z" fill="{GREY}" stroke="{INK}" stroke-width="3"/>'
                f'<path d="M20 28H120V46C120 62 104 62 104 48C104 84 84 84 84 56C84 68 68 68 68 54C68 100 46 100 46 52C46 62 20 62 20 46Z" fill="{c}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/></g>')
        svg(f"paint-{name}.svg", 240, 164, f"Paint the house {name}", "", body)


def contributions():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return None
    q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}}}",
         "variables": {"u": os.environ.get("PROFILE_USER", "dozceo")}}
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps(q).encode(), {"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        reply = json.load(urllib.request.urlopen(req, timeout=30))
    except OSError as e:
        print("contributions not read, keeping the last picture:", e)
        return None
    cal = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], [(w["contributionDays"][0]["date"], sum(d["contributionCount"] for d in w["contributionDays"])) for w in cal["weeks"]]


def shelf(data):
    """One book for each week. A busier week is a taller book."""
    W, H, floor = 1200, 370, 276
    back, front = shell(H, GREY)
    if data:
        json.dump(data, open(YEAR, "w", encoding="utf-8"))
    elif os.path.exists(YEAR):
        data = json.load(open(YEAR, encoding="utf-8"))
    if not data:
        body = f'{back}<rect x="66" y="{floor}" width="{W-132}" height="16" rx="4" fill="{WOOD}"/>{text("hand","The books arrive on the first run.",600,190,34,INK,"middle")}'
        return svg("shelf.svg", W, H, "An empty book shelf", "", body + front)
    total, weeks = data
    weeks = weeks[-52:]
    top = max(c for _, c in weeks) or 1
    step, books, spots = (W - 160) / len(weeks), "", []
    for i, (d, c) in enumerate(weeks):
        h = 12 + 150 * math.sqrt(c / top) if c else 7
        x, w = 80 + i * step, step - 2.5
        col = (RED, BLUE, YELLOW, GREEN, PINK)[(int(d[5:7]) - 1) % 5] if c else "#c9c6bd"
        books += f'<rect x="{x:.1f}" y="{floor-h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="2.5" fill="{col}"/>'
        if h > 46:
            books += f'<path d="M{x+3:.1f} {floor-h+12:.1f}h{w-6:.1f}M{x+3:.1f} {floor-12}h{w-6:.1f}" stroke="#fff" stroke-width="2.5" opacity=".75"/>'
        spots.append((x + w / 2, floor - h - 15))
    css, _, _ = hop([(sum(p[0] for p in g) / len(g), min(p[1] for p in g)) for g in (spots[k:k+3] for k in range(0, len(spots), 3))], .5, 34, 0)
    months, seen, last = "", None, -99
    for i, (d, _) in enumerate(weeks):
        if d[5:7] != seen:
            seen = d[5:7]
            if i - last > 2:
                months += text("small", date.fromisoformat(d).strftime("%b"), 80 + i * step, floor + 44, 20, INK); last = i
    body = (f'{back}{text("wall",f"{total:,}",80,66,44,RED)}'
            f'{text("small","contributions in a year. One book a week.",94+width("wall",f"{total:,}",44),64,24,INK)}{books}'
            f'<rect x="66" y="{floor}" width="{W-132}" height="16" rx="4" fill="{WOOD}"/>{months}<g class="go"><g class="up"><g class="spin">{ball(15)}</g></g></g>{front}')
    svg("shelf.svg", W, H, f"{total:,} contributions in a year, one book for each week", css, body)


def paint(colour, by):
    colour = colour.strip().lower()
    if colour not in WALLS:
        sys.exit(f"unknown colour, choose one of: {', '.join(WALLS)}")
    st = json.load(open(STATE, encoding="utf-8"))
    st = {"wall": colour, "before": st["wall"], "by": by, "times": st.get("times", 0) + 1}
    json.dump(st, open(STATE, "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    if sys.argv[1:2] == ["paint"]:
        paint(sys.argv[2], os.environ.get("PAINTER", "dozceo"))
    hero(); pots(); rooms(); shelf(contributions()); street()
