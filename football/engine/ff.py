"""Data-driven FootballFacts67 renderer (voxel stadium). Script: ~/kv/scripts/<NAME>.json = list of dicts.
Render: FF_NAME=<NAME> python3 render.py ff <NAME>"""
import json, math, os
from PIL import Image, ImageDraw
import stadium as W
from kit import *

NAME = os.environ["FF_NAME"]
BASE = os.path.expanduser("~/kv")
SC_ = json.load(open(f"{BASE}/scripts/{NAME}.json"))
TM = load_timing(NAME)
LINES = [{**s, "start": tl["start"], "end": tl["end"]} for s, tl in zip(SC_, TM["lines"])]
CH = chunks_from_timing({"lines": [{"text": l["t"], "start": l["start"], "end": l["end"]} for l in LINES]})
DUR = TM["total"] + 0.6
COLS = {"r": (232, 72, 64), "g": (60, 176, 84), "y": (255, 214, 48), "b": (60, 124, 232), "w": (255, 255, 255), "k": (40, 40, 48)}
MAP = None
GY = 1230
HANDLE = "FOLLOW @FOOTBALLFACTS-67 FOR DAILY FACTS"


def mp():
    global MAP
    if MAP is None:
        MAP = W.render()
    return MAP


SKIN = (240, 200, 170); DARK = (40, 40, 48); WHITE = (248, 248, 248)
KITS = {
    "red": ((214, 56, 52), WHITE, (214, 56, 52)),
    "blue": ((52, 110, 214), WHITE, (52, 110, 214)),
    "yellow": ((246, 196, 40), DARK, (246, 196, 40)),
    "white": (WHITE, DARK, WHITE),
    "green": ((46, 156, 72), WHITE, (46, 156, 72)),
    "keeper": ((60, 200, 120), DARK, (60, 200, 120)),
    "ref": (DARK, DARK, DARK),
}


def player(kit="red", pose="stand", leg=0, hair=(70, 50, 34), skin=SKIN):
    shirt, shorts, socks = KITS.get(kit, KITS["red"])
    v = {}
    la, lb = ((1, -1) if leg else (-1, 1)) if pose in ("run",) else (0, 0)
    if pose == "kick":
        la, lb = 0, 2
    # legs: boots, socks, skin, shorts
    for (x0, x1, off) in ((0, 2, la), (3, 5, lb)):
        box(v, x0, x1, off, 2 + off, 0, 1, DARK)
        box(v, x0, x1, off, 2 + off, 1, 3, socks)
        box(v, x0, x1, off, 2 + off, 3, 4, skin)
    box(v, 0, 5, 0, 2, 4, 6, shorts)
    box(v, 0, 5, 0, 2, 6, 11, shirt)
    if kit == "ref":
        v[(2, 1, 10)] = (255, 214, 48)
    if pose == "up":
        box(v, -1, 0, 0, 2, 9, 15, shirt if kit != "keeper" else shirt); box(v, 5, 6, 0, 2, 9, 15, shirt)
        v[(-1, 0, 14)] = skin if kit != "keeper" else WHITE; v[(5, 0, 14)] = skin if kit != "keeper" else WHITE
    elif pose == "point":
        box(v, -1, 0, 0, 2, 6, 11, shirt); box(v, 5, 9, 0, 2, 10, 11, shirt); v[(9, 0, 10)] = skin
    else:
        aa, ab = ((-1, 1) if leg else (1, -1)) if pose == "run" else (0, 0)
        box(v, -1, 0, aa, 2 + aa, 7, 11, shirt); box(v, 5, 6, ab, 2 + ab, 7, 11, shirt)
        g = WHITE if kit == "keeper" else skin
        v[(-1, aa, 6)] = g; v[(5, ab, 6)] = g
    box(v, 1, 4, 0, 2, 11, 15, skin)
    box(v, 1, 4, 0, 2, 14, 16, hair)
    v[(1, 1, 13)] = DARK; v[(3, 1, 13)] = DARK
    return v


def ballvox():
    v = {}
    for x in range(3):
        for y in range(3):
            for z in range(3):
                v[(x, y, z)] = DARK if (x + y + z) % 3 == 0 else WHITE
    return v


CHARS = {
    "player": lambda pose, leg, kw: player(kw.get("kit", "red"), pose, leg, tuple(kw.get("hair", (70, 50, 34))), tuple(kw.get("skin", SKIN))),
    "keeper": lambda pose, leg, kw: player("keeper", pose, leg),
    "ref": lambda pose, leg, kw: player("ref", pose, leg, (30, 30, 30)),
    "ball": lambda pose, leg, kw: ballvox(),
}
_cs = {}


def csprite(who, pose="stand", leg=0, **kw):
    key = (who, pose, leg, tuple(sorted((k, str(v)) for k, v in kw.items())))
    if key not in _cs:
        _cs[key] = voxel_sprite(CHARS[who](pose, leg, kw), 14)
    return _cs[key]


def ball2d(d, x, y, r=36, rot=0):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(250, 250, 250, 255), outline=(30, 30, 40, 255), width=4)
    for k in range(5):
        a = rot + k * 2 * math.pi / 5
        px, py = x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6
        d.ellipse([px - r * 0.2, py - r * 0.2, px + r * 0.2, py + r * 0.2], fill=(30, 30, 40, 255))
    d.ellipse([x - r * 0.25, y - r * 0.25, x + r * 0.25, y + r * 0.25], fill=(30, 30, 40, 255))


def prop(ui, what, x, y, s=1.0, t=1.0, LBL=None):
    d = ImageDraw.Draw(ui)
    k = s
    if what == "ball":
        ball2d(d, x, y - 36 * k, 36 * k, rot=t * 4)
    elif what == "goal":
        w, h = 420 * k, 200 * k
        for n in range(1, 10):
            xx = x - w + n * 2 * w / 10
            d.line([(xx, y - h), (xx, y)], fill=(220, 226, 236, 200), width=3)
        for n in range(1, 5):
            d.line([(x - w, y - h + n * h / 5), (x + w, y - h + n * h / 5)], fill=(220, 226, 236, 200), width=3)
        d.line([(x - w, y), (x - w, y - h), (x + w, y - h), (x + w, y)], fill=(255, 255, 255, 255), width=int(16 * k))
    elif what in ("card_y", "card_r"):
        c = (255, 214, 48) if what == "card_y" else (226, 52, 52)
        sc = back_out(min(1, max(0, t / 0.35)))
        w, h = 90 * k * sc, 130 * k * sc
        d.rounded_rectangle([x - w + 8, y - 2 * h + 10, x + w + 8, y + 10], 14, fill=(0, 0, 0, 80))
        d.rounded_rectangle([x - w, y - 2 * h, x + w, y], 14, fill=c + (255,), outline=(255, 255, 255, 255), width=6)
    elif what == "trophy":
        G = (240, 190, 40, 255); Gd = (180, 130, 20, 255)
        d.polygon([(x - 110 * k, y - 380 * k), (x + 110 * k, y - 380 * k), (x + 70 * k, y - 220 * k), (x - 70 * k, y - 220 * k)], fill=G, outline=Gd)
        d.arc([x - 170 * k, y - 380 * k, x - 50 * k, y - 260 * k], 90, 270, fill=Gd, width=int(14 * k))
        d.arc([x + 50 * k, y - 380 * k, x + 170 * k, y - 260 * k], 270, 90, fill=Gd, width=int(14 * k))
        d.rectangle([x - 22 * k, y - 220 * k, x + 22 * k, y - 110 * k], fill=G)
        d.rectangle([x - 90 * k, y - 110 * k, x + 90 * k, y - 60 * k], fill=Gd)
        d.rectangle([x - 110 * k, y - 60 * k, x + 110 * k, y], fill=(90, 60, 30, 255))
        d.ellipse([x - 60 * k, y - 370 * k, x - 30 * k, y - 300 * k], fill=(255, 240, 160, 200))
    elif what == "stopwatch":
        r = 150 * k
        d.ellipse([x - r, y - 2 * r, x + r, y], fill=(250, 250, 250, 255), outline=(30, 40, 60, 255), width=12)
        d.rectangle([x - 26 * k, y - 2 * r - 50 * k, x + 26 * k, y - 2 * r], fill=(30, 40, 60, 255))
        a = -math.pi / 2 + t * 2 * math.pi / 3
        d.line([(x, y - r), (x + math.cos(a) * r * 0.8, y - r + math.sin(a) * r * 0.8)], fill=(226, 52, 52, 255), width=10)
        d.ellipse([x - 14, y - r - 14, x + 14, y - r + 14], fill=(30, 40, 60, 255))
    elif what == "traffic":
        d.rounded_rectangle([x - 80 * k, y - 470 * k, x + 80 * k, y - 20 * k], 30, fill=(40, 44, 54, 255), outline=(20, 20, 26, 255), width=6)
        d.rectangle([x - 14 * k, y - 20 * k, x + 14 * k, y + 160 * k], fill=(60, 64, 74, 255))
        on = int(t * 1.2) % 3
        for n, c in enumerate(((226, 52, 52), (255, 190, 40), (60, 200, 90))):
            cy = y - 390 * k + n * 140 * k
            col = c if n == on else tuple(int(v * 0.35) for v in c)
            d.ellipse([x - 55 * k, cy - 55 * k, x + 55 * k, cy + 55 * k], fill=col + (255,))
    elif what == "board":
        a, b = (LBL or "0 - 0").split("|") if LBL and "|" in LBL else ((LBL or "0 - 0"), "")
        w = 340 * k
        d.rounded_rectangle([x - w, y - 230 * k, x + w, y], 26, fill=(24, 30, 44, 240), outline=(255, 214, 48, 255), width=8)
        d.text((x, y - 140 * k), a, font=font(int(120 * k)), fill=(255, 214, 48, 255), anchor="mm")
        if b:
            d.text((x, y - 45 * k), b, font=font(int(40 * k), ui=True), fill=(255, 255, 255, 255), anchor="mm")
    elif what == "globe":
        r = 150 * k
        d.ellipse([x - r, y - 2 * r, x + r, y], fill=(70, 150, 230, 255), outline=(30, 46, 74, 255), width=8)
        for (ox, oy, rw, rh) in ((-60, -220, 70, 50), (40, -150, 80, 60), (-40, -90, 50, 35), (70, -240, 40, 30)):
            d.ellipse([x + ox * k - rw * k, y + oy * k - rh * k, x + ox * k + rw * k, y + oy * k + rh * k], fill=(90, 190, 100, 255))


def check(d, x, y, s=1.0):
    d.ellipse([x - 30 * s, y - 30 * s, x + 30 * s, y + 30 * s], fill=(60, 176, 84, 255), outline=(255, 255, 255, 255), width=4)
    d.line([(x - 14 * s, y), (x - 3 * s, y + 12 * s), (x + 16 * s, y - 12 * s)], fill=(255, 255, 255, 255), width=int(8 * s))


SPOT_ORDER = ["center", "goal_r", "box_l", "corner", "wing", "goal_l", "box_r"]


def camera(l, idx, p):
    spot = l.get("spot")
    if spot is None:
        scenes = []
        for x in LINES:
            if x.get("scene") not in scenes:
                scenes.append(x.get("scene"))
        spot = SPOT_ORDER[scenes.index(l.get("scene")) % len(SPOT_ORDER)]
    if spot == "map":
        cx, cy = W.island_center()
        return Cam(cx, cy + 200, 2.6 * lerp(1.03, 0.97, p))
    x, y = W.cap_img(spot)
    z = l.get("zoom", 0.7)
    return Cam(x + lerp(-60, 60, p) * z * 2, y + 200 * z, z * lerp(1.04, 0.97, p))


def line_at(t):
    cur, idx = LINES[0], 0
    for n, l in enumerate(LINES):
        if t >= l["start"] - 0.15:
            cur, idx = l, n
    return cur, idx


def scene_start(idx):
    sc = LINES[idx].get("scene")
    k = idx
    while k > 0 and LINES[k - 1].get("scene") == sc:
        k -= 1
    j = idx
    while j + 1 < len(LINES) and LINES[j + 1].get("scene") == sc:
        j += 1
    return LINES[k]["start"] - 0.15, (LINES[j + 1]["start"] - 0.15 if j + 1 < len(LINES) else DUR)


def frame(t):
    l, idx = line_at(t)
    s0, s1 = scene_start(idx)
    p = (t - s0) / max(0.1, s1 - s0)
    lt = t - (l["start"] - 0.15)
    st = t - s0
    cam = camera(l, idx, p)
    base = shot(mp(), cam).convert("RGBA")
    if l.get("tint"):
        base = Image.blend(base, Image.new("RGBA", base.size, COLS.get(l["tint"], (200, 30, 30)) + (255,)), 0.16)
    base.alpha_composite(VIG)
    ui = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)
    mid = FW / 2
    first = abs((l["start"] - 0.15) - s0) < 1e-6
    if l.get("tag"):
        pill(ui, l["tag"], mid, 110, bg=COLS["y"], size=40, t=1)
    if l.get("title"):
        big_title(ui, l["title"], 220, l.get("title_size", 104), t=lt / 0.3 if first or not l.get("keep") else 1)
    if l.get("title2"):
        big_title(ui, l["title2"], 330, 96, t=(lt - 0.15) / 0.3, color=COLS["y"])
    if l.get("pill"):
        pill(ui, l["pill"], mid, 250 if not l.get("title") else 360, bg=(255, 255, 255), size=50, t=lt / 0.3 if first else 1)
    if l.get("pill2"):
        pill(ui, l["pill2"], mid, 345 if not l.get("title") else 450, bg=COLS["y"], size=38, t=(lt - 0.3) / 0.3)
    for pr in l.get("props", []):
        prop(ui, pr["what"], pr.get("x", mid), pr.get("y", GY), pr.get("s", 1.0), t=lt, LBL=pr.get("label"))
    chars = l.get("chars", [])
    n = len(chars)
    for k, c in enumerate(chars):
        x = c.get("x", mid if n == 1 else 200 + k * (680 / max(1, n - 1)))
        y = c.get("y", GY)
        pose = c.get("pose", "stand")
        leg = int(t * 5 + k) % 2 if pose == "run" else 0
        mv = c.get("move")
        if mv:
            x = lerp(mv[0], mv[1], min(1, lt / max(0.5, l["end"] - l["start"])))
        if c.get("jump"):
            y -= abs(math.sin(t * 5 + k)) * 60
        kw = {kk: (tuple(vv) if isinstance(vv, list) else vv) for kk, vv in c.items() if kk in ("kit", "hair", "skin")}
        sc = c.get("sc", 2.2 if c["who"] != "ball" else 1.6)
        place(ui, csprite(c["who"], pose, leg, **kw), x, y, scale=sc,
              angle=c.get("angle", 0) + (math.sin(t * 10) * 8 if c.get("wiggle") else 0), flip=c.get("flip", False))
        if c.get("label"):
            im, (ax, ay) = csprite(c["who"], pose, leg, **kw)
            pill(ui, c["label"], x, y - ay * sc - 50, bg=COLS.get(c.get("label_bg", "w"), COLS["w"]), size=38, t=1)
    if l.get("shot"):   # ball flying from a to b during line
        a, b = l["shot"][:2]
        q = ease(min(1, max(0, (lt - 0.3) / 0.9)))
        bx, by = lerp(a[0], b[0], q), lerp(a[1], b[1], q) - math.sin(q * math.pi) * l.get("arc", 160)
        ball2d(d, bx, by, 34, rot=t * 12)
    if l.get("big"):
        big_title(ui, l["big"], l.get("big_y", 560), l.get("big_size", 150), t=(lt - 0.2) / 0.3, color=COLS.get(l.get("big_col", "w"), COLS["w"]))
    if l.get("stamp"):
        s, c = (l["stamp"] + ["r"])[:2]
        stamp(ui, s, mid, l.get("stamp_y", 560), t=(lt - 0.4) / 0.4, color=COLS.get(c, COLS["r"]), size=l.get("stamp_size", 100))
    if l.get("stat"):
        lab, val = l["stat"][:2]
        stat_box(ui, lab, val, mid, 1720, w=600, t=lt / 0.3 if first else 1)
    if l.get("count"):
        a, b, suf = l["count"]
        kk = int(lerp(a, b, ease_out(min(1, lt / max(0.6, (l["end"] - l["start"]) * 0.8)))))
        big_title(ui, (f"{kk}" if 1000 <= b <= 2100 else f"{kk:,}") + suf, l.get("count_y", 560), 150, color=COLS["y"], t=1)
    if l.get("checks"):
        its = l["checks"]
        dur = (l["end"] - l["start"]) / len(its)
        for k, s in enumerate(its):
            if lt >= k * dur:
                cx_ = mid + (k - (len(its) - 1) / 2) * min(300, 980 / len(its))
                cy0 = 250 if not l.get("title") else 420
                pill(ui, s, cx_, cy0, bg=(255, 255, 255), size=38, pad=16, t=(lt - k * dur) / 0.25)
                if lt - k * dur > 0.3:
                    check(d, cx_, cy0 + 90, 0.9)
    if l.get("options"):  # vote options A/B/C with labels
        opts = l["options"]
        cols = [COLS["r"], COLS["b"], COLS["g"], COLS["y"]]
        for k, s in enumerate(opts):
            y = 420 + k * 150
            tt = (lt - k * 0.25) / 0.3
            if tt > 0.05:
                sc_ = max(0.05, back_out(min(1, tt)))
                w = 420 * sc_
                d.rounded_rectangle([mid - w, y - 55 * sc_, mid + w, y + 55 * sc_], 30, fill=(255, 255, 255, 240), outline=cols[k % 4] + (255,), width=8)
                cxo, ro = mid - w + 20 + 40 * sc_, max(1, 40 * sc_)
                d.ellipse([cxo - ro, y - ro, cxo + ro, y + ro], fill=cols[k % 4] + (255,))
                d.text((cxo, y), "ABCD"[k], font=font(int(56 * sc_) + 1), fill=(255, 255, 255, 255), anchor="mm")
                d.text((mid + 40, y), s, font=font(int(56 * sc_) + 1), fill=(30, 40, 60, 255), anchor="mm")
    if l.get("cta"):
        opts = l["cta"]
        for k, s in enumerate(opts):
            x = mid + (k - (len(opts) - 1) / 2) * min(330, 980 / len(opts))
            pill(ui, s, x, 1700, bg=[COLS["r"], COLS["b"], COLS["g"], COLS["y"]][k % 4], fg=(255, 255, 255), size=52 if len(opts) < 4 else 42,
                 pad=50 if len(opts) < 4 else 22, t=(lt - 0.3 - k * 0.15) / 0.3)
    if l.get("follow"):
        pill(ui, l["follow"] if l["follow"] is not True else HANDLE, mid, 1810, bg=COLS["y"], size=36, t=(lt - 0.2) / 0.3)
    subtitle(ui, CH, t, y=l.get("sub_y", 1470))
    base.alpha_composite(ui)
    if lt < 0.1 and idx > 0 and first:
        base = Image.blend(base, Image.new("RGBA", base.size, (255, 255, 255, 255)), 0.45 * (1 - lt / 0.1))
    return base.convert("RGB")
