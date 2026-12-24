"""Draws every moving picture on the profile. Standard library only.

  python scripts/draw.py               redraw everything
  python scripts/draw.py paint blue    repaint the wall, then redraw the hero
"""
import json, math, os, re, sys, urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets")
STATE = os.path.join(HERE, "wall.json")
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


def svg(name, w, h, title, css, body):
    page = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">'
            f'<title>{title}</title><style>{css}{CALM}</style><clipPath id="page"><rect width="{w}" height="{h}" rx="24"/></clipPath>'
            f'<g clip-path="url(#page)">{body}</g></svg>')
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)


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
    st = json.load(open(STATE, encoding="utf-8"))
    wall, ink, pen = WALLS[st["wall"]]
    before = WALLS[st["before"]][0]
    name, W, H, shelf, left = "HARISANKAR", 1200, 508, 320, 76
    size = (W - 2 * left) / width("wall", name, 1)
    cap = size * .69
    x, spots, letters = left, [], ""
    for i, c in enumerate(name):
        w = width("wall", c, size)
        spots.append((x + w / 2, shelf - cap - 27))
        letters += f'<g class="l l{i}">{text("wall", c, x, shelf, size, ink)}</g>'
        x += w
    css, route, total = hop(spots, .6, 104, 13)
    for i in range(len(name)):
        hits = sorted({round(k * 100 / len(route), 3) for k, p in enumerate(route + [route[0]]) if p == i})
        press = "transform:scale(1.03,.88)"
        rest = "transform:none"
        fr = {}
        for t in hits:
            for dt, v in ((-.7, rest), (0, press), (1.6, "transform:scale(.985,1.05)"), (3.2, rest)):
                if 0 <= t + dt <= 100:
                    fr[t + dt] = v
        fr.setdefault(0, rest); fr.setdefault(100, rest)
        css += f"@keyframes s{i}{{" + "".join(f"{t:.2f}%{{{v}}}" for t, v in sorted(fr.items())) + f"}}.l{i}{{animation:s{i} {total:.2f}s linear infinite}}"
    css += (".l{transform-box:fill-box;transform-origin:50% 100%}"
            "@keyframes paint{from{transform:translateX(-1290px)}to{transform:none}}.paint{animation:paint 2.6s cubic-bezier(.5,0,.3,1) both}"
            "@keyframes swing{from{transform:rotate(-4deg)}to{transform:rotate(4deg)}}.sign{transform-origin:1010px 340px;animation:swing 2.4s ease-in-out infinite alternate}"
            "@keyframes sway{from{transform:rotate(-3deg)}to{transform:rotate(4deg)}}.vine{transform-origin:120px 340px;animation:sway 3.6s ease-in-out infinite alternate}")
    vine = f'<g transform="translate(0 -52)"><path d="M120 392C104 430 138 456 116 520" fill="none" stroke="{INK if st["wall"]=="green" else "#146b48"}" stroke-width="5" stroke-linecap="round"/>'
    leaf = "#8fd6a8" if st["wall"] == "green" else GREEN
    for lx, ly, a in ((114, 414, 200), (118, 432, -20), (124, 452, 200), (121, 474, -15), (116, 494, 195), (116, 516, 80)):
        vine += f'<path transform="translate({lx} {ly}) rotate({a})" d="M0 0C10-16 30-16 42 0C30 14 10 14 0 0Z" fill="{leaf}" stroke="{wall}" stroke-width="2.5"/>'
    vine += "</g>"
    by = re.sub(r"[^A-Za-z0-9-]", "", st.get("by", ""))[:39]
    sign_size = min(30, 190 / max(width("hand", by, 1), 1))
    body = (f'<rect width="{W}" height="{H}" fill="{before}"/><g class="paint"><path d="M-20 0H{W+10}V{H}H-20Z" fill="{wall}"/>'
            f'<rect x="{W+4}" y="0" width="58" height="{H}" rx="20" fill="#fff"/><rect x="{W+2}" y="0" width="24" height="{H}" fill="{wall}"/></g>'
            f'<rect y="{H-14}" width="{W}" height="14" fill="{INK}" opacity=".12"/>'
            f'<g class="vine">{vine}</g>'
            f'<g class="sign"><path d="M930 340V374M1090 340V374" stroke="{INK}" stroke-width="3"/><rect x="900" y="372" width="220" height="92" rx="8" fill="#fff" stroke="{INK}" stroke-width="3"/>'
            f'{text("small","WALL PAINTED BY",1010,402,17,INK,"middle")}{text("hand",by,1010,443,sign_size,RED,"middle")}</g>'
            f'{letters}<rect x="44" y="{shelf}" width="{W-88}" height="20" rx="4" fill="{WOOD}"/><rect x="44" y="{shelf+13}" width="{W-88}" height="7" rx="3" fill="{WOOD2}"/>'
            f'{text("wall","I turn ideas into tools",212,396,37,pen)}{text("wall","you can walk into.",212,440,37,pen)}'
            f'<g class="go"><g class="up"><g class="spin">{ball(27)}</g></g></g>')
    svg("hero.svg", W, H, "Harisankar. I turn ideas into tools you can walk into.", css, body)


def card(name, bg, fg, title, line, status, css, art):
    body = (f'<rect width="600" height="380" fill="{bg}"/>{art}'
            f'{text("wall",title,32,300,38,fg)}{text("small",line,32,332,20,fg)}'
            f'{text("small",status,32,358,16,fg)}')
    svg(f"card-{name}.svg", 600, 380, f"{title}: {line}", css, body)


def window(x, y, w, h, colour, cls=""):
    return (f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#fff" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M{x} {y+22}V{y+9}a9 9 0 0 1 9-9H{x+w-9}a9 9 0 0 1 9 9V{y+22}Z" fill="{colour}" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M{x+16} {y+42}H{x+w-30}M{x+16} {y+58}H{x+w-52}" stroke="{INK}" stroke-width="5" stroke-linecap="round" opacity=".25"/></g>')


def cards():
    # Muri: open windows come up out of their box
    logo = open(os.path.join(HERE, "muri-logo.svg"), encoding="utf-8").read()
    logo = re.sub(r"<svg [^>]*?viewBox=\"([^\"]+)\"[^>]*>", r'<svg x="26" y="22" width="290" height="196" viewBox="\1">', logo, count=1)
    css = "".join(f"@keyframes w{i}{{0%,{8+i*5}%{{transform:translateY(150px)}}{20+i*5}%,{74+i*3}%{{transform:none}}{88+i*3}%,100%{{transform:translateY(150px)}}}}.w{i}{{animation:w{i} 6s cubic-bezier(.3,1.3,.5,1) infinite}}" for i in range(3))
    art = (f'<clipPath id="box"><path d="M320 0H600V196H320Z"/></clipPath><g clip-path="url(#box)">{window(352,42,120,90,BLUE,"w0")}{window(448,30,120,90,GREEN,"w1")}{window(400,96,124,92,PINK,"w2")}</g>'
           f'<path d="M340 194H584L572 252H352Z" fill="{RED}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><rect x="424" y="212" width="76" height="22" rx="4" fill="{GREY}"/>')
    card("muri", YELLOW, INK, "Muri", "Your computer's desktop, as a 3D room.", "three.js + Electron  ·  open source", css, logo + art)

    # HandPilot: tracked hand pinches and drags a window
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
    css = ("@keyframes hx{0%,14%{transform:translate(0,0)}26%,34%{transform:translate(-46px,14px)}60%,72%{transform:translate(120px,-6px)}92%,100%{transform:translate(0,0)}}"
           "@keyframes wx{0%,34%{transform:translate(0,0)}60%,86%{transform:translate(166px,-20px)}96%,100%{transform:translate(0,0)}}"
           "@keyframes a{0%,28%{opacity:1}29%,66%{opacity:0}67%,100%{opacity:1}}@keyframes z{0%,28%{opacity:0}29%,66%{opacity:1}67%,100%{opacity:0}}"
           ".hx{animation:hx 6s ease-in-out infinite}.wx{animation:wx 6s ease-in-out infinite}.a{animation:a 6s infinite}.z{opacity:0;animation:z 6s infinite}")
    art = f'{window(140,56,150,104,YELLOW,"wx")}<g class="hx"><g transform="translate(330 238)"><g class="a">{hand(open_)}</g><g class="z">{hand(pinch)}</g></g></g>'
    card("handpilot", BLUE, GREY, "HandPilot", "Run Windows with your hands and a webcam.", "Python  ·  fully offline  ·  v1.0", css, art)

    # JARVIS: a voice wave becomes a block in the day
    css = "@keyframes v{from{transform:scaleY(.18)}to{transform:none}}.v{transform-box:fill-box;transform-origin:50% 50%;animation:v .5s ease-in-out infinite alternate}"
    css += "@keyframes drop{0%,30%{transform:translate(-60px,0);opacity:0}42%,58%{transform:none;opacity:1}68%,92%{transform:translateY(76px);opacity:1}100%{transform:translateY(76px);opacity:0}}.drop{animation:drop 5s cubic-bezier(.4,0,.2,1) infinite}"
    art = ""
    for i in range(13):
        h = 40 + 130 * abs(math.sin(i * 1.7)) * math.sin((i + 1) / 14 * math.pi)
        art += f'<rect class="v" style="animation-delay:{-(i*.37)%1:.2f}s;animation-duration:{.42+(i*7%5)*.07:.2f}s" x="{34+i*18}" y="{140-h/2:.0f}" width="10" height="{h:.0f}" rx="5" fill="{(PINK,YELLOW,RED)[i%3]}"/>'
    art += f'<rect x="320" y="34" width="248" height="212" rx="12" fill="{GREY}"/>'
    for i, t in enumerate(("9", "10", "11", "12", "1")):
        art += text("small", t, 352, 65 + i * 38, 17, INK, "middle") + f'<path d="M374 {59+i*38}H552" stroke="{INK}" stroke-width="2" opacity=".18"/>'
    art += f'<rect x="380" y="63" width="166" height="30" rx="6" fill="{BLUE}"/><g class="drop"><rect x="380" y="101" width="166" height="30" rx="6" fill="{RED}"/></g>'
    card("jarvis", INK, GREY, "JARVIS", "Say it, and your day rearranges itself.", "Python  ·  LangGraph + Gemini  ·  voice app next", css, art)

    # Recursive Mentor: notes go in, the mentor answers
    css = "".join(f"@keyframes n{i}{{0%,{i*9}%{{transform:none;opacity:1}}{24+i*9}%{{transform:translate({230-i*8}px,{40-i*42}px) rotate({20-i*14}deg) scale(.3);opacity:1}}{25+i*9}%,92%{{transform:translate({230-i*8}px,{40-i*42}px) scale(.3);opacity:0}}93%{{transform:none;opacity:0}}100%{{transform:none;opacity:1}}}}.n{i}{{animation:n{i} 7s ease-in infinite}}" for i in range(3))
    css += "@keyframes say{0%,52%{transform:scale(0)}60%,90%{transform:none}96%,100%{transform:scale(0)}}.say{transform-origin:392px 214px;animation:say 7s cubic-bezier(.3,1.5,.5,1) infinite}@keyframes blink{0%,94%,100%{transform:none}97%{transform:scaleY(.1)}}.eye{transform-box:fill-box;transform-origin:50% 50%;animation:blink 3.5s infinite}"
    art = (f'<path d="M330 120V96" stroke="{INK}" stroke-width="5"/><circle cx="330" cy="90" r="9" fill="{RED}"/><rect x="270" y="118" width="120" height="104" rx="26" fill="{GREY}" stroke="{INK}" stroke-width="4"/>'
           f'<rect class="eye" x="300" y="148" width="14" height="24" rx="7" fill="{INK}"/><rect class="eye" x="346" y="148" width="14" height="24" rx="7" fill="{INK}"/><path d="M308 194H352" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    for i, (c, y) in enumerate(((YELLOW, 40), (PINK, 104), ("#ffffff", 168))):
        art += f'<g class="n{i}" style="transform-origin:{80+i*20}px {y+36}px"><rect x="{40+i*20}" y="{y}" width="92" height="74" rx="4" fill="{c}"/><path d="M{54+i*20} {y+22}h62M{54+i*20} {y+38}h54M{54+i*20} {y+54}h34" stroke="{INK}" stroke-width="4" stroke-linecap="round" opacity=".55"/></g>'
    art += f'<g class="say"><path d="M418 60H566a14 14 0 0 1 14 14V158a14 14 0 0 1-14 14H436L404 196L410 160V74a14 14 0 0 1 8-14Z" fill="#fff"/>{text("hand","You keep",492,104,32,INK,"middle")}{text("hand","avoiding this.",492,140,30,RED,"middle")}</g>'
    card("mentor", GREEN, GREY, "Recursive Mentor", "A Telegram mentor that learns from my notes.", "Python  ·  Gemini + Google Docs", css, art)


def pots():
    """The five buttons that repaint the wall."""
    for name, (c, _, _) in WALLS.items():
        body = (f'<path d="M34 34a36 30 0 0 1 72 0" fill="none" stroke="#8b8794" stroke-width="5"/><path d="M26 36H114L107 116a8 8 0 0 1-8 7H41a8 8 0 0 1-8-7Z" fill="{GREY}" stroke="{INK}" stroke-width="3"/>'
                f'<path d="M20 28H120V46C120 62 104 62 104 48C104 84 84 84 84 56C84 68 68 68 68 54C68 100 46 100 46 52C46 62 20 62 20 46Z" fill="{c}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
        svg(f"paint-{name}.svg", 140, 130, f"Paint the wall {name}", "", body)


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
    W, H, floor = 1200, 330, 262
    if not data:
        if os.path.exists(os.path.join(OUT, "shelf.svg")):
            return
        body = f'<rect width="{W}" height="{H}" fill="{GREY}"/><rect x="40" y="{floor}" width="{W-80}" height="16" rx="4" fill="{WOOD}"/>{text("hand","The books arrive on the first run.",600,190,34,INK,"middle")}'
        return svg("shelf.svg", W, H, "An empty book shelf", "", body)
    total, weeks = data
    weeks = weeks[-52:]
    top = max(c for _, c in weeks) or 1
    step, books, spots = (W - 100) / len(weeks), "", []
    for i, (d, c) in enumerate(weeks):
        h = 12 + 150 * math.sqrt(c / top) if c else 7
        x, w = 50 + i * step, step - 2.5
        col = (RED, BLUE, YELLOW, GREEN, PINK)[(int(d[5:7]) - 1) % 5] if c else "#c9c6bd"
        books += f'<rect x="{x:.1f}" y="{floor-h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="2.5" fill="{col}"/>'
        if h > 46:
            books += f'<path d="M{x+3:.1f} {floor-h+12:.1f}h{w-6:.1f}M{x+3:.1f} {floor-12}h{w-6:.1f}" stroke="#fff" stroke-width="2.5" opacity=".75"/>'
        spots.append((x + w / 2, floor - h - 15))
    css, _, _ = hop(spots[::3], .5, 44, 0)
    months, seen, last = "", None, -99
    for i, (d, _) in enumerate(weeks):
        if d[5:7] != seen:
            seen = d[5:7]
            if i - last > 2:
                months += text("small", date.fromisoformat(d).strftime("%b"), 50 + i * step, floor + 42, 17, INK); last = i
    body = (f'<rect width="{W}" height="{H}" fill="{GREY}"/>{text("wall",f"{total:,}",50,58,40,RED)}'
            f'{text("small","contributions in a year. One book a week.",62+width("wall",f"{total:,}",40),56,20,INK)}{books}'
            f'<rect x="40" y="{floor}" width="{W-80}" height="16" rx="4" fill="{WOOD}"/>{months}<g class="go"><g class="up"><g class="spin">{ball(15)}</g></g></g>')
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
        hero()
    else:
        hero(); cards(); pots(); shelf(contributions())
