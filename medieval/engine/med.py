"""Data-driven Medieval renderer. Script: ~/kv/scripts/<NAME>.json = list of dicts (see MED_FORMAT.md).
Usage in render.py: module 'med' with env MED_NAME=<NAME>."""
import json, math, os
from PIL import Image, ImageDraw
import world as W
from kit import *

NAME = os.environ["MED_NAME"]
BASE = "/home/claude/kv"
SC_ = json.load(open(f"{BASE}/scripts/{NAME}.json"))
TM = load_timing(NAME)
LINES = [{**s, "start": tl["start"], "end": tl["end"]} for s, tl in zip(SC_, TM["lines"])]
CH = chunks_from_timing({"lines": [{"text": l["t"], "start": l["start"], "end": l["end"]} for l in LINES]})
DUR = TM["total"] + 0.6
KC = {k: W.KINGDOMS[k]["ui"] for k in W.KORDER}
COLS = {"r": (232, 72, 64), "g": (60, 176, 84), "y": (255, 214, 48), "b": (60, 124, 232), "w": (255, 255, 255)}
MAP = None
GY = 1230


def mp():
    global MAP
    if MAP is None:
        MAP = W.render_map(stage=3, roads=True)
    return MAP


# ---------- extra voxel characters ----------
SKIN = (240, 200, 170); BROWN = (122, 84, 52); DARK = (40, 40, 48)


def human(tunic, legs, pose="stand", leg=0, hair=(90, 60, 40), robe=False, extra=None):
    v = {}
    la, lb = ((1, -1) if leg else (-1, 1)) if pose in ("run", "walk") else (0, 0)
    if robe:
        box(v, 0, 5, 0, 2, 0, 6, tunic)
    else:
        box(v, 0, 2, la, 2 + la, 0, 6, legs); box(v, 3, 5, lb, 2 + lb, 0, 6, legs)
        box(v, 0, 2, la, 2 + la, 0, 1, DARK); box(v, 3, 5, lb, 2 + lb, 0, 1, DARK)
    box(v, 0, 5, 0, 2, 6, 11, tunic)
    if pose == "up":
        box(v, -1, 0, 0, 2, 9, 15, SKIN); box(v, 5, 6, 0, 2, 9, 15, SKIN)
    else:
        box(v, -1, 0, 0, 2, 6, 11, tunic); box(v, 5, 6, 0, 2, 6, 11, tunic)
        v[(-1, 0, 6)] = SKIN; v[(5, 0, 6)] = SKIN
    box(v, 1, 4, 0, 2, 11, 15, SKIN)
    box(v, 1, 4, 0, 2, 14, 16, hair)
    v[(1, 1, 13)] = DARK; v[(3, 1, 13)] = DARK
    if extra:
        extra(v)
    return v


def crown(v):
    for x in range(1, 4):
        v[(x, 0, 16)] = (236, 186, 40); v[(x, 1, 16)] = (236, 186, 40)
    v[(1, 0, 17)] = (236, 186, 40); v[(3, 0, 17)] = (236, 186, 40); v[(2, 1, 17)] = (236, 186, 40)


def hood(v):
    H = (110, 80, 50)
    box(v, 0, 5, -1, 0, 10, 17, H)      # back
    box(v, 0, 1, -1, 2, 10, 17, H)      # sides
    box(v, 4, 5, -1, 2, 10, 17, H)
    box(v, 1, 4, -1, 2, 15, 17, H)      # top
    box(v, 1, 4, 0, 2, 11, 15, SKIN)
    v[(1, 1, 13)] = DARK; v[(3, 1, 13)] = DARK


def horns(v):
    box(v, 1, 4, 0, 2, 15, 17, (150, 158, 172))
    v[(0, 1, 16)] = (240, 236, 220); v[(-1, 1, 17)] = (240, 236, 220); v[(4, 1, 16)] = (240, 236, 220); v[(5, 1, 17)] = (240, 236, 220)


def helmet(v):
    box(v, 1, 4, 0, 2, 15, 17, (150, 158, 172))


def animal(kind):
    v = {}
    if kind == "pig":
        P = (247, 170, 190)
        box(v, 0, 8, 0, 4, 2, 6, P)
        for x, y in ((0, 0), (0, 3), (7, 0), (7, 3)):
            box(v, x, x + 1, y, y + 1, 0, 2, W.shade(P, 0.85))
        box(v, 8, 10, 0, 4, 3, 7, P); box(v, 10, 11, 1, 3, 4, 6, (230, 140, 160))
        v[(9, 0, 6)] = DARK
    elif kind == "rat":
        Gc = (120, 120, 128)
        box(v, 0, 4, 0, 2, 0, 2, Gc); box(v, 4, 6, 0, 2, 0, 2, Gc); v[(5, 0, 2)] = (230, 160, 170)
        box(v, -4, 0, 1, 2, 0, 1, (200, 150, 160))
    elif kind == "dragon":
        Gd = (60, 150, 80); Gl = (120, 200, 120)
        box(v, 0, 12, 0, 5, 6, 11, Gd)
        box(v, 12, 15, 1, 4, 9, 14, Gd); box(v, 15, 19, 1, 4, 11, 14, Gd)
        v[(18, 1, 13)] = (250, 220, 60)
        for x, y in ((1, 0), (1, 4), (9, 0), (9, 4)):
            box(v, x, x + 2, y, y + 1, 0, 6, Gd)
        box(v, -6, 0, 2, 3, 7, 9, Gd)
        box(v, 3, 9, -6, 0, 11, 12, Gl); box(v, 3, 9, 5, 11, 11, 12, Gl)
        for x in range(1, 12, 3):
            v[(x, 2, 11)] = (230, 90, 60)
    return v


CHARS = {
    "knight": lambda pose, leg, kw: knight(pose if pose in ("stand", "run", "up", "climb", "crouch") else "stand", leg, kw.get("plume", (214, 56, 52))),
    "peasant": lambda pose, leg, kw: human((150, 110, 70), (100, 80, 60), pose, leg),
    "monk": lambda pose, leg, kw: human((110, 80, 50), (110, 80, 50), pose, leg, robe=True, extra=hood),
    "king": lambda pose, leg, kw: human((190, 40, 50), (90, 30, 40), pose, leg, robe=True, extra=crown),
    "viking": lambda pose, leg, kw: human((120, 100, 80), (80, 70, 60), pose, leg, hair=(200, 120, 40), extra=horns if kw.get("horns") else helmet),
    "lady": lambda pose, leg, kw: human((110, 80, 170), (110, 80, 170), pose, leg, hair=(150, 90, 40), robe=True),
    "archer": lambda pose, leg, kw: human((60, 120, 70), (90, 70, 50), pose, leg),
    "pig": lambda pose, leg, kw: animal("pig"),
    "rat": lambda pose, leg, kw: animal("rat"),
    "dragon": lambda pose, leg, kw: animal("dragon"),
    "horse": lambda pose, leg, kw: horse(),
}
_cs = {}


def csprite(who, pose="stand", leg=0, **kw):
    key = (who, pose, leg, tuple(sorted((k, str(v)) for k, v in kw.items())))
    if key not in _cs:
        _cs[key] = voxel_sprite(CHARS[who](pose, leg, kw), 14)
    return _cs[key]


# ---------- props (2D) ----------
def prop(ui, what, x, y, s=1.0, t=1.0, LBL=None):
    d = ImageDraw.Draw(ui)
    k = s
    if what == "castle":
        W.draw_castle(d, x, y, (214, 56, 52), 4.0 * k)
    elif what == "chest":
        d.rounded_rectangle([x - 90 * k, y - 110 * k, x + 90 * k, y], 16, fill=(140, 90, 50, 255), outline=(60, 40, 20, 255), width=6)
        d.rectangle([x - 90 * k, y - 70 * k, x + 90 * k, y - 56 * k], fill=(236, 186, 40, 255))
        for n in range(6):
            cx = x - 60 * k + n * 24 * k
            d.ellipse([cx - 14, y - 140 * k - (n % 2) * 12, cx + 14, y - 112 * k - (n % 2) * 12], fill=(250, 204, 40, 255), outline=(150, 100, 20, 255), width=3)
    elif what == "book":
        d.polygon([(x - 120 * k, y - 40 * k), (x, y), (x, y - 120 * k), (x - 120 * k, y - 160 * k)], fill=(245, 236, 210, 255), outline=(90, 60, 30, 255))
        d.polygon([(x, y), (x + 120 * k, y - 40 * k), (x + 120 * k, y - 160 * k), (x, y - 120 * k)], fill=(235, 224, 196, 255), outline=(90, 60, 30, 255))
        for n in range(5):
            yy = y - 130 * k + n * 18 * k
            d.line([(x - 100 * k, yy - 30 * k + n * 0), (x - 15 * k, yy + 0)], fill=(80, 70, 60, 255), width=3)
    elif what == "bow":
        d.arc([x - 60 * k, y - 260 * k, x + 60 * k, y], 270, 90, fill=(120, 80, 40, 255), width=int(12 * k))
        d.line([(x, y - 260 * k), (x, y)], fill=(240, 240, 240, 255), width=3)
        d.line([(x - 80 * k, y - 130 * k), (x + 70 * k, y - 130 * k)], fill=(150, 110, 60, 255), width=6)
    elif what == "trebuchet":
        d.polygon([(x - 140 * k, y), (x, y - 200 * k), (x + 140 * k, y)], outline=(120, 80, 40, 255), width=int(16 * k))
        ang = math.radians(-35 + 90 * t)
        ax, ay = x + math.cos(ang) * 230 * k, y - 200 * k - math.sin(ang) * 230 * k
        bx, by = x - math.cos(ang) * 90 * k, y - 200 * k + math.sin(ang) * 90 * k
        d.line([(bx, by), (ax, ay)], fill=(150, 100, 50, 255), width=int(18 * k))
        d.rectangle([bx - 40 * k, by, bx + 40 * k, by + 60 * k], fill=(110, 110, 120, 255))
        d.ellipse([ax - 26 * k, ay - 26 * k, ax + 26 * k, ay + 26 * k], fill=(150, 150, 160, 255))
    elif what == "bucket":
        d.polygon([(x - 60 * k, y - 120 * k), (x + 60 * k, y - 120 * k), (x + 45 * k, y), (x - 45 * k, y)], fill=(130, 90, 50, 255), outline=(70, 50, 30, 255))
        d.arc([x - 60 * k, y - 200 * k, x + 60 * k, y - 60 * k], 180, 360, fill=(80, 80, 90, 255), width=6)
        d.ellipse([x - 60 * k, y - 132 * k, x + 60 * k, y - 108 * k], fill=(110, 90, 40, 255))
    elif what == "bread":
        d.ellipse([x - 110 * k, y - 80 * k, x + 110 * k, y], fill=(214, 160, 80, 255), outline=(150, 100, 40, 255), width=5)
        for n in range(3):
            d.line([(x - 50 * k + n * 45 * k, y - 70 * k), (x - 30 * k + n * 45 * k, y - 20 * k)], fill=(170, 110, 50, 255), width=5)
    elif what == "sack":
        d.ellipse([x - 90 * k, y - 170 * k, x + 90 * k, y], fill=(200, 170, 120, 255), outline=(130, 100, 60, 255), width=5)
        d.rectangle([x - 30 * k, y - 190 * k, x + 30 * k, y - 160 * k], fill=(160, 130, 80, 255))
        d.text((x, y - 85 * k), LBL or "PEPPER", font=font(int(34 * k)), fill=(90, 60, 30, 255), anchor="mm")
    elif what == "shield":
        cols = [KC["red"], KC["blue"], KC["yellow"], KC["green"]]
        w, h = 160 * k, 200 * k
        d.pieslice([x - w / 2, y - h, x + w / 2, y], 0, 180, fill=cols[3])
        d.rectangle([x - w / 2, y - h, x, y - h / 2], fill=cols[0]); d.rectangle([x, y - h, x + w / 2, y - h / 2], fill=cols[1])
        d.pieslice([x - w / 2, y - h, x + w / 2, y], 90, 180, fill=cols[2])
        d.rectangle([x - w / 2, y - h / 2, x, y - h / 4], fill=cols[2]); d.rectangle([x, y - h / 2, x + w / 2, y - h / 4], fill=cols[3])
    elif what == "coins":
        for n in range(7):
            d.ellipse([x - 44, y - 22 - n * 16, x + 44, y + 6 - n * 16], fill=(250, 204, 40, 255), outline=(150, 100, 20, 255), width=3)
    elif what == "fire":
        for n in range(5):
            fx = x + (n - 2) * 40 * k + math.sin(t * 20 + n) * 6
            hh = (120 + 40 * math.sin(t * 15 + n * 2)) * k
            d.polygon([(fx - 30 * k, y), (fx, y - hh), (fx + 30 * k, y)], fill=(250, 140 + n * 15, 40, 230))
    elif what == "bath":
        d.rounded_rectangle([x - 200 * k, y - 120 * k, x + 200 * k, y], 40, fill=(140, 100, 60, 255), outline=(90, 60, 30, 255), width=6)
        d.ellipse([x - 180 * k, y - 140 * k, x + 180 * k, y - 100 * k], fill=(130, 200, 240, 255))
        for n in range(4):
            q = ((t * 0.7) + n / 4) % 1
            bx = x - 120 * k + n * 80 * k
            d.ellipse([bx - 14, y - 160 * k - q * 160 * k - 14, bx + 14, y - 160 * k - q * 160 * k + 14], outline=(255, 255, 255, int(220 * (1 - q))), width=4)
    elif what == "window":
        d.rectangle([x - 160 * k, y - 400 * k, x + 160 * k, y], fill=(170, 166, 160, 255), outline=(110, 106, 100, 255), width=6)
        d.rectangle([x - 18 * k, y - 330 * k, x + 18 * k, y - 70 * k], fill=(30, 30, 40, 255))
        d.rectangle([x - 70 * k, y - 220 * k, x + 70 * k, y - 190 * k], fill=(30, 30, 40, 255))
    elif what == "horn":
        d.polygon([(x - 20 * k, y), (x + 20 * k, y), (x + 4 * k, y - 300 * k)], fill=(240, 236, 220, 255), outline=(180, 170, 150, 255))
        for n in range(6):
            yy = y - 30 * k - n * 45 * k
            d.line([(x - 16 * k + n * 2.5 * k, yy), (x + 16 * k - n * 2.5 * k, yy - 20 * k)], fill=(190, 180, 160, 255), width=3)
    elif what == "globe":
        r = 150 * k
        d.ellipse([x - r + 8, y - 2 * r + 14, x + r + 8, y + 14], fill=(0, 0, 0, 70))
        d.ellipse([x - r, y - 2 * r, x + r, y], fill=(70, 150, 230, 255), outline=(30, 46, 74, 255), width=8)
        for (ox, oy, rw, rh) in ((-60, -220, 70, 50), (40, -150, 80, 60), (-40, -90, 50, 35), (70, -240, 40, 30)):
            d.ellipse([x + ox * k - rw * k, y + oy * k - rh * k, x + ox * k + rw * k, y + oy * k + rh * k], fill=(90, 190, 100, 255))
        d.ellipse([x - r * 0.55, y - 1.8 * r, x - r * 0.15, y - 1.5 * r], fill=(255, 255, 255, 110))
    elif what == "orb":
        r = 70 * k
        d.ellipse([x - r, y - 2 * r, x + r, y], fill=(236, 186, 40, 255), outline=(150, 100, 20, 255), width=6)
        d.line([(x - r, y - r), (x + r, y - r)], fill=(150, 100, 20, 255), width=6)
        d.line([(x, y - 2 * r), (x, y - 2 * r - 50 * k)], fill=(236, 186, 40, 255), width=int(14 * k))
        d.line([(x - 25 * k, y - 2 * r - 30 * k), (x + 25 * k, y - 2 * r - 30 * k)], fill=(236, 186, 40, 255), width=int(14 * k))
    elif what == "maiden":
        w, h = 120 * k, 420 * k
        d.rounded_rectangle([x - w + 8, y - h + 12, x + w + 8, y + 12], 50, fill=(0, 0, 0, 70))
        d.rounded_rectangle([x - w, y - h, x + w, y], 50, fill=(110, 116, 128, 255), outline=(50, 54, 62, 255), width=8)
        d.line([(x, y - h + 20), (x, y - 10)], fill=(60, 64, 72, 255), width=6)
        d.ellipse([x - 55 * k, y - h + 30 * k, x + 55 * k, y - h + 140 * k], fill=(150, 156, 168, 255), outline=(60, 64, 72, 255), width=5)
        d.ellipse([x - 25 * k, y - h + 70 * k, x - 12 * k, y - h + 84 * k], fill=(40, 40, 48, 255)); d.ellipse([x + 12 * k, y - h + 70 * k, x + 25 * k, y - h + 84 * k], fill=(40, 40, 48, 255))
        for n in range(3):
            d.ellipse([x - w + 16, y - h * 0.7 + n * 110 * k, x - w + 36, y - h * 0.7 + n * 110 * k + 20], fill=(80, 84, 92, 255))
    elif what == "barrel":
        d.rounded_rectangle([x - 90 * k, y - 300 * k, x + 90 * k, y - 40 * k], 40, fill=(150, 100, 55, 255), outline=(90, 60, 30, 255), width=6)
        for yy in (y - 260 * k, y - 170 * k, y - 80 * k):
            d.line([(x - 90 * k, yy), (x + 90 * k, yy)], fill=(80, 80, 90, 255), width=8)
        d.ellipse([x - 40 * k, y - 380 * k, x + 40 * k, y - 300 * k], fill=(240, 200, 170, 255), outline=(150, 110, 80, 255), width=3)
        d.ellipse([x - 20 * k, y - 350 * k, x - 10 * k, y - 340 * k], fill=(40, 40, 48, 255)); d.ellipse([x + 10 * k, y - 350 * k, x + 20 * k, y - 340 * k], fill=(40, 40, 48, 255))
    elif what == "pot":
        d.ellipse([x - 120 * k, y - 160 * k, x + 120 * k, y], fill=(60, 60, 66, 255))
        d.ellipse([x - 110 * k, y - 170 * k, x + 110 * k, y - 130 * k], fill=(200, 150, 80, 255))
        for n in range(3):
            q = ((t * 0.8) + n / 3) % 1
            d.ellipse([x - 40 * k + n * 40 * k - 16, y - 200 * k - q * 140 * k - 16, x - 40 * k + n * 40 * k + 16, y - 200 * k - q * 140 * k + 16], fill=(255, 255, 255, int(160 * (1 - q))))


def door(ui, x, y, col, label, opened, reward, t):
    d = ImageDraw.Draw(ui)
    d.rounded_rectangle([x - 110, y - 330, x + 110, y], 26, fill=(30, 30, 40, 255) if opened else col + (255,), outline=(255, 255, 255, 255), width=8)
    if not opened:
        d.ellipse([x + 60, y - 170, x + 80, y - 150], fill=(250, 214, 48, 255))
        d.text((x, y - 200), label, font=font(110), fill=(255, 255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(20, 24, 36))
    else:
        d.text((x, y - 170), reward, font=font(46), fill=col + (255,), anchor="mm", stroke_width=4, stroke_fill=(20, 24, 36))


def check(d, x, y, s=1.0):
    d.ellipse([x - 30 * s, y - 30 * s, x + 30 * s, y + 30 * s], fill=(60, 176, 84, 255), outline=(255, 255, 255, 255), width=4)
    d.line([(x - 14 * s, y), (x - 3 * s, y + 12 * s), (x + 16 * s, y - 12 * s)], fill=(255, 255, 255, 255), width=int(8 * s))


SPOTS = ["red", "yellow", "blue", "green"]


def camera(l, idx, p):
    spot = l.get("spot")
    if spot is None:
        scenes = []
        for x in LINES:
            if x.get("scene") not in scenes:
                scenes.append(x.get("scene"))
        spot = SPOTS[scenes.index(l.get("scene")) % 4]
    if spot == "map":
        return Cam(CX, CY + 300, 1.25 * lerp(1.03, 0.97, p))
    x, y = W.cap_img(spot)
    z = l.get("zoom", 0.55)
    return Cam(x + lerp(-60, 60, p) * z * 2, y + 260 * z, z * lerp(1.04, 0.97, p))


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
    lt = t - (l["start"] - 0.15)   # since line start
    st = t - s0                    # since scene start
    cam = camera(l, idx, p)
    base = shot(mp(), cam).convert("RGBA")
    if l.get("tint"):
        base = Image.blend(base, Image.new("RGBA", base.size, COLS.get(l["tint"], (200, 30, 30)) + (255,)), 0.16)
    base.alpha_composite(VIG)
    ui = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)
    mid = FW / 2
    first_line_of_scene = abs((l["start"] - 0.15) - s0) < 1e-6
    tt_scene = st / 0.3
    if l.get("title"):
        big_title(ui, l["title"], 220, l.get("title_size", 104), t=lt / 0.3 if first_line_of_scene or not l.get("keep") else 1)
    if l.get("tag"):
        tg, tc = l["tag"][:2]
        pill(ui, tg, mid, 110, bg=KC.get(tc, COLS["w"]), fg=(255, 255, 255), size=40, t=1)
    if l.get("title2"):
        big_title(ui, l["title2"], 330, 96, t=(lt - 0.15) / 0.3, color=COLS["y"])
    if l.get("pill"):
        pill(ui, l["pill"], mid, 250 if not l.get("title") else 360, bg=(255, 255, 255), size=50, t=lt / 0.3 if first_line_of_scene else 1)
    if l.get("pill2"):
        pill(ui, l["pill2"], mid, 345 if not l.get("title") else 450, bg=COLS["y"], size=38, t=(lt - 0.3) / 0.3)
    # props
    for pr in l.get("props", []):
        prop(ui, pr["what"], pr.get("x", mid), pr.get("y", GY), pr.get("s", 1.0), t=st, LBL=pr.get("label"))
    # characters
    chars = l.get("chars", [])
    n = len(chars)
    for k, c in enumerate(chars):
        x = c.get("x", mid if n == 1 else 200 + k * (680 / max(1, n - 1)))
        y = c.get("y", GY)
        pose = c.get("pose", "stand")
        leg = int(t * 5 + k) % 2 if pose in ("run", "walk") else 0
        mv = c.get("move")
        if mv:
            x = lerp(mv[0], mv[1], min(1, lt / max(0.5, l["end"] - l["start"])))
        if c.get("jump"):
            y -= abs(math.sin(t * 5)) * 60
        kw = {kk: (tuple(vv) if isinstance(vv, list) else vv) for kk, vv in c.items() if kk in ("plume", "horns")}
        place(ui, csprite(c["who"], pose, leg, **kw), x, y, scale=c.get("sc", 2.2 if c["who"] not in ("dragon", "horse", "pig", "rat") else {"dragon": 1.7, "horse": 2.2, "pig": 1.5, "rat": 2.0}[c["who"]]),
              angle=c.get("angle", 0) + (math.sin(t * 10) * 8 if c.get("wiggle") else 0), flip=c.get("flip", False))
        if c.get("label"):
            im, (ax, ay) = csprite(c["who"], pose, leg, **kw)
            pill(ui, c["label"], x, y - ay * c.get("sc", 2.2) - 50, bg=c.get("label_bg") and COLS[c["label_bg"]] or (255, 255, 255), size=38, t=1)
    if l.get("big"):
        big_title(ui, l["big"], l.get("big_y", 560), l.get("big_size", 150), t=(lt - 0.2) / 0.3, color=COLS.get(l.get("big_col", "w"), COLS["w"]))
    if l.get("stamp"):
        s, c = (l["stamp"] + ["r"])[:2]
        stamp(ui, s, mid, l.get("stamp_y", 560), t=(lt - 0.4) / 0.4, color=COLS.get(c, COLS["r"]), size=l.get("stamp_size", 100))
    if l.get("stat"):
        lab, val = l["stat"][:2]
        stat_box(ui, lab, val, mid, 1720, w=560, t=lt / 0.3 if first_line_of_scene else 1)
    if l.get("count"):
        a, b, suf = l["count"]
        k = int(lerp(a, b, ease_out(min(1, lt / max(0.6, (l["end"] - l["start"]) * 0.8)))))
        big_title(ui, (f"{k}" if 1000 <= b <= 2100 else f"{k:,}") + suf, 560, 150, color=COLS["y"], t=1)
    if l.get("checks"):
        its = l["checks"]
        dur = (l["end"] - l["start"]) / len(its)
        for k, s in enumerate(its):
            if lt >= k * dur:
                cx_ = mid + (k - (len(its) - 1) / 2) * min(260, 980 / len(its))
                cy0 = 250 if not l.get("title") else 420
                pill(ui, s, cx_, cy0, bg=(255, 255, 255), size=38, pad=16, t=(lt - k * dur) / 0.25)
                if lt - k * dur > 0.3:
                    check(d, cx_, cy0 + 90, 0.9)
    if l.get("grid"):
        items = l["grid"]
        cols_n = 3
        dur = max(0.15, (l["end"] - l["start"]) / len(items))
        for k, it in enumerate(items):
            tt = (lt - k * dur * 0.9) / 0.25
            if tt <= 0:
                continue
            cx_ = mid + ((k % cols_n) - 1) * 320
            cy_ = 520 + (k // cols_n) * 245
            sc = back_out(min(1, tt))
            w, h = 150 * sc, 110 * sc
            col = [KC["red"], KC["blue"], KC["yellow"], KC["green"]][(k // 3) % 4 if l.get("grid_season") else k % 4]
            d.rounded_rectangle([cx_ - w, cy_ - h, cx_ + w, cy_ + h], 24, fill=(255, 255, 255, 240), outline=col + (255,), width=8)
            d.text((cx_, cy_ - 60 * sc), it[0], font=font(int(44 * sc) + 1), fill=col + (255,), anchor="mm")
            d.text((cx_, cy_ + 10 * sc), it[1], font=font(int(46 * sc) + 1), fill=(30, 40, 60, 255), anchor="mm")
            if len(it) > 2 and sc > 0.6:
                d.text((cx_, cy_ + 64 * sc), it[2], font=font(int(28 * sc) + 1, ui=True, weight="Medium"), fill=(110, 110, 120, 255), anchor="mm")
    if l.get("doors"):
        dd = l["doors"]
        nd = dd.get("n", 4)
        cl = [KC["red"], KC["blue"], KC["yellow"], KC["green"]]
        for k in range(nd):
            x = mid + (k - (nd - 1) / 2) * 250
            opened = dd.get("open") is not None and (k == dd["open"] or dd.get("open") == "all") and lt > 0.6
            tt = ease_out((st - k * 0.1) / 0.3)
            if tt > 0:
                door(ui, x, 1000, cl[k], str(k + 1), opened, (dd.get("rewards") or ["", "", "", ""])[k], st)
    if l.get("cta"):
        opts = l["cta"]
        for k, s in enumerate(opts):
            x = mid + (k - (len(opts) - 1) / 2) * min(330, 980 / len(opts))
            pill(ui, s, x, 1700, bg={"RED": KC["red"], "BLUE": KC["blue"], "YELLOW": KC["yellow"], "GREEN": KC["green"]}.get(s.upper(), [COLS["g"], COLS["r"], COLS["b"], COLS["y"]][k % 4]), fg=(255, 255, 255), size=52 if len(opts) < 4 else 42, pad=50 if len(opts) < 4 else 22, t=(lt - 0.3 - k * 0.15) / 0.3)
    if l.get("follow"):
        pill(ui, l["follow"], mid, 1810, bg=COLS["y"], size=40, t=(lt - 0.2) / 0.3)
    subtitle(ui, CH, t, y=l.get("sub_y", 1470))
    base.alpha_composite(ui)
    if lt < 0.1 and idx > 0 and first_line_of_scene:
        base = Image.blend(base, Image.new("RGBA", base.size, (255, 255, 255, 255)), 0.45 * (1 - lt / 0.1))
    return base.convert("RGB")
