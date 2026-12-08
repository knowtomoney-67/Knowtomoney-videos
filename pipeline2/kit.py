import os
"""Frame toolkit: camera on the world map, UI widgets, voxel sprites, subtitles."""
import math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import world as W

FW, FH, FPS = 1080, 1920, 30
FONT_T = os.path.expanduser("~/kv/fonts/") + "LilitaOne-Regular.ttf"
FONT_U = os.path.expanduser("~/kv/fonts/") + "Fredoka.ttf"
_fc = {}


def font(size, ui=False, weight="Bold"):
    key = (size, ui, weight)
    if key not in _fc:
        if ui:
            f = ImageFont.truetype(FONT_U, size)
            try:
                f.set_variation_by_name(weight)
            except Exception:
                pass
        else:
            f = ImageFont.truetype(FONT_T, size)
        _fc[key] = f
    return _fc[key]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def back_out(x):
    x = max(0.0, min(1.0, x))
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------- camera ----------------
class Cam:
    def __init__(self, x, y, z):
        self.x, self.y, self.z = x, y, z

    def box(self):
        return (self.x - FW / 2 * self.z, self.y - FH / 2 * self.z, self.x + FW / 2 * self.z, self.y + FH / 2 * self.z)

    def to_frame(self, px, py):
        x0, y0, _, _ = self.box()
        return (px - x0) / self.z, (py - y0) / self.z


def shot(img, cam):
    x0, y0, x1, y1 = cam.box()
    return img.resize((FW, FH), Image.BILINEAR, box=(x0, y0, x1, y1))


def cam_lerp(a, b, t):
    # zoom interpolated in log space
    return Cam(lerp(a.x, b.x, t), lerp(a.y, b.y, t), math.exp(lerp(math.log(a.z), math.log(b.z), t)))


CX, CY = W.island_center()
FULL = Cam(CX, CY + 40, 2.25)


def cap_cam(k, z=0.9, dy=0):
    x, y = W.cap_img(k)
    return Cam(x, y + dy, z)


# ---------------- drawing helpers ----------------
def text_center(d, xy, s, f, fill=(255, 255, 255), stroke=0, stroke_fill=(30, 30, 40), anchor="mm"):
    d.text(xy, s, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, anchor=anchor)


def big_title(layer, s, y, size=118, t=1.0, color=(255, 255, 255)):
    """White chunky title with drop shadow, pops in with t (0..1)."""
    if t <= 0:
        return
    sc = back_out(t)
    f = font(int(size * (0.6 + 0.4 * sc)))
    tmp = Image.new("RGBA", (FW, int(size * 2.2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    cy = tmp.height // 2
    d.text((FW // 2 + 6, cy + 8), s, font=f, fill=(20, 40, 70, 150), anchor="mm")
    d.text((FW // 2, cy), s, font=f, fill=color + (255,), stroke_width=7, stroke_fill=(30, 46, 74, 255), anchor="mm")
    if t < 1:
        tmp.putalpha(tmp.getchannel("A").point(lambda v: int(v * min(1, t * 3))))
    layer.alpha_composite(tmp, (0, int(y - tmp.height // 2)))


def pill(layer, s, cx, cy, bg=(255, 204, 40), fg=(30, 30, 40), size=46, t=1.0, pad=26):
    if t <= 0:
        return
    sc = back_out(t)
    f = font(int(size * sc) + 1, ui=True)
    d = ImageDraw.Draw(layer)
    w = d.textlength(s, font=f) + pad * 2 * sc
    h = size * 1.55 * sc
    a = int(255 * min(1, t * 3))
    d.rounded_rectangle([cx - w / 2, cy - h / 2 + 6, cx + w / 2, cy + h / 2 + 6], radius=h / 2, fill=(0, 0, 0, int(a * 0.25)))
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h / 2, fill=bg + (a,), outline=(30, 30, 40, a), width=4)
    d.text((cx, cy + 2), s, font=f, fill=fg + (a,), anchor="mm")


def stat_box(layer, label, value, cx, cy, w=380, color=(255, 204, 40), t=1.0):
    if t <= 0:
        return
    a = int(255 * min(1, t * 3))
    dy = (1 - ease_out(t)) * 40
    d = ImageDraw.Draw(layer)
    h = 132
    x0, y0 = cx - w / 2, cy - h / 2 + dy
    d.rounded_rectangle([x0 + 4, y0 + 8, x0 + w + 4, y0 + h + 8], 26, fill=(0, 0, 0, int(a * 0.3)))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 26, fill=(28, 40, 64, int(a * 0.92)), outline=(255, 255, 255, a), width=4)
    d.text((cx, y0 + 34), label, font=font(30, ui=True), fill=color + (a,), anchor="mm")
    d.text((cx, y0 + 88), value, font=font(64), fill=(255, 255, 255, a), anchor="mm")


def comment(layer, user, msg, cx, cy, dot=None, when="1 min", t=1.0, w=760):
    if t <= 0:
        return
    tt = ease_out(t)
    a = int(255 * min(1, t * 2.5))
    x0 = cx - w / 2 + (1 - tt) * 300
    y0 = cy - 80
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([x0 + 6, y0 + 10, x0 + w + 6, y0 + 170], 34, fill=(0, 0, 0, int(a * 0.25)))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 160], 34, fill=(255, 255, 255, a))
    av = dot or (150, 150, 160)
    d.ellipse([x0 + 28, y0 + 30, x0 + 128, y0 + 130], fill=av + (a,))
    d.text((x0 + 78, y0 + 80), user[0].upper(), font=font(52), fill=(255, 255, 255, a), anchor="mm")
    d.text((x0 + 152, y0 + 52), user, font=font(36, ui=True), fill=(30, 30, 40, a), anchor="lm")
    uw = d.textlength(user, font=font(36, ui=True))
    d.text((x0 + 168 + uw, y0 + 54), when, font=font(30, ui=True, weight="Regular"), fill=(140, 140, 150, a), anchor="lm")
    d.text((x0 + 152, y0 + 108), msg, font=font(44, ui=True, weight="Medium"), fill=(20, 20, 28, a), anchor="lm")
    if dot:
        mw = d.textlength(msg, font=font(44, ui=True, weight="Medium"))
        d.ellipse([x0 + 166 + mw, y0 + 90, x0 + 202 + mw, y0 + 126], fill=dot + (a,), outline=(30, 30, 40, a), width=3)


def pin(layer, x, y, color, t=1.0, s=1.0, letter=None):
    if t <= 0:
        return
    sc = back_out(t) * s
    d = ImageDraw.Draw(layer)
    r = 26 * sc
    d.ellipse([x - 10 * sc, y - 5 * sc, x + 10 * sc, y + 5 * sc], fill=(0, 0, 0, 70))
    d.polygon([(x, y), (x - r * 0.62, y - r * 1.5), (x + r * 0.62, y - r * 1.5)], fill=(255, 255, 255, 255))
    d.ellipse([x - r, y - r * 2.6, x + r, y - r * 0.6], fill=(255, 255, 255, 255))
    d.ellipse([x - r * 0.78, y - r * 2.38, x + r * 0.78, y - r * 0.82], fill=color + (255,))
    if letter and sc > 0.5:
        d.text((x, y - r * 1.6), letter, font=font(int(26 * sc)), fill=(255, 255, 255), anchor="mm")


def stamp(layer, s, cx, cy, t=1.0, color=(226, 52, 52), size=70, angle=-8):
    if t <= 0:
        return
    sc = 1.8 - 0.8 * ease_out(min(1, t * 2.5))
    f = font(int(size))
    tmp = Image.new("RGBA", (FW, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    w = d.textlength(s, font=f) + 60
    d.rounded_rectangle([FW / 2 - w / 2, 60, FW / 2 + w / 2, 200], 22, outline=color + (255,), width=10, fill=(255, 255, 255, 210))
    d.text((FW / 2, 132), s, font=f, fill=color + (255,), anchor="mm")
    tmp = tmp.rotate(angle, resample=Image.BICUBIC, expand=False)
    tmp = tmp.resize((int(FW * sc), int(260 * sc)), Image.BILINEAR)
    a = min(1, t * 4)
    tmp.putalpha(tmp.getchannel("A").point(lambda v: int(v * a)))
    layer.alpha_composite(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)))


def vignette():
    y = np.linspace(-1, 1, FH)[:, None]
    x = np.linspace(-1, 1, FW)[None, :]
    v = np.clip((x ** 2 * 0.5 + y ** 2 * 0.6) - 0.25, 0, 1) * 110
    top = np.clip(1 - (np.linspace(0, 1, FH) / 0.16), 0, 1)[:, None] * 80
    a = np.clip(v + top, 0, 140).astype(np.uint8)
    im = Image.new("RGBA", (FW, FH), (10, 30, 60, 0))
    im.putalpha(Image.fromarray(a))
    return im


VIG = vignette()


# ---------------- subtitles ----------------
def chunks_from_timing(timing, maxw=4):
    out = []
    for ln in timing["lines"]:
        words = ln["text"].split()
        groups, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= maxw or w[-1] in ".?!,":
                groups.append(cur); cur = []
        if cur:
            groups.append(cur)
        tot = sum(len(" ".join(g)) + 2 for g in groups)
        t = ln["start"]
        dur = ln["end"] - ln["start"]
        for g in groups:
            d = dur * (len(" ".join(g)) + 2) / tot
            out.append((t, t + d, " ".join(g)))
            t += d
    return out


def subtitle(layer, chunks, t, y=1450, hl=(255, 214, 48)):
    for a, b, s in chunks:
        if a <= t < b + 0.05:
            p = (t - a) / 0.12
            sc = 0.82 + 0.18 * back_out(min(1, p))
            s2 = s.upper()
            f = font(int(92 * sc))
            d = ImageDraw.Draw(layer)
            words = s2.split()
            # wrap to max width
            lines, cur = [], ""
            for w in words:
                test = (cur + " " + w).strip()
                if d.textlength(test, font=f) > FW - 120 and cur:
                    lines.append(cur); cur = w
                else:
                    cur = test
            lines.append(cur)
            wmax = max(d.textlength(ln, font=f) for ln in lines)
            if wmax > FW - 80:  # single very long word: shrink to fit
                f = font(max(40, int(92 * sc * (FW - 80) / wmax)))
            for k, ln in enumerate(lines):
                yy = y + (k - (len(lines) - 1) / 2) * 104
                d.text((FW / 2 + 5, yy + 7), ln, font=f, fill=(0, 0, 0, 110), anchor="mm")
                d.text((FW / 2, yy), ln, font=f, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(24, 30, 44, 255), anchor="mm")
            return


# ---------------- voxel sprites ----------------
def voxel_sprite(vox, s=14):
    """vox: dict (x,y,z)->rgb. Returns RGBA sprite and anchor (foot point)."""
    if not vox:
        return Image.new("RGBA", (2, 2)), (1, 1)
    xs = [k[0] for k in vox]; ys = [k[1] for k in vox]; zs = [k[2] for k in vox]
    pts = []
    def proj(x, y, z):
        return ((x - y) * s, (x + y) * s * 0.5 - z * s * 1.12)
    for (x, y, z) in vox:
        pts.append(proj(x, y, z))
    minx = min(p[0] for p in pts) - s * 2; maxx = max(p[0] for p in pts) + s * 2
    miny = min(p[1] for p in pts) - s * 2; maxy = max(p[1] for p in pts) + s * 2
    im = Image.new("RGBA", (int(maxx - minx), int(maxy - miny)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    keyset = set(vox)
    for (x, y, z) in sorted(vox, key=lambda k: (k[0] + k[1], k[2])):
        c = vox[(x, y, z)]
        px, py = proj(x, y, z)
        px -= minx; py -= miny
        h = s * 1.12
        top = [(px, py - s * 0.5 - h + s * 0.5), (px + s, py - h + s * 0.5), (px, py + s * 0.5 - h + s * 0.5), (px - s, py - h + s * 0.5)]
        # simpler explicit cube
        T = py - h
        top = [(px, T - s * 0.5), (px + s, T), (px, T + s * 0.5), (px - s, T)]
        left = [(px - s, T), (px, T + s * 0.5), (px, py + s * 0.5), (px - s, py)]
        right = [(px, T + s * 0.5), (px + s, T), (px + s, py), (px, py + s * 0.5)]
        if (x + 1, y, z) not in keyset:
            d.polygon(right, fill=W.shade(c, 0.66))
        if (x, y + 1, z) not in keyset:
            d.polygon(left, fill=W.shade(c, 0.82))
        if (x, y, z + 1) not in keyset:
            d.polygon(top, fill=c)
    fx, fy = proj((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0)
    return im, (fx - minx, fy - miny + s * 0.5)


STEEL = (196, 204, 216); STEEL_D = (150, 158, 172); SKIN = (240, 200, 170)
BLACK = (40, 40, 48); RED = (214, 56, 52); BROWN = (122, 84, 52); GOLD = (236, 186, 40)


def box(v, x0, x1, y0, y1, z0, z1, c):
    for x in range(x0, x1):
        for y in range(y0, y1):
            for z in range(z0, z1):
                v[(x, y, z)] = c


def knight(pose="stand", leg=0, plume=RED):
    v = {}
    # legs
    la, lb = (0, 0) if pose != "run" else ((1, -1) if leg else (-1, 1))
    if pose == "crouch":
        box(v, 0, 2, 0, 2, 0, 3, STEEL_D); box(v, 3, 5, 0, 2, 0, 3, STEEL_D)
        base = 3
    else:
        box(v, 0, 2, 0 + la, 2 + la, 0, 6, STEEL_D); box(v, 3, 5, 0 + lb, 2 + lb, 0, 6, STEEL_D)
        box(v, 0, 2, la, 2 + la, 0, 1, BLACK); box(v, 3, 5, lb, 2 + lb, 0, 1, BLACK)
        base = 6
    # torso
    box(v, 0, 5, 0, 2, base, base + 5, STEEL)
    box(v, 1, 4, 1, 2, base + 1, base + 4, (220, 228, 238))
    box(v, 0, 5, 0, 2, base, base + 1, BROWN)  # belt
    v[(2, 1, base)] = GOLD
    # arms
    if pose in ("up", "climb"):
        box(v, -1, 0, 0, 2, base + 3, base + 10, STEEL_D); box(v, 5, 6, 0, 2, base + 3, base + 10, STEEL_D)
    else:
        aa, ab = (0, 0) if pose != "run" else ((-1, 1) if leg else (1, -1))
        box(v, -1, 0, aa, 2 + aa, base, base + 5, STEEL_D); box(v, 5, 6, ab, 2 + ab, base, base + 5, STEEL_D)
    # head / helmet
    hb = base + 5
    box(v, 1, 4, 0, 2, hb, hb + 4, STEEL)
    box(v, 1, 4, 1, 2, hb + 1, hb + 2, BLACK)  # visor slit (front y=1 side)
    box(v, 2, 3, 0, 2, hb + 4, hb + 6, plume)
    box(v, 2, 3, -1, 0, hb + 4, hb + 5, plume)
    return v


def horse():
    v = {}
    C = (150, 100, 62); D = (96, 62, 38)
    for (x, y) in ((0, 0), (0, 2), (7, 0), (7, 2)):
        box(v, x, x + 1, y, y + 1, 0, 5, D)
    box(v, 0, 8, 0, 3, 5, 9, C)
    box(v, 8, 10, 0, 3, 8, 12, C)
    box(v, 9, 12, 0, 3, 11, 14, C)
    box(v, 7, 9, 1, 2, 9, 14, D)  # mane
    box(v, -1, 0, 1, 2, 5, 9, D)   # tail
    box(v, 2, 6, 0, 3, 9, 10, RED)  # saddle cloth
    return v


def crane():
    v = {}
    Wd = (170, 120, 70)
    box(v, 0, 2, 0, 2, 0, 26, Wd)
    box(v, 0, 16, 0, 2, 26, 28, Wd)
    box(v, -2, 4, -2, 4, 0, 1, (120, 90, 60))
    return v


def ladder():
    v = {}
    Wd = (176, 128, 74)
    for x in range(0, 26):
        v[(x, 0, 18)] = Wd; v[(x, 3, 18)] = Wd
        if x % 3 == 0:
            for y in range(1, 3):
                v[(x, y, 18)] = W.shade(Wd, 0.9)
    box(v, 0, 1, 0, 1, 0, 18, Wd); box(v, 0, 1, 3, 4, 0, 18, Wd)
    box(v, 25, 26, 0, 1, 0, 18, Wd); box(v, 25, 26, 3, 4, 0, 18, Wd)
    return v


_sc = {}


def sprite(name, *args, s=14):
    key = (name, args, s)
    if key not in _sc:
        fn = {"knight": knight, "horse": horse, "crane": crane, "ladder": ladder}[name]
        _sc[key] = voxel_sprite(fn(*args), s)
    return _sc[key]


def place(layer, spr, x, y, scale=1.0, angle=0, alpha=1.0, flip=False):
    im, (ax, ay) = spr
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT); ax = im.width - ax
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
        ax *= scale; ay *= scale
    if angle:
        R = int(max(im.width, im.height) * 2.2)
        big = Image.new("RGBA", (R, R))
        big.alpha_composite(im, (int(R / 2 - ax), int(R / 2 - ay)))
        im = big.rotate(angle, resample=Image.BICUBIC, center=(R / 2, R / 2))
        ax, ay = R / 2, R / 2
    if alpha < 1:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    # shadow
    d = ImageDraw.Draw(layer)
    sw = min(im.width, 300) * 0.28
    d.ellipse([x - sw, y - sw * 0.3, x + sw, y + sw * 0.3], fill=(0, 0, 0, int(60 * alpha)))
    layer.alpha_composite(im, (int(x - ax), int(y - ay)))


def load_timing(name):
    return json.load(open(os.path.expanduser(f"~/kv/out/{name}/timing.json")))


def scene_span(timing, scene):
    ls = [l for l in timing["lines"] if l["scene"] == scene]
    return ls[0]["start"], ls[-1]["end"]


def line_start(timing, contains):
    for l in timing["lines"]:
        if contains in l["text"]:
            return l["start"]
    raise KeyError(contains)


def word_time(timing, contains, word):
    """approximate time a word is spoken inside a line (by character position)."""
    for l in timing["lines"]:
        if contains in l["text"]:
            p = l["text"].find(word)
            return l["start"] + (l["end"] - l["start"]) * p / max(1, len(l["text"]))
    raise KeyError(contains)
