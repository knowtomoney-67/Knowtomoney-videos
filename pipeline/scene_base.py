import bpy, math, sys
from mathutils import Vector

FPS = 30
BPM = 128
BEAT = 60 / BPM
def F(sec): return int(round(sec * FPS))

# shot boundaries (seconds)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
sc.display.render_aa = '5'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'OBJECT'
sh.show_shadows = True; sh.shadow_intensity = 0.55
sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.show_object_outline = False
sc.display.light_direction = (0.45, -0.35, 0.82)
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.02, 0.03, 0.07)
sc.render.image_settings.file_format = 'PNG'

def col(o, c):
    o.color = (c[0], c[1], c[2], 1)
    for ch in o.children_recursive: ch.color = (c[0], c[1], c[2], 1)

def mesh_prim(kind, name, loc=(0, 0, 0), scale=(1, 1, 1), color=(1, 1, 1), parent=None, **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(location=loc, **kw)
    o = bpy.context.object; o.name = name; o.scale = scale
    o.color = (*color, 1)
    if parent: o.parent = parent
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    bpy.ops.object.empty_add(location=loc); o = bpy.context.object; o.name = name
    if parent: o.parent = parent; o.location = loc
    return o

def key(o, attr, frame, val, interp='BEZIER'):
    setattr(o, attr, val); o.keyframe_insert(attr, frame=frame)

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

# ---------------- room ----------------
FLOOR = (0.55, 0.42, 0.32); WALL = (0.36, 0.44, 0.62)
mesh_prim('plane', 'floor', (0, 0, 0), (9, 9, 1), FLOOR)
mesh_prim('cube', 'backwall', (0, 3.2, 4), (9, 0.1, 4), WALL)
mesh_prim('cube', 'leftwall', (-5, 0, 4), (0.1, 9, 4), (0.19, 0.22, 0.31))
mesh_prim('cube', 'window', (-1.6, 3.08, 2.6), (1.1, 0.02, 0.8), (0.55, 0.72, 0.95))
mesh_prim('cube', 'winbar_v', (-1.6, 3.05, 2.6), (0.04, 0.02, 0.8), (0.9, 0.9, 0.92))
mesh_prim('cube', 'winbar_h', (-1.6, 3.05, 2.6), (1.1, 0.02, 0.04), (0.9, 0.9, 0.92))
mesh_prim('cylinder', 'moon', (-1.2, 3.04, 2.95), (0.22, 0.22, 0.01), (0.98, 0.96, 0.85), rotation=(math.pi / 2, 0, 0))
mesh_prim('cube', 'rug', (0, 0.2, 0.01), (2.8, 1.6, 0.01), (0.52, 0.2, 0.22))
mesh_prim('cylinder', 'plantpot', (-3.6, 2.4, 0.3), (0.3, 0.3, 0.3), (0.85, 0.85, 0.82))
mesh_prim('ico_sphere', 'plant', (-3.6, 2.4, 0.95), (0.5, 0.5, 0.6), (0.25, 0.6, 0.35), subdivisions=1)

# ---------------- dummies ----------------
def dummy(name, x, c):
    root = empty(name + "_root", (x, 0, 0))
    hips = empty(name + "_hips", (0, 0, 0.85), root)
    body = mesh_prim('cylinder', name + "_body", (0, 0, 0.0), (0.32, 0.22, 0.34), c, hips, vertices=24)
    body.location = (0, 0, 0.32); smooth(body)
    for z in (0.0, 0.64):
        s = mesh_prim('uv_sphere', name + "_bcap", (0, 0, z), (0.32, 0.22, 0.12), c, hips); s.location = (0, 0, z); smooth(s)
    neck = empty(name + "_neck", (0, 0, 0.72), hips)
    head = mesh_prim('uv_sphere', name + "_head", (0, 0, 0.3), (0.3, 0.3, 0.3), c, neck); head.location = (0, 0, 0.3); smooth(head)
    eyes = []
    for ex in (-0.1, 0.1):
        e = mesh_prim('uv_sphere', name + "_eye", (0, 0, 0), (0.045, 0.03, 0.06), (0.05, 0.05, 0.06), neck)
        e.location = (ex, -0.27, 0.34); eyes.append(e)
    limbs = {}
    for side, sx in (("L", -1), ("R", 1)):
        sh_ = empty(f"{name}_sh{side}", (0.38 * sx, 0, 0.6), hips)
        a = mesh_prim('cylinder', name + "_arm", (0, 0, 0), (0.085, 0.085, 0.3), c, sh_, vertices=16); a.location = (0, 0, -0.3); smooth(a)
        h = mesh_prim('uv_sphere', name + "_hand", (0, 0, 0), (0.1, 0.1, 0.1), c, sh_); h.location = (0, 0, -0.62); smooth(h)
        hp = empty(f"{name}_hip{side}", (0.15 * sx, 0, 0.85), root)
        l = mesh_prim('cylinder', name + "_leg", (0, 0, 0), (0.1, 0.1, 0.42), c, hp, vertices=16); l.location = (0, 0, -0.42); smooth(l)
        f = mesh_prim('uv_sphere', name + "_foot", (0, 0, 0), (0.12, 0.17, 0.07), c, hp); f.location = (0, -0.05, -0.83); smooth(f)
        limbs["arm" + side] = sh_; limbs["leg" + side] = hp
    return dict(root=root, hips=hips, neck=neck, eyes=eyes, **limbs)

WHITE = (0.92, 0.93, 0.95); ORANGE = (0.98, 0.45, 0.1)
SP = dummy("tim", -1.1, WHITE)
VS = dummy("max", 1.1, ORANGE)

def tag(text, x, bg):
    bpy.ops.object.text_add(location=(x, -0.05, 2.5), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object; t.data.body = text; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'
    t.data.size = 0.2; t.data.extrude = 0.01; t.color = (0.05, 0.05, 0.08, 1)
    bpy.context.view_layer.update()
    w = t.dimensions.x
    p = mesh_prim('cube', 'tagbg', (x, 0.0, 2.5), (w / 2 + 0.12, 0.02, 0.17), bg)
    return t, p

tag("TIM", -1.1, (0.95, 0.95, 0.97))
tag("MAX", 1.1, (0.98, 0.6, 0.25))

