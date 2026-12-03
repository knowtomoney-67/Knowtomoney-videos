import math
import numpy as np
from PIL import Image, ImageDraw
import world as W
from kit import *

TM = load_timing("EP1")
CH = chunks_from_timing(TM)
DUR = TM["total"] + 0.6

MAPS = None


def maps():
    global MAPS
    if MAPS is None:
        MAPS = {
            "grey": W.render_map(grey=True),
            0: W.render_map(stage=0),
            1: W.render_map(stage=1),
            2: W.render_map(stage=2, roads=True),
            3: W.render_map(stage=3, roads=True),
        }
    return MAPS


FULLC = Cam(CX, CY + 170, 2.05)
KCOL = {k: W.KINGDOMS[k]["ui"] for k in W.KORDER}
r = np.random.default_rng(3)
PINS = []
land = np.argwhere(W.T["land"] & (W.T["lev"] >= 2) & ~W.T["river"])
r.shuffle(land)
for (i, j) in land[:90]:
    k = W.KORDER[W.T["kid"][i, j]]
    PINS.append((k, i, j, r.random()))

L = lambda s: line_start(TM, s)
T_GREEN = L("Four kingdoms")
T_CLOSE = L("Real mountains")
T_ZERO = L("And not a single")
T_RULES = L("Here's how")
T_C1 = L("Comment your color")
T_C2 = L("One comment")
T_SW = L("never switch")
T_NAMES = L("Every pin")
T_UPD = L("Every episode")
T_EMPTY = L("Right now")
T_FF = L("Let's fast")
T_VILL = L("Villages grow")
T_MAYBE = L("And then?")
T_TEAM = L("team up")
T_WAR = L("Maybe there's war")
T_SWAL = L("swallows")
T_DEC = L("nobody has")
T_REW = L("back to day zero")
T_NEXT = L("In the next episode")
T_MORE = L("The more citizens")
T_CTA = L("So which color")
WT = {k: word_time(TM, "Four kingdoms", k.capitalize() if k != "green" else "green") for k in W.KORDER}


def kcenter(k):
    # visual centre of each kingdom (mean of its tiles)
    ii, jj = np.nonzero(W.T["kid"] == W.KORDER.index(k))
    return W.to_img(ii.mean(), jj.mean(), 3)


KC = {k: kcenter(k) for k in W.KORDER}


def camera(t):
    if t < T_GREEN:
        return cam_lerp(Cam(CX, CY + 180, 2.7), FULLC, ease_out(t / T_GREEN))
    if t < T_CLOSE:
        return FULLC
    if t < T_ZERO:
        mx, my = W.to_img(W.N / 2 - 3, W.N / 2 + 2, 6)
        a = Cam(mx - 260, my, 1.05); b = Cam(mx + 260, my + 160, 0.95)
        p = (t - T_CLOSE) / (T_ZERO - T_CLOSE)
        if p < 0.2:
            return cam_lerp(FULLC, a, ease(p / 0.2))
        return cam_lerp(a, b, ease((p - 0.2) / 0.8))
    if t < T_EMPTY:
        if t < T_ZERO + 0.8:
            mx, my = W.to_img(W.N / 2 - 3, W.N / 2 + 2, 6)
            return cam_lerp(Cam(mx + 260, my + 160, 0.95), FULLC, ease((t - T_ZERO) / 0.8))
        return FULLC
    if t < T_FF:
        a = cap_cam("red", 0.7, 60)
        if t < T_EMPTY + 1.0:
            return cam_lerp(FULLC, a, ease(t - T_EMPTY))
        return cam_lerp(a, cap_cam("red", 0.62, 60), (t - T_EMPTY - 1) / 5)
    if t < T_MAYBE:
        return cam_lerp(cap_cam("red", 0.62, 60), FULLC, ease((t - T_FF) / (T_MAYBE - T_FF)))
    return FULLC


def map_frame(t, cam):
    M = maps()
    if t < T_GREEN:
        return shot(M["grey"], cam)
    if t < T_GREEN + 1.6:
        g = shot(M["grey"], cam); c = shot(M[0], cam)
        p = ease((t - T_GREEN) / 1.6)
        yy, xx = np.ogrid[0:FH, 0:FW]
        ccx, ccy = cam.to_frame(CX, CY)
        dd = np.sqrt((xx - ccx) ** 2 + (yy - ccy) ** 2)
        mask = np.clip((p * 1500 - dd) / 120, 0, 1)
        return Image.composite(c, g, Image.fromarray((mask * 255).astype(np.uint8)))
    if T_FF <= t < T_REW + 0.6:
        st = [(T_FF + 0.7, 0), (T_FF + 1.7, 1), (T_VILL + 0.2, 2), (T_VILL + 1.6, 3)]
        if t >= T_REW:
            a, b, p = 3, 0, (t - T_REW) / 0.6
            return Image.blend(shot(M[a], cam), shot(M[b], cam), ease(p))
        cur = 0
        for k, (ts, s) in enumerate(st):
            if t >= ts:
                cur = s
        nxt = None
        for ts, s in st:
            if s == cur + 1 and ts - 0.45 <= t < ts:
                nxt = s
        base = shot(M[cur], cam)
        if nxt is not None:
            # crossfade into next stage just before it lands
            ts = [x for x, s in st if s == nxt][0]
            return Image.blend(base, shot(M[nxt], cam), ease((t - (ts - 0.45)) / 0.45))
        return base
    return shot(M[0], cam)


def frame(t):
    cam = camera(t)
    if T_MAYBE <= t < T_REW:
        cam = FULLC
    base = map_frame(t, cam).convert("RGBA")
    # war flash tint
    if T_WAR <= t < T_DEC:
        p = 0.22 * (0.6 + 0.4 * math.sin((t - T_WAR) * 9))
        base = Image.blend(base, Image.new("RGBA", base.size, (200, 30, 30, 255)), p)
    base.alpha_composite(VIG)
    ui = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)
    fc = lambda x, y: cam.to_frame(x, y)

    # ---- title (hook)
    if t < T_CLOSE:
        big_title(ui, "BUILD YOUR KINGDOM", 210, 104, t=min(1, t / 0.35))
        pill(ui, "EPISODE 1", FW / 2, 330, t=min(1, (t - 0.3) / 0.35))
    # ---- kingdom names
    if T_GREEN <= t < T_ZERO + 0.8:
        for k in W.KORDER:
            x, y = fc(*KC[k])
            tt = (t - WT[k]) / 0.35
            if t > T_CLOSE:
                tt = 1 - (t - T_CLOSE) / 0.3
            pill(ui, k.upper(), x, y - 30, bg=KCOL[k], fg=(255, 255, 255), size=44, t=tt)
    if T_CLOSE <= t < T_ZERO:
        p = (t - T_CLOSE)
        labels = [("MOUNTAINS", 0.0), ("RIVERS", 1.0), ("FORESTS", 2.0)]
        for s, o in labels:
            if p >= o:
                pill(ui, s, FW / 2, 250 + 0, bg=(255, 255, 255), size=52, t=min(1, (p - o) / 0.3) if p < o + 1.0 else 1 - (p - o - 1.0) / 0.15)
    # ---- counters
    cit = 0
    if t >= T_C1 + 1.3:
        cit = 1
    if t >= T_C2 + 1.3:
        cit = 2
    show_pins = []
    if T_ZERO <= t < T_EMPTY:
        if t >= T_NAMES:
            cit = 2 + int(min(1, (t - T_NAMES) / 3.0) * 88)
        lab = "CITIZENS" if t < T_NAMES else "CITIZENS · EXAMPLE"
        stat_box(ui, lab, f"{cit:,}", FW / 2 - 205 if t < T_RULES else FW / 2, 1700, w=380 if t < T_NAMES else 520, t=min(1, (t - T_ZERO) / 0.3))
        if t < T_RULES:
            stat_box(ui, "HOUSES", "0", FW / 2 + 205, 1700, t=min(1, (t - T_ZERO - 0.4) / 0.3))
    if T_RULES <= t < T_C1 + 0.2:
        big_title(ui, "HOW IT WORKS", 230, 110, t=min(1, (t - T_RULES) / 0.3))
    # comments + flying pins
    def fly(k, i, j, t0, cy):
        x1, y1 = fc(*W.to_img(i, j, W.T["lev"][i, j]))
        p = (t - t0) / 0.8
        if p < 0:
            return
        if p < 1:
            q = ease(p)
            x = lerp(FW / 2 - 300, x1, q); y = lerp(cy, y1, q) - math.sin(q * 3.14) * 220
            pin(ui, x, y, KCOL[k], t=1, s=1.3 - 0.3 * q)
        else:
            pin(ui, x1, y1, KCOL[k], t=1, letter=None)
    ri, rj = W.T["caps"]["red"]; bi, bj = W.T["caps"]["blue"]
    if T_C1 <= t < T_EMPTY:
        if t < T_SW:
            comment(ui, "knight_mia", "Red", FW / 2, 300, dot=KCOL["red"], t=(t - T_C1) / 0.4)
        if T_C2 <= t < T_SW:
            comment(ui, "tom.builds", "Blue", FW / 2, 490, dot=KCOL["blue"], when="2 min", t=(t - T_C2) / 0.4)
        fly("red", ri + 2, rj + 1, T_C1 + 0.5, 300)
        fly("blue", bi + 1, bj + 2, T_C2 + 0.5, 490)
    if T_SW <= t < T_NAMES:
        comment(ui, "knight_mia", "Actually... Green", FW / 2, 300, dot=KCOL["green"], when="just now", t=(t - T_SW) / 0.35)
        stamp(ui, "NO SWITCHING · 1× ONLY", FW / 2, 560, t=(t - T_SW - 0.7) / 0.5, size=58)
    if T_NAMES <= t < T_EMPTY:
        for n, (k, i, j, o) in enumerate(PINS):
            t0 = T_NAMES + 0.2 + o * 3.0
            x, y = fc(*W.to_img(i, j, W.T["lev"][i, j]))
            pin(ui, x, y, KCOL[k], t=(t - t0) / 0.3, s=0.75)
        pill(ui, "EXAMPLE", FW / 2, 250, bg=(255, 255, 255), size=44, t=(t - T_NAMES) / 0.3)
        if t >= T_UPD:
            big_title(ui, "EVERY EPISODE:", 370, 80, t=(t - T_UPD) / 0.3)
            big_title(ui, "MAP UPDATE", 460, 96, t=(t - T_UPD - 0.2) / 0.3, color=(255, 214, 48))
    # ---- empty capital
    if T_EMPTY <= t < T_FF:
        x, y = fc(*W.cap_img("red"))
        pill(ui, "RED CAPITAL", FW / 2, 250, bg=KCOL["red"], fg=(255, 255, 255), size=52, t=(t - T_EMPTY - 0.6) / 0.3)
        b = abs(math.sin((t - T_EMPTY) * 4)) * 26
        if t > T_EMPTY + 1.0:
            big_title(ui, "?", y - 120 - b, 170, t=(t - T_EMPTY - 1.0) / 0.3)
        stat_box(ui, "BUILDINGS", "0", FW / 2, 1700, t=(t - T_EMPTY - 0.8) / 0.3, color=KCOL["red"])
    # ---- fast forward
    if T_FF <= t < T_MAYBE:
        pill(ui, ">> FAST FORWARD", FW / 2, 250, bg=(255, 255, 255), size=50, t=(t - T_FF) / 0.3)
        day = 1 + int(min(1, max(0, (t - T_FF - 0.5) / (T_MAYBE - T_FF - 0.8))) * 14)
        stat_box(ui, "DAY", str(day), FW / 2, 1700, t=(t - T_FF) / 0.3)
    # ---- maybe montage
    if T_MAYBE <= t < T_REW:
        pill(ui, "PREVIEW · MAYBE…", FW / 2, 250, bg=(255, 255, 255), size=48, t=(t - T_MAYBE) / 0.3)
        def link(a, b, col, t0, t1, lab, dash=True, coin=False):
            if not (t0 <= t < t1):
                return
            x0, y0 = fc(*W.cap_img(a)); x1, y1 = fc(*W.cap_img(b))
            p = ease_out((t - t0) / 0.5)
            xe, ye = lerp(x0, x1, p), lerp(y0, y1, p)
            n = 26
            for s in range(n):
                if s % 2 == 0 and s / n <= p:
                    xa, ya = lerp(x0, x1, s / n), lerp(y0, y1, s / n)
                    xb, yb = lerp(x0, x1, min(p, (s + 1) / n)), lerp(y0, y1, min(p, (s + 1) / n))
                    d.line([(xa, ya - 40), (xb, yb - 40)], fill=col + (255,), width=18)
            if coin:
                q = ((t - t0) * 0.6) % 1
                cx_, cy_ = lerp(x0, x1, q), lerp(y0, y1, q) - 40
                d.ellipse([cx_ - 22, cy_ - 22, cx_ + 22, cy_ + 22], fill=(246, 196, 40, 255), outline=(150, 100, 20, 255), width=4)
            pill(ui, lab, (x0 + x1) / 2, (y0 + y1) / 2 - 110, bg=col, fg=(255, 255, 255), size=46, t=(t - t0 - 0.2) / 0.3)
        link("red", "blue", (240, 180, 30), T_MAYBE + 0.7, T_TEAM, "TRADE", coin=True)
        link("blue", "green", (60, 180, 90), T_TEAM, T_WAR, "ALLIANCE")
        if T_WAR <= t < T_REW:
            x0, y0 = fc(*W.cap_img("yellow")); x1, y1 = fc(*W.cap_img("green"))
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - 40
            sw = 1 + 0.15 * math.sin((t - T_WAR) * 14)
            for ang in (45, -45):
                rad = math.radians(ang)
                dx, dy = math.cos(rad) * 140 * sw, math.sin(rad) * 140 * sw
                d.line([(mx - dx, my - dy), (mx + dx, my + dy)], fill=(236, 236, 246, 255), width=22)
                d.line([(mx - dx * 0.55 - dy * 0.3, my - dy * 0.55 + dx * 0.3), (mx - dx * 0.55 + dy * 0.3, my - dy * 0.55 - dx * 0.3)], fill=(120, 80, 40, 255), width=14)
            if t < T_DEC:
                stamp(ui, "WAR", FW / 2, 450, t=(t - T_WAR) / 0.4, size=100)
            if t >= T_SWAL:
                p = ease((t - T_SWAL) / 1.6)
                gx, gy = fc(*KC["green"])
                rr = p * 330
                ov = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
                od = ImageDraw.Draw(ov)
                od.ellipse([gx - rr, gy - rr * 0.55, gx + rr, gy + rr * 0.55], fill=KCOL["yellow"] + (120,))
                ui.alpha_composite(ov)
        if t >= T_DEC:
            big_title(ui, "?", 860, 380, t=(t - T_DEC) / 0.4)
            big_title(ui, "YOU DECIDE", 1180, 130, t=(t - T_DEC - 1.2) / 0.3, color=(255, 214, 48))
    if T_REW <= t < T_NEXT:
        pill(ui, "<< BACK TO DAY 0", FW / 2, 250, bg=(255, 255, 255), size=50, t=(t - T_REW) / 0.3)
        day = max(0, 15 - int((t - T_REW) / 0.6 * 15))
        stat_box(ui, "DAY", str(day), FW / 2, 1700, t=1)
    # ---- next episode card
    if T_NEXT <= t < T_CTA:
        ov = Image.new("RGBA", (FW, FH), (14, 28, 52, int(150 * min(1, (t - T_NEXT) / 0.3))))
        ui.alpha_composite(ov)
        d = ImageDraw.Draw(ui)
        pill(ui, "NEXT: EPISODE 2", FW / 2, 300, size=52, t=(t - T_NEXT) / 0.3)
        if t < T_MORE:
            big_title(ui, "FIRST BUILDING VOTE", 440, 92, t=(t - T_NEXT - 0.2) / 0.3)
            for n in range(6):
                tt = ease_out((t - T_NEXT - 0.5 - n * 0.15) / 0.3)
                if tt <= 0:
                    continue
                cx_ = FW / 2 + ((n % 3) - 1) * 290; cy_ = 700 + (n // 3) * 290
                s = 120 * back_out(min(1, tt))
                d.rounded_rectangle([cx_ - s, cy_ - s, cx_ + s, cy_ + s], 34, fill=(255, 255, 255, 235), outline=(30, 30, 40, 255), width=6)
                d.text((cx_, cy_ + 6), "?", font=font(int(150 * min(1, tt))), fill=(60, 80, 120, 255), anchor="mm")
        else:
            big_title(ui, "CITIZENS RANKING", 440, 92, t=(t - T_MORE) / 0.3)
            for n, k in enumerate(W.KORDER):
                tt = ease_out((t - T_MORE - 0.2 - n * 0.12) / 0.3)
                y = 620 + n * 150
                d.rounded_rectangle([140, y - 55, 140 + 800 * tt, y + 55], 30, fill=KCOL[k] + (255,), outline=(255, 255, 255, 255), width=5)
                if tt > 0.5:
                    d.text((190, y + 2), f"{n+1}. {k.upper()}", font=font(56), fill=(255, 255, 255, 255), anchor="lm", stroke_width=4, stroke_fill=(30, 30, 40))
                    d.text((900, y + 2), "0", font=font(64), fill=(255, 255, 255, 255), anchor="rm", stroke_width=4, stroke_fill=(30, 30, 40))
    # ---- CTA
    if t >= T_CTA:
        big_title(ui, "WHICH COLOR RULES?", 230, 100, t=(t - T_CTA) / 0.3)
        for k in W.KORDER:
            x, y = fc(*W.cap_img(k))
            pul = 1 + 0.12 * math.sin(t * 7 + W.KORDER.index(k))
            pin(ui, x, y, KCOL[k], t=(t - T_CTA - 0.2) / 0.3, s=1.4 * pul)
        for n, k in enumerate(W.KORDER):
            cx_ = FW / 2 + (-1 if n % 2 == 0 else 1) * 230
            cy_ = 1660 + (n // 2) * 130
            pill(ui, k.upper(), cx_, cy_, bg=KCOL[k], fg=(255, 255, 255), size=54, pad=80, t=(t - T_CTA - 1.0 - n * 0.15) / 0.3)
    # subtitles: during CTA buttons move subs up
    sy = 1440
    if t >= T_CTA + 1.0:
        sy = 1430
    if T_NEXT <= t < T_CTA:
        sy = 1460
    subtitle(ui, CH, t, y=sy)
    base.alpha_composite(ui)
    return base.convert("RGB")
