"""Knowtomoney 'Geldinsel': isometric voxel island with town buildings (reuses world.py terrain)."""
import numpy as np
from PIL import Image, ImageDraw
import world as W

Y = (250, 204, 21); R = (239, 68, 68); G = (34, 197, 94)
GRASS = (132, 204, 104)
# fixed places on the island (grid coordinates)
c = (W.N - 1) / 2
PLACES = {
    "bank":     (int(c - 6), int(c - 10)),
    "home_max": (int(c + 10), int(c - 6)),
    "home_tim": (int(c - 12), int(c + 6)),
    "shop":     (int(c + 4), int(c + 10)),
    "office":   (int(c - 2), int(c + 1)),
}


def flat_level(i, j):
    return max(2, min(4, int(W.T["lev"][i, j])))


def draw_bank(d, x, y, s=1.0):
    stone = (236, 232, 222)
    w, h = 60 * s, 70 * s
    d.polygon([(x - w, y - 18 * s), (x, y), (x, y - h), (x - w, y - h - 18 * s)], fill=stone)
    d.polygon([(x, y), (x + w, y - 18 * s), (x + w, y - h - 18 * s), (x, y - h)], fill=W.shade(stone, 0.8))
    for k in range(4):  # columns
        cx = x - w + 12 * s + k * 14 * s
        d.rectangle([cx, y - h - 6 * s + k * 4 * s, cx + 6 * s, y - 14 * s + k * 4 * s], fill=W.shade(stone, 0.9))
    top = y - h
    d.polygon([(x - w - 6, top - 18 * s), (x, top + 4), (x + w + 6, top - 18 * s), (x, top - 60 * s)], fill=(200, 196, 186))
    d.polygon([(x, top + 4), (x + w + 6, top - 18 * s), (x, top - 60 * s)], fill=(170, 166, 158))
    d.ellipse([x - 22 * s, top - 92 * s, x + 22 * s, top - 48 * s], fill=Y, outline=(150, 110, 10), width=3)
    d.text((x, top - 70 * s), "€", fill=(120, 84, 0), anchor="mm")


def draw_tower(d, x, y, s=1.0):
    glass = (150, 196, 236)
    w, h = 34 * s, 150 * s
    d.polygon([(x - w, y - 10 * s), (x, y), (x, y - h), (x - w, y - h - 10 * s)], fill=glass)
    d.polygon([(x, y), (x + w, y - 10 * s), (x + w, y - h - 10 * s), (x, y - h)], fill=W.shade(glass, 0.78))
    for k in range(9):
        yy = y - 14 * s - k * 15 * s
        d.line([(x - w + 4, yy - 9 * s), (x - 3, yy)], fill=(230, 244, 255), width=2)
        d.line([(x + 3, yy), (x + w - 4, yy - 9 * s)], fill=(200, 222, 240), width=2)
    d.polygon([(x - w, y - h - 10 * s), (x, y - h), (x + w, y - h - 10 * s), (x, y - h - 20 * s)], fill=(210, 230, 248))


def draw_shop(d, x, y, s=1.0):
    W.draw_house(d, x, y, R, 1.6 * s)
    d.rectangle([x - 18 * s, y - 30 * s, x - 2 * s, y - 22 * s], fill=(255, 255, 255))


def render_town(grade="none"):
    im = Image.new("RGB", (W.IMG_W, W.IMG_H), W.WATER_DEEP)
    d = ImageDraw.Draw(im)
    T = W.T
    lev, land, forest, river, dist = T["lev"], T["land"], T["forest"], T["river"], T["dist"]
    # flatten town area so buildings sit nicely
    town = {}
    for k, (pi, pj) in PLACES.items():
        town[(pi, pj)] = k
    road = np.zeros((W.N, W.N), bool)
    pl = list(PLACES.values())
    hub = PLACES["office"]
    for p in pl:
        for t in np.linspace(0, 1, 80):
            road[int(round(hub[0] + (p[0] - hub[0]) * t)), int(round(hub[1] + (p[1] - hub[1]) * t))] = True
    r = np.random.default_rng(11)
    houses = {}
    for (pi, pj) in pl:
        for _ in range(10):
            a = r.random() * 6.283; rad = 2 + r.random() * 4
            ii, jj = int(round(pi + np.cos(a) * rad)), int(round(pj + np.sin(a) * rad))
            if land[ii, jj] and not river[ii, jj] and not road[ii, jj] and (ii, jj) not in town:
                houses[(ii, jj)] = [(70, 120, 210), (220, 90, 70), (240, 170, 40), (60, 160, 90)][int(r.random() * 4)]
    near = lambda i, j: min(abs(i - p[0]) + abs(j - p[1]) for p in pl) < 9
    for s in range(2 * W.N - 1):
        for i in range(max(0, s - W.N + 1), min(W.N, s + 1)):
            j = s - i
            L = lev[i, j]
            if not land[i, j]:
                if dist[i, j] < 5:
                    W.draw_box(d, i, j, 0, 0, W.mix(W.WATER_SHALLOW, W.WATER_DEEP, min(1, (dist[i, j] - 1) / 4)))
                continue
            if near(i, j) and L > 1:
                L = flat_level(i, j)
            if L == 1:
                top = (236, 222, 170)
            elif L >= 9:
                top = (244, 246, 250)
            elif L >= 6:
                top = (160, 158, 150)
            else:
                top = W.shade(GRASS, 0.95 + 0.025 * L)
            if river[i, j]:
                top = (120, 200, 238)
            if road[i, j] and not river[i, j]:
                top = (196, 196, 204)
            x, t = W.draw_box(d, i, j, 0, L, top)
            if (i, j) in town:
                k = town[(i, j)]
                if k == "bank": draw_bank(d, x, t + 8, 1.4)
                elif k == "office": draw_tower(d, x, t + 8, 1.3)
                elif k == "shop": draw_shop(d, x, t + 8)
                elif k == "home_max": W.draw_house(d, x, t + 8, (249, 115, 22), 2.0)
                elif k == "home_tim": W.draw_house(d, x, t + 8, (59, 130, 246), 2.0)
            elif (i, j) in houses:
                W.draw_house(d, x, t + 6, houses[(i, j)], 1.0)
            elif forest[i, j] and not road[i, j] and not near(i, j):
                W.draw_tree(d, x - 7, t + 2, 0.8, (52, 142, 66))
                W.draw_tree(d, x + 6, t - 1, 0.7, (68, 160, 80))
    if grade == "cold":
        im = Image.blend(im, Image.new("RGB", im.size, (70, 110, 170)), 0.18)
    elif grade == "night":
        im = Image.blend(im, Image.new("RGB", im.size, (16, 22, 64)), 0.55)
    elif grade == "gold":
        im = Image.blend(im, Image.new("RGB", im.size, (255, 196, 90)), 0.14)
    return im


def place_img(k):
    i, j = PLACES[k]
    return W.to_img(i, j, flat_level(i, j))
