# 3D look test for "העולם של נועם": one continuous shot, ~10 s.
# Noam inside his mug house -> runs out the door into the top rack -> meets Yoav -> low angle on the clouds.
#   python3 anim3d/scene.py --still 60 [--res 50]      # one frame to anim3d/out/still_0060.png
#   python3 anim3d/scene.py --render [--res 100]       # frames + mux -> anim3d/out/x3d_test.mp4
import bpy, math, os, sys, argparse, random, subprocess
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import numpy as np
import audiolib as A
from voices import spoken_text

FPS = 24
OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- audio / timeline
LINES = [('noam', 'שלום, אני נועם! יואב מחכה בחוץ.'),
         ('yoav', 'תסתכל למעלה! העננים ענקיים!'),
         ('noam', 'יום שמח!')]
clips = [A.tts(c, t)[0] for c, t in LINES]
durs = [len(a) / A.SR for a in clips]
T1 = 0.25                       # line 1 start (s)
RUN0 = T1 + durs[0] + 0.15      # Noam turns and runs
ARRIVE = RUN0 + 2.2             # stops in front of Yoav
T2 = ARRIVE + 0.1               # Yoav line
BLINK = T2 + 0.5                # Yoav blinks -> coin falls
LOOKUP = T2 + durs[1] * 0.45    # they look up
FIVE = T2 + durs[1] + 0.15      # high five
T3 = FIVE + 0.25                # "יום שמח"
END = T3 + durs[2] + 0.6
F = lambda s: int(round(s * FPS)) + 1
NF = F(END)
print(f'durations {[round(d,2) for d in durs]}, total {END:.2f}s, {NF} frames')

def envelope(a):
    hop = A.SR // FPS
    e = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a), hop)])
    return np.clip(e / (e.max() + 1e-6) * 1.6, 0, 1)

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
random.seed(7)

def mat(name, color, rough=0.5, sss=0.0, coat=0.0, sheen=0.0, emit=None, emit_strength=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = tuple(v / 255 for v in color) if max(color) > 1 else color
    b.inputs['Base Color'].default_value = (*[x ** 2.2 for x in c], 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.08, 0.04, 0.03)
        b.inputs['Subsurface Scale'].default_value = 0.05
    if coat: b.inputs['Coat Weight'].default_value = coat
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if emit:
        e = tuple(v / 255 for v in emit)
        b.inputs['Emission Color'].default_value = (*[x ** 2.2 for x in e], 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    return m

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def add_bevel(o, w, seg=5):
    m = o.modifiers.new('bevel', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'NONE'; m.harden_normals = False
    smooth(o)
    return m

def link(o, parent=None):
    if o.name not in sc.collection.objects: pass
    if parent: o.parent = parent
    return o

def rbox(name, size, loc, m, parent=None, r=0.3, seg=5):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o.location = loc
    add_bevel(o, min(size) * r, seg)
    o.data.materials.append(m); link(o, parent); return o

def sphere(name, r, loc, m, parent=None, scale=(1, 1, 1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object; o.name = name; o.scale = scale; smooth(o)
    o.data.materials.append(m); link(o, parent); return o

def cyl(name, r, depth, loc, m, parent=None, rot=(0, 0, 0), bevel=0.0, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name
    if bevel: add_bevel(o, bevel, 4)
    else: smooth(o)
    o.data.materials.append(m); link(o, parent); return o

def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None); sc.collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o

def key(o, f, **kw):
    for k, v in kw.items():
        setattr(o, k, v); o.keyframe_insert(k, frame=f)

# ---------------------------------------------------------------- characters
INKM = mat('ink', (28, 24, 38), 0.4)
WHITE_EYE = mat('eye', (250, 250, 248), 0.08, coat=1)
PUPIL = mat('pupil', (12, 10, 14), 0.05, coat=1)
SPARK = mat('spark', (255, 255, 255), 0.0, emit=(255, 255, 255), emit_strength=6)
MOUTH = mat('mouth', (120, 32, 42), 0.35)
CHEEK = mat('cheek', (255, 150, 150), 0.6)
BUTTON = mat('button', (230, 30, 40), 0.2, coat=1)

def character(name, skin, shirt, pants, hair, shoes, iris, tall=1.0, hairstyle='tuft', glasses=False):
    S = mat(f'{name}_skin', skin, 0.45, sss=0.25)
    SH = mat(f'{name}_shirt', shirt, 0.75, sheen=0.4)
    PA = mat(f'{name}_pants', pants, 0.8, sheen=0.3)
    HA = mat(f'{name}_hair', hair, 0.55, coat=0.2)
    SO = mat(f'{name}_shoes', shoes, 0.35, coat=0.6)
    IR = mat(f'{name}_iris', iris, 0.15, coat=1)
    root = empty(f'{name}_root', (0, 0, 0))
    hip_h = 0.46 * tall
    hips = empty(f'{name}_hips', (0, 0, hip_h), root)
    parts = dict(root=root, hips=hips)
    for side, sx in (('L', 1), ('R', -1)):
        lp = empty(f'{name}_leg{side}', (0.12 * sx, 0, 0), hips)
        rbox(f'{name}_thigh{side}', (0.17, 0.19, hip_h - 0.06), (0, 0, hip_h / 2 + 0.03 - hip_h), PA, lp, r=0.35)
        rbox(f'{name}_shoe{side}', (0.21, 0.3, 0.11), (0, -0.04, 0.055 - hip_h), SO, lp, r=0.45)
        parts[f'leg{side}'] = lp
    torso_h = 0.5 * tall
    torso = empty(f'{name}_torso', (0, 0, 0), hips)
    rbox(f'{name}_body', (0.54, 0.34, torso_h), (0, 0, torso_h / 2 - 0.02), SH, torso, r=0.28)
    rbox(f'{name}_belt', (0.55, 0.35, 0.09), (0, 0, 0.0), PA, torso, r=0.4)
    rbox(f'{name}_pocket', (0.13, 0.03, 0.11), (0.13, -0.175, torso_h * 0.7), mat(f'{name}_pk', [v * 0.85 for v in shirt], 0.8), torso, r=0.3)
    cyl(f'{name}_button', 0.065, 0.05, (0, 0.18, torso_h * 0.55), BUTTON, torso, rot=(math.pi / 2, 0, 0), bevel=0.015)
    parts['torso'] = torso
    for side, sx in (('L', 1), ('R', -1)):
        ap = empty(f'{name}_arm{side}', (0.34 * sx, 0, torso_h - 0.08), torso)
        rbox(f'{name}_sleeve{side}', (0.16, 0.16, 0.2), (0, 0, -0.07), SH, ap, r=0.4)
        rbox(f'{name}_forearm{side}', (0.12, 0.12, 0.24), (0, 0, -0.26), S, ap, r=0.45)
        sphere(f'{name}_hand{side}', 0.085, (0, 0, -0.41), S, ap)
        parts[f'arm{side}'] = ap
    neck = empty(f'{name}_neck', (0, 0, torso_h - 0.02), torso)
    hz = 0.33
    head = empty(f'{name}_head', (0, 0, 0), neck)
    rbox(f'{name}_skull', (0.64, 0.58, 0.58), (0, 0, hz), S, head, r=0.3)
    parts['head'] = head; parts['neck'] = neck
    eyes = []
    for sx in (1, -1):
        ex = 0.135 * sx
        e = empty(f'{name}_eye{sx}', (ex, -0.285, hz + 0.05), head)
        sphere(f'{name}_white{sx}', 1, (0, 0, 0), WHITE_EYE, e, scale=(0.105, 0.05, 0.125))
        sphere(f'{name}_iris{sx}', 1, (0.005 * sx, -0.03, -0.005), IR, e, scale=(0.068, 0.03, 0.075))
        sphere(f'{name}_pupil{sx}', 1, (0.005 * sx, -0.048, -0.005), PUPIL, e, scale=(0.036, 0.02, 0.04))
        sphere(f'{name}_spark{sx}', 0.016, (0.025, -0.062, 0.03), SPARK, e)
        rbox(f'{name}_brow{sx}', (0.13, 0.035, 0.035), (ex, -0.29, hz + 0.21), HA, head, r=0.45)
        sphere(f'{name}_cheek{sx}', 1, (0.22 * sx, -0.27, hz - 0.09), CHEEK, head, scale=(0.06, 0.02, 0.04))
        eyes.append(e)
    parts['eyes'] = eyes
    mouth = empty(f'{name}_mouth', (0, -0.285, hz - 0.12), head)
    smile = sphere(f'{name}_smile', 1, (0, -0.292, hz - 0.13), MOUTH, head, scale=(0.075, 0.02, 0.012))
    bpy.context.view_layer.objects.active = smile; smile.select_set(True)
    bpy.ops.object.transform_apply(scale=True); smile.select_set(False)
    for v in smile.data.vertices: v.co.z += 6.0 * (v.co.x) ** 2      # a gentle smile curve
    sphere(f'{name}_lips', 1, (0, 0, -0.035), MOUTH, mouth, scale=(0.06, 0.022, 0.045))
    sphere(f'{name}_tongue', 1, (0, -0.012, -0.06), mat(f'{name}_tg', (240, 110, 120), 0.4), mouth, scale=(0.04, 0.02, 0.018))
    mouth.scale = (0.6, 1, 0.02)
    parts['mouth'] = mouth
    if hairstyle == 'tuft':
        rbox(f'{name}_hairtop', (0.67, 0.61, 0.13), (0, 0.01, hz + 0.29), HA, head, r=0.4)
        for i, (x, z, rot) in enumerate([(-0.2, 0.36, 0.25), (0.0, 0.38, -0.1), (0.2, 0.35, -0.3)]):
            o = rbox(f'{name}_chunk{i}', (0.24, 0.5, 0.12), (x, -0.03, hz + z), HA, head, r=0.45); o.rotation_euler = (0.15, rot, 0)
        rbox(f'{name}_fringe', (0.62, 0.1, 0.1), (0, -0.28, hz + 0.25), HA, head, r=0.45)
        for sx in (1, -1):
            rbox(f'{name}_side{sx}', (0.06, 0.3, 0.22), (0.32 * sx, 0.05, hz + 0.17), HA, head, r=0.45)
        rbox(f'{name}_back', (0.66, 0.12, 0.36), (0, 0.27, hz + 0.12), HA, head, r=0.35)
        a1 = rbox(f'{name}_ant1', (0.06, 0.06, 0.18), (0.05, 0, hz + 0.45), HA, head, r=0.45)
        a2 = rbox(f'{name}_ant2', (0.13, 0.06, 0.06), (0.1, 0, hz + 0.53), HA, head, r=0.45)
    else:
        for i in range(26):
            x = random.uniform(-0.3, 0.3); y = random.uniform(-0.25, 0.28)
            rbox(f'{name}_curl{i}', (0.15, 0.15, 0.13), (x, y, hz + 0.3 + random.uniform(-0.02, 0.06)), HA, head, r=0.45, seg=3)
        rbox(f'{name}_hairback', (0.66, 0.14, 0.3), (0, 0.26, hz + 0.15), HA, head, r=0.4)
    if glasses:
        for sx in (1, -1):
            ex = 0.135 * sx
            for (w, h, dx, dz) in ((0.2, 0.025, 0, 0.095), (0.2, 0.025, 0, -0.095), (0.025, 0.21, 0.1, 0), (0.025, 0.21, -0.1, 0)):
                rbox(f'{name}_gl{sx}{dx}{dz}', (w, 0.03, h), (ex + dx, -0.33, hz + 0.05 + dz), INKM, head, r=0.45, seg=3)
        rbox(f'{name}_bridge', (0.08, 0.03, 0.025), (0, -0.33, hz + 0.07), INKM, head, r=0.45, seg=3)
        rbox(f'{name}_hood', (0.5, 0.18, 0.22), (0, 0.24, -0.02), SH, neck, r=0.45)
    return parts

noam = character('noam', (244, 199, 155), (255, 107, 53), (38, 62, 120), (84, 52, 30), (250, 250, 250), (110, 70, 40))
yoav = character('yoav', (198, 139, 89), (59, 178, 115), (107, 114, 128), (30, 30, 36), (255, 200, 60), (60, 40, 25),
                 tall=1.12, hairstyle='curls', glasses=True)

# ---------------------------------------------------------------- the mug house (interior + exterior)
R, WALL, HH = 2.6, 0.16, 3.4
MUG_IN = mat('mug_in', (250, 238, 214), 0.25, coat=0.6)
MUG_OUT = mat('mug_out', (64, 178, 190), 0.12, coat=1)
WOOD = mat('wood', (196, 140, 92), 0.55)
RUG = mat('rug', (240, 120, 110), 0.95, sheen=0.6)
bpy.ops.mesh.primitive_cylinder_add(radius=R + WALL, depth=HH, location=(0, 0, HH / 2), vertices=96)
house = bpy.context.object; house.name = 'house'
house.data.materials.append(MUG_OUT); house.data.materials.append(MUG_IN)
for p in house.data.polygons: p.use_smooth = True
def cutter(name, size, loc, kind='box', rot=(0, 0, 0)):
    if kind == 'box':
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    else:
        bpy.ops.mesh.primitive_cylinder_add(radius=size[0], depth=size[1], location=loc, rotation=rot, vertices=64); o = bpy.context.object
    o.name = name; o.display_type = 'WIRE'; o.hide_render = True; return o
inner = cutter('inner', (R, HH - 0.2), (0, 0, (HH - 0.2) / 2 - 0.01), 'cyl')
door_box = cutter('doorbox', (1.15, 1.0, 1.55), (0, R, 0.775))
door_top = cutter('doortop', (0.575, 1.0), (0, R, 1.55), 'cyl', rot=(math.pi / 2, 0, 0))
win = cutter('win', (0.45, 1.2), (R, 0, 1.75), 'cyl', rot=(0, math.pi / 2, 0))
win2 = cutter('win2', (0.4, 1.2), (-R * 0.7, -R * 0.7, 1.8), 'cyl', rot=(0, math.pi / 2, -math.pi / 4))
for c in (inner, door_box, door_top, win, win2):
    m = house.modifiers.new(c.name, 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
    m.material_mode = 'TRANSFER' if c is inner else 'INDEX'
add_bevel(house, 0.04, 3)
house.modifiers['bevel'].angle_limit = math.radians(40); house.modifiers['bevel'].limit_method = 'ANGLE'
# the cutter's inner surface gets interior material via transfer: give cutter that material
inner.data.materials.append(MUG_IN)
# handle of the mug on the outside
bpy.ops.mesh.primitive_torus_add(major_radius=0.85, minor_radius=0.2, location=(-R - WALL - 0.75, 0.4, 1.7), rotation=(math.pi / 2, 0, 0))
h = bpy.context.object; h.name = 'handle'; smooth(h); h.data.materials.append(MUG_OUT)
h.modifiers.new('sub', 'SUBSURF').levels = 1
# rim at the bottom (mug is upside down)
bpy.ops.mesh.primitive_torus_add(major_radius=R + WALL, minor_radius=0.06, location=(0, 0, 0.04), major_segments=96)
o = bpy.context.object; smooth(o); o.data.materials.append(mat('rim', (250, 250, 250), 0.1, coat=1))
# interior floor, rug, props
cyl('floor', R, 0.06, (0, 0, 0.0), WOOD)
cyl('rug', 1.3, 0.03, (0.1, -0.3, 0.04), RUG, bevel=0.012)
BED = mat('bed', (90, 120, 200), 0.85, sheen=0.5)
rbox('bedframe', (0.9, 1.8, 0.35), (-1.5, 0.4, 0.2), WOOD, r=0.2)
rbox('mattress', (0.85, 1.7, 0.2), (-1.5, 0.4, 0.45), mat('matt', (245, 245, 240), 0.8), r=0.4)
rbox('blanket', (0.9, 1.2, 0.12), (-1.5, 0.65, 0.56), BED, r=0.45)
rbox('pillow', (0.6, 0.35, 0.16), (-1.5, -0.25, 0.6), mat('pillow', (255, 220, 120), 0.8, sheen=0.5), r=0.5)
rbox('desk', (1.0, 0.55, 0.06), (1.55, 1.1, 0.75), WOOD, r=0.3)
for dx in (-0.42, 0.42):
    for dy in (-0.22, 0.22):
        rbox(f'dleg{dx}{dy}', (0.06, 0.06, 0.72), (1.55 + dx, 1.1 + dy, 0.36), WOOD, r=0.3)
rbox('book1', (0.25, 0.18, 0.05), (1.4, 1.1, 0.81), mat('b1', (240, 70, 90), 0.6), r=0.2)
rbox('book2', (0.22, 0.16, 0.05), (1.42, 1.08, 0.86), mat('b2', (80, 200, 140), 0.6), r=0.2)
cyl('lampbase', 0.09, 0.03, (1.85, 1.2, 0.8), INKM, bevel=0.01)
cyl('lampstem', 0.015, 0.35, (1.85, 1.2, 0.97), INKM)
cyl('lampshade', 0.13, 0.16, (1.85, 1.2, 1.18), mat('shade', (255, 230, 170), 0.6, emit=(255, 210, 140), emit_strength=3), bevel=0.02)
rbox('shelf', (1.1, 0.25, 0.05), (-0.6, -2.15, 1.6), WOOD, r=0.3)
for i, c in enumerate([(255, 200, 60), (120, 160, 255), (255, 120, 180)]):
    rbox(f'toy{i}', (0.16, 0.16, 0.16), (-0.95 + i * 0.32, -2.12, 1.71), mat(f'toy{i}', c, 0.35, coat=0.5), r=0.35)
poster = rbox('poster', (0.9, 0.03, 0.65), (0, 0, 2.0), mat('poster', (255, 245, 200), 0.6), r=0.1)
poster.location = (-1.85, 1.75, 1.9); poster.rotation_euler = (0, 0, math.radians(-45))
# poster drawing: three cloud blobs
for i in range(3):
    s = sphere(f'pc{i}', 0.09, (0, 0, 0), mat('pcl', (110, 170, 240), 0.6), poster, scale=(1.3, 0.3, 0.8))
    s.location = (-0.2 + i * 0.18, -0.03, 0.05 + 0.04 * (i % 2))
# ceiling (the mug's bottom) and a little ceiling lamp
cyl('ceilinglamp', 0.22, 0.06, (0, 0, HH - 0.25), mat('cl', (255, 240, 210), 0.3, emit=(255, 225, 180), emit_strength=4), bevel=0.02)

# ---------------------------------------------------------------- outside: the top rack
GROUND = mat('ground', (236, 238, 242), 0.35, coat=0.3)
ROD = mat('rod', (250, 250, 252), 0.18, coat=1)
bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, -0.02)); g = bpy.context.object; g.data.materials.append(GROUND)
for i in range(-30, 31):
    y = i * 1.4
    if abs(y) < R + 0.3: continue
    cyl(f'rodx{i}', 0.045, 160, (0, y, 0.0), ROD, rot=(0, math.pi / 2, 0), verts=16)
for i in range(-12, 13):
    cyl(f'rody{i}', 0.06, 160, (i * 4.5, 0, 0.0), ROD, rot=(math.pi / 2, 0, 0), verts=16)
# rows of tines (big rounded posts) far behind
for row, y in enumerate((11.0, 17.0)):
    for i in range(-14, 15):
        x = i * 1.3 + (0.65 if row else 0)
        t = cyl(f'tine{row}_{i}', 0.07, 2.6 + row, (x, y, 1.3 + row / 2), ROD, verts=16)
        sphere(f'tinecap{row}_{i}', 0.07, (x, y, 2.6 + row), ROD, seg=12)
# neighbour mug houses
GLAZES = [(255, 170, 60), (230, 90, 110), (130, 110, 230), (250, 220, 90), (90, 200, 150), (240, 240, 235), (80, 150, 230)]
WINDOW = mat('window', (255, 220, 150), 0.3, emit=(255, 205, 130), emit_strength=5)
def neighbour(x, y, r, hgt, col, rot):
    m = mat(f'glaze{x}{y}', col, 0.12, coat=1)
    c = cyl(f'nh{x}_{y}', r, hgt, (x, y, hgt / 2), m, bevel=0.06, verts=64)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.4, minor_radius=r * 0.08, location=(x + math.cos(rot) * (r + r * 0.2), y + math.sin(rot) * (r + r * 0.2), hgt * 0.5), rotation=(math.pi / 2, 0, rot + math.pi / 2))
    hh = bpy.context.object; smooth(hh); hh.data.materials.append(m)
    d = rot + math.pi
    rbox(f'nd{x}{y}', (0.7, 0.12, 1.3), (x + math.cos(d) * r, y + math.sin(d) * r, 0.65), mat(f'ndm{x}{y}', (120, 80, 50), 0.6), r=0.3).rotation_euler = (0, 0, d + math.pi / 2)
    for k in (-0.7, 0.7):
        a = d + k
        o = sphere(f'nw{x}{y}{k}', 0.25, (x + math.cos(a) * r, y + math.sin(a) * r, hgt * 0.6), WINDOW, scale=(1, 1, 1))
        o.scale = (0.25, 1, 1); o.rotation_euler = (0, 0, a)
for (x, y) in [(-6, 6), (5, 9), (-2, 14), (9, 3), (-10, 12), (3, 20), (12, 14), (-8, -2), (14, 24), (-14, 22), (7, -6)]:
    r = random.uniform(1.8, 2.6); hgt = random.uniform(2.8, 3.8)
    neighbour(x, y, r, hgt, random.choice(GLAZES), random.uniform(0, 6.28))
# the dishwasher's steel walls far away
STEEL = mat('steel', (200, 205, 212), 0.32, metal=1)
for (loc, size) in [((0, 70, 12), (200, 1, 26)), ((0, -60, 12), (200, 1, 26)), ((55, 0, 12), (1, 200, 26)), ((-55, 0, 12), (1, 200, 26))]:
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = size; o.data.materials.append(STEEL)
for i in range(-20, 21):   # vertical ribs on the far wall
    rbox(f'rib{i}', (0.6, 0.6, 26), (i * 5, 69.3, 12), STEEL, r=0.4, seg=3)
# a spoon lamp post next to the path
SPOON = mat('spoon', (220, 225, 232), 0.12, metal=1)
cyl('spoonpost', 0.05, 3.2, (2.2, 4.0, 1.6), SPOON, verts=24)
sphere('spoonhead', 0.35, (2.2, 4.0, 3.35), SPOON, scale=(0.7, 0.35, 1))
sphere('spoonlight', 0.12, (2.2, 3.85, 3.15), WINDOW)

# ---------------------------------------------------------------- the sky ceiling with clouds
sky = bpy.data.materials.new('sky'); sky.use_nodes = True
nt = sky.node_tree; nt.nodes.clear()
outn = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
grad = nt.nodes.new('ShaderNodeTexGradient'); ramp = nt.nodes.new('ShaderNodeValToRGB'); tc = nt.nodes.new('ShaderNodeTexCoord')
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.004, 0.004, 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
ramp.color_ramp.elements[0].color = (0.1, 0.32, 0.95, 1); ramp.color_ramp.elements[1].color = (0.38, 0.62, 1.0, 1)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], grad.inputs['Vector'])
nt.links.new(grad.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
em.inputs['Strength'].default_value = 1.2; nt.links.new(em.outputs['Emission'], outn.inputs['Surface'])
bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 22)); ceil = bpy.context.object; ceil.data.materials.append(sky)
CLOUD_W = mat('cloudw', (255, 255, 255), 0.9, emit=(255, 255, 255), emit_strength=0.6, sss=0.3)
CLOUD_B = mat('cloudb', (78, 80, 94), 0.9)
def cloud(cx, cy, cz, size, m, n=9):
    for i in range(n):
        a = i / n * 2 * math.pi
        rr = size * random.uniform(0.35, 0.6)
        sphere(f'cl{cx}{cy}{i}', rr, (cx + math.cos(a) * size * 0.7 * random.uniform(0.6, 1.1), cy + math.sin(a) * size * 0.3, cz + random.uniform(-0.2, 0.3) * size), m, seg=24)
    sphere(f'clc{cx}{cy}', size * 0.75, (cx, cy, cz + size * 0.25), m, seg=24)
for (x, y, z, s) in [(1, 20, 13, 4.5), (-8, 26, 15, 3.8), (11, 19, 12.5, 3.4), (-2, 36, 17, 5), (18, 30, 15, 4)]:
    cloud(x, y, z, s, CLOUD_W)
for (x, y, z, s) in [(-24, 24, 17, 3.0), (-30, 32, 18, 2.4), (-18, 36, 18.5, 2.0)]:
    cloud(x, y, z, s, CLOUD_B, n=8)

# ---------------------------------------------------------------- lights & world
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.32, 0.52, 1.0, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.5; sun.angle = math.radians(8); sun.color = (1, 0.96, 0.9)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(25))
def light(name, kind, loc, energy, color, size=1.0, rot=(0, 0, 0)):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color
    if kind == 'AREA': l.size = size
    if kind == 'POINT': l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
light('roomkey', 'POINT', (0.6, -1.2, 2.6), 180, (1, 0.85, 0.65), 0.6)
light('lamp', 'POINT', (1.85, 1.2, 1.2), 25, (1, 0.75, 0.45), 0.1)
light('winlight', 'AREA', (R - 0.3, 0, 1.75), 60, (0.85, 0.92, 1), 0.9, rot=(0, math.radians(-90), 0))
light('fill_in', 'AREA', (-0.6, -2.0, 1.4), 40, (0.9, 0.9, 1), 1.2, rot=(math.radians(80), 0, math.radians(-15)))
light('rim_out', 'AREA', (2.5, 7.5, 3.0), 300, (1, 0.95, 0.9), 3, rot=(math.radians(-60), 0, math.radians(160)))

# ---------------------------------------------------------------- animation
def face(dx, dy): return math.atan2(dx, -dy)

def walk(p, f0, f1, path, speed=2.6, run=True):
    """path: list of (x,y); moves root along it between frames, with a run cycle."""
    root = p['root']; pts = [Vector((x, y, 0)) for x, y in path]
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]; total = sum(seg)
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, f1 - f0)
        u = u * u * (3 - 2 * u) * 0.25 + u * 0.75   # ease a little
        d = u * total; i = 0
        while i < len(seg) - 1 and d > seg[i]: d -= seg[i]; i += 1
        pos = pts[i].lerp(pts[i + 1], d / seg[i]); dirv = pts[i + 1] - pts[i]
        key(root, f, location=pos)
        key(root, f, rotation_euler=(0, 0, face(dirv.x, dirv.y)))
        ph = (f - f0) / FPS * speed * 2 * math.pi
        amp = (0.75 if run else 0.45) * min(1, (f - f0) / 4, (f1 - f) / 4 + 0.2)
        key(p['legL'], f, rotation_euler=(math.sin(ph) * amp, 0, 0))
        key(p['legR'], f, rotation_euler=(-math.sin(ph) * amp, 0, 0))
        key(p['armL'], f, rotation_euler=(-math.sin(ph) * amp * 0.9, -0.1, 0))
        key(p['armR'], f, rotation_euler=(math.sin(ph) * amp * 0.9, 0.1, 0))
        key(p['hips'], f, location=(0, 0, p['hips'].location.z if f == f0 else p['_hz'] + abs(math.sin(ph)) * 0.05 * (amp > 0.1)))
        key(p['torso'], f, rotation_euler=(-0.15 * (amp > 0.1), 0, math.sin(ph) * 0.06))

def idle(p, f0, f1, seed=0):
    for f in range(f0, f1 + 1, 4):
        t = f / FPS + seed
        key(p['torso'], f, rotation_euler=(0, math.sin(t * 1.3) * 0.02, math.sin(t * 0.9) * 0.03))
        key(p['hips'], f, location=(0, 0, p['_hz'] + math.sin(t * 2.1) * 0.006))

def lipsync(p, f0, a):
    e = envelope(a)
    key(p['mouth'], f0 - 1, scale=(0.6, 1, 0.02))
    for i, v in enumerate(e):
        key(p['mouth'], f0 + i, scale=(0.6 + 0.4 * v, 1, 0.02 + 0.98 * v))
        if i % 3 == 0:
            key(p['head'], f0 + i, rotation_euler=(math.sin(i * 0.4) * 0.05 * v, 0, math.sin(i * 0.23) * 0.05))
    key(p['mouth'], f0 + len(e) + 1, scale=(0.6, 1, 0.02))

def blink(p, f):
    for e in p['eyes']:
        key(e, f - 1, scale=(1, 1, 1)); key(e, f + 1, scale=(1, 1, 0.08)); key(e, f + 3, scale=(1, 1, 1))

def wave(p, side, f0, f1):
    arm = p['arm' + side]; s = 1 if side == 'L' else -1
    key(arm, f0, rotation_euler=(0, 0, 0))
    for f in range(f0 + 4, f1 - 3, 3):
        key(arm, f, rotation_euler=(-0.25, -s * (2.4 + 0.3 * math.sin((f - f0) * 0.9)), 0))
    key(arm, f1, rotation_euler=(0, -s * 0.05, 0))

for p in (noam, yoav):
    p['_hz'] = p['hips'].location.z
    for part in ('legL', 'legR', 'armL', 'armR', 'torso', 'head', 'neck'):
        p[part].rotation_mode = 'XYZ'
    p['root'].rotation_mode = 'XYZ'

f1, frun, farr = F(T1), F(RUN0), F(ARRIVE)
NOAM_IN = (0.0, -0.35); NOAM_OUT = (-0.3, 5.25); YOAV = (1.0, 5.45)
key(noam['root'], 1, location=(*NOAM_IN, 0), rotation_euler=(0, 0, 0))
idle(noam, 1, frun)
lipsync(noam, f1, clips[0])
wave(noam, 'R', f1 + 2, f1 + 30)
# he points over his shoulder to the door while saying Yoav is outside
key(noam['armL'], f1 + 40, rotation_euler=(0, 0, 0))
key(noam['armL'], f1 + 48, rotation_euler=(1.1, -0.35, 0))
key(noam['armL'], frun - 4, rotation_euler=(1.1, -0.35, 0))
key(noam['head'], f1 + 40, rotation_euler=(0, 0, 0)); key(noam['head'], f1 + 48, rotation_euler=(0, 0, 0.5)); key(noam['head'], f1 + 60, rotation_euler=(0, 0, 0))
# turn on the spot, then run out of the door
key(noam['root'], frun, location=(*NOAM_IN, 0), rotation_euler=(0, 0, 0))
key(noam['root'], frun + 6, rotation_euler=(0, 0, math.pi))
walk(noam, frun + 6, farr, [NOAM_IN, (0.0, 1.2), (0.0, 2.6), (-0.1, 3.8), NOAM_OUT], speed=2.4)
ang = face(0.75, -0.65)   # towards Yoav, cheated open to the camera
key(noam['root'], farr + 5, rotation_euler=(0, 0, ang))
for part in ('legL', 'legR', 'armL', 'armR'):
    key(noam[part], farr + 4, rotation_euler=(0, 0, 0))
key(noam['torso'], farr + 4, rotation_euler=(0, 0, 0)); key(noam['hips'], farr + 4, location=(0, 0, noam['_hz']))
# Yoav waits outside, turns to Noam as he arrives
key(yoav['root'], 1, location=(*YOAV, 0), rotation_euler=(0, 0, face(-1, -0.6) + 0.6))
idle(yoav, 1, NF, seed=3)
key(yoav['root'], farr - 12, rotation_euler=(0, 0, face(-1, -0.6) + 0.6))
key(yoav['root'], farr, rotation_euler=(0, 0, face(-0.75, -0.65)))
f2 = F(T2)
lipsync(yoav, f2, clips[1])
key(yoav['armR'], f2, rotation_euler=(0, 0, 0)); key(yoav['armR'], f2 + 6, rotation_euler=(-0.6, 0.35, 0))
flook = F(LOOKUP)
# Yoav points up at the sky
key(yoav['armR'], flook - 6, rotation_euler=(-0.6, 0.35, 0)); key(yoav['armR'], flook + 2, rotation_euler=(-0.25, 2.85, 0))
for p in (noam, yoav):
    key(p['neck'], flook - 4, rotation_euler=(0, 0, 0)); key(p['neck'], flook + 8, rotation_euler=(-0.5, 0, 0))
# Yoav blinks -> a coin falls from the sky (the world's rule)
fb = F(BLINK); blink(yoav, fb); blink(yoav, fb + 30)
COIN = mat('coin', (255, 200, 60), 0.25, metal=1)
coin = cyl('coin', 0.09, 0.025, (0, 0, 0), COIN, bevel=0.008)
coin.rotation_mode = 'XYZ'
cx, cy = YOAV[0] + 0.3, YOAV[1] - 0.45
key(coin, 1, location=(cx, cy, 30)); key(coin, fb + 2, location=(cx, cy, 6), rotation_euler=(0, 0, 0))
key(coin, fb + 14, location=(cx, cy, 0.02), rotation_euler=(8, 0, 3))
key(coin, fb + 19, location=(cx, cy, 0.3), rotation_euler=(10, 0, 4)); key(coin, fb + 24, location=(cx + 0.05, cy, 0.02), rotation_euler=(11.5, 0, 4.5))
key(coin, fb + 27, location=(cx + 0.06, cy, 0.08), rotation_euler=(12.4, 0, 4.6)); key(coin, fb + 30, location=(cx + 0.07, cy, 0.0125), rotation_euler=(math.pi * 4, 0, 4.7))
# high five, then Noam: "יום שמח"
f5, f3 = F(FIVE), F(T3)
for p in (noam, yoav):
    key(p['neck'], f5 - 8, rotation_euler=(-0.5, 0, 0)); key(p['neck'], f5, rotation_euler=(0, 0, 0))
key(noam['armL'], f5 - 8, rotation_euler=(0, 0, 0)); key(noam['armL'], f5, rotation_euler=(-0.35, -2.5, 0)); key(noam['armL'], f5 + 10, rotation_euler=(-0.3, -2.3, 0)); key(noam['armL'], f5 + 18, rotation_euler=(0, -0.1, 0))
key(yoav['armR'], f5 - 8, rotation_euler=(-0.25, 2.85, 0)); key(yoav['armR'], f5, rotation_euler=(-0.35, 2.5, 0)); key(yoav['armR'], f5 + 10, rotation_euler=(-0.3, 2.3, 0)); key(yoav['armR'], f5 + 18, rotation_euler=(0, 0.1, 0))
for p in (noam, yoav):
    key(p['hips'], f5 + 2, location=(0, 0, p['_hz'])); key(p['hips'], f5 + 7, location=(0, 0, p['_hz'] + 0.12)); key(p['hips'], f5 + 12, location=(0, 0, p['_hz']))
lipsync(noam, f3, clips[2])

# ---------------------------------------------------------------- camera
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 30; cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.2
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
tgt = empty('cam_target', (0, 0, 1))
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
cam_d.dof.focus_object = tgt
CAM = [  # (time s, camera, target, lens)
    (0.0, (0.55, -2.25, 1.05), (0.0, -0.35, 1.2), 30),
    (RUN0 - 0.1, (0.35, -1.75, 1.15), (0.0, -0.35, 1.25), 32),
    (RUN0 + 0.5, (0.25, -1.5, 1.25), (0.0, 0.9, 1.05), 28),
    (RUN0 + 1.3, (0.15, -0.3, 1.7), (0.0, 3.6, 0.9), 26),
    (ARRIVE - 0.25, (0.2, 2.35, 1.55), (0.3, 5.3, 1.0), 24),
    (ARRIVE + 0.7, (0.4, 2.95, 1.25), (0.35, 5.35, 1.05), 24),
    (LOOKUP, (0.4, 3.0, 1.1), (0.35, 5.4, 1.3), 24),
    (LOOKUP + 1.2, (0.4, 3.35, 0.6), (0.35, 5.6, 2.1), 19),
    (END, (0.4, 3.4, 0.55), (0.35, 5.6, 2.2), 18),
]
for t, cp, tp, lens in CAM:
    f = F(t); key(cam, f, location=cp); key(tgt, f, location=tp); cam_d.lens = lens; cam_d.keyframe_insert('lens', frame=f)
for o in (cam, tgt):
    for fc in (o.animation_data.action.fcurves if hasattr(o.animation_data.action, 'fcurves') else []):
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'

# ---------------------------------------------------------------- render settings
r = sc.render
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = 48; sc.cycles.use_denoising = True; r_ = sc.render; r_.use_persistent_data = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False; sc.cycles.transmission_bounces = 4
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
r.resolution_x, r.resolution_y = 1920, 1080
r.use_motion_blur = True; r.motion_blur_shutter = 0.4
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
r.image_settings.file_format = 'PNG'

def mux(frames_pattern, outp):
    # voice track
    n = int(END * A.SR) + A.SR
    voice = np.zeros(n, np.float32)
    for (c, _), a, t in zip(LINES, clips, (T1, T2, T3)):
        o = int(t * A.SR); voice[o:o + len(a)] += a[:n - o] * 0.9
    sfx = np.zeros(n, np.float32)
    def put(name, t, g=0.6):
        s = A.sfx(name); o = int(t * A.SR); sfx[o:o + len(s)] += s[:n - o] * g
    put('whoosh', RUN0 + 0.2, 0.35); put('coin', BLINK + 14 / FPS, 0.7); put('pop', FIVE + 0.02, 0.6); put('ding', LOOKUP + 0.3, 0.25)
    m = A.music(END + 1, seed=4, mood='happy')[:n]
    duck = np.convolve((np.abs(voice) > 0.01).astype(float), np.ones(4000) / 4000, 'same')
    mix = voice + sfx + m * 0.8 * (1 - 0.6 * np.minimum(1, duck * 3))
    mix /= max(1, np.abs(mix).max() / 0.95)
    wav = os.path.join(OUT, 'mix.wav'); A.write_wav(wav, mix)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', frames_pattern, '-i', wav,
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', outp], check=True)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--still', type=str); ap.add_argument('--render', action='store_true')
    ap.add_argument('--res', type=int, default=100); ap.add_argument('--samples', type=int, default=48)
    ap.add_argument('--range', type=str, help='f0-f1'); ap.add_argument('--chunk', type=str, help='i/n'); ap.add_argument('--mux', action='store_true')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    r.resolution_percentage = a.res; sc.cycles.samples = a.samples
    if a.still:
        for s in a.still.split(','):
            sc.frame_set(int(s)); r.filepath = os.path.join(OUT, f'still_{int(s):04d}.png')
            bpy.ops.render.render(write_still=True); print('wrote', r.filepath)
    if a.render:
        if a.chunk:
            i, n = map(int, a.chunk.split('/')); per = -(-NF // n)
            sc.frame_start, sc.frame_end = 1 + i * per, min(NF, (i + 1) * per)
        elif a.range:
            f0, f1_ = map(int, a.range.split('-')); sc.frame_start, sc.frame_end = f0, f1_
        r.filepath = os.path.join(OUT, 'frames', 'f'); bpy.ops.render.render(animation=True)
    if a.mux or (a.render and not a.range and not a.chunk):
        os.makedirs(os.path.join(HERE, 'video'), exist_ok=True); vp = os.path.join(HERE, 'video', 'x3d_test.mp4'); mux(os.path.join(OUT, 'frames', 'f%04d.png'), vp); print('video', vp)
