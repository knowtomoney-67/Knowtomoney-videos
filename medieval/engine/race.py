"""Country marble race. Script ~/kv/scripts/<NAME>.json: list of {"scene","t", optional "title","pill","big",
"lead": country (gets a boost during this line), "crash": country (drops back), "phase": "intro"|"lineup"|"race"|"finish"|"podium"|"cta"}
Countries come from RACERS env/JSON head: first element may be {"racers": [[name,[c1,c2,c3]],...], "winner_order": [...]}"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw
import world as W
from kit import *

NAME = os.environ["MED_NAME"]
RAW = json.load(open(f"/home/claude/kv/scripts/{NAME}.json"))
CFG = RAW[0]; SC_ = RAW[1:]
TM = load_timing(NAME)
LINES = [{**s, "start": tl["start"], "end": tl["end"]} for s, tl in zip(SC_, TM["lines"])]
CH = chunks_from_timing({"lines": [{"text": l["t"], "start": l["start"], "end": l["end"]} for l in LINES]})
DUR = TM["total"] + 0.6
RACERS = CFG["racers"]
N = len(RACERS)
MAP = W.render_map(stage=3, roads=True)

# ---- track: spiral from the central mountain down to the south coast (image coords)
c = (W.N - 1) / 2
pts = []
for k in range(400):
    a = k / 399
    ang = a * 2.6 * math.pi + 0.6
    r = 4 + a * 26
    i = c + math.cos(ang) * r * 0.75 + math.sin(ang) * r * 0.75 - 2
    j = c + math.cos(ang) * r * 0.75 - math.sin(ang) * r * 0.75 + 2
    i = min(max(i, 1), W.N - 2); j = min(max(j, 1), W.N - 2)
    lv = W.T["lev"][int(i), int(j)] if W.T["land"][int(i), int(j)] else 1
    pts.append(W.to_img(i, j, max(1, lv)))
pts = np.array(pts)
seg = np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(1))
cum = np.concatenate([[0], np.cumsum(seg)])
TRACK_LEN = cum[-1]


def track_pos(s):
    s = min(max(s, 0), TRACK_LEN - 1)
    k = int(np.searchsorted(cum, s) - 1)
    k = min(max(k, 0), len(pts) - 2)
    f = (s - cum[k]) / max(1e-6, seg[k])
    return pts[k] * (1 - f) + pts[k + 1] * f


RACE = [l for l in LINES if l.get("phase") == "race"]
T0 = RACE[0]["start"] - 0.2
T1 = RACE[-1]["end"]
# precompute progress with boosts so that final order = CFG["winner_order"]
dt = 1 / 30
steps = int((T1 - T0) / dt) + 2
rng = np.random.default_rng(4)
idx = {n: k for k, (n, _) in enumerate(RACERS)}
prog = np.zeros((steps, N))
vel = np.ones(N) * TRACK_LEN / (T1 - T0) * 0.9
p = np.zeros(N) - np.arange(N) * 8
for s in range(steps):
    t = T0 + s * dt
    line = None
    for l in RACE:
        if l["start"] - 0.2 <= t < l["end"] + 0.3:
            line = l
    boost = np.ones(N) + rng.normal(0, 0.05, N)
    if line:
        if line.get("lead"):
            boost[idx[line["lead"]]] += 0.55
        if line.get("crash"):
            boost[idx[line["crash"]]] = 0.05
    p += vel * boost * dt
    prog[s] = p
# rescale so the winner order at the end matches CFG and leader finishes exactly at T1
order = CFG["winner_order"]
final = prog[-1].copy()
target = {n: TRACK_LEN * (1.0 - 0.035 * r) for r, n in enumerate(order)}
for n in RACERS:
    k = idx[n[0]]
    if n[0] not in target:
        target[n[0]] = TRACK_LEN * (0.70 - 0.03 * k)
for k, (n, _) in enumerate(RACERS):
    prog[:, k] = prog[:, k] * (target[n] / max(1, final[k]))


def progress(t):
    s = int((t - T0) / dt)
    s = min(max(s, 0), steps - 1)
    return prog[s] if t >= T0 else np.zeros(N) - np.arange(N) * 8 * 0


def marble(ui, x, y, cols, r=30, label=None, big=False):
    d = ImageDraw.Draw(ui)
    d.ellipse([x - r + 4, y - r + 8, x + r + 4, y + r + 8], fill=(0, 0, 0, 80))
    mask = Image.new("L", (2 * r, 2 * r), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
    tile = Image.new("RGBA", (2 * r, 2 * r))
    td = ImageDraw.Draw(tile)
    n = len(cols)
    for k, cc in enumerate(cols):
        td.rectangle([0, k * 2 * r / n, 2 * r, (k + 1) * 2 * r / n], fill=tuple(cc) + (255,))
    td.ellipse([r * 0.3, r * 0.25, r * 0.8, r * 0.7], fill=(255, 255, 255, 120))
    ui.paste(tile, (int(x - r), int(y - r)), mask)
    d.ellipse([x - r, y - r, x + r, y + r], outline=(30, 30, 40, 255), width=4)
    if label:
        f = font(30 if not big else 40, ui=True)
        w = d.textlength(label, font=f)
        d.rounded_rectangle([x - w / 2 - 12, y - r - 52, x + w / 2 + 12, y - r - 12], 14, fill=(255, 255, 255, 235))
        d.text((x, y - r - 32), label, font=f, fill=(20, 24, 36, 255), anchor="mm")


def line_at(t):
    cur = LINES[0]
    for l in LINES:
        if t >= l["start"] - 0.15:
            cur = l
    return cur


def frame(t):
    l = line_at(t)
    ph = l.get("phase", "intro")
    lt = t - (l["start"] - 0.15)
    pr = progress(t)
    if ph in ("race", "finish"):
        lead = np.argmax(pr)
        lx, ly = track_pos(pr[lead])
        cam = Cam(lx, ly + 80, 0.5)
    elif ph in ("intro", "lineup", "count"):
        sx, sy = track_pos(0)
        cam = Cam(sx, sy + 200, 0.8 if ph != "intro" else lerp(1.6, 0.85, ease(min(1, t / 4))))
    else:
        cam = Cam(CX, CY + 300, 1.6)
    base = shot(MAP, cam).convert("RGBA")
    base.alpha_composite(VIG)
    ui = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)
    # track
    tp = [cam.to_frame(*pp) for pp in pts[::2]]
    d.line(tp, fill=(120, 80, 50, 255), width=int(64 / cam.z), joint="curve")
    d.line(tp, fill=(214, 180, 130, 255), width=int(46 / cam.z), joint="curve")
    fx, fy = cam.to_frame(*pts[-1])
    for k in range(6):
        for m in range(2):
            d.rectangle([fx - 60 + k * 20, fy - 40 + m * 20, fx - 40 + k * 20, fy - 20 + m * 20], fill=(20, 20, 20, 255) if (k + m) % 2 else (255, 255, 255, 255))
    if ph in ("intro", "lineup", "count"):
        for k, (n, cols) in enumerate(RACERS):
            s = -k * 34 / cam.z * 0.5
            x, y = cam.to_frame(*track_pos(0))
            xx = x + (k - (N - 1) / 2) * 120
            marble(ui, xx, y + 120 + (k % 2) * 70, cols, 44, n if ph == "lineup" else None)
    elif ph in ("race", "finish"):
        order_now = list(np.argsort(-pr))
        for k in reversed(order_now):
            x, y = cam.to_frame(*track_pos(pr[k]))
            off = (k - (N - 1) / 2) * 6
            marble(ui, x + off * 2, y + off - 10, RACERS[k][1], 40, RACERS[k][0] if order_now.index(k) < 3 else None)
        # live ranking
        for r, k in enumerate(order_now[:4]):
            y = 420 + r * 70
            d.rounded_rectangle([40, y - 28, 380, y + 28], 18, fill=(20, 28, 48, 210))
            marble(ui, 80, y, RACERS[k][1], 20)
            d.text((115, y), f"{r + 1}. {RACERS[k][0]}", font=font(36), fill=(255, 255, 255, 255), anchor="lm")
    elif ph in ("podium", "cta"):
        top = CFG["winner_order"][:3]
        hts = [380, 280, 220]
        xs = [540, 280, 800]
        for r, n in enumerate(top):
            cols = dict(RACERS)[n]
            x = xs[r]; h = hts[r]
            d.rounded_rectangle([x - 120, 1250 - h, x + 120, 1250], 18, fill=[(246, 196, 40), (200, 205, 215), (205, 127, 50)][r] + (255,), outline=(30, 30, 40, 255), width=6)
            d.text((x, 1250 - h / 2), str(r + 1), font=font(120), fill=(255, 255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(30, 30, 40))
            marble(ui, x, 1250 - h - 60 - abs(math.sin(t * 5 + r)) * 20, cols, 50, n, big=True)
    if l.get("title"):
        big_title(ui, l["title"], 220, l.get("title_size", 100), t=lt / 0.3)
    if l.get("pill"):
        pill(ui, l["pill"], FW / 2, 250 if not l.get("title") else 350, bg=(255, 255, 255), size=48, t=lt / 0.3)
    if l.get("big"):
        big_title(ui, l["big"], 700, l.get("big_size", 150), t=(lt - 0.1) / 0.25, color=(255, 214, 48))
    if l.get("cta"):
        for k, s in enumerate(l["cta"]):
            pill(ui, s, FW / 2, 1660 + k * 110, bg=(255, 214, 48) if k == 0 else (255, 255, 255), size=46, t=(lt - 0.3 - k * 0.2) / 0.3)
    subtitle(ui, CH, t, y=1470)
    base.alpha_composite(ui)
    return base.convert("RGB")
