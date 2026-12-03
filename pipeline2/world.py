import os
"""Isometric voxel island renderer for the Four Kingdoms account."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TW, TH, ZS = 48, 24, 11          # tile width, tile height, px per height level
N = 84                            # grid size
PAD = 900                         # water padding around map
PADY = 2000
WATER_DEEP = (96, 186, 232)
WATER_SHALLOW = (138, 214, 240)
KINGDOMS = {
    "red":    {"grass": (226, 156, 138), "roof": (214, 64, 58),  "ui": (232, 72, 64)},
    "blue":   {"grass": (150, 186, 226), "roof": (52, 110, 214), "ui": (60, 124, 232)},
    "yellow": {"grass": (232, 208, 118), "roof": (236, 176, 30), "ui": (246, 190, 40)},
    "green":  {"grass": (146, 206, 110), "roof": (46, 156, 72),  "ui": (60, 176, 84)},
}
KORDER = ["red", "blue", "yellow", "green"]
rng = np.random.default_rng(7)


def noise(n, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((cells, cells)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
    return np.asarray(im).astype(np.float32) / 255.0


def build_terrain():
    i, j = np.mgrid[0:N, 0:N].astype(np.float32)
    c = (N - 1) / 2
    u = (i + j) / 2 - c          # screen vertical axis
    v = (i - j) / 2              # screen horizontal axis
    n1 = noise(N, 9, 1); n2 = noise(N, 18, 2); n3 = noise(N, 30, 3)
    d = np.sqrt((u / 38.0) ** 2 + (v / 20.0) ** 2) + (n1 - 0.5) * 0.35 + (n2 - 0.5) * 0.12
    land = d < 1.0
    # height: higher inland, ridge along the kingdom borders (u≈0 or v≈0)
    inland = np.clip(1.0 - d, 0, 1)
    ridge = np.exp(-(u / 4.5) ** 2) * 0.55 + np.exp(-(v / 3.5) ** 2) * 0.45
    ridge = np.exp(-(u / 3.0) ** 2) * np.exp(-(v / 9.0) ** 2) + np.exp(-(v / 2.5) ** 2) * np.exp(-(u / 14.0) ** 2) * 0.8
    hh = 2 + np.clip(inland * 4, 0, 1) * (n2 * 2.2 + n3 * 0.8) + ridge * 5.5 * (0.6 + n1 * 0.6)
    lev = np.where(land, np.clip(np.round(hh), 2, 9), 0).astype(int)
    lev = np.where(land & (d > 0.88), 1, lev)
    # kingdoms: quadrants with wobbly borders
    wu = u + (noise(N, 7, 11) - 0.5) * 9
    wv = v + (noise(N, 7, 12) - 0.5) * 7
    kid = np.where(wu < 0, np.where(wv < 0, 0, 1), np.where(wv < 0, 2, 3))
    kid = np.where(land, kid, -1)
    forest = (noise(N, 14, 21) > 0.56) & land & (lev >= 2) & (lev <= 5)
    # rivers: walk downhill from 4 high points
    river = np.zeros_like(land)
    for (si, sj) in [(N // 2 - 6, N // 2 - 2), (N // 2 + 3, N // 2 + 6), (N // 2 + 6, N // 2 - 5), (N // 2 - 3, N // 2 + 3)]:
        a, b = si, sj
        for _ in range(80):
            if not land[a, b]:
                break
            river[a, b] = True
            best = None
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                na, nb = a + da, b + db
                if 0 <= na < N and 0 <= nb < N and not river[na, nb]:
                    score = lev[na, nb] + rng.random() * 0.9 + (0 if not land[na, nb] else 0)
                    if best is None or score < best[0]:
                        best = (score, na, nb)
            if best is None:
                break
            _, a, b = best
    forest &= ~river
    # distance-to-land for water shading
    dist = np.full((N, N), 99.0)
    li, lj = np.nonzero(land)
    P = np.pad(land, 5)
    for di in range(-4, 5):
        for dj in range(-4, 5):
            dd = np.hypot(di, dj)
            sh = P[5 + di:5 + di + N, 5 + dj:5 + dj + N]
            dist = np.where(sh, np.minimum(dist, dd), dist)
    # capitals: a flat-ish spot inside each kingdom
    caps = {}
    for k, (cu, cv) in enumerate([(-17, -8), (-17, 8), (16, -8), (16, 8)]):
        ci = int(round(c + cu + cv)); cj = int(round(c + cu - cv))
        caps[KORDER[k]] = (ci, cj)
    return dict(lev=lev, land=land, kid=kid, forest=forest, river=river, dist=dist, caps=caps, u=u, v=v)


T = build_terrain()
IMG_W = N * TW + 2 * PAD
IMG_H = N * TH + 2 * PADY


def to_img(i, j, z=0):
    x = PAD + (i - j) * TW / 2 + N * TW / 2
    y = PADY + (i + j) * TH / 2 - z * ZS
    return x, y


def shade(c, f):
    return tuple(int(max(0, min(255, v * f))) for v in c)


def mix(a, b, t):
    return tuple(int(a[k] * (1 - t) + b[k] * t) for k in range(3))


def draw_box(d, i, j, z0, z1, top, left=None, right=None, outline=None):
    x, y = to_img(i, j, 0)
    hw, hh = TW / 2, TH / 2
    t = y - z1 * ZS
    b = y - z0 * ZS
    topp = [(x, t - hh), (x + hw, t), (x, t + hh), (x - hw, t)]
    if z1 > z0:
        d.polygon([(x - hw, t), (x, t + hh), (x, b + hh), (x - hw, b)], fill=left or shade(top, 0.8))
        d.polygon([(x, t + hh), (x + hw, t), (x + hw, b), (x, b + hh)], fill=right or shade(top, 0.64))
    d.polygon(topp, fill=top, outline=outline)
    return x, t


def draw_tree(d, x, y, s=1.0, col=(58, 150, 70)):
    d.rectangle([x - 2 * s, y - 10 * s, x + 2 * s, y + 2 * s], fill=(120, 82, 50))
    d.polygon([(x, y - 34 * s), (x + 11 * s, y - 8 * s), (x - 11 * s, y - 8 * s)], fill=col)
    d.polygon([(x, y - 34 * s), (x + 11 * s, y - 8 * s), (x, y - 6 * s)], fill=shade(col, 0.78))


def draw_house(d, x, y, roof, s=1.0):
    w, h = 10 * s, 12 * s
    wall = (246, 236, 214)
    d.polygon([(x - w, y - h * 0.4), (x, y), (x, y - h), (x - w, y - h * 1.4)], fill=wall)
    d.polygon([(x, y), (x + w, y - h * 0.4), (x + w, y - h * 1.4), (x, y - h)], fill=shade(wall, 0.8))
    d.polygon([(x - w - 2, y - h * 1.4), (x, y - h), (x, y - h - 12 * s), (x - w * 0.5, y - h * 1.9 - 6 * s)], fill=roof)
    d.polygon([(x, y - h), (x + w + 2, y - h * 1.4), (x + w * 0.5, y - h * 1.9 - 6 * s), (x, y - h - 12 * s)], fill=shade(roof, 0.75))


def draw_castle(d, x, y, roof, s=1.0):
    stone = (214, 210, 204)
    for dx, tall in ((-16, 30), (16, 30), (0, 46)):
        cx = x + dx * s
        w = 9 * s
        top = y - tall * s
        d.polygon([(cx - w, y - 4 * s), (cx, y), (cx, top + 4 * s), (cx - w, top)], fill=stone)
        d.polygon([(cx, y), (cx + w, y - 4 * s), (cx + w, top), (cx, top + 4 * s)], fill=shade(stone, 0.78))
        d.polygon([(cx - w - 2, top), (cx + w + 2, top), (cx, top - 18 * s)], fill=roof)
        d.polygon([(cx, top + 2), (cx + w + 2, top), (cx, top - 18 * s)], fill=shade(roof, 0.75))
    d.rectangle([x - 4 * s, y - 16 * s, x + 4 * s, y - 2 * s], fill=(90, 62, 40))


def render_map(grey=False, trees=True, stage=0, roads=False, flags=False):
    """stage: 0 empty, 1 a few houses, 2 villages, 3 towns + castles."""
    im = Image.new("RGB", (IMG_W, IMG_H), WATER_DEEP)
    d = ImageDraw.Draw(im)
    lev, land, kid, forest, river, dist = T["lev"], T["land"], T["kid"], T["forest"], T["river"], T["dist"]
    caps = T["caps"]
    # village sites
    sites = {}
    r = np.random.default_rng(5)
    for k, (ci, cj) in caps.items():
        lst = []
        for rad in range(0, 9):
            for _ in range(3 + rad):
                a = r.random() * 6.283
                ii, jj = int(round(ci + np.cos(a) * rad)), int(round(cj + np.sin(a) * rad))
                if 0 <= ii < N and 0 <= jj < N and land[ii, jj] and not river[ii, jj] and KORDER[kid[ii, jj]] == k:
                    lst.append((rad, ii, jj))
        sites[k] = lst
    houses = {}
    lim = {0: -1, 1: 2, 2: 4, 3: 7}[stage]
    for k, lst in sites.items():
        for rad, ii, jj in lst:
            if 0 < rad <= lim:
                houses[(ii, jj)] = k
    road = np.zeros((N, N), bool)
    if roads:
        cl = list(caps.values())
        for a, b in [(0, 1), (0, 2), (1, 3), (2, 3)]:
            (i0, j0), (i1, j1) = cl[a], cl[b]
            for t in np.linspace(0, 1, 120):
                road[int(round(i0 + (i1 - i0) * t)), int(round(j0 + (j1 - j0) * t))] = True
    grey_c = (176, 176, 172)
    for s in range(2 * N - 1):
        for i in range(max(0, s - N + 1), min(N, s + 1)):
            j = s - i
            L = lev[i, j]
            if not land[i, j]:
                if dist[i, j] < 5:
                    col = mix(WATER_SHALLOW, WATER_DEEP, min(1, (dist[i, j] - 1) / 4))
                    draw_box(d, i, j, 0, 0, col)
                continue
            k = KORDER[kid[i, j]]
            if grey:
                top = shade(grey_c, 0.9 + 0.03 * L)
                if L >= 6:
                    top = shade((150, 148, 146), 0.95 + 0.02 * L)
            else:
                if L == 1:
                    top = (236, 222, 170)
                elif L >= 9:
                    top = (244, 246, 250)
                elif L >= 6:
                    top = mix(KINGDOMS[k]["grass"], (150, 146, 140), 0.65)
                else:
                    top = shade(KINGDOMS[k]["grass"], 0.96 + 0.025 * L)
                if river[i, j]:
                    top = (120, 200, 238)
                if road[i, j] and not river[i, j]:
                    top = (214, 190, 150)
            # kingdom border outline
            border = False
            if not grey:
                for di, dj in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    ni, nj = i + di, j + dj
                    if 0 <= ni < N and 0 <= nj < N and kid[ni, nj] >= 0 and kid[ni, nj] != kid[i, j]:
                        border = True
            x, t = draw_box(d, i, j, 0, L, top, outline=shade(top, 0.78) if border else None)
            if border:
                d.ellipse([x - 3, t - 3, x + 3, t + 3], fill=(255, 255, 255))
            if not grey and trees and forest[i, j] and (i, j) not in houses:
                draw_tree(d, x - 7, t + 2, 0.8, (52, 142, 66))
                draw_tree(d, x + 6, t - 1, 0.7, (68, 160, 80))
            if (i, j) in houses and not grey:
                draw_house(d, x, t + 6, KINGDOMS[houses[(i, j)]]["roof"], 1.0)
            if stage >= 3 and not grey and any((i, j) == caps[kk] for kk in caps):
                draw_castle(d, x, t + 8, KINGDOMS[k]["roof"], 1.3)
    return im


def cap_img(k):
    i, j = T["caps"][k]
    return to_img(i, j, T["lev"][i, j])


def island_center():
    c = (N - 1) / 2
    return to_img(c, c, 3)


if __name__ == "__main__":
    import time
    t = time.time()
    m = render_map(stage=3, roads=True)
    print("render", time.time() - t, m.size)
    cx, cy = island_center()
    m.crop((int(cx - 1500), int(cy - 1150), int(cx + 1500), int(cy + 1150))).resize((1500, 1150)).save(os.path.expanduser("~/kv/test_map.png"))
    g = render_map(grey=True)
    g.crop((int(cx - 1500), int(cy - 1150), int(cx + 1500), int(cy + 1150))).resize((1500, 1150)).save(os.path.expanduser("~/kv/test_grey.png"))
