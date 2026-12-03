import math
from PIL import Image, ImageDraw
import world as W
from kit import *

TM = load_timing("INFO1")
CH = chunks_from_timing(TM)
DUR = TM["total"] + 0.6
MAP = None


def mp():
    global MAP
    if MAP is None:
        MAP = W.render_map(stage=3, roads=True)
    return MAP


L = lambda s: line_start(TM, s)
T_CRANE = L("In movies"); T_TURT = L("turtle"); T_NOPE = L("almost no evidence")
T_W = L("A full suit"); T_LOT = L("sounds like a lot"); T_SPR = L("unlike a heavy"); T_JOINT = L("Every plate")
T_TEST = L("Researchers"); T_RUN = L("They could run"); T_BOU = L("Boucicaut"); T_LAD = L("ladder")
T_EN = L("So was armor"); T_TREAD = L("treadmill"); T_BR = L("breathing"); T_TR = L("trained")
T_TIN = L("tin cans"); T_TANK = L("tanks of"); T_CTA = L("Did you believe"); T_FOL = L("And follow"); T_TOM = L("Tomorrow")

GY = 1230   # ground line for sprites
SC = 2.4    # sprite scale
SPOTS = [  # (start time, kingdom capital, zoom, dx)
    (0, "red", 0.55, 0), (T_CRANE, "yellow", 0.5, 120), (T_NOPE, "red", 0.62, -80), (T_W, "blue", 0.5, 0),
    (T_TEST, "green", 0.52, 60), (T_BOU, "red", 0.5, 140), (T_EN, "yellow", 0.55, -100), (T_TR, "blue", 0.55, 80),
    (T_TANK, None, 1.25, 0), (T_CTA, "red", 0.6, 0)]


def camera(t):
    cur = SPOTS[0]; nxt_t = DUR
    for n, s in enumerate(SPOTS):
        if t >= s[0]:
            cur = s; nxt_t = SPOTS[n + 1][0] if n + 1 < len(SPOTS) else DUR
    t0, k, z, dx = cur
    p = (t - t0) / max(0.1, nxt_t - t0)
    if k is None:
        x, y = CX, CY + 300
    else:
        x, y = W.cap_img(k)
        y += 260 * z
    return Cam(x + dx + lerp(-60, 60, p) * z * 2, y, z * lerp(1.04, 0.97, p))


def K(ui, x, pose="stand", leg=0, y=GY, sc=SC, angle=0, flip=False, plume=None):
    args = (pose, leg) if plume is None else (pose, leg, plume)
    place(ui, sprite("knight", *args, s=14), x, y, scale=sc, angle=angle, flip=flip)


def check(d, x, y, s=1.0):
    d.ellipse([x - 30 * s, y - 30 * s, x + 30 * s, y + 30 * s], fill=(60, 176, 84, 255), outline=(255, 255, 255, 255), width=4)
    d.line([(x - 14 * s, y), (x - 3 * s, y + 12 * s), (x + 16 * s, y - 12 * s)], fill=(255, 255, 255, 255), width=int(8 * s))


def frame(t):
    cam = camera(t)
    base = shot(mp(), cam).convert("RGBA")
    if T_EN <= t < T_TR:
        # warm tint while energy drains
        base = Image.blend(base, Image.new("RGBA", base.size, (255, 120, 60, 255)), 0.08)
    base.alpha_composite(VIG)
    ui = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)
    mid = FW / 2

    if t < T_CRANE:
        big_title(ui, "KNIGHTS IN ARMOR", 220, 108, t=t / 0.35)
        pill(ui, "MYTH OR TRUTH?", mid, 340, t=(t - 0.3) / 0.35)
        p = ease_out(min(1, t / 0.6))
        K(ui, mid, y=lerp(300, GY, p) - abs(math.sin(min(1, t / 0.6) * 9)) * 30 * (1 - p))
    elif t < T_TURT:
        pill(ui, "IN MOVIES…", mid, 250, bg=(255, 255, 255), size=52, t=(t - T_CRANE) / 0.3)
        WD = (170, 120, 70, 255); WD2 = (130, 90, 52, 255)
        d.rectangle([150, 470, 190, GY + 40], fill=WD); d.rectangle([190, 470, 204, GY + 40], fill=WD2)
        d.rectangle([150, 440, 720, 480], fill=WD); d.rectangle([150, 480, 720, 492], fill=WD2)
        d.line([(190, 640), (360, 480)], fill=WD, width=22)
        d.rectangle([110, GY + 20, 240, GY + 60], fill=WD2)
        place(ui, sprite("horse", s=14), 760, GY + 60, scale=2.6)
        sw = math.sin((t - T_CRANE) * 2.4) * 7
        kim, (kax, kay) = sprite("knight", "up", 0, s=14)
        tipx, tipy = 620, 490
        hy = lerp(tipy + 140 + kay * 1.7, tipy + 260 + kay * 1.7, ease((t - T_CRANE) / 2.8))
        hx = tipx + sw * 5
        d.line([(tipx, tipy), (hx, hy - kay * 1.7 + 10)], fill=(60, 50, 40, 255), width=7)
        K(ui, hx, "up", y=hy, sc=1.7, angle=sw)
        big_title(ui, "?!", 380, 150, t=(t - T_CRANE - 1.2) / 0.3)
    elif t < T_NOPE:
        pill(ui, "STUCK LIKE A TURTLE?", mid, 250, bg=(255, 255, 255), size=50, t=(t - T_TURT) / 0.3)
        wig = math.sin((t - T_TURT) * 10) * 8
        K(ui, mid, y=GY - 20, angle=90 + wig)
    elif t < T_W:
        K(ui, mid, angle=90 if t < T_NOPE + 1.4 else 0, y=GY - (20 if t < T_NOPE + 1.4 else 0))
        stamp(ui, "MYTH", mid, 520, t=(t - T_NOPE) / 0.4, size=120)
        if t > T_NOPE + 1.4:
            pill(ui, "HERE'S THE TRUTH", mid, 250, bg=(60, 176, 84), fg=(255, 255, 255), size=52, t=(t - T_NOPE - 1.4) / 0.3)
    elif t < T_SPR:
        squash = 1.0 if t < T_LOT else 1 - 0.06 * abs(math.sin((t - T_LOT) * 6))
        K(ui, mid, sc=SC * squash)
        pill(ui, "1400s BATTLE ARMOR", mid, 250, bg=(255, 255, 255), size=50, t=(t - T_W) / 0.3)
        stat_box(ui, "WEIGHT", "30–50 KG", mid, 1720, w=520, t=(t - T_W - 1.8) / 0.3)
    elif t < T_TEST:
        K(ui, mid)
        lab = "SPREAD OVER THE BODY" if t < T_JOINT else "MOVES WITH THE JOINTS"
        pill(ui, lab, mid, 250, bg=(255, 255, 255), size=50, t=(t - (T_SPR if t < T_JOINT else T_JOINT)) / 0.3)
        # highlight body parts in sequence
        parts = [(GY - 560, GY - 430, 120), (GY - 430, GY - 270, 170), (GY - 420, GY - 260, 220), (GY - 260, GY - 20, 150)]
        k = int(((t - T_SPR) * 2.2) % 4)
        y0, y1, w = parts[k]
        d.rounded_rectangle([mid - w, y0, mid + w, y1], 24, outline=(255, 214, 48, 255), width=9)
    elif t < T_BOU:
        if t < T_RUN:
            pill(ui, "MODERN TESTS", mid, 250, bg=(255, 255, 255), size=52, t=(t - T_TEST) / 0.3)
            K(ui, mid - 210)
            K(ui, mid + 210, plume=(52, 110, 214)) if (t - T_TEST) > 1.2 else None
            if (t - T_TEST) > 1.2:
                pill(ui, "REAL", mid - 210, 560, bg=(255, 255, 255), size=40, t=(t - T_TEST - 1.2) / 0.3)
                pill(ui, "EXACT COPY", mid + 210, 560, bg=(255, 214, 48), size=40, t=(t - T_TEST - 1.5) / 0.3)
        else:
            p = t - T_RUN
            seg = (T_BOU - T_RUN) / 4
            items = ["RUN", "CROUCH", "ROLL", "STAND UP"]
            for n, s in enumerate(items):
                if p >= n * seg:
                    y = 240 + n * 0
                    cx_ = 150 + n * 260
                    tt = (p - n * seg) / 0.25
                    pill(ui, s, cx_, 250, bg=(255, 255, 255), size=40, pad=18, t=tt)
                    if tt > 1:
                        check(d, cx_, 340, 0.9)
            if p < seg:
                q = p / seg
                K(ui, lerp(180, 800, q), "run", int(p * 8) % 2)
            elif p < 2 * seg:
                K(ui, 800, "crouch")
            elif p < 3 * seg:
                q = (p - 2 * seg) / seg
                K(ui, lerp(800, 540, q), "crouch", angle=-360 * ease(q), y=GY - 60 * math.sin(q * 3.14))
            else:
                K(ui, 540, "up" if (p - 3 * seg) > 0.4 else "crouch")
    elif t < T_EN:
        pill(ui, "BOUCICAUT · FRENCH KNIGHT", mid, 250, bg=(255, 255, 255), size=44, t=(t - T_BOU) / 0.3)
        pill(ui, "CLAIMED IN HIS BIOGRAPHY", mid, 340, bg=(255, 214, 48), size=34, t=(t - T_BOU - 0.5) / 0.3)
        if t < T_LAD:
            place(ui, sprite("horse", s=14), 720, GY + 40, scale=2.7)
            p = (t - T_BOU - 1.6) / 1.0
            if p < 0:
                K(ui, 260, "crouch" if p > -0.5 else "stand", plume=(52, 110, 214))
            else:
                q = ease(min(1, p))
                x = lerp(260, 690, q); y = lerp(GY, GY - 330, q) - math.sin(min(1, p) * 3.14) * 260
                K(ui, x, "up" if p < 1 else "stand", y=y, plume=(52, 110, 214))
                if p > 1.2:
                    big_title(ui, "IN FULL ARMOR!", 560, 90, t=(p - 1.2) / 0.3, color=(255, 214, 48))
        else:
            ly = 600
            for px in (150, 930):
                d.rectangle([px - 14, ly, px + 14, GY + 40], fill=(150, 104, 60, 255))
            d.rectangle([130, ly - 40, 950, ly - 18], fill=(176, 128, 74, 255))
            d.rectangle([130, ly + 18, 950, ly + 40], fill=(150, 104, 60, 255))
            for rx in range(150, 950, 60):
                d.rectangle([rx - 8, ly - 30, rx + 8, ly + 30], fill=(196, 146, 90, 255))
            p = (t - T_LAD) / (T_EN - T_LAD)
            x = lerp(230, 850, p)
            kim, (kax, kay) = sprite("knight", "climb", 0, s=14)
            K(ui, x, "climb", y=ly + 30 + kay * 1.6 + math.sin(p * 30) * 6, plume=(52, 110, 214), sc=1.6)
            big_title(ui, "ARMS ONLY", 470, 100, t=(t - T_LAD - 0.8) / 0.3, color=(255, 214, 48))
    elif t < T_TR:
        lab = "NOT EASY" if t < T_TREAD else ("WALKING IN ARMOR" if t < T_BR else "HARD TO BREATHE")
        pill(ui, lab, mid, 250, bg=(255, 255, 255), size=50, t=1 if t > T_EN + 0.3 else (t - T_EN) / 0.3)
        K(ui, mid, "run", int(t * 4) % 2)
        if t >= T_TREAD:
            p = min(1, (t - T_TREAD) / 3.0)
            x0, y0 = 190, 1680
            d.rounded_rectangle([x0 - 8, y0 - 48, FW - x0 + 8, y0 + 48], 30, fill=(28, 40, 64, 235), outline=(255, 255, 255, 255), width=4)
            wfill = (FW - 2 * x0) * (1 - 0.55 * ease(p))
            col = (60, 176, 84) if p < 0.5 else (232, 72, 64)
            d.rounded_rectangle([x0, y0 - 38, x0 + wfill, y0 + 38], 24, fill=col + (255,))
            d.text((mid, y0 - 90), "ENERGY", font=font(40, ui=True), fill=(255, 214, 48, 255), anchor="mm", stroke_width=3, stroke_fill=(30, 30, 40))
            if p > 0.6:
                big_title(ui, "MORE THAN 2×", 520, 110, t=(p - 0.6) / 0.15, color=(255, 214, 48))
        if t >= T_BR:
            for n in range(3):
                q = ((t - T_BR) * 1.3 + n / 3) % 1
                x = mid + 120 + q * 140; y = GY - 470 - q * 80
                r = 18 + q * 34
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(220 * (1 - q))))
    elif t < T_TANK:
        if t < T_TIN:
            pill(ui, "TRAINED FOR LIFE", mid, 250, bg=(255, 255, 255), size=52, t=(t - T_TR) / 0.3)
            K(ui, mid, "crouch" if int(t * 3) % 2 else "up")
        else:
            pill(ui, "SLOW TIN CANS?", mid, 250, bg=(255, 255, 255), size=52, t=(t - T_TIN) / 0.3)
            K(ui, mid)
            stamp(ui, "NOPE", mid, 560, t=(t - T_TIN - 0.8) / 0.4, size=110)
    elif t < T_CTA:
        big_title(ui, "THE TANKS OF", 220, 96, t=(t - T_TANK) / 0.3)
        big_title(ui, "THE BATTLEFIELD", 320, 110, t=(t - T_TANK - 0.2) / 0.3, color=(255, 214, 48))
        plumes = [(214, 56, 52), (52, 110, 214), (236, 176, 30), (46, 156, 72), (214, 56, 52)]
        march = (t - T_TANK) * 60
        for n in range(5):
            x = 140 + n * 200 + march
            K(ui, x, "run", (int(t * 5) + n) % 2, y=GY - (n % 2) * 40, sc=1.7, plume=plumes[n])
    else:
        big_title(ui, "DID YOU BELIEVE IT?", 300, 100, t=(t - T_CTA) / 0.3)
        pill(ui, "YES", mid - 170, 560, bg=(60, 176, 84), fg=(255, 255, 255), size=56, pad=60, t=(t - T_CTA - 0.8) / 0.3)
        pill(ui, "NO", mid + 170, 560, bg=(232, 72, 64), fg=(255, 255, 255), size=56, pad=70, t=(t - T_CTA - 1.0) / 0.3)
        K(ui, mid, "up" if int(t * 2) % 2 else "stand")
        if t >= T_FOL:
            pill(ui, "FOLLOW: 1 MEDIEVAL FACT A DAY", mid, 1700, bg=(255, 214, 48), size=42, t=(t - T_FOL) / 0.3)
        if t >= T_TOM:
            pill(ui, "TOMORROW: THE WORST JOB", mid, 1800, bg=(255, 255, 255), size=38, t=(t - T_TOM) / 0.3)
    subtitle(ui, CH, t, y=1470)
    base.alpha_composite(ui)
    return base.convert("RGB")
