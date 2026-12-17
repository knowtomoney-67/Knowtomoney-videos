"""Knowtomoney voxel renderer: reads script.json + timing.json from the working dir, renders frame(t).
Run via render.py (parallel parts) – see README in this folder."""
import json, math, os
from PIL import Image, ImageDraw
import world as W
import town as TW
from kit import *

S = json.load(open("script.json"))
TM = json.load(open("timing.json"))
LINES = []
for s, tl in zip(S, TM["lines"]):
    LINES.append({**s, "start": tl["start"], "end": tl["start"] + tl["dur"]})
VEND = TM["voice_end"]
END_CARD = 3.2
DUR = VEND + 0.5 + END_CARD
CH = chunks_from_timing({"lines": [{"text": l.get("sub", l["t"]), "start": l["start"], "end": l["end"]} for l in LINES]}, maxw=3)
COL = {"y": TW.Y, "r": TW.R, "g": TW.G, None: (255, 255, 255)}
ORANGE = (249, 115, 22)
_maps = {}


def town(grade):
    g = grade or "none"
    if g not in _maps:
        _maps[g] = TW.render_town(g)
    return _maps[g]


# ---------------- characters ----------------
SKIN = (240, 200, 168); JEANS = (56, 86, 150); SHOE = (40, 40, 48)


def person(shirt, hair, pose="idle", leg=0):
    v = {}
    la, lb = ((1, -1) if leg else (-1, 1)) if pose == "walk" else (0, 0)
    box(v, 0, 2, la, 2 + la, 0, 6, JEANS); box(v, 3, 5, lb, 2 + lb, 0, 6, JEANS)
    box(v, 0, 2, la, 2 + la, 0, 1, SHOE); box(v, 3, 5, lb, 2 + lb, 0, 1, SHOE)
    box(v, 0, 5, 0, 2, 6, 11, shirt)
    up_l = pose in ("happy", "shock", "party")
    up_r = pose in ("happy", "shock", "party", "thumbs", "wave")
    box(v, -1, 0, 0, 2, 6 if not up_l else 9, 11 if not up_l else 15, shirt if not up_l else SKIN)
    box(v, 5, 6, 0, 2, 6 if not up_r else 9, 11 if not up_r else 15, shirt if not up_r else SKIN)
    if not up_l: box(v, -1, 0, 0, 2, 6, 7, SKIN)
    if not up_r: box(v, 5, 6, 0, 2, 6, 7, SKIN)
    hz = 11 if pose != "sad" else 10
    box(v, 1, 4, 0, 2, hz, hz + 4, SKIN)
    box(v, 1, 4, 0, 2, hz + 3, hz + 5, hair)
    v[(1, 1, hz + 2)] = (40, 40, 48); v[(3, 1, hz + 2)] = (40, 40, 48)  # eyes
    return v


_ps = {}


def pspr(who, pose, leg=0):
    key = (who, pose, leg)
    if key not in _ps:
        shirt = (245, 245, 245) if who == "tim" else ORANGE
        hair = (110, 70, 40) if who == "tim" else (40, 36, 34)
        _ps[key] = voxel_sprite(person(shirt, hair, pose, leg), 15)
    return _ps[key]


def coin_stack(ui, x, y, n, t):
    d = ImageDraw.Draw(ui)
    for k in range(n):
        if t * 10 < k:
            break
        yy = y - k * 18
        d.ellipse([x - 44, yy - 14, x + 44, yy + 14], fill=(200, 150, 10, 255))
        d.ellipse([x - 44, yy - 22, x + 44, yy + 6], fill=TW.Y + (255,), outline=(150, 110, 10, 255), width=3)


def piggy(ui, x, y, s=1.0):
    d = ImageDraw.Draw(ui)
    P = (247, 160, 190, 255); PD = (220, 120, 160, 255)
    d.ellipse([x - 90 * s, y - 120 * s, x + 90 * s, y], fill=P)
    d.ellipse([x + 60 * s, y - 80 * s, x + 110 * s, y - 40 * s], fill=PD)
    for dx in (-60, -20, 30, 60):
        d.rectangle([x + dx * s, y - 20 * s, x + (dx + 18) * s, y + 10 * s], fill=PD)
    d.rectangle([x - 20 * s, y - 124 * s, x + 20 * s, y - 112 * s], fill=(120, 60, 90, 255))
    d.ellipse([x + 30 * s, y - 90 * s, x + 42 * s, y - 78 * s], fill=(40, 40, 48, 255))


def doc_prop(ui, x, y, label, t, talk=True):
    """Talking paper form (for format 13 'object explains itself'). (x, y) = bottom centre."""
    d = ImageDraw.Draw(ui)
    a = ease_out(min(1, t / 0.3))
    if a <= 0:
        return
    bob = math.sin(t * 5) * 10
    w, h = 300 * a, 400 * a
    x0, y0 = x - w / 2, y - h + bob
    d.rounded_rectangle([x0 + 14, y0 + 14, x0 + w + 14, y0 + h + 14], 18, fill=(0, 0, 0, 90))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 18, fill=(252, 252, 246, 255), outline=(20, 24, 36, 255), width=6)
    d.polygon([(x0 + w - 70 * a, y0), (x0 + w, y0 + 70 * a), (x0 + w - 70 * a, y0 + 70 * a)], fill=(215, 215, 205, 255), outline=(20, 24, 36, 255))
    if a < 0.9:
        return
    fs = 30
    while fs > 18 and d.textlength(label, font=font(fs)) > w - 100:
        fs -= 1
    f = font(fs)
    d.text((x - 33, y0 + 42), label, font=f, fill=(20, 24, 36, 255), anchor="mm")
    for k in range(3):
        d.rounded_rectangle([x0 + 40, y0 + 80 + k * 30, x0 + w - 40 - (k % 2) * 60, y0 + 92 + k * 30], 6, fill=(170, 176, 190, 255))
    ey = y0 + 215
    for ex in (x - 55, x + 55):
        d.ellipse([ex - 24, ey - 30, ex + 24, ey + 30], fill=(255, 255, 255, 255), outline=(20, 24, 36, 255), width=5)
        d.ellipse([ex - 11, ey - 8, ex + 13, ey + 18], fill=(20, 24, 36, 255))
    mo = (abs(math.sin(t * 13)) * 34 + 6) if talk else 8
    d.rounded_rectangle([x - 50, ey + 60, x + 50, ey + 60 + mo], 16, fill=(150, 40, 50, 255), outline=(20, 24, 36, 255), width=5)
    d.rounded_rectangle([x0 + 40, y0 + h - 60, x0 + 120, y0 + h - 30], 6, outline=(20, 24, 36, 255), width=4)
    d.line([(x0 + 48, y0 + h - 46), (x0 + 70, y0 + h - 34), (x0 + 112, y0 + h - 70)], fill=TW.G + (255,), width=8)


def fireworks(ui, t):
    """Coloured bursts behind titles/figures (line field "fireworks": true, best with grade "night")."""
    d = ImageDraw.Draw(ui)
    cols = [TW.Y, TW.R, TW.G, (96, 165, 250), (232, 121, 249)]
    pos = [(210, 640), (860, 560), (540, 760), (170, 960), (900, 900)]
    for k, (x, y) in enumerate(pos):
        q = ((t - k * 0.37) % 1.85) / 1.85
        if t < k * 0.2:
            continue
        rr = 190 * ease_out(min(1, q * 1.6)); a = int(255 * max(0, 1 - q) ** 0.8); sz = 11 * (1 - q) + 3
        for n in range(14):
            an = n / 14 * 6.283
            for f in (1, 0.62):
                px, py = x + math.cos(an) * rr * f, y + math.sin(an) * rr * f + 70 * q * q
                d.rectangle([px - sz, py - sz, px + sz, py + sz], fill=cols[k] + (a,))


def txt_lines(ui, lines, y0, t):
    """KTM style: big words, coloured word gets a coloured box."""
    d = ImageDraw.Draw(ui)
    for n, (s, c) in enumerate(lines):
        tt = (t - n * 0.12) / 0.25
        if tt <= 0:
            continue
        sc = 0.75 + 0.25 * back_out(min(1, tt))
        f = font(int(108 * sc))
        y = y0 + n * 128
        w = d.textlength(s, font=f)
        if c:
            d.rounded_rectangle([FW / 2 - w / 2 - 26, y - 66 * sc, FW / 2 + w / 2 + 26, y + 60 * sc], 26, fill=COL[c] + (255,), outline=(20, 24, 36, 255), width=6)
            d.text((FW / 2, y), s, font=f, fill=(255, 255, 255, 255), stroke_width=7, stroke_fill=(20, 24, 36, 255), anchor="mm")
        else:
            d.text((FW / 2 + 6, y + 8), s, font=f, fill=(0, 0, 0, 120), anchor="mm")
            d.text((FW / 2, y), s, font=f, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(20, 24, 36, 255), anchor="mm")


def num_of(s):
    digits = "".join(ch for ch in str(s) if ch.isdigit())
    return int(digits) if digits else None


def fmt_de(n):
    return f"{n:,}".replace(",", ".")


def camera(l, p):
    shot = l.get("shot", "map")
    if shot == "map":
        return cam_lerp(Cam(CX, CY + 220, 2.25), Cam(CX, CY + 200, 2.05), p)
    k = shot if shot in TW.PLACES else "office"
    x, y = TW.place_img(k)
    z = 0.62 if shot != "duo" else 0.7
    return Cam(x + lerp(-50, 50, p) * 1.2, y + 330 * z, z * lerp(1.03, 0.97, p))


def split_base(p):
    """Format 19: left half Max' house (cold), right half Tim's house (gold)."""
    out = Image.new("RGBA", (FW, FH))
    for k, (pl, g) in enumerate((("home_max", "cold"), ("home_tim", "gold"))):
        im = shot(town(g), camera({"shot": pl}, p)).convert("RGBA")
        out.paste(im.crop((FW // 4, 0, FW // 4 + FW // 2, FH)), (k * FW // 2, 0))
    return out


def line_at(t):
    cur = LINES[0]
    for l in LINES:
        if t >= l["start"] - 0.15:
            cur = l
    return cur


def frame(t):
    if t >= VEND + 0.5:
        return end_card(t - VEND - 0.5)
    l = line_at(t)
    idx = LINES.index(l)
    nxt = LINES[idx + 1]["start"] - 0.15 if idx + 1 < len(LINES) else VEND + 0.5
    st = l["start"] - 0.15
    p = (t - st) / max(0.1, nxt - st)
    lt = t - st  # time since line start
    cam = camera(l, p)
    if l.get("split"):
        base = split_base(p)
    else:
        base = shot(town(l.get("grade")), cam).convert("RGBA")
    base.alpha_composite(VIG)
    ui = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)
    if l.get("fireworks"):
        fireworks(ui, lt)
    GY = 1240
    if l.get("split"):
        d.rectangle([FW / 2 - 8, 0, FW / 2 + 8, FH], fill=(255, 255, 255, 255))
        for k, s in enumerate(l.get("labels") or []):
            pill(ui, s, 270 + 540 * k, 660, bg=(TW.R, TW.G)[k], fg=(255, 255, 255), size=62, t=(lt - 0.5 - k * 0.5) / 0.3)
    who = [w for w in ("tim", "max") if l.get(w)]
    xs = {"max": 270, "tim": 810} if l.get("split") else {"tim": 330, "max": 750} if len(who) == 2 else {w: (330 if l.get("doc") else FW / 2) for w in who}
    for w in who:
        pose = l[w]
        leg = int(t * 4) % 2 if pose == "walk" else 0
        bob = abs(math.sin(t * 6)) * 24 if pose in ("happy", "party") else 0
        shake = math.sin(t * 40) * 6 if pose == "shock" else 0
        place(ui, pspr(w, pose, leg), xs[w] + shake, GY - bob, scale=1.25)
        im, (ax, ay) = pspr(w, pose, leg); ay *= 1.25
        pill(ui, w.upper(), xs[w], GY - ay - 40 - bob, bg=(255, 255, 255) if w == "tim" else ORANGE, fg=(20, 24, 36) if w == "tim" else (255, 255, 255), size=36, t=1)
        if pose == "shock" and not l.get("split"):
            big_title(ui, "!", GY - ay - 130, 110, color=TW.R)
        if pose == "sad":
            yy = GY - ay + 40 + (lt * 60) % 40
            d.ellipse([xs[w] + 70, yy, xs[w] + 92, yy + 30], fill=(120, 190, 250, 220))
    if l.get("coins"):
        cx_ = (xs.get("tim", FW / 2) - 190) if "tim" in xs else FW / 2 + 260
        coin_stack(ui, cx_, GY, int(l["coins"]), lt)
    if l.get("piggy"):
        piggy(ui, FW / 2 + 300 if who else FW / 2, GY)
    if l.get("doc"):
        dx = FW / 2 if len(who) != 1 else 760
        dy = GY if len(who) < 2 else 1000
        doc_prop(ui, dx, dy, l["doc"], lt, talk=l.get("talk", True))
    if l.get("txt"):
        txt_lines(ui, l["txt"], 300, lt)
    if l.get("stat"):
        lab, val, c = (l["stat"] + [None])[:3]
        import re
        m = re.search(r"\d[\d.]*", str(val))
        shown = val
        if m:
            n = int(m.group().replace(".", ""))
            if n > 20:
                k = int(n * ease_out(min(1, lt / 1.2)))
                shown = val[:m.start()] + fmt_de(k) + val[m.end():]
        stat_box(ui, lab, shown, FW / 2, 1720, w=560, color=COL.get(c, TW.Y), t=lt / 0.3)
    if l.get("count"):
        a, b, suf = l["count"]
        k = int(lerp(a, b, ease_out(min(1, lt / max(0.6, (l["end"] - l["start"]) * 0.8)))))
        big_title(ui, fmt_de(k) + " " + suf, 820, 150, color=TW.Y, t=1)
    if l.get("stamp"):
        s, c = (l["stamp"] + ["r"])[:2]
        stamp(ui, s, FW / 2, l.get("stamp_y", 760), t=(lt - 0.4) / 0.4, color=COL.get(c, TW.R), size=100)
    if l.get("comment"):
        u, m = l["comment"]
        comment(ui, u, m, FW / 2, l.get("comment_y", 760), t=lt / 0.4, w=880)
    if l.get("bars"):
        for n, (lab, pct, c) in enumerate(l["bars"]):
            tt = ease_out((lt - n * 0.15) / 0.4)
            y = 580 + n * 125
            d.rounded_rectangle([110, y - 50, 110 + 860 * pct / 100 * tt, y + 50], 26, fill=COL.get(c, TW.Y) + (255,), outline=(255, 255, 255, 255), width=5)
            if tt > 0.3:
                d.text((150, y + 2), lab, font=font(52), fill=(255, 255, 255, 255), anchor="lm", stroke_width=5, stroke_fill=(20, 24, 36))
    if l.get("doors"):
        n = int(l["doors"]); op = l.get("open")
        for k in range(n):
            x = FW / 2 + (k - (n - 1) / 2) * 300
            tt = ease_out((lt - k * 0.12) / 0.3)
            if tt <= 0:
                continue
            colr = [TW.R, TW.Y, TW.G][k % 3]
            opened = op is not None and k == op and lt > 1.0
            d.rounded_rectangle([x - 115, 560, x + 115, 960], 20, fill=(20, 24, 36, 255) if opened else colr + (255,), outline=(255, 255, 255, 255), width=8)
            d.text((x, 760), ("€" if opened else str(k + 1)), font=font(150), fill=(255, 255, 255, 255) if not opened else TW.Y + (255,), anchor="mm", stroke_width=6, stroke_fill=(20, 24, 36))
    if l.get("card"):
        a = min(1, lt / 0.2)
        ov = Image.new("RGBA", (FW, FH), (14, 20, 38, int(200 * a)))
        ui = Image.alpha_composite(ov, ui) if False else ui
        base.alpha_composite(ov)
        big_title(ui, l["card"], 900, 120, t=lt / 0.3, color=TW.Y)
    subtitle(ui, CH, t, y=1480)
    base.alpha_composite(ui)
    # white flash at cuts
    if lt < 0.12 and idx > 0 and LINES[idx - 1].get("shot") != l.get("shot"):
        base = Image.blend(base, Image.new("RGBA", base.size, (255, 255, 255, 255)), 0.55 * (1 - lt / 0.12))
    return base.convert("RGB")


def end_card(t):
    base = shot(town("gold"), Cam(CX, CY + 200, 2.05)).convert("RGBA")
    base = Image.blend(base, Image.new("RGBA", base.size, (14, 20, 38, 255)), 0.55)
    ui = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    big_title(ui, "FOLG MIR!", 800, 150, t=t / 0.35, color=TW.Y)
    pill(ui, "@knowtomoney67", FW / 2, 960, bg=(255, 255, 255), size=56, t=(t - 0.3) / 0.3)
    d = ImageDraw.Draw(ui)
    if t > 0.6:
        d.text((FW / 2, 1080), "Allgemeine Infos – keine Anlageberatung", font=font(40, ui=True, weight="Medium"), fill=(220, 226, 240, 255), anchor="mm")
    place(ui, pspr("tim", "wave"), FW / 2 - 160, 1420)
    place(ui, pspr("max", "happy"), FW / 2 + 160, 1420 - abs(math.sin(t * 6)) * 20)
    base.alpha_composite(ui)
    return base.convert("RGB")
