# Turns a 3D episode file (episodes3d/*.py) into an animated Blender scene, renders it and mixes the sound.
#   python3 anim3d/director.py episodes3d/e3d001.py --info
#   python3 anim3d/director.py episodes3d/e3d001.py --still 40,300 --res 25 --samples 8
#   python3 anim3d/director.py episodes3d/e3d001.py --render --chunk 3/20     (GitHub Actions)
#   python3 anim3d/director.py episodes3d/e3d001.py --mux                     (frames -> anim3d/video/<id>.mp4)
import sys, os, math, json, argparse, importlib.util, subprocess, random
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'engine'))
import numpy as np
import audiolib as A
from voices import spoken_text

FPS = 24
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument('ep'); ap.add_argument('--still'); ap.add_argument('--render', action='store_true'); ap.add_argument('--mux', action='store_true')
ap.add_argument('--chunk'); ap.add_argument('--range'); ap.add_argument('--res', type=int, default=100); ap.add_argument('--samples', type=int, default=14)
ap.add_argument('--info', action='store_true')
ARGS = ap.parse_args(argv)

spec = importlib.util.spec_from_file_location('ep', ARGS.ep); _m = importlib.util.module_from_spec(spec); spec.loader.exec_module(_m)
EP = _m.EP; EID = EP['id']
OUT = os.path.join(HERE, 'out', EID); os.makedirs(OUT, exist_ok=True)
VIDDIR = os.path.join(HERE, 'video'); os.makedirs(VIDDIR, exist_ok=True)

ACT_DUR = dict(wave=1.2, point_up=1.2, point=1.0, jump=0.9, shrug=1.0, high_five=1.1, coin=1.5, slap=1.3, shock=1.0, laugh=1.4,
               nod=0.8, shake=0.9, look_up=1.8, float=1.8, land=1.2, freeze=1.5, spin=1.0, think=1.4)
SFX_FOR = dict(jump='boing', high_five='pop', coin='coin', slap='slap', shock='gasp', float='whoosh', land='thud', spin='zip', wave=None)

# ---------------------------------------------------------------- pass 1: timeline (audio only, no Blender needed)
def plan():
    t = 0.4; beats = []; voice = []
    for si, sc in enumerate(EP['scenes']):
        pos = {c: tuple(p[:2]) for c, p in sc['cast'].items()}
        for bi, b in enumerate(sc['beats']):
            d = dict(b); d['scene'] = si; d['t0'] = t
            dur = 0.0
            if 'say' in b:
                a = A.tts(b.get('voice', b['say'][0]), spoken_text(b['say']))[0]  # 'voice': sneeze swaps voices
                d['audio'] = a; voice.append((t + 0.05, a)); dur = max(dur, len(a) / A.SR + b.get('gap', 0.3))
            if 'walk' in b:
                p0 = pos[b['walk']]; p1 = tuple(b['to']); dist = math.dist(p0, p1)
                run = b.get('run', dist > 2.2); spd = 2.3 if run else 1.25
                d['run'] = run; d['from'] = p0; dur = max(dur, dist / spd + 0.3, 0.8); pos[b['walk']] = p1
            acts = b.get('do')
            if acts:
                for act, who in norm_acts(b):
                    dur = max(dur, b.get('dur', ACT_DUR.get(act, 1.0)))
            if b.get('sky') and 'say' not in b: dur = max(dur, 2.2)
            if 'pause' in b: dur = max(dur, b['pause'])
            d['dur'] = max(dur, 0.5); t += d['dur']; beats.append(d)
        t += 0.0
    return beats, voice, t + 0.6

def norm_acts(b):
    acts = b.get('do')
    if not acts: return []
    if isinstance(acts, str): acts = [acts]
    out = []
    for a in acts:
        if isinstance(a, (list, tuple)): out.append((a[0], a[1] if len(a) > 1 else None))
        else: out.append((a, b.get('who') or (b['say'][0] if 'say' in b else None)))
    return out

BEATS, VOICE, END = plan()
NF = int(round(END * FPS)) + 1
F = lambda s: int(round(s * FPS)) + 1
if ARGS.info:
    for b in BEATS:
        print(int(b['t0'] * FPS) + 1, b['scene'], (b.get('say') or [b.get('walk') or b.get('do')])[0], b.get('cam', ''), (b.get('say') or ['', ''])[1][:30])
    print(f'{EID}: {END:.1f}s, {NF} frames, {len(BEATS)} beats'); sys.exit(0)

# ---------------------------------------------------------------- pass 2: Blender
import bpy
from mathutils import Vector
import lib3d as L

sc = L.reset(FPS, NF, EP.get('seed', 7))
names = sorted({c for s in EP['scenes'] for c in s['cast']})
CAST = L.build_cast(names)
L.build_world(EP.get('mood', 'happy'))
rnd = random.Random(EP.get('seed', 7))

def key(o, f, **kw):
    for k, v in kw.items():
        setattr(o, k, v); o.keyframe_insert(k, frame=f)

def face(dx, dy): return math.atan2(dx, -dy)

level = EP.get('start_level', 0)
def noam_scale(lv): return 0.9 ** lv

# character state
ST = {c: dict(pos=None, ang=0.0, z=0.0, scene=None) for c in names}
HIDE_Z = -50.0
for c, P in CAST.items():
    if c == 'noam': P['root'].scale = (noam_scale(level),) * 3
    key(P['root'], 1, location=(0, 0, HIDE_Z))
    key(P['mouth'], 1, scale=(0.6, 1, 0.02))

def head(c):
    P = CAST[c]; s = P['root'].scale[0]
    x, y = ST[c]['pos']; return Vector((x, y, ST[c]['z'] + P['head_h'] / P['size'] * s))

def set_angle(c, f, ang, turn=5):
    cur = ST[c]['ang']; ang = cur + ((ang - cur + math.pi) % (2 * math.pi) - math.pi)
    if abs(ang - cur) < 1e-3: return
    key(CAST[c]['root'], f, rotation_euler=(0, 0, cur)); key(CAST[c]['root'], f + turn, rotation_euler=(0, 0, ang)); ST[c]['ang'] = ang

def hold(c, f):
    o = CAST[c]['root']; bpy.context.scene.frame_set(f); key(o, f, location=o.location.copy())

def place_char(c, f, pos):
    hold(c, f - 1)
    ST[c]['pos'] = tuple(pos)
    key(CAST[c]['root'], f, location=(pos[0], pos[1], ST[c]['z']))

def hide_char(c, f):
    hold(c, f - 1)
    key(CAST[c]['root'], f, location=(0, 0, HIDE_Z)); ST[c]['scene'] = None

BUSY = {c: [] for c in names}   # frame ranges where hips/torso are animated (no idle there)
ARMBUSY = {c: [] for c in names}

def rest_arms(c, f):
    P = CAST[c]; key(P['armL'], f, rotation_euler=(0, -0.06, 0)); key(P['armR'], f, rotation_euler=(0, 0.06, 0))

# ---------------------------------------------------------------- actions
COINS = []
SFX = []
def sfx(name, t, g=0.6):
    if name: SFX.append((name, t, g))

def act(name, who, f0, others):
    global level
    P = CAST.get(who) if who else None
    t0 = (f0 - 1) / FPS
    sfx(SFX_FOR.get(name), t0 + 0.1)
    s = lambda side: 1 if side == 'L' else -1
    if name == 'wave':
        arm = P['armR']; ARMBUSY[who].append((f0, f0 + 30))
        for f in range(f0 + 4, f0 + 26, 3):
            key(arm, f, rotation_euler=(-0.25, 2.4 + 0.3 * math.sin((f - f0) * 0.9), 0))
        key(arm, f0, rotation_euler=(0, 0.06, 0)); key(arm, f0 + 30, rotation_euler=(0, 0.06, 0))
    elif name in ('point_up', 'think'):
        arm = P['armR']; ARMBUSY[who].append((f0, f0 + 30))
        key(arm, f0, rotation_euler=(0, 0.06, 0)); key(arm, f0 + 6, rotation_euler=(-0.25, 2.85, 0) if name == 'point_up' else (-2.2, 0.5, 0))
        key(arm, f0 + 24, rotation_euler=(-0.25, 2.85, 0) if name == 'point_up' else (-2.2, 0.5, 0)); key(arm, f0 + 32, rotation_euler=(0, 0.06, 0))
        if name == 'think':
            key(P['neck'], f0, rotation_euler=(0, 0, 0)); key(P['neck'], f0 + 6, rotation_euler=(0, 0.2, 0)); key(P['neck'], f0 + 30, rotation_euler=(0, 0, 0))
    elif name == 'point':
        arm = P['armR']; ARMBUSY[who].append((f0, f0 + 26))
        key(arm, f0, rotation_euler=(0, 0.06, 0)); key(arm, f0 + 5, rotation_euler=(-1.5, 0.2, 0)); key(arm, f0 + 20, rotation_euler=(-1.5, 0.2, 0)); key(arm, f0 + 26, rotation_euler=(0, 0.06, 0))
    elif name == 'jump':
        h = P['hips']; z = P['_hz']; BUSY[who].append((f0, f0 + 22))
        key(h, f0, location=(0, 0, z)); key(h, f0 + 3, location=(0, 0, z - 0.06)); key(h, f0 + 10, location=(0, 0, z + 0.45)); key(h, f0 + 18, location=(0, 0, z)); key(h, f0 + 21, location=(0, 0, z - 0.03)); key(h, f0 + 24, location=(0, 0, z))
        ARMBUSY[who].append((f0, f0 + 22))
        key(P['armL'], f0, rotation_euler=(0, -0.06, 0)); key(P['armL'], f0 + 10, rotation_euler=(-0.2, -2.6, 0)); key(P['armL'], f0 + 22, rotation_euler=(0, -0.06, 0))
        key(P['armR'], f0, rotation_euler=(0, 0.06, 0)); key(P['armR'], f0 + 10, rotation_euler=(-0.2, 2.6, 0)); key(P['armR'], f0 + 22, rotation_euler=(0, 0.06, 0))
    elif name == 'shrug':
        ARMBUSY[who].append((f0, f0 + 24))
        for side, sg in (('L', -1), ('R', 1)):
            a = P['arm' + side]; key(a, f0, rotation_euler=(0, 0.06 * sg, 0)); key(a, f0 + 6, rotation_euler=(-0.9, 0.9 * sg, 0)); key(a, f0 + 18, rotation_euler=(-0.9, 0.9 * sg, 0)); key(a, f0 + 24, rotation_euler=(0, 0.06 * sg, 0))
        key(P['neck'], f0, rotation_euler=(0, 0, 0)); key(P['neck'], f0 + 6, rotation_euler=(0, 0.25, 0)); key(P['neck'], f0 + 20, rotation_euler=(0, 0, 0))
    elif name == 'high_five':
        a, b = (who, others[0]) if others else (who, None)
        pairs = [(a, 'L', -1)] + ([(b, 'R', 1)] if b else [])
        for c, side, sg in pairs:
            arm = CAST[c]['arm' + side]; ARMBUSY[c].append((f0, f0 + 26))
            key(arm, f0, rotation_euler=(0, 0.06 * sg, 0)); key(arm, f0 + 8, rotation_euler=(-0.35, 2.5 * sg, 0)); key(arm, f0 + 16, rotation_euler=(-0.3, 2.3 * sg, 0)); key(arm, f0 + 26, rotation_euler=(0, 0.06 * sg, 0))
            h = CAST[c]['hips']; z = CAST[c]['_hz']; BUSY[c].append((f0 + 8, f0 + 22))
            key(h, f0 + 9, location=(0, 0, z)); key(h, f0 + 14, location=(0, 0, z + 0.12)); key(h, f0 + 19, location=(0, 0, z))
        SFX[-1] = ('pop', t0 + 8 / FPS, 0.6)
    elif name == 'coin':
        c = L.coin_obj(f'coin{len(COINS)}'); COINS.append(c)
        ang = ST[who]['ang']; x, y = ST[who]['pos']
        cx, cy = x + math.cos(ang) * 0.4, y + math.sin(ang) * 0.4 - 0.15
        for e in P['eyes']:
            key(e, f0, scale=(1, 1, 1)); key(e, f0 + 2, scale=(1, 1, 0.08)); key(e, f0 + 4, scale=(1, 1, 1))
        key(c, f0, location=(cx, cy, 25)); key(c, f0 + 6, location=(cx, cy, 5), rotation_euler=(0, 0, 0))
        key(c, f0 + 16, location=(cx, cy, 0.02), rotation_euler=(8, 0, 3)); key(c, f0 + 21, location=(cx, cy, 0.3), rotation_euler=(10, 0, 4))
        key(c, f0 + 26, location=(cx + 0.05, cy, 0.02), rotation_euler=(11.5, 0, 4.5)); key(c, f0 + 29, location=(cx + 0.06, cy, 0.08), rotation_euler=(12.4, 0, 4.6))
        key(c, f0 + 32, location=(cx + 0.07, cy, 0.0125), rotation_euler=(math.pi * 4, 0, 4.7))
        SFX[-1] = ('coin', t0 + 16 / FPS, 0.7)
    elif name == 'slap':   # Roi's big hand -> Noam shrinks one step (a cartoon gag)
        roi = CAST[who]; tgt = others[0] if others else 'noam'
        ARMBUSY[who].append((f0, f0 + 24))
        arm = roi['armR']; key(arm, f0, rotation_euler=(0, 0.06, 0)); key(arm, f0 + 8, rotation_euler=(-1.4, 1.1, 0)); key(arm, f0 + 11, rotation_euler=(-1.4, -0.5, 0)); key(arm, f0 + 24, rotation_euler=(0, 0.06, 0))
        n = CAST[tgt]; key(n['neck'], f0 + 10, rotation_euler=(0, 0, 0)); key(n['neck'], f0 + 12, rotation_euler=(0, 0, 0.5)); key(n['neck'], f0 + 22, rotation_euler=(0, 0, 0))
        if tgt == 'noam':
            s0 = noam_scale(level); level += 1; s1 = noam_scale(level)
            key(n['root'], f0 + 11, scale=(s0,) * 3); key(n['root'], f0 + 16, scale=(s1 * 0.92,) * 3); key(n['root'], f0 + 20, scale=(s1 * 1.03,) * 3); key(n['root'], f0 + 24, scale=(s1,) * 3)
            sfx('boing', t0 + 14 / FPS, 0.5)
        SFX[-2 if tgt == 'noam' else -1] = ('slap', t0 + 11 / FPS, 0.55)
    elif name == 'shock':
        for e in P['eyes']:
            key(e, f0, scale=(1, 1, 1)); key(e, f0 + 3, scale=(1.25, 1, 1.3)); key(e, f0 + 20, scale=(1.25, 1, 1.3)); key(e, f0 + 26, scale=(1, 1, 1))
        h = P['hips']; z = P['_hz']; BUSY[who].append((f0, f0 + 12))
        key(h, f0, location=(0, 0, z)); key(h, f0 + 4, location=(0, 0, z + 0.15)); key(h, f0 + 10, location=(0, 0, z))
    elif name == 'laugh':
        BUSY[who].append((f0, f0 + 34)); h = P['hips']; z = P['_hz']
        for i, f in enumerate(range(f0, f0 + 34, 4)):
            key(h, f, location=(0, 0, z + (0.05 if i % 2 else 0)))
            key(P['torso'], f, rotation_euler=(0.12 if i % 2 else 0.05, 0, 0))
        key(P['neck'], f0, rotation_euler=(0, 0, 0)); key(P['neck'], f0 + 6, rotation_euler=(-0.35, 0, 0)); key(P['neck'], f0 + 30, rotation_euler=(0, 0, 0))
    elif name in ('nod', 'shake'):
        n = P['neck']
        for i, f in enumerate(range(f0, f0 + 20, 4)):
            key(n, f, rotation_euler=((0.2 if i % 2 else -0.05) if name == 'nod' else 0, 0, (0.3 if i % 2 else -0.3) if name == 'shake' else 0))
        key(n, f0 + 22, rotation_euler=(0, 0, 0))
    elif name == 'look_up':
        dur = int(ACT_DUR['look_up'] * FPS)
        for c in [who] + list(others):
            n = CAST[c]['neck']; key(n, f0, rotation_euler=(0, 0, 0)); key(n, f0 + 8, rotation_euler=(-0.5, 0, 0)); key(n, f0 + dur - 6, rotation_euler=(-0.5, 0, 0)); key(n, f0 + dur + 2, rotation_euler=(0, 0, 0))
    elif name == 'float':
        x, y = ST[who]['pos']; z0 = ST[who]['z']; ST[who]['z'] = 1.0
        key(P['root'], f0, location=(x, y, z0)); key(P['root'], f0 + 36, location=(x, y, 1.0))
    elif name == 'land':
        x, y = ST[who]['pos']; z0 = ST[who]['z']; ST[who]['z'] = 0.0
        key(P['root'], f0, location=(x, y, z0)); key(P['root'], f0 + 18, location=(x, y, 0.0))
    elif name == 'spin':
        a = ST[who]['ang']; key(P['root'], f0, rotation_euler=(0, 0, a)); key(P['root'], f0 + 20, rotation_euler=(0, 0, a + 2 * math.pi))
        ST[who]['ang'] = a + 2 * math.pi
    elif name == 'freeze':
        BUSY[who].append((f0, f0 + int(ACT_DUR['freeze'] * FPS)))

def walk(c, f0, f1, p0, p1, run):
    P = CAST[c]; root = P['root']; BUSY[c].append((f0, f1 + 4)); ARMBUSY[c].append((f0, f1 + 4))
    d = Vector((p1[0] - p0[0], p1[1] - p0[1], 0)); ang = face(d.x, d.y)
    set_angle(c, f0, ang, 4)
    speed = 2.4 if run else 1.6
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, f1 - f0); u = u * u * (3 - 2 * u) * 0.3 + u * 0.7
        key(root, f, location=(p0[0] + d.x * u, p0[1] + d.y * u, ST[c]['z']))
        ph = (f - f0) / FPS * speed * 2 * math.pi
        amp = (0.75 if run else 0.45) * min(1, (f - f0) / 4, (f1 - f) / 4 + 0.15)
        key(P['legL'], f, rotation_euler=(math.sin(ph) * amp, 0, 0)); key(P['legR'], f, rotation_euler=(-math.sin(ph) * amp, 0, 0))
        key(P['armL'], f, rotation_euler=(-math.sin(ph) * amp * 0.9, -0.1, 0)); key(P['armR'], f, rotation_euler=(math.sin(ph) * amp * 0.9, 0.1, 0))
        key(P['hips'], f, location=(0, 0, P['_hz'] + abs(math.sin(ph)) * (0.05 if run else 0.025) * (amp > 0.1)))
        key(P['torso'], f, rotation_euler=((-0.15 if run else -0.04) * (amp > 0.1), 0, math.sin(ph) * 0.06))
    for part in ('legL', 'legR'): key(P[part], f1 + 4, rotation_euler=(0, 0, 0))
    rest_arms(c, f1 + 4); key(P['torso'], f1 + 4, rotation_euler=(0, 0, 0)); key(P['hips'], f1 + 4, location=(0, 0, P['_hz']))
    ST[c]['pos'] = tuple(p1)

def lipsync(c, f0, a):
    hop = A.SR // FPS
    e = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a), hop)])
    e = np.clip(e / (e.max() + 1e-6) * 1.6, 0, 1)
    P = CAST[c]
    key(P['mouth'], f0 - 1, scale=(0.6, 1, 0.02))
    for i, v in enumerate(e):
        key(P['mouth'], f0 + i, scale=(0.6 + 0.4 * v, 1, 0.02 + 0.98 * v))
        if i % 3 == 0:
            key(P['head'], f0 + i, rotation_euler=(math.sin(i * 0.4) * 0.05 * v, 0, math.sin(i * 0.23) * 0.06))
    key(P['mouth'], f0 + len(e) + 1, scale=(0.6, 1, 0.02)); key(P['head'], f0 + len(e) + 4, rotation_euler=(0, 0, 0))
    return len(e)

def talk_gesture(c, f0, n):
    if n < 30: return
    P = CAST[c]; side = rnd.choice('LR'); sg = 1 if side == 'L' else -1; arm = P['arm' + side]
    a, b = f0 + rnd.randint(2, 8), f0 + n - rnd.randint(4, 10)
    if any(x0 <= a <= x1 or x0 <= b <= x1 for x0, x1 in ARMBUSY[c]): return
    ARMBUSY[c].append((a, b + 8))
    pose = rnd.choice([(-0.9, -0.5 * sg, 0), (-0.6, -0.9 * sg, 0), (-1.1, -0.2 * sg, 0)])
    key(arm, a, rotation_euler=(0, -0.06 * sg, 0)); key(arm, a + 7, rotation_euler=pose)
    key(arm, (a + b) // 2, rotation_euler=(pose[0] * 0.8, pose[1] * 1.1, 0)); key(arm, b, rotation_euler=pose); key(arm, b + 8, rotation_euler=(0, -0.06 * sg, 0))

# ---------------------------------------------------------------- camera
cam_d = bpy.data.cameras.new('cam'); cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.4
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
tgt = L.empty('cam_target', (0, 0, 1))
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
cam_d.dof.focus_object = tgt
CAMKEYS = []   # (frame, pos, target, lens, cut)

def clamp(p, place):
    p = Vector(p)
    if L.PLACES[place]['inside']:
        r = math.hypot(p.x, p.y)
        if r > 2.3: p.x *= 2.3 / r; p.y *= 2.3 / r
        p.z = min(p.z, 3.0)
    else:
        if p.y < 3.25: p.y = 3.25          # stay in front of Noam's house
    return p

def cam_pose(preset, place, chars, subject=None):
    n = Vector((*L.PLACES[place]['normal'], 0)).normalized(); s = Vector((-n.y, n.x, 0))
    hs = [head(c) for c in chars] or [Vector((*L.PLACES[place]['center'], 1.2))]
    cen = sum(hs, Vector()) / len(hs)
    if preset == 'close':
        sub = subject or chars[0]; h = head(sub); t = h - Vector((0, 0, 0.28))
        a = ST[sub]['ang']; fv = Vector((math.sin(a), -math.cos(a), 0))
        dv = (n + fv * 1.3).normalized()
        p = t + dv * 2.05 * CAST[sub]['size'] + Vector((0, 0, 0.12)); lens = 26 if L.PLACES[place]['inside'] else 32
    elif preset == 'two':
        spread = max([(a - b).length for a in hs for b in hs] + [0.8])
        d = max(2.5, spread * 1.4 + 1.2); zs = [h.z for h in hs]; t = cen - Vector((0, 0, 0.2))
        t.z = (max(zs) + min(zs)) / 2 - 0.25
        p = cen + n * d + s * 0.15; p.z = t.z + 0.25
        lens = 28 - min(8, (max(zs) - min(zs)) * 8) - (4 if L.PLACES[place]['inside'] else 0)
    elif preset == 'wide':
        spread = max([(a - b).length for a in hs for b in hs] + [1.0])
        t = cen - Vector((0, 0, 0.45)); p = cen + n * (3.6 + spread * 0.8) + (s * 0.7 if L.PLACES[place]['inside'] else Vector()) + Vector((0, 0, 0.8 if not L.PLACES[place]['inside'] else 0.15)); lens = 24 if not L.PLACES[place]['inside'] else 19
    elif preset == 'low':
        t = cen - n * 0.6 + Vector((0, 0, 0.35)); p = cen + n * 2.7; p.z = 0.5; lens = 22
    elif preset == 'sky':
        t = cen - n * 5 + Vector((0, 0, 8.5)); p = cen + n * 1.7; p.z = 0.55; lens = 20
    else:
        raise ValueError(preset)
    return clamp(p, place), t, lens

def add_cam(f, pose, cut=False):
    CAMKEYS.append((f, pose[0].copy(), pose[1].copy(), pose[2], cut))

# ---------------------------------------------------------------- pass 3: animate beats
prev_scene = None; last_pose = None; last_preset = None; exchange = 0
for b in BEATS:
    si = b['scene']; S = EP['scenes'][si]; place = S['place']
    f0 = F(b['t0']); f1 = F(b['t0'] + b['dur'])
    if si != prev_scene:
        for c in names:
            if c in S['cast']:
                pc = S['cast'][c]; ST[c]['z'] = pc[2] if len(pc) > 2 else 0.0
                place_char(c, f0 - 1, pc[:2]); ST[c]['scene'] = si
            elif ST[c]['scene'] is not None:
                hide_char(c, f0 - 1)
        last_pose = None; exchange = 0
    present = [c for c in names if ST[c]['scene'] == si]
    anchor = (b['say'][0] if 'say' in b else None) or b.get('who') or b.get('walk')
    framing = [c for c in present if not anchor or math.dist(ST[c]['pos'], ST[anchor]['pos']) <= 3.0]
    speaker = b['say'][0] if 'say' in b else None
    to = b.get('to') or (None if not speaker else ('cam' if len(present) == 1 else min((c for c in present if c != speaker), key=lambda c: math.dist(ST[c]['pos'], ST[speaker]['pos']))))
    # facing
    nn = Vector((*L.PLACES[place]['normal'], 0)).normalized()
    fr = framing or present
    cen0 = sum((Vector((*ST[c]['pos'], 1.2)) for c in fr), Vector()) / max(1, len(fr)) if fr else Vector((*L.PLACES[place]['center'], 1.2))
    camp = clamp(cen0 + nn * 3.0, place)
    def cheat_face(c, target_xy):
        x, y = ST[c]['pos']; a1 = face(target_xy[0] - x, target_xy[1] - y); a2 = face(camp.x - x, camp.y - y)
        d = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        return a1 + d * 0.38
    if 'walk' in b:
        walk(b['walk'], f0, f0 + int((b['dur'] - 0.3) * FPS), b['from'], tuple(b['to']), b['run'])
        for c in present:
            if c != b['walk']: set_angle(c, f0 + 8, cheat_face(c, b['to']))
    elif speaker:
        if to == 'cam' or b.get('_skycut'):
            x, y = ST[speaker]['pos']; set_angle(speaker, f0, face(camp.x - x, camp.y - y))
        elif to in ST and ST[to]['pos']:
            set_angle(speaker, f0, cheat_face(speaker, ST[to]['pos']))
        for c in present:
            if c != speaker: set_angle(c, f0 + 3, cheat_face(c, ST[speaker]['pos']))
    # camera preset
    preset = b.get('cam')
    if 'walk' in b and not preset: preset = 'follow'
    if b.get('sky'): preset = 'sky'
    if not preset:
        if speaker and to == 'cam': preset = 'close'
        elif speaker:
            preset = 'wide' if (len(framing) > 2 and exchange == 0) else ('two' if exchange % 3 == 0 else 'close')
            exchange += 1
        else: preset = 'two' if len(framing) > 1 else 'close'
    subject = speaker or b.get('who') or (present[0] if present else None)
    # sky cutaway from inside: place camera outside looking up
    cut = si != prev_scene
    if preset == 'sky' and L.PLACES[place]['inside']:
        pose = (Vector((0.4, 4.2, 0.6)), Vector((0.2, 12.0, 9.0)), 20); cut = True
        add_cam(f0, pose, True); add_cam(f1 - 1, (pose[0] + Vector((0, 0.3, 0)), pose[1], 20)); last_pose = None
        b['_skycut'] = True
    elif preset == 'follow':
        c = b['walk']; p0, p1 = b['from'], tuple(b['to']); f1w = f0 + int((b['dur'] - 0.3) * FPS)
        n = Vector((*L.PLACES[place]['normal'], 0)).normalized()
        if not L.PLACES[place]['inside']:     # outside: track from the side so the house never squeezes the camera
            n = (Vector((-n.y, n.x, 0)) * 1.1 + n * 0.35).normalized()
        for k, f in enumerate(range(f0, f1w + 1, 6)):
            u = (f - f0) / max(1, f1w - f0); u = u * u * (3 - 2 * u) * 0.3 + u * 0.7
            w = Vector((p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u, 1.0))
            p = clamp(w + n * 2.6 + Vector((0, 0, 0.55)), place)
            add_cam(f, (p, w + Vector((0, 0, 0.1)), 26), cut and k == 0)
        last_pose = None
    else:
        pose = cam_pose(preset, place, framing, subject)
        if last_pose is None or cut:
            add_cam(f0, pose, cut)
        elif preset != last_preset or subject != b.get('_subj'):
            add_cam(f0, last_pose); add_cam(f0 + 10, pose)
        else:
            add_cam(f0, pose)
        dr = (pose[0] + (pose[1] - pose[0]) * 0.04, pose[1], pose[2])   # slow push in
        add_cam(f1 - 1, dr); last_pose = dr
    last_preset = preset; b['_subj'] = subject
    if speaker:
        n = lipsync(speaker, f0 + 1, b['audio'])
        if not norm_acts(b): talk_gesture(speaker, f0 + 1, n)
    for name, who in norm_acts(b):
        who = who or subject
        others = [c for c in present if c != who]
        if name == 'high_five' and b.get('with'): others = [b['with']]
        if name == 'slap': others = [b.get('with', 'noam')]
        act(name, who, f0, others)
    prev_scene = si
    b['f0'], b['f1'] = f0, f1

# idle breathing + blinks in the gaps
def busy(c, f, table): return any(a <= f <= z for a, z in table[c])
for c in names:
    P = CAST[c]; ph = rnd.uniform(0, 6)
    for f in range(1, NF + 1, 6):
        if busy(c, f, BUSY) or busy(c, f + 6, BUSY) or busy(c, f - 6, BUSY): continue
        t = f / FPS + ph
        key(P['torso'], f, rotation_euler=(0, math.sin(t * 1.3) * 0.02, math.sin(t * 0.9) * 0.03))
        key(P['hips'], f, location=(0, 0, P['_hz'] + math.sin(t * 2.1) * 0.006))
    if c != 'noam':     # Noam almost never blinks (that's the joke of his world)
        f = rnd.randint(30, 80)
        while f < NF - 5:
            for e in P['eyes']:
                if not any(abs(f - k) < 6 for k in []):
                    key(e, f - 1, scale=(1, 1, 1)); key(e, f + 1, scale=(1, 1, 0.08)); key(e, f + 3, scale=(1, 1, 1))
            f += rnd.randint(60, 110)

# camera keys
for f, p, t, lens, cut in sorted(CAMKEYS, key=lambda k: k[0]):
    if cut and f > 1:
        # hold the previous pose until the frame before the cut
        key(cam, f - 1, location=cam.location.copy()); key(tgt, f - 1, location=tgt.location.copy())
        cam_d.keyframe_insert('lens', frame=f - 1)
    key(cam, f, location=p); key(tgt, f, location=t); cam_d.lens = lens; cam_d.keyframe_insert('lens', frame=f)
# make cuts hard (constant interpolation on the key before each cut)
cut_frames = {f - 1 for f, *_r, cut in CAMKEYS if cut and f > 1}
for o in (cam, tgt, cam_d):
    for fc in L.fcurves(o):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in cut_frames: kp.interpolation = 'CONSTANT'

END_LEVEL = level
L.render_setup(ARGS.res, ARGS.samples)

# ---------------------------------------------------------------- sound + video
def title_png(text, path):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1920, 1080; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(os.path.join(ROOT, 'fonts', 'Fredoka.ttf'), 92)
    try: f.set_variation_by_name('Bold')
    except Exception: pass
    bb = d.textbbox((0, 0), text, font=f, direction='rtl', language='he'); w = bb[2] - bb[0]; h = bb[3] - bb[1]
    x, y = (W - w) // 2, int(H * 0.78)
    d.rounded_rectangle((x - 50, y - 30, x + w + 50, y + h + 50), 40, fill=(255, 255, 255, 235))
    d.text((x - bb[0], y - bb[1] + 4), text, font=f, fill=(255, 107, 53, 255), direction='rtl', language='he', stroke_width=0)
    im.save(path)

def mux():
    n = int(END * A.SR) + A.SR
    voice = np.zeros(n, np.float32)
    for t, a in VOICE:
        o = int(t * A.SR); voice[o:o + len(a)] += a[:n - o] * 0.9
    fx = np.zeros(n, np.float32)
    for name, t, g in SFX:
        s = A.sfx(name); o = int(t * A.SR); fx[o:o + len(s)] += s[:n - o] * g
    m = A.music(END + 1, seed=EP.get('seed', 1), mood=EP.get('music', 'happy'))[:n]
    duck = np.convolve((np.abs(voice) > 0.01).astype(float), np.ones(4000) / 4000, 'same')
    mix = voice + fx + m * 0.75 * (1 - 0.6 * np.minimum(1, duck * 3))
    mix /= max(1, np.abs(mix).max() / 0.95)
    wav = os.path.join(OUT, 'mix.wav'); A.write_wav(wav, mix)
    card = EP.get('title_card') or EP['title'].split('|')[0].strip()
    png = os.path.join(OUT, 'title.png'); title_png(card, png)
    outp = os.path.join(VIDDIR, f'{EID}.mp4')
    flt = "[1:v]format=rgba,fade=t=in:st=0.6:d=0.3:alpha=1,fade=t=out:st=3.4:d=0.4:alpha=1[t];[0:v][t]overlay=0:0:enable='between(t,0.6,3.9)'[v]"
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(OUT, 'frames', 'f%04d.png'),
                    '-loop', '1', '-t', '4', '-i', png, '-i', wav, '-filter_complex', flt, '-map', '[v]', '-map', '2:a',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', outp], check=True)
    json.dump(dict(id=EID, duration=END, end_level=END_LEVEL, title=EP.get('title'), frames=NF), open(os.path.join(VIDDIR, f'{EID}.json'), 'w'), ensure_ascii=False)
    print('video', outp)

r = sc.render
if ARGS.still:
    for s_ in ARGS.still.split(','):
        sc.frame_set(int(s_)); r.filepath = os.path.join(OUT, f'still_{int(s_):04d}.png')
        bpy.ops.render.render(write_still=True); print('wrote', r.filepath)
if ARGS.render:
    if ARGS.chunk:
        i, k = map(int, ARGS.chunk.split('/'))   # interleaved frames so slow scenes spread over all machines
        sc.frame_start, sc.frame_end, sc.frame_step = 1 + i, NF, k
    elif ARGS.range:
        a_, b_ = map(int, ARGS.range.split('-')); sc.frame_start, sc.frame_end = a_, b_
    r.filepath = os.path.join(OUT, 'frames', 'f')
    if sc.frame_start <= sc.frame_end: bpy.ops.render.render(animation=True)
if ARGS.mux:
    mux()
print(f'{EID}: {END:.1f}s {NF} frames, end level {END_LEVEL}')
