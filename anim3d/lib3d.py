# Building blocks for the 3D version of "העולם של נועם": materials, characters, the world, lights, render setup.
import bpy, math, os, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

def reset(fps, nframes, seed=7):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = fps; sc.frame_start = 1; sc.frame_end = nframes
    random.seed(seed)
    return sc

def scene(): return bpy.context.scene

# ---------------------------------------------------------------- materials & primitives
_mats = {}
def mat(name, color, rough=0.5, sss=0.0, coat=0.0, sheen=0.0, emit=None, emit_strength=0.0, metal=0.0):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = tuple(v / 255 for v in color)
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
    _mats[name] = m
    return m

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def add_bevel(o, w, seg=5):
    m = o.modifiers.new('bevel', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'NONE'
    smooth(o); return m

def rbox(name, size, loc, m, parent=None, r=0.3, seg=5):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o.location = loc
    add_bevel(o, min(size) * r, seg)
    o.data.materials.append(m)
    if parent: o.parent = parent
    return o

def sphere(name, r, loc, m, parent=None, scale=(1, 1, 1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object; o.name = name; o.scale = scale; smooth(o)
    o.data.materials.append(m)
    if parent: o.parent = parent
    return o

def cyl(name, r, depth, loc, m, parent=None, rot=(0, 0, 0), bevel=0.0, verts=48, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name
    if bevel: add_bevel(o, bevel, 4)
    else: smooth(o)
    o.data.materials.append(m)
    if parent: o.parent = parent
    return o

def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None); scene().collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o

def bake_scale(o):
    """apply object scale into the mesh, keep origin."""
    s = o.scale.copy(); o.scale = (1, 1, 1)
    for v in o.data.vertices: v.co = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z))

# ---------------------------------------------------------------- characters
CAST = {
    'noam':   dict(skin=(244, 199, 155), shirt=(255, 107, 53), pants=(38, 62, 120), hair=(84, 52, 30), shoes=(250, 250, 250),
                   iris=(110, 70, 40), hairstyle='tuft', size=1.0),
    'yoav':   dict(skin=(198, 139, 89), shirt=(59, 178, 115), pants=(107, 114, 128), hair=(30, 30, 36), shoes=(255, 200, 60),
                   iris=(60, 40, 25), hairstyle='curls', glasses=True, hood=True, tall=1.12, size=1.0),
    'maayan': dict(skin=(250, 210, 170), shirt=(166, 108, 255), pants=(166, 108, 255), hair=(150, 95, 50), shoes=(255, 105, 180),
                   iris=(90, 60, 35), hairstyle='pigtails', dress=True, size=0.78),
    'roi':    dict(skin=(232, 180, 140), shirt=(192, 40, 48), pants=(44, 62, 80), hair=(20, 20, 24), shoes=(40, 40, 40),
                   iris=(50, 35, 25), hairstyle='flat', eyes='smug', bighand=True, hood=True, tall=1.15, wide=1.18, size=1.18),
    'dad':    dict(skin=(236, 190, 150), shirt=(90, 120, 160), pants=(60, 60, 70), hair=(120, 120, 125), shoes=(30, 30, 30),
                   iris=(70, 50, 35), hairstyle='bald', mustache=True, tall=1.2, wide=1.15, size=1.3),
    'mom':    dict(skin=(240, 196, 160), shirt=(20, 160, 150), pants=(20, 160, 150), hair=(120, 40, 30), shoes=(240, 240, 240),
                   iris=(60, 110, 70), hairstyle='bun', dress=True, tall=1.15, size=1.25),
}

def character(name, skin, shirt, pants, hair, shoes, iris, tall=1.0, wide=1.0, hairstyle='tuft', glasses=False, hood=False,
              dress=False, bighand=False, mustache=False, eyes='wide', size=1.0):
    INKM = mat('ink', (28, 24, 38), 0.4)
    WHITE_EYE = mat('eye', (250, 250, 248), 0.08, coat=1)
    PUPIL = mat('pupil', (12, 10, 14), 0.05, coat=1)
    SPARK = mat('spark', (255, 255, 255), 0.0, emit=(255, 255, 255), emit_strength=6)
    MOUTH = mat('mouth', (120, 32, 42), 0.35)
    CHEEK = mat('cheek', (255, 150, 150), 0.6)
    BUTTON = mat('button', (230, 30, 40), 0.2, coat=1)
    S = mat(f'{name}_skin', skin, 0.45, sss=0.2)
    SH = mat(f'{name}_shirt', shirt, 0.75, sheen=0.4)
    PA = mat(f'{name}_pants', pants, 0.8, sheen=0.3)
    HA = mat(f'{name}_hair', hair, 0.55, coat=0.2)
    SO = mat(f'{name}_shoes', shoes, 0.35, coat=0.6)
    IR = mat(f'{name}_iris', iris, 0.15, coat=1)
    root = empty(f'{name}_root', (0, 0, 0)); root.scale = (size, size, size)
    hip_h = 0.46 * tall * (0.85 if dress else 1)
    hips = empty(f'{name}_hips', (0, 0, hip_h), root)
    P = dict(root=root, hips=hips, size=size, _hz=hip_h, name=name)
    for side, sx in (('L', 1), ('R', -1)):
        lp = empty(f'{name}_leg{side}', (0.12 * sx * wide, 0, 0), hips)
        rbox(f'{name}_thigh{side}', (0.17, 0.19, hip_h - 0.06), (0, 0, hip_h / 2 + 0.03 - hip_h), S if dress else PA, lp, r=0.35)
        rbox(f'{name}_shoe{side}', (0.21, 0.3, 0.11), (0, -0.04, 0.055 - hip_h), SO, lp, r=0.45)
        P[f'leg{side}'] = lp
    torso_h = 0.5 * tall
    torso = empty(f'{name}_torso', (0, 0, 0), hips)
    if dress:
        d = cyl(f'{name}_dress', 0.4 * wide, torso_h + 0.12, (0, 0, torso_h / 2 - 0.08), SH, torso, verts=4, r2=0.24 * wide, bevel=0.05)
        d.rotation_euler = (0, 0, math.pi / 4); d.scale = (1, 0.8, 1)
    else:
        rbox(f'{name}_body', (0.54 * wide, 0.34 * wide ** 0.5, torso_h), (0, 0, torso_h / 2 - 0.02), SH, torso, r=0.28)
        rbox(f'{name}_belt', (0.55 * wide, 0.35 * wide ** 0.5, 0.09), (0, 0, 0.0), PA, torso, r=0.4)
        rbox(f'{name}_pocket', (0.13, 0.03, 0.11), (0.13 * wide, -0.175 * wide ** 0.5, torso_h * 0.7),
             mat(f'{name}_pk', tuple(int(v * 0.85) for v in shirt), 0.8), torso, r=0.3)
    cyl(f'{name}_button', 0.065, 0.05, (0, 0.18 * wide ** 0.5, torso_h * 0.55), BUTTON, torso, rot=(math.pi / 2, 0, 0), bevel=0.015)
    P['torso'] = torso
    for side, sx in (('L', 1), ('R', -1)):
        ap = empty(f'{name}_arm{side}', (0.34 * sx * wide, 0, torso_h - 0.08), torso)
        rbox(f'{name}_sleeve{side}', (0.16, 0.16, 0.2), (0, 0, -0.07), SH, ap, r=0.4)
        rbox(f'{name}_forearm{side}', (0.12, 0.12, 0.24), (0, 0, -0.26), S, ap, r=0.45)
        hr = 0.085 * (2.0 if bighand and side == 'R' else 1)
        sphere(f'{name}_hand{side}', hr, (0, 0, -0.41 - (hr - 0.085)), S, ap)
        P[f'arm{side}'] = ap
    neck = empty(f'{name}_neck', (0, 0, torso_h - 0.02), torso)
    hz = 0.33
    head = empty(f'{name}_head', (0, 0, 0), neck)
    rbox(f'{name}_skull', (0.64, 0.58, 0.58), (0, 0, hz), S, head, r=0.3)
    P['head'] = head; P['neck'] = neck
    smug = eyes == 'smug'
    eyes = []; lids = []
    for sx in (1, -1):
        ex = 0.135 * sx
        e = empty(f'{name}_eye{sx}', (ex, -0.285, hz + 0.05), head)
        sphere(f'{name}_white{sx}', 1, (0, 0, 0), WHITE_EYE, e, scale=(0.105, 0.05, 0.125))
        sphere(f'{name}_iris{sx}', 1, (0.005 * sx, -0.03, -0.005), IR, e, scale=(0.068, 0.03, 0.075))
        sphere(f'{name}_pupil{sx}', 1, (0.005 * sx, -0.048, -0.005), PUPIL, e, scale=(0.036, 0.02, 0.04))
        sphere(f'{name}_spark{sx}', 0.016, (0.025, -0.062, 0.03), SPARK, e)
        eyes.append(e)
        if smug:
            lid = sphere(f'{name}_lid{sx}', 1, (0, -0.005, 0.035), S, e, scale=(0.115, 0.06, 0.07))
            lids.append(lid)
        brow = rbox(f'{name}_brow{sx}', (0.13, 0.035, 0.035), (ex, -0.295, hz + 0.2), HA if hairstyle != 'bald' else mat('ink2', (60, 50, 50), 0.6), head, r=0.45)
        sphere(f'{name}_cheek{sx}', 1, (0.22 * sx, -0.27, hz - 0.09), CHEEK, head, scale=(0.06, 0.02, 0.04))
    P['eyes'] = eyes
    smile = sphere(f'{name}_smile', 1, (0, -0.292, hz - 0.13), MOUTH, head, scale=(0.075, 0.02, 0.012))
    bake_scale(smile)
    for v in smile.data.vertices: v.co.z += 6.0 * v.co.x ** 2
    mouth = empty(f'{name}_mouth', (0, -0.285, hz - 0.12), head)
    sphere(f'{name}_lips', 1, (0, 0, -0.035), MOUTH, mouth, scale=(0.06, 0.022, 0.045))
    sphere(f'{name}_tongue', 1, (0, -0.012, -0.06), mat(f'{name}_tg', (240, 110, 120), 0.4), mouth, scale=(0.04, 0.02, 0.018))
    mouth.scale = (0.6, 1, 0.02)
    P['mouth'] = mouth
    if mustache:
        rbox(f'{name}_stache', (0.26, 0.06, 0.07), (0, -0.3, hz - 0.06), mat('stache', (70, 60, 60), 0.7), head, r=0.45)
    if hairstyle == 'tuft':
        rbox(f'{name}_hairtop', (0.67, 0.61, 0.13), (0, 0.01, hz + 0.29), HA, head, r=0.4)
        for i, (x, z, rot) in enumerate([(-0.2, 0.36, 0.25), (0.0, 0.38, -0.1), (0.2, 0.35, -0.3)]):
            rbox(f'{name}_chunk{i}', (0.24, 0.5, 0.12), (x, -0.03, hz + z), HA, head, r=0.45)
        rbox(f'{name}_fringe', (0.62, 0.1, 0.1), (0, -0.28, hz + 0.25), HA, head, r=0.45)
        for sx in (1, -1):
            rbox(f'{name}_side{sx}', (0.06, 0.3, 0.22), (0.32 * sx, 0.05, hz + 0.17), HA, head, r=0.45)
        rbox(f'{name}_back', (0.66, 0.12, 0.36), (0, 0.27, hz + 0.12), HA, head, r=0.35)
        rbox(f'{name}_ant1', (0.06, 0.06, 0.18), (0.05, 0, hz + 0.45), HA, head, r=0.45)
        rbox(f'{name}_ant2', (0.13, 0.06, 0.06), (0.1, 0, hz + 0.53), HA, head, r=0.45)
    elif hairstyle == 'curls':
        rnd = random.Random(name)
        for i in range(26):
            x = rnd.uniform(-0.3, 0.3); y = rnd.uniform(-0.25, 0.28)
            rbox(f'{name}_curl{i}', (0.15, 0.15, 0.13), (x, y, hz + 0.3 + rnd.uniform(-0.02, 0.06)), HA, head, r=0.45, seg=3)
        rbox(f'{name}_hairback', (0.66, 0.14, 0.3), (0, 0.26, hz + 0.15), HA, head, r=0.4)
    elif hairstyle == 'pigtails':
        rbox(f'{name}_hairtop', (0.68, 0.62, 0.14), (0, 0.01, hz + 0.29), HA, head, r=0.4)
        rbox(f'{name}_fringe', (0.62, 0.1, 0.12), (0, -0.28, hz + 0.24), HA, head, r=0.45)
        rbox(f'{name}_back', (0.66, 0.12, 0.42), (0, 0.27, hz + 0.1), HA, head, r=0.35)
        BAND = mat('band', (255, 105, 180), 0.4, coat=0.5)
        for sx in (1, -1):
            rbox(f'{name}_tail{sx}', (0.2, 0.2, 0.2), (0.42 * sx, 0.05, hz + 0.22), HA, head, r=0.4)
            rbox(f'{name}_bandb{sx}', (0.07, 0.12, 0.12), (0.33 * sx, 0.05, hz + 0.22), BAND, head, r=0.45)
    elif hairstyle == 'flat':
        rbox(f'{name}_hairtop', (0.68, 0.62, 0.12), (0, 0.01, hz + 0.3), HA, head, r=0.3)
        f = rbox(f'{name}_fringe', (0.7, 0.12, 0.14), (0.04, -0.28, hz + 0.24), HA, head, r=0.35)
        f.rotation_euler = (0, 0.18, 0)
        rbox(f'{name}_back', (0.66, 0.12, 0.38), (0, 0.27, hz + 0.12), HA, head, r=0.35)
        for sx in (1, -1):
            rbox(f'{name}_side{sx}', (0.06, 0.4, 0.26), (0.32 * sx, 0.04, hz + 0.16), HA, head, r=0.45)
    elif hairstyle == 'bald':
        for sx in (1, -1):
            rbox(f'{name}_side{sx}', (0.07, 0.45, 0.2), (0.32 * sx, 0.05, hz + 0.08), HA, head, r=0.45)
        rbox(f'{name}_back', (0.6, 0.08, 0.2), (0, 0.29, hz + 0.06), HA, head, r=0.4)
    elif hairstyle == 'bun':
        rbox(f'{name}_hairtop', (0.68, 0.62, 0.14), (0, 0.01, hz + 0.29), HA, head, r=0.4)
        rbox(f'{name}_fringe', (0.62, 0.1, 0.12), (0, -0.28, hz + 0.24), HA, head, r=0.45)
        rbox(f'{name}_back', (0.66, 0.12, 0.46), (0, 0.27, hz + 0.08), HA, head, r=0.35)
        for sx in (1, -1):
            rbox(f'{name}_side{sx}', (0.07, 0.5, 0.4), (0.33 * sx, 0.02, hz + 0.08), HA, head, r=0.45)
        rbox(f'{name}_bun', (0.26, 0.26, 0.26), (0, 0.05, hz + 0.47), HA, head, r=0.35)
    if glasses:
        for sx in (1, -1):
            ex = 0.135 * sx
            for (w, h, dx, dz) in ((0.2, 0.025, 0, 0.095), (0.2, 0.025, 0, -0.095), (0.025, 0.21, 0.1, 0), (0.025, 0.21, -0.1, 0)):
                rbox(f'{name}_gl{sx}{dx}{dz}', (w, 0.03, h), (ex + dx, -0.33, hz + 0.05 + dz), INKM, head, r=0.45, seg=3)
        rbox(f'{name}_bridge', (0.08, 0.03, 0.025), (0, -0.33, hz + 0.07), INKM, head, r=0.45, seg=3)
    if hood:
        rbox(f'{name}_hood', (0.5 * wide, 0.18, 0.22), (0, 0.24, -0.02), SH, neck, r=0.45)
    for part in ('legL', 'legR', 'armL', 'armR', 'torso', 'head', 'neck', 'root'):
        P[part].rotation_mode = 'XYZ'
    P['head_h'] = (hip_h + torso_h + hz) * size
    return P

def build_cast(names):
    return {n: character(n, **CAST[n]) for n in names}

# ---------------------------------------------------------------- the world
R, WALL, HH = 2.6, 0.16, 3.4
PLACES = {
    # stage: where the camera looks from (unit vector from the action toward the camera)
    'room':   dict(normal=(0.0, -1.0), center=(0.0, -0.2), inside=True),
    'street': dict(normal=(0.25, -1.0), center=(0.3, 5.6), inside=False),
}

def build_world(mood='happy'):
    sc = scene()
    MUG_IN = mat('mug_in', (250, 238, 214), 0.25, coat=0.6)
    MUG_OUT = mat('mug_out', (64, 178, 190), 0.12, coat=1)
    WOOD = mat('wood', (196, 140, 92), 0.55)
    RUG = mat('rug', (240, 120, 110), 0.95, sheen=0.6)
    INKM = mat('ink', (28, 24, 38), 0.4)
    bpy.ops.mesh.primitive_cylinder_add(radius=R + WALL, depth=HH, location=(0, 0, HH / 2), vertices=96)
    house = bpy.context.object; house.name = 'house'
    house.data.materials.append(MUG_OUT); house.data.materials.append(MUG_IN); smooth(house)
    def cutter(name, size, loc, kind='box', rot=(0, 0, 0)):
        if kind == 'box':
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=size[0], depth=size[1], location=loc, rotation=rot, vertices=64); o = bpy.context.object
        o.name = name; o.display_type = 'WIRE'; o.hide_render = True; return o
    inner = cutter('inner', (R, HH - 0.2), (0, 0, (HH - 0.2) / 2 - 0.01), 'cyl'); inner.data.materials.append(MUG_IN)
    cuts = [inner, cutter('doorbox', (1.15, 1.0, 1.55), (0, R, 0.775)),
            cutter('doortop', (0.575, 1.0), (0, R, 1.55), 'cyl', rot=(math.pi / 2, 0, 0)),
            cutter('win', (0.45, 1.2), (R, 0, 1.75), 'cyl', rot=(0, math.pi / 2, 0)),
            cutter('win2', (0.4, 1.2), (-R * 0.7, -R * 0.7, 1.8), 'cyl', rot=(0, math.pi / 2, -math.pi / 4))]
    for c in cuts:
        m = house.modifiers.new(c.name, 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
        m.material_mode = 'TRANSFER' if c is inner else 'INDEX'
    b = add_bevel(house, 0.04, 3); b.limit_method = 'ANGLE'; b.angle_limit = math.radians(40)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.85, minor_radius=0.2, location=(-R - WALL - 0.75, 0.4, 1.7), rotation=(math.pi / 2, 0, 0))
    h = bpy.context.object; smooth(h); h.data.materials.append(MUG_OUT); h.modifiers.new('sub', 'SUBSURF').levels = 1
    bpy.ops.mesh.primitive_torus_add(major_radius=R + WALL, minor_radius=0.06, location=(0, 0, 0.04), major_segments=96)
    o = bpy.context.object; smooth(o); o.data.materials.append(mat('rim', (250, 250, 250), 0.1, coat=1))
    # interior
    cyl('floor', R, 0.06, (0, 0, 0.0), WOOD)
    cyl('rug', 1.3, 0.03, (0.1, -0.3, 0.04), RUG, bevel=0.012)
    rbox('bedframe', (0.9, 1.8, 0.35), (-1.5, 0.4, 0.2), WOOD, r=0.2)
    rbox('mattress', (0.85, 1.7, 0.2), (-1.5, 0.4, 0.45), mat('matt', (245, 245, 240), 0.8), r=0.4)
    rbox('blanket', (0.9, 1.2, 0.12), (-1.5, 0.65, 0.56), mat('bed', (90, 120, 200), 0.85, sheen=0.5), r=0.45)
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
    poster = rbox('poster', (0.9, 0.03, 0.65), (-1.85, 1.75, 1.9), mat('poster', (255, 245, 200), 0.6), r=0.1)
    poster.rotation_euler = (0, 0, math.radians(-45))
    for i in range(3):
        s = sphere(f'pc{i}', 0.09, (0, 0, 0), mat('pcl', (110, 170, 240), 0.6), poster, scale=(1.3, 0.3, 0.8))
        s.location = (-0.2 + i * 0.18, -0.03, 0.05 + 0.04 * (i % 2))
    cyl('ceilinglamp', 0.22, 0.06, (0, 0, HH - 0.25), mat('cl', (255, 240, 210), 0.3, emit=(255, 225, 180), emit_strength=4), bevel=0.02)
    # outside: the top rack
    GROUND = mat('ground', (236, 238, 242), 0.35, coat=0.3)
    ROD = mat('rod', (250, 250, 252), 0.18, coat=1)
    bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, -0.02)); bpy.context.object.data.materials.append(GROUND)
    for i in range(-30, 31):
        y = i * 1.4
        if abs(y) < R + 0.3: continue
        cyl(f'rodx{i}', 0.045, 160, (0, y, 0.0), ROD, rot=(0, math.pi / 2, 0), verts=16)
    for i in range(-12, 13):
        cyl(f'rody{i}', 0.06, 160, (i * 4.5, 0, 0.0), ROD, rot=(math.pi / 2, 0, 0), verts=16)
    for row, y in enumerate((11.0, 17.0)):
        for i in range(-14, 15):
            x = i * 1.3 + (0.65 if row else 0)
            cyl(f'tine{row}_{i}', 0.07, 2.6 + row, (x, y, 1.3 + row / 2), ROD, verts=16)
            sphere(f'tinecap{row}_{i}', 0.07, (x, y, 2.6 + row), ROD, seg=12)
    GLAZES = [(255, 170, 60), (230, 90, 110), (130, 110, 230), (250, 220, 90), (90, 200, 150), (240, 240, 235), (80, 150, 230)]
    WINDOW = mat('window', (255, 220, 150), 0.3, emit=(255, 205, 130), emit_strength=5)
    rnd = random.Random(7)
    for (x, y) in [(-6, 6), (5.5, 9.5), (-2, 14), (9, 3), (-10, 12), (3, 20), (12, 14), (-8, -2), (14, 24), (-14, 22), (7, -6)]:
        r = rnd.uniform(1.8, 2.6); hgt = rnd.uniform(2.8, 3.8); col = rnd.choice(GLAZES); rot = rnd.uniform(0, 6.28)
        m = mat(f'glaze{x}{y}', col, 0.12, coat=1)
        cyl(f'nh{x}_{y}', r, hgt, (x, y, hgt / 2), m, bevel=0.06, verts=64)
        bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.4, minor_radius=r * 0.08,
                                         location=(x + math.cos(rot) * r * 1.2, y + math.sin(rot) * r * 1.2, hgt * 0.5), rotation=(math.pi / 2, 0, rot + math.pi / 2))
        hh = bpy.context.object; smooth(hh); hh.data.materials.append(m)
        d = rot + math.pi
        rbox(f'nd{x}{y}', (0.7, 0.12, 1.3), (x + math.cos(d) * r, y + math.sin(d) * r, 0.65), mat('ndm', (120, 80, 50), 0.6), r=0.3).rotation_euler = (0, 0, d + math.pi / 2)
        for k in (-0.7, 0.7):
            a = d + k
            o = sphere(f'nw{x}{y}{k}', 0.25, (x + math.cos(a) * r, y + math.sin(a) * r, hgt * 0.6), WINDOW)
            o.scale = (0.25, 1, 1); o.rotation_euler = (0, 0, a)
    STEEL = mat('steel', (200, 205, 212), 0.32, metal=1)
    for (loc, size) in [((0, 70, 12), (200, 1, 26)), ((0, -60, 12), (200, 1, 26)), ((55, 0, 12), (1, 200, 26)), ((-55, 0, 12), (1, 200, 26))]:
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = size; o.data.materials.append(STEEL)
    for i in range(-20, 21):
        rbox(f'rib{i}', (0.6, 0.6, 26), (i * 5, 69.3, 12), STEEL, r=0.4, seg=3)
    SPOON = mat('spoon', (220, 225, 232), 0.12, metal=1)
    cyl('spoonpost', 0.05, 3.2, (2.6, 4.3, 1.6), SPOON, verts=24)
    sphere('spoonhead', 0.35, (2.6, 4.3, 3.35), SPOON, scale=(0.7, 0.35, 1))
    sphere('spoonlight', 0.12, (2.6, 4.15, 3.15), WINDOW)
    # sky ceiling and clouds
    sky = bpy.data.materials.new('sky'); sky.use_nodes = True
    nt = sky.node_tree; nt.nodes.clear()
    outn = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    grad = nt.nodes.new('ShaderNodeTexGradient'); ramp = nt.nodes.new('ShaderNodeValToRGB'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.004, 0.004, 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    gray = mood == 'gray'; sad = mood == 'sad'
    c0 = (0.1, 0.32, 0.95, 1) if not (gray or sad) else (0.25, 0.28, 0.36, 1)
    c1 = (0.38, 0.62, 1.0, 1) if not (gray or sad) else (0.45, 0.48, 0.55, 1)
    ramp.color_ramp.elements[0].color = c0; ramp.color_ramp.elements[1].color = c1
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], grad.inputs['Vector'])
    nt.links.new(grad.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    em.inputs['Strength'].default_value = 1.2; nt.links.new(em.outputs['Emission'], outn.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 22)); bpy.context.object.data.materials.append(sky)
    CLOUD_W = mat('cloudw', (255, 255, 255), 0.9, emit=(255, 255, 255), emit_strength=0.6, sss=0.3)
    CLOUD_B = mat('cloudb', (78, 80, 94), 0.9)
    def cloud(cx, cy, cz, size, m, n=9):
        for i in range(n):
            a = i / n * 2 * math.pi; rr = size * rnd.uniform(0.35, 0.6)
            sphere(f'cl{cx}{cy}{i}', rr, (cx + math.cos(a) * size * 0.7 * rnd.uniform(0.6, 1.1), cy + math.sin(a) * size * 0.3, cz + rnd.uniform(-0.2, 0.3) * size), m, seg=24)
        sphere(f'clc{cx}{cy}', size * 0.75, (cx, cy, cz + size * 0.25), m, seg=24)
    ws, bs = {'happy': (1.0, 1.0), 'sad': (0.45, 2.0), 'gray': (0.8, 1.6)}.get(mood, (1, 1))
    for (x, y, z, s) in [(1, 20, 13, 4.5), (-8, 26, 15, 3.8), (11, 19, 12.5, 3.4), (-2, 36, 17, 5), (18, 30, 15, 4)]:
        cloud(x, y, z, s * ws, CLOUD_W)
    for (x, y, z, s) in [(-24, 24, 17, 3.0), (-30, 32, 18, 2.4), (-18, 36, 18.5, 2.0)]:
        cloud(x * (0.6 if bs > 1 else 1), y, z, s * bs, CLOUD_B, n=8)
    # lights
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.32, 0.52, 1.0, 1) if mood == 'happy' else (0.4, 0.44, 0.55, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.5 if mood == 'happy' else 2.5; sun.angle = math.radians(8); sun.color = (1, 0.96, 0.9)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(25))
    def light(name, kind, loc, energy, color, size=1.0, rot=(0, 0, 0)):
        l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color
        if kind == 'AREA': l.size = size
        if kind == 'POINT': l.shadow_soft_size = size
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
    light('roomkey', 'POINT', (0.6, -1.2, 2.6), 280, (1, 0.85, 0.65), 0.6)
    light('lamp', 'POINT', (1.85, 1.2, 1.2), 35, (1, 0.75, 0.45), 0.1)
    light('winlight', 'AREA', (R - 0.3, 0, 1.75), 80, (0.85, 0.92, 1), 0.9, rot=(0, math.radians(-90), 0))
    light('fill_in', 'AREA', (-0.6, -2.0, 1.4), 70, (0.9, 0.9, 1), 1.2, rot=(math.radians(80), 0, math.radians(-15)))
    light('rim_out', 'AREA', (2.5, 8.5, 3.0), 300, (1, 0.95, 0.9), 3, rot=(math.radians(-60), 0, math.radians(160)))

def coin_obj(name):
    COIN = mat('coin', (255, 200, 60), 0.25, metal=1)
    c = cyl(name, 0.09, 0.025, (0, 0, -5), COIN, bevel=0.008); c.rotation_mode = 'XYZ'; return c

# ---------------------------------------------------------------- render setup
def render_setup(res=100, samples=14):
    sc = scene(); r = sc.render
    r.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.use_fast_gi = True
    sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 4; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y = 1920, 1080; r.resolution_percentage = res
    r.use_motion_blur = True; r.motion_blur_shutter = 0.4
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    r.image_settings.file_format = 'PNG'

def fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in layer.strips:
            for bag in getattr(strip, 'channelbags', []):
                out += list(bag.fcurves)
    return out
