import json, sys, math
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene_base.py")).read())
WORK = os.environ.get("WORK", os.getcwd())

S = json.load(open(os.path.join(WORK, "script.json")))
TM = json.load(open(os.path.join(WORK, "timing.json")))
VOICE_END = TM["voice_end"]
END = max(61.5, VOICE_END + 3.2)
starts = [0.0] + [l["start"] for l in TM["lines"][1:]]
ends = starts[1:] + [VOICE_END + 0.25]
shots = [(starts[i], ends[i], S[i]) for i in range(len(S))]
shots.append((VOICE_END + 0.25, END, dict(S[-1], cam="tim_front2")))
sc.frame_start, sc.frame_end = 0, F(END) - 1
json.dump({"shots": [(a, b) for a, b, _ in shots], "end": END}, open(os.path.join(WORK, "shots.json"), "w"))

# ---------------- props ----------------
GOLD = (1.0, 0.78, 0.15)
HIDE = 9.0
def vis(o, f, on, base_loc=None, base_scale=None):
    """visibility via scale (0 = hidden). key at f-1 previous and f new handled by caller."""
    key(o, 'scale', f, base_scale if on else (0, 0, 0))

coins = []
for i, cx in enumerate([-1.75, -1.75, -1.75, 1.75, 1.75, 1.75]):
    c = mesh_prim('cylinder', 'coin', (cx, -0.3, HIDE), (0.22, 0.22, 0.04), GOLD, vertices=24)
    coins.append((c, i % 3, cx))
safe = mesh_prim('cube', 'safe', (-2.05, 0.2, 0.42), (0.4, 0.38, 0.42), (0.28, 0.3, 0.34))
mesh_prim('cylinder', 'dial', (-2.05, -0.19, 0.5), (0.12, 0.12, 0.02), (0.75, 0.75, 0.78), rotation=(math.pi / 2, 0, 0))
boxes = []
BOXC = [(0.9, 0.25, 0.4), (0.3, 0.55, 0.95), (0.95, 0.85, 0.2), (0.6, 0.35, 0.9), (0.25, 0.8, 0.6), (0.95, 0.5, 0.6)]
for i, (bx, by, bs) in enumerate([(1.9, -0.45, .28), (2.5, 0.2, .3), (0.45, -0.65, .22), (2.0, 0.55, .26), (2.8, -0.45, .2), (0.6, 0.5, .24)]):
    b = mesh_prim('cube', 'box', (bx, by, bs), (bs, bs, bs), BOXC[i]); b.rotation_euler = (0, 0, 0.3 * i)
    boxes.append((b, (bs, bs, bs)))
# dispo sign (text + panel, moved together)
bpy.ops.object.text_add(location=(1.1, -0.21, HIDE), rotation=(math.pi / 2, 0, 0))
dt = bpy.context.object; dt.data.body = "DISPO -2.000 €"; dt.data.align_x = 'CENTER'; dt.data.align_y = 'CENTER'
dt.data.size = 0.26; dt.data.extrude = 0.02; dt.color = (1, 1, 1, 1)
dsign = mesh_prim('cube', 'dsign', (1.1, -0.15, HIDE), (1.25, 0.03, 0.3), (0.85, 0.12, 0.15))
SIGN_Z = 3.0

def make_car(name, x, col):
    car = empty(name, (x, 1.4, 0))
    cb = mesh_prim('cube', 'carbody', (0, 0, 0), (1.1, 0.55, 0.25), col, car); cb.location = (0, 0, 0.45)
    cc = mesh_prim('cube', 'carcab', (0, 0, 0), (0.6, 0.5, 0.2), (0.7, 0.85, 0.95), car); cc.location = (-0.1, 0, 0.85)
    for wx in (-0.7, 0.7):
        for wy in (-0.55, 0.55):
            w = mesh_prim('cylinder', 'wheel', (0, 0, 0), (0.24, 0.24, 0.1), (0.08, 0.08, 0.09), car, rotation=(math.pi / 2, 0, 0))
            w.location = (wx, wy, 0.24)
    smoke = []
    for k in range(4):
        s = mesh_prim('uv_sphere', 'smoke', (0, 0, 0), (1, 1, 1), (0.55, 0.57, 0.6), car); smooth(s)
        s.location = (0.7, -0.1, 0.8); s.scale = (0, 0, 0); smoke.append(s)
    return car, smoke

carT, smokeT = make_car('carT', -2.6, (0.15, 0.55, 0.95))
carM, smokeM = make_car('carM', 2.6, (0.85, 0.2, 0.25))
stack = []
for i in range(7):
    s = mesh_prim('cylinder', 'stack', (-1.62, -0.6, 0.05 + i * 0.1), (0.24, 0.24, 0.05), GOLD, vertices=24)
    stack.append(s)
STACK_S = (0.24, 0.24, 0.05)

# ---------------- camera ----------------
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 30
tgt = empty('target')
con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
CAMS = {
    "wide": ((0, -6.6, 2.0), (0, -5.9, 1.9), (0, 0, 1.45), (0, 0, 1.45)),
    "max_close": ((2.2, -3.6, 1.7), (1.8, -3.0, 1.6), (1.4, 0, 1.2), (1.3, 0, 1.25)),
    "max_party2": ((0.3, -3.4, 1.5), (0.7, -3.0, 1.6), (1.3, 0, 1.3), (1.3, 0, 1.3)),
    "max_sad": ((2.0, -3.4, 2.4), (1.6, -2.9, 2.2), (1.2, 0, 1.6), (1.2, 0, 1.5)),
    "tim_close": ((-2.3, -3.6, 1.7), (-1.9, -3.0, 1.6), (-1.5, 0, 1.1), (-1.4, 0, 1.15)),
    "tim_safe": ((-2.9, -3.2, 1.5), (-2.5, -2.8, 1.4), (-1.7, 0, 0.9), (-1.7, 0, 0.95)),
    "tim_win": ((-1.0, -5.4, 2.0), (-0.9, -4.6, 1.9), (-1.9, 0.6, 1.0), (-1.8, 0.6, 1.05)),
    "tim_front": ((-1.1, -3.4, 1.7), (-1.1, -2.8, 1.65), (-1.1, 0, 1.45), (-1.1, 0, 1.45)),
    "tim_front2": ((-1.1, -2.8, 1.65), (-1.1, -2.5, 1.65), (-1.1, 0, 1.45), (-1.1, 0, 1.45)),
    "cars": ((0, -7.4, 2.3), (0, -6.7, 2.2), (0, 0.8, 1.0), (0, 0.8, 1.0)),
    "card": ((0, -9, 3), (0, -9, 3), (0, 0, 1.2), (0, 0, 1.2)),
}

# ---------------- poses ----------------
def pose(d, f, armL=(0, 0.12, 0), armR=(0, -0.12, 0), neck=(0, 0, 0), hips=(0, 0, 0), rootz=0.0):
    key(d['armL'], 'rotation_euler', f, armL); key(d['armR'], 'rotation_euler', f, armR)
    key(d['neck'], 'rotation_euler', f, neck); key(d['hips'], 'rotation_euler', f, hips)
    r = d['root']; loc = r.location.copy(); loc.z = rootz; key(r, 'location', f, loc)

def eyes(d, f, sad):
    for e in d['eyes']:
        key(e, 'scale', f, (0.05, 0.03, 0.015) if sad else (0.045, 0.03, 0.06))

def animate(d, state, f0, f1):
    step = 7
    k = 0
    for f in range(f0, f1, step):
        a = k % 2 == 0
        if state == "idle":
            pose(d, f, neck=(0.06 if a else -0.02, 0, 0))
        elif state == "sad":
            pose(d, f, armL=(0, 0.04, 0), armR=(0, -0.04, 0), neck=(0.75 if a else 0.7, 0, 0), hips=(0.28, 0, 0))
        elif state == "look":
            pose(d, f, armR=(-0.9, -0.2, 0) if d is SP else (0, -0.12, 0), armL=(-0.9, 0.2, 0) if d is VS else (0, 0.12, 0), neck=(0.2, 0, 0))
        elif state == "party":
            pose(d, f, armL=(0, 2.7 if a else 2.3, 0), armR=(0, -2.7 if a else -2.3, 0), rootz=0.16 if a else 0.0, neck=(-0.2, 0, 0))
        elif state == "safe":
            pose(d, f, armL=(0, 1.0 if a else 0.6, 0), neck=(0.25 if not a else -0.05, 0, 0))
        elif state == "thumbs":
            pose(d, f, armR=(0, -2.75 if a else -2.6, 0), neck=(-0.1, 0, 0))
        elif state == "shock":
            pose(d, f, armL=(0, 2.6 if a else 2.45, 0), armR=(0, -2.6 if a else -2.45, 0), hips=(-0.1, 0, 0), rootz=0.05 if a else 0.0)
        elif state == "celebrate":
            pose(d, f, armL=(0, 2.8, 0), armR=(0, -2.8, 0), rootz=0.22 if a else 0.0, neck=(-0.25, 0, 0))
        elif state == "wave":
            pose(d, f, armR=(0, -2.9 if a else -2.3, 0), neck=(-0.05, 0, 0))
        k += 1
    eyes(d, f0, state == "sad")

prev = dict(sign=0, boxes=0, carT=0, carM=0, stack=0)
for i, (a, b, s) in enumerate(shots):
    f0, f1 = F(a), F(b)
    c0, c1, g0, g1 = CAMS[s["cam"]]
    key(cam, 'location', f0, c0); key(cam, 'location', f1 - 1, c1)
    key(tgt, 'location', f0, g0); key(tgt, 'location', f1 - 1, g1)
    animate(SP, s["tim"], f0, f1); animate(VS, s["max"], f0, f1)
    # sign
    sv = s.get("sign", 0)
    if sv == 2:
        for o, y in ((dsign, -0.15), (dt, -0.21)):
            key(o, 'location', f0, (1.1, y, 7)); key(o, 'location', f0 + 5, (1.1, y, 7)); key(o, 'location', f0 + 11, (1.1, y, SIGN_Z))
    else:
        for o, y in ((dsign, -0.15), (dt, -0.21)):
            key(o, 'location', f0, (1.1, y, SIGN_Z if sv else HIDE))
    # boxes
    bv = s.get("boxes", 0)
    for j, (bo, bs) in enumerate(boxes):
        if bv == 2:
            fp = f0 + 6 + j * 6
            key(bo, 'scale', f0, (0, 0, 0)); key(bo, 'scale', fp, (0, 0, 0)); key(bo, 'scale', fp + 4, tuple(x * 1.25 for x in bs)); key(bo, 'scale', fp + 7, bs)
        else:
            key(bo, 'scale', f0, bs if bv else (0, 0, 0))
    # cars
    for car, flag, smoke in ((carT, "carT", smokeT), (carM, "carM", smokeM)):
        key(car, 'scale', f0, (1, 1, 1) if s.get(flag) else (0, 0, 0))
        for k2, sm in enumerate(smoke):
            if s.get("smoke"):
                fs = f0 + 8 + k2 * 6
                key(sm, 'scale', f0, (0, 0, 0)); key(sm, 'location', f0, (0.7, -0.1, 0.8))
                key(sm, 'scale', fs, (0.05, 0.05, 0.05)); key(sm, 'location', fs, (0.7, -0.1, 0.8))
                key(sm, 'scale', min(f1 - 1, fs + 30), (0.32, 0.32, 0.32)); key(sm, 'location', min(f1 - 1, fs + 30), (0.7 + 0.1 * k2, -0.1, 1.6 + 0.2 * k2))
            else:
                key(sm, 'scale', f0, (0, 0, 0))
    # coin stack: animate from previous count to new
    n0, n1 = prev["stack"], s.get("stack", 0)
    if s["cam"] == "card": n0 = n1 = 0
    for j, so in enumerate(stack):
        on0, on1 = j < n0, j < n1
        key(so, 'scale', f0, STACK_S if on0 else (0, 0, 0))
        if on0 != on1:
            fj = f0 + 6 + abs(j - n0) * 5
            key(so, 'scale', fj, STACK_S if on0 else (0, 0, 0)); key(so, 'scale', fj + 3, STACK_S if on1 else (0, 0, 0))
    # falling coins
    for c, ci, cx in coins:
        if s.get("coins"):
            fc = f0 + 10 + ci * 7
            key(c, 'location', f0, (cx, -0.3, 6)); key(c, 'location', fc, (cx, -0.3, 6)); key(c, 'location', fc + 8, (cx, -0.3, 0.05 + 0.09 * ci))
        else:
            key(c, 'location', f0, (cx, -0.3, HIDE))
    prev = dict(stack=n1)

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = args[0] if args else os.path.join(WORK, "frames") + "/"
    if len(args) > 1 and args[1] == "still":
        for fr in [int(x) for x in args[2].split(",")]:
            sc.frame_set(fr); sc.render.filepath = f"{out}still_{fr:04d}"; bpy.ops.render.render(write_still=True)
    else:
        a0, a1 = (int(args[1]), int(args[2])) if len(args) > 2 else (sc.frame_start, sc.frame_end)
        sc.frame_start, sc.frame_end = a0, a1
        sc.render.filepath = out + "f_"
        bpy.ops.render.render(animation=True)
