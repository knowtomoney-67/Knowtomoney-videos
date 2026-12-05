"""Isometric voxel-style football stadium for FootballFacts67 (same look family as the medieval island)."""
import numpy as np
from PIL import Image, ImageDraw

K = 26            # px per metre along the iso axes
L, Wd = 105, 68   # pitch size (m)
M = 14            # run-off around pitch (m)
ST = 22           # stand depth (m)
OX, OY = 0, 0
rng = np.random.default_rng(11)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def iso(u, v, z=0):
    """u along pitch length, v along width (metres, 0,0 = corner), z height (m)."""
    return ((u - v) * K + OX, (u + v) * K * 0.5 - z * K * 0.9 + OY)


_EXT = (-M - ST, L + M + ST, -M - ST, Wd + M + ST)


def _bounds():
    us = (_EXT[0], _EXT[1]); vs = (_EXT[2], _EXT[3])
    pts = [iso(u, v, z) for u in us for v in vs for z in (0, 14)]
    return min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)


_bx0, _bx1, _by0, _by1 = _bounds()
PADX, PADY = 1400, 1800
OX = -_bx0 + PADX
OY = -_by0 + PADY
SIZE = (int(_bx1 - _bx0 + 2 * PADX), int(_by1 - _by0 + 2 * PADY))


def quad(d, u0, v0, u1, v1, z, fill):
    d.polygon([iso(u0, v0, z), iso(u1, v0, z), iso(u1, v1, z), iso(u0, v1, z)], fill=fill)


def block(d, u0, v0, u1, v1, z0, z1, top):
    # visible faces for this projection: +u side (right) and +v side (left)
    d.polygon([iso(u1, v0, z0), iso(u1, v1, z0), iso(u1, v1, z1), iso(u1, v0, z1)], fill=shade(top, 0.66))
    d.polygon([iso(u0, v1, z0), iso(u1, v1, z0), iso(u1, v1, z1), iso(u0, v1, z1)], fill=shade(top, 0.82))
    quad(d, u0, v0, u1, v1, z1, top)


def line(d, pts, w=7):
    d.line([iso(*p) for p in pts], fill=(250, 250, 250), width=w)


def ellipse_pts(cu, cv, r, a0=0, a1=360, n=60):
    a = np.radians(np.linspace(a0, a1, n))
    return [(cu + r * np.cos(x), cv + r * np.sin(x)) for x in a]


def goal(d, u, side):
    """side=-1 goal at u=0 (net extends to negative u), +1 at u=L."""
    v0, v1 = Wd / 2 - 3.66, Wd / 2 + 3.66
    dep = 2.0 * side
    post = (250, 250, 250)
    net = (225, 230, 236)
    # net back + sides (light)
    ub = u + dep
    d.polygon([iso(ub, v0, 0), iso(ub, v1, 0), iso(ub, v1, 2.44), iso(ub, v0, 2.44)], fill=net + (0,), outline=net)
    for k in range(9):
        vv = v0 + (v1 - v0) * k / 8
        d.line([iso(ub, vv, 0), iso(ub, vv, 2.44)], fill=net, width=2)
    for k in range(5):
        zz = 2.44 * k / 4
        d.line([iso(ub, v0, zz), iso(ub, v1, zz)], fill=net, width=2)
    for vv in (v0, v1):
        d.line([iso(u, vv, 2.44), iso(ub, vv, 2.44)], fill=net, width=3)
        d.line([iso(ub, vv, 0), iso(ub, vv, 2.44)], fill=net, width=3)
    # frame
    d.line([iso(u, v0, 0), iso(u, v0, 2.44)], fill=post, width=12)
    d.line([iso(u, v1, 0), iso(u, v1, 2.44)], fill=post, width=12)
    d.line([iso(u, v0, 2.44), iso(u, v1, 2.44)], fill=post, width=12)


CROWD = [(232, 72, 64), (60, 124, 232), (255, 214, 48), (250, 250, 250), (60, 176, 84), (240, 140, 50)]


def stands(d):
    """Tiered stands on all four sides; drawn back-to-front."""
    tiers = 6
    tier_d = ST / tiers
    seat = (70, 82, 104)

    def tier_rows(side):
        for k in range(tiers):
            z0, z1 = k * 1.6, (k + 1) * 1.6
            a = M + k * tier_d
            if side == "top":      # v < 0 side (far)
                yield (-M - ST, -a - tier_d, L + M + ST, -a, 0, z1)
            elif side == "left":   # u < 0 side (far)
                yield (-a - tier_d, -M, -a, Wd + M, 0, z1)
            elif side == "right":  # u > L (near)
                yield (L + a, -M, L + a + tier_d, Wd + M, 0, z1)
            else:                  # v > Wd (near)
                yield (-M - ST, Wd + a, L + M + ST, Wd + a + tier_d, 0, z1)

    def crowd_on(u0, v0, u1, v1, z):
        nu = max(1, int((u1 - u0) / 1.4)); nv = max(1, int((v1 - v0) / 1.4))
        for i in range(nu):
            for j in range(nv):
                if rng.random() < 0.82:
                    c = CROWD[rng.integers(len(CROWD))]
                    x, y = iso(u0 + (i + 0.5) * (u1 - u0) / nu, v0 + (j + 0.5) * (v1 - v0) / nv, z)
                    d.rectangle([x - 7, y - 16, x + 7, y], fill=c)
                    d.rectangle([x - 5, y - 24, x + 5, y - 16], fill=(240, 200, 170))

    # far sides first (top, left) from outer tier inwards
    for side in ("top", "left"):
        for (u0, v0, u1, v1, z0, z1) in reversed(list(tier_rows(side))):
            block(d, u0, v0, u1, v1, 0, z1, seat)
            crowd_on(u0, v0, u1, v1, z1)
    return tier_rows


def render():
    im = Image.new("RGB", SIZE, (34, 44, 66))
    d = ImageDraw.Draw(im, "RGBA")
    # ground
    quad(d, _EXT[0] - 40, _EXT[2] - 40, _EXT[1] + 40, _EXT[3] + 40, 0, (40, 52, 76))
    tier_rows = stands(d)
    # run-off grass
    quad(d, -M, -M, L + M, Wd + M, 0, (64, 150, 72))
    # stripes
    n = 14
    for k in range(n):
        u0 = -M + (L + 2 * M) * k / n; u1 = -M + (L + 2 * M) * (k + 1) / n
        quad(d, u0, -M, u1, Wd + M, 0, (88, 182, 86) if k % 2 == 0 else (76, 166, 76))
    # lines
    line(d, [(0, 0), (L, 0), (L, Wd), (0, Wd), (0, 0)])
    line(d, [(L / 2, 0), (L / 2, Wd)])
    line(d, ellipse_pts(L / 2, Wd / 2, 9.15) + [ellipse_pts(L / 2, Wd / 2, 9.15)[0]])
    for u, s in ((0, 1), (L, -1)):
        line(d, [(u, Wd / 2 - 20.16), (u + s * 16.5, Wd / 2 - 20.16), (u + s * 16.5, Wd / 2 + 20.16), (u, Wd / 2 + 20.16)])
        line(d, [(u, Wd / 2 - 9.16), (u + s * 5.5, Wd / 2 - 9.16), (u + s * 5.5, Wd / 2 + 9.16), (u, Wd / 2 + 9.16)])
        x, y = iso(u + s * 11, Wd / 2)
        d.ellipse([x - 8, y - 5, x + 8, y + 5], fill=(250, 250, 250))
    x, y = iso(L / 2, Wd / 2)
    d.ellipse([x - 9, y - 6, x + 9, y + 6], fill=(250, 250, 250))
    # ad boards
    for (u0, v0, u1, v1) in ((-4, -4, L + 4, -3.4), (-4, -4, -3.4, Wd + 4)):
        block(d, u0, v0, u1, v1, 0, 1.0, (40, 110, 220))
    goal(d, 0, -1)
    goal(d, L, 1)
    # near stands (right, bottom) — keep them low so they frame the pitch
    for side in ("right", "bottom"):
        for (u0, v0, u1, v1, z0, z1) in list(tier_rows(side))[:3]:
            block(d, u0, v0, u1, v1, 0, z1 * 0.6, (70, 82, 104))
    # floodlights
    for (u, v) in ((-M - ST + 2, -M - ST + 2), (L + M + 6, -M - ST + 2), (-M - ST + 2, Wd + M + 6)):
        x0, y0 = iso(u, v, 0); x1, y1 = iso(u, v, 26)
        d.line([(x0, y0), (x1, y1)], fill=(180, 186, 196), width=14)
        d.rectangle([x1 - 60, y1 - 46, x1 + 60, y1], fill=(220, 224, 232))
        for k in range(4):
            d.ellipse([x1 - 50 + k * 26, y1 - 38, x1 - 30 + k * 26, y1 - 18], fill=(255, 250, 200))
    return im


SPOTS = {
    "center": (L / 2, Wd / 2),
    "goal_l": (6, Wd / 2),
    "goal_r": (L - 6, Wd / 2),
    "box_l": (16, Wd / 2 - 10),
    "box_r": (L - 16, Wd / 2 + 8),
    "corner": (L - 2, Wd - 2),
    "stands": (L / 2, -M - 6),
    "wing": (L * 0.3, Wd - 4),
}


def cap_img(k):
    u, v = SPOTS[k]
    return iso(u, v)


def island_center():
    return iso(L / 2, Wd / 2)


if __name__ == "__main__":
    import os, time
    t = time.time(); m = render(); print(time.time() - t, m.size)
    m.resize((m.width // 4, m.height // 4)).save(os.path.expanduser("~/kv/test_stadium.png"))
