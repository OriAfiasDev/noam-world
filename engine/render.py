# Renderer for "העולם של נועם". Usage:
#   python3 render.py episodes/ep001.py [--stills 1,5,9] [--out videos/]
import sys, os, json, math, re, argparse, importlib.util, subprocess, tempfile, random
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from chars import draw_char, CAST, INK, cloud, shade
import audiolib as A
from voices import spoken_text

ROOT = os.path.abspath(os.path.join(HERE, '..'))
FONT = os.path.join(ROOT, 'fonts', 'Fredoka.ttf')
FPS = 30
LEVELS = [(1.0, 'גובה מלא'), (0.82, 'גובה של ארון'), (0.66, 'גובה של כיסא'), (0.5, 'גובה של קרטון חלב'),
          (0.38, 'גובה של ספל'), (0.28, 'גובה של כפית'), (0.2, 'גובה של קוביית סוכר')]
SCALE = {'noam': 1.0, 'yoav': 1.0, 'maayan': 0.86, 'roi': 1.08, 'dad': 1.08, 'mom': 1.02}
NAME = {'noam': 'נועם', 'yoav': 'יואב', 'maayan': 'מעיין', 'roi': 'רועי', 'dad': 'אבא', 'mom': 'אמא', 'teacher': 'המורה'}
SUBCOL = {'noam': (255, 170, 120), 'yoav': (140, 230, 170), 'maayan': (210, 170, 255), 'roi': (255, 130, 130),
          'dad': (160, 190, 230), 'mom': (120, 230, 220), 'teacher': (255, 230, 120)}
NIQQUD = re.compile('[\u0591-\u05C7]')

_fonts = {}
def F(size, var='Bold'):
    k = (size, var)
    if k not in _fonts:
        f = ImageFont.truetype(FONT, size); f.set_variation_by_name(var); _fonts[k] = f
    return _fonts[k]

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def elastic(x):
    x = max(0, min(1, x))
    return 1 if x >= 1 else 1 - math.cos(x * math.pi * 3.5) * math.exp(-x * 5)

# ---------------- backgrounds ----------------
def sky(d, W, top, bottom, dark):
    sx = int(W * dark)
    d.rectangle([0, top, sx, bottom], fill=(86, 90, 112))
    d.rectangle([sx, top, W, bottom], fill=(150, 215, 255))
    return sx

def make_bg(kind, W, H, ground, darkfrac=0.5, board=''):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(img)
    U = min(W, H) / 1080
    if kind == 'rack':
        sb = int(ground - 0.26 * H)
        sx = sky(d, W, 0, sb, darkfrac)
        rnd = random.Random(3)
        for i in range(7):
            cx = rnd.uniform(0.05, 0.95) * W; cy = rnd.uniform(0.08, 0.38) * sb
            cloud(img, cx, cy, rnd.uniform(220, 380) * U, (30, 31, 42) if cx < sx else (255, 255, 255), ink=False, seed=i)
        d.line([(sx, 0), (sx, sb)], fill=INK, width=int(5 * U))
        d.rectangle([0, sb, W, H], fill=(176, 188, 202))
        for x in range(0, W, int(90 * U)): d.line([(x, sb), (x, H)], fill=(166, 178, 192), width=int(3 * U))
        cols = [(255, 214, 102), (120, 200, 160), (240, 120, 110), (170, 140, 230), (110, 180, 230), (255, 170, 90)]
        for i, cx in enumerate(np.linspace(0.04, 0.96, 6)):
            w, h = 150 * U, 170 * U; x0 = cx * W - w / 2
            d.rounded_rectangle([x0, ground - h, x0 + w, ground], radius=18 * U, fill=cols[i], outline=INK, width=int(6 * U))
            d.rounded_rectangle([cx * W - 22 * U, ground - 82 * U, cx * W + 22 * U, ground - 20 * U], radius=6 * U, fill=(110, 70, 45), outline=INK, width=int(5 * U))
            d.rounded_rectangle([x0 + 22 * U, ground - h + 28 * U, x0 + 54 * U, ground - h + 60 * U], radius=4 * U, fill=(255, 236, 150), outline=INK, width=int(5 * U))
        floor(d, W, H, ground, U)
    elif kind == 'home':
        d.rectangle([0, 0, W, ground], fill=(255, 236, 205))
        for x in range(0, W, int(160 * U)):
            d.rectangle([x, 0, x + int(8 * U), ground], fill=(245, 222, 188))
        # round window with the split sky
        r = 150 * U; cx, cy = W * 0.5, ground * 0.36
        win = Image.new('RGBA', (int(2 * r), int(2 * r)))
        wd = ImageDraw.Draw(win); sky(wd, int(2 * r), 0, int(2 * r), darkfrac)
        cloud(win, r * 0.45, r * 0.7, r * 0.9, (30, 31, 42), ink=False, seed=2)
        cloud(win, r * 1.5, r * 0.9, r * 0.9, (255, 255, 255), ink=False, seed=4)
        m = Image.new('L', win.size, 0); ImageDraw.Draw(m).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
        img.paste(win, (int(cx - r), int(cy - r)), m)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=int(10 * U))
        d.line([(cx - r, cy), (cx + r, cy)], fill=INK, width=int(7 * U)); d.line([(cx, cy - r), (cx, cy + r)], fill=INK, width=int(7 * U))
        # sofa + lamp + rug
        sx0 = W * 0.06
        d.rounded_rectangle([sx0, ground - 190 * U, sx0 + 340 * U, ground - 20 * U], radius=20 * U, fill=(90, 140, 200), outline=INK, width=int(7 * U))
        d.rounded_rectangle([sx0 + 20 * U, ground - 120 * U, sx0 + 320 * U, ground - 20 * U], radius=14 * U, fill=(110, 160, 220), outline=INK, width=int(6 * U))
        lx = W * 0.9
        d.rectangle([lx - 6 * U, ground - 300 * U, lx + 6 * U, ground], fill=INK)
        d.polygon([(lx - 60 * U, ground - 300 * U), (lx + 60 * U, ground - 300 * U), (lx + 35 * U, ground - 390 * U), (lx - 35 * U, ground - 390 * U)], fill=(255, 210, 90), outline=INK)
        floor(d, W, H, ground, U, wood=True)
    elif kind == 'school':
        d.rectangle([0, 0, W, ground], fill=(205, 214, 226))
        for x in range(int(40 * U), W, int(130 * U)):
            d.rounded_rectangle([x, 0, x + 22 * U, ground], radius=10 * U, fill=(230, 234, 240), outline=INK, width=int(4 * U))
        for y in (ground * 0.12, ground * 0.6):
            d.rounded_rectangle([0, y, W, y + 22 * U], radius=10 * U, fill=(230, 234, 240), outline=INK, width=int(4 * U))
        bw, bh = W * 0.42, ground * 0.32; bx, by = W / 2 - bw / 2, ground * 0.17
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=12 * U, fill=(46, 110, 80), outline=(120, 80, 40), width=int(14 * U))
        if board:
            he(img, (W / 2, by + bh / 2), board, F(int(52 * U), 'SemiBold'), (240, 240, 230), stroke=0)
        floor(d, W, H, ground, U, wood=True)
    return img

def floor(d, W, H, ground, U, wood=False):
    if wood:
        d.rectangle([0, ground, W, H], fill=(196, 140, 90))
        for y in np.arange(ground + 30 * U, H, 46 * U): d.line([(0, y), (W, y)], fill=(170, 118, 72), width=int(4 * U))
    else:
        d.rectangle([0, ground, W, H], fill=(150, 160, 174))
        d.rounded_rectangle([0, ground, W, ground + 22 * U], radius=11 * U, fill=(230, 234, 240), outline=INK, width=int(5 * U))
        for x in range(int(60 * U), W, int(120 * U)):
            d.rounded_rectangle([x, ground + 22 * U, x + 12 * U, H], radius=5 * U, fill=(215, 220, 228), outline=INK, width=int(3 * U))
    d.line([(0, ground), (W, ground)], fill=INK, width=int(6 * U))

def he(img, xy, s, f, fill, stroke=0, stroke_fill=INK, anchor='mm'):
    ImageDraw.Draw(img).text(xy, s, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, anchor=anchor, direction='rtl', language='he')

def wrap(s, f, maxw):
    words = s.split(); lines = []; cur = ''
    d = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f, direction='rtl', language='he') <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

# ---------------- timeline ----------------
def build(ep, fmt):
    W, H = (1920, 1080) if fmt == 'long' else (1080, 1920)
    ground = int(H * (0.9 if fmt == 'long' else 0.74))
    U = H * 0.078 if fmt == 'long' else W * 0.1
    clips = []; audio = []; t = 0.0
    level = ep.get('start_level', 0)
    warnings = []; missing = []
    def add(c):
        nonlocal t
        c['t0'] = t; clips.append(c); t += c['dur']
    for si, sc in enumerate(ep['scenes']):
        st = {n: dict(x=v.get('x', 0.5), expr=v.get('expr', 'happy'), fy=0.0, vis=True) for n, v in sc.get('chars', {}).items()}
        bgk = (sc.get('bg', 'rack'), sc.get('sky', 0.5), sc.get('board', ''))
        for b in sc['beats']:
            base = dict(scene=si, bg=bgk, chars=json.loads(json.dumps(st)), level=level, cam=b.get('cam', 'wide'), kind='hold')
            if 'expr' in b:
                for n, e in b['expr'].items():
                    if n in st: st[n]['expr'] = e
                base['chars'] = json.loads(json.dumps(st))
            if 'say' in b:
                who, text = b['say'][:2]
                try:
                    a, w = A.tts(who, spoken_text(b['say']))
                except A.MissingTTS as e:
                    missing.append(str(e)); a = np.zeros(int(A.SR * 1.5), np.float32)
                dur = len(a) / A.SR + b.get('gap', 0.35)
                audio.append(('voice', t + 0.08, a, who))
                c = dict(base, kind='say', who=who, text=NIQQUD.sub('', text), dur=dur, env=envelope(a), to=b.get('to'))
                if b.get('sfx'): audio.append(('sfx', t + 0.05, A.sfx(b['sfx']), None))
                add(c)
            elif 'slap' in b:
                old = level; level = min(level + 1, len(LEVELS) - 1)
                c = dict(base, kind='slap', dur=1.9, old=old, new=level)
                audio.append(('sfx', t + 0.45, A.sfx('slap'), None)); audio.append(('sfx', t + 0.58, A.sfx('boing'), None))
                add(c)
            elif 'grow' in b:
                old = level; level = 0
                c = dict(base, kind='grow', dur=2.2, old=old, new=0)
                audio.append(('sfx', t + 0.2, A.sfx('sting'), None)); add(c)
            elif 'coins' in b:
                c = dict(base, kind='coins', who=b['coins'], n=b.get('n', 3), dur=1.8)
                for k in range(b.get('n', 3)): audio.append(('sfx', t + 0.5 + k * 0.35, A.sfx('coin'), None))
                add(c)
            elif 'wash' in b:
                c = dict(base, kind='wash', dur=b.get('dur', 2.8)); audio.append(('sfx', t + 0.1, A.sfx('rain'), None)); add(c)
            elif 'float' in b:
                n = b['float']; up = b.get('up', 0.28)
                c = dict(base, kind='float', who=n, fy0=st[n]['fy'], fy1=up, dur=1.2)
                st[n]['fy'] = up; audio.append(('sfx', t + 0.1, A.sfx('whoosh'), None)); add(c)
            elif 'move' in b:
                c = dict(base, kind='move', moves={n: (st[n]['x'], x) for n, x in b['move'].items()}, dur=b.get('dur', 0.8))
                for n, x in b['move'].items(): st[n]['x'] = x
                audio.append(('sfx', t + 0.05, A.sfx('zip'), None)); add(c)
            elif 'enter' in b:
                n = b['enter']; st[n] = dict(x=b.get('x', 0.8), expr=b.get('e', 'happy'), fy=0.0, vis=True)
                c = dict(base, kind='move', chars=json.loads(json.dumps(st)), moves={n: (1.25 if b.get('x', 0.8) > 0.5 else -0.25, b.get('x', 0.8))}, dur=0.8)
                audio.append(('sfx', t + 0.05, A.sfx('whoosh'), None)); add(c)
            elif 'exit' in b:
                n = b['exit']; x0 = st[n]['x']; x1 = 1.3 if x0 > 0.5 else -0.3
                c = dict(base, kind='move', moves={n: (x0, x1)}, dur=0.7)
                del st[n]; audio.append(('sfx', t + 0.05, A.sfx('whoosh'), None)); add(c)
            elif 'title' in b:
                c = dict(base, kind='title', text=b['title'], dur=2.8); audio.append(('sfx', t + 0.1, A.sfx('sting'), None)); add(c)
            elif 'end' in b:
                c = dict(base, kind='end', dur=5.0); audio.append(('sfx', t + 0.2, A.sfx('ding'), None)); add(c)
            elif 'sky' in b:
                c = dict(base, kind='sky', s0=bgk[1], s1=b['sky'], dur=1.6); bgk = (bgk[0], b['sky'], bgk[2])
                audio.append(('sfx', t + 0.1, A.sfx('whoosh'), None)); add(c)
            elif 'sfx' in b:
                c = dict(base, kind='hold', dur=b.get('dur', 0.8)); audio.append(('sfx', t + 0.05, A.sfx(b['sfx']), None)); add(c)
            elif 'pause' in b:
                add(dict(base, kind='hold', dur=b['pause']))
            else:
                raise ValueError(b)
    return dict(W=W, H=H, ground=ground, U=U, clips=clips, duration=t, fmt=fmt, end_level=level, missing=missing), audio, warnings

def envelope(a):
    hop = A.SR // FPS
    n = len(a) // hop + 1
    e = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(a) else 0 for i in range(n)])
    return (e > max(0.02, e.max() * 0.18)).astype(int).tolist()

# ---------------- frame rendering ----------------
_sprites = {}; _bgs = {}
def sprite(name, h, expr, mouth, blink, look, wave):
    h = int(h // 3 * 3)
    k = (name, h, expr, mouth, blink, look, wave)
    if k in _sprites: return _sprites[k]
    S = 2; u = h / 7.2 * S
    cw, ch = int(9 * u), int(10.5 * u)
    im = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    draw_char(im, name, cw / 2, ch - u * 0.2, u, look=look, expr=expr, mouth_open=mouth, blink=blink, wave=wave)
    bb = im.getbbox(); im = im.crop(bb)
    im = im.resize((max(1, im.width // S), max(1, im.height // S)), Image.LANCZOS)
    ox = (cw / 2 - bb[0]) / S; oy = (ch - u * 0.2 - bb[1]) / S
    if len(_sprites) > 600: _sprites.clear()
    _sprites[k] = (im, ox, oy); return _sprites[k]

def bg_img(T, key):
    k = (T['fmt'], key)
    if k not in _bgs:
        if len(_bgs) > 12: _bgs.clear()
        _bgs[k] = make_bg(key[0], T['W'], T['H'], T['ground'], key[1], key[2])
    return _bgs[k]

def clip_at(T, t):
    cs = T['clips']; lo, hi = 0, len(cs) - 1
    while lo < hi:
        m = (lo + hi + 1) // 2
        if cs[m]['t0'] <= t: lo = m
        else: hi = m - 1
    return lo

def cam_rect(T, c, chars, level):
    W, H, ground, U = T['W'], T['H'], T['ground'], T['U']
    cam = c['cam']
    if cam == 'wide' or cam not in chars and cam != 'close': return (W / 2, H / 2, 1.0)
    who = 'noam' if cam == 'close' else cam
    x = chars[who]['x'] * W
    hgt = 7.2 * U * SCALE.get(who, 1) * (LEVELS[level][0] if who == 'noam' else 1)
    z = (2.0 if cam == 'close' else 1.45) if T['fmt'] == 'long' else (1.6 if cam == 'close' else 1.25)
    z = min(z * (1 / max(0.45, hgt / (7.2 * U))) ** 0.3, 3.2)
    cy = ground - hgt * 0.62 - chars[who].get('fy', 0) * H
    return (x, cy, z)

def render_frame(T, t):
    W, H, ground, U = T['W'], T['H'], T['ground'], T['U']
    i = clip_at(T, t); c = T['clips'][i]; lt = t - c['t0']
    fi = int(lt * FPS)
    if c['kind'] in ('title', 'end'): return card(T, c, lt)
    key = tuple(c['bg'])
    if c['kind'] == 'sky':
        s = c['s0'] + (c['s1'] - c['s0']) * ease(lt / c['dur']); key = (key[0], round(s, 2), key[2])
    frame = bg_img(T, key).copy()
    chars = c['chars']; level = c['level']
    # level animation
    lv_scale = LEVELS[level][0]
    if c['kind'] in ('slap', 'grow'):
        o, n = LEVELS[c['old']][0], LEVELS[c['new']][0]
        start = 0.55 if c['kind'] == 'slap' else 0.4
        lv_scale = o + (n - o) * (elastic((lt - start) / 0.7) if lt > start else 0)
    speaker = c.get('who') if c['kind'] == 'say' else None
    order = sorted(chars.items(), key=lambda kv: (kv[0] == 'noam' and c['kind'] == 'slap', kv[0] == speaker))
    for n, st in order:
        if not st.get('vis', True): continue
        x = st['x']; fy = st.get('fy', 0); expr = st['expr']; wave = False
        if c['kind'] == 'move' and n in c['moves']:
            a, b = c['moves'][n]; x = a + (b - a) * ease(lt / c['dur'])
        if c['kind'] == 'float' and n == c['who']:
            fy = c['fy0'] + (c['fy1'] - c['fy0']) * ease(lt / c['dur'])
        h = 7.2 * U * SCALE.get(n, 1)
        if n == 'noam': h *= lv_scale
        mouth = False
        if n == speaker:
            e = c['env']; mouth = bool(e[fi]) if fi < len(e) else False
        # look direction
        look = (0, 0)
        tgt = None
        if speaker and n != speaker and speaker in chars: tgt = chars[speaker]['x']
        elif n == speaker and c.get('to') in chars: tgt = chars[c['to']]['x']
        elif n == speaker and c['cam'] in ('close', n): tgt = None
        elif n == speaker:
            others = [v['x'] for k, v in chars.items() if k != n]
            tgt = min(others, key=lambda v: abs(v - x)) if others else None
        if tgt is not None: look = (max(-1, min(1, (tgt - x) * 6)), 0)
        blink = False
        if n != 'noam':
            ph = (t + sum(map(ord, n)) % 7 * 0.53) % 3.4; blink = ph < 0.12
        bob = math.sin(t * 2.2 + sum(map(ord, n)) % 5) * U * 0.04
        if n == speaker: bob += math.sin(t * 9) * U * 0.03
        if c['kind'] == 'slap':
            if n == 'roi' and 'noam' in chars:
                dx = (chars['noam']['x'] - x); push = 0.38 * dx * (ease(lt / 0.4) if lt < 0.5 else 1 - ease((lt - 1.1) / 0.6))
                x = x + push; expr = 'angry' if lt < 0.6 else 'smug'
            if n == 'noam': expr = 'shock' if 0.45 < lt < 1.3 else 'sad'
        if c['kind'] == 'grow' and n == 'noam': expr = 'happy'; wave = lt > 1.0
        if c['kind'] == 'wash': expr = 'shock'
        if c['kind'] == 'coins' and n == c['who']: expr = 'happy'
        im, ox, oy = sprite(n, h, expr, mouth, blink, (round(look[0], 1), round(look[1], 1)), wave)
        px = int(x * W - ox); py = int(ground - fy * H - oy + bob)
        if c['kind'] == 'float' or fy > 0:
            sh = ImageDraw.Draw(frame); sw = h * 0.25
            sh.ellipse([x * W - sw, ground - 8, x * W + sw, ground + 8], fill=(0, 0, 0, 60))
        frame.alpha_composite(im, (px, py))
    d = ImageDraw.Draw(frame)
    # effects
    if c['kind'] == 'slap' and 'noam' in chars and 0.42 < lt < 0.75:
        nx = chars['noam']['x'] * W; ny = ground - 7.2 * U * LEVELS[c['old']][0] * 0.8
        star(d, nx, ny, U * 1.4 * (1 + (lt - 0.42) * 2), (255, 230, 80))
        he(frame, (nx, ny - U * 1.6), 'בוינג!', F(int(U * 0.9)), (255, 255, 255), stroke=int(U * 0.12))
    if c['kind'] == 'grow' and 0.3 < lt < 1.6:
        nx = chars['noam']['x'] * W
        for k in range(10):
            a = k / 10 * 2 * math.pi + lt * 3; r = U * (1.5 + lt * 2)
            star(d, nx + math.cos(a) * r, ground - U * 3 + math.sin(a) * r, U * 0.3, (255, 236, 120))
    if c['kind'] == 'coins' and c['who'] in chars:
        cx = chars[c['who']]['x'] * W; top = ground - 7.2 * U * SCALE.get(c['who'], 1) * (lv_scale if c['who'] == 'noam' else 1)
        for k in range(c['n']):
            tt = lt - 0.2 - k * 0.35
            if tt < 0: continue
            y = min(top - U * 0.3, -U + tt * H * 1.6)
            if tt < 0.9:
                r = U * 0.38; xx = cx + (k - 1) * U * 0.5
                d.ellipse([xx - r, y - r, xx + r, y + r], fill=(255, 200, 40), outline=INK, width=int(U * 0.08))
                he(frame, (xx, y), '₪', F(int(r * 1.1)), INK)
        if lt > 0.6: he(frame, (cx, top - U * 1.4), f"+{c['n']} ₪", F(int(U * 0.8)), (255, 230, 80), stroke=int(U * 0.1))
    if c['kind'] == 'wash':
        rnd = random.Random(int(t * 30))
        for k in range(140):
            x = rnd.uniform(0, W); y = (rnd.uniform(0, H) + t * H * 1.5) % H
            d.line([(x, y), (x - U * 0.1, y + U * 0.6)], fill=(120, 190, 255, 255), width=max(2, int(U * 0.07)))
        for k in range(18):
            x = rnd.uniform(0, W); y = rnd.uniform(0, H); r = rnd.uniform(0.1, 0.35) * U
            d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255), width=max(2, int(U * 0.05)))
    # camera
    prev = T['clips'][i - 1] if i > 0 else c
    r1 = cam_rect(T, c, chars, level)
    r0 = cam_rect(T, prev, prev['chars'], prev['level']) if prev['kind'] not in ('title', 'end') else r1
    k = ease(lt / 0.35)
    cx = r0[0] + (r1[0] - r0[0]) * k; cy = r0[1] + (r1[1] - r0[1]) * k; z = r0[2] + (r1[2] - r0[2]) * k
    shake = 0
    if c['kind'] == 'slap' and 0.45 < lt < 0.8: shake = U * 0.25 * math.sin(lt * 90)
    if z > 1.001 or shake:
        cw, chh = W / z, H / z
        x0 = min(max(cx - cw / 2, 0), W - cw) + shake; y0 = min(max(cy - chh / 2, 0), H - chh)
        frame = frame.crop((int(x0), int(y0), int(x0 + cw), int(y0 + chh))).resize((W, H), Image.BILINEAR)
    hl = level
    if c['kind'] in ('slap', 'grow'): hl = c['new'] if lt >= 0.6 else c['old']
    hud(T, frame, c, lt, hl)
    return frame.convert('RGB')

def star(d, x, y, r, col):
    pts = []
    for k in range(16):
        a = k / 16 * 2 * math.pi; rr = r if k % 2 == 0 else r * 0.45
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    d.polygon(pts, fill=col, outline=INK)

def hud(T, frame, c, lt, level):
    W, H = T['W'], T['H']; s = min(W, H) / 1080
    d = ImageDraw.Draw(frame)
    # height meter (top right)
    lab = LEVELS[level][1]
    f = F(int(30 * s), 'SemiBold'); f2 = F(int(24 * s), 'Medium')
    pw, ph = 330 * s, 92 * s; x1 = W - 24 * s; x0 = x1 - pw; y0 = 24 * s
    d.rounded_rectangle([x0, y0, x1, y0 + ph], radius=18 * s, fill=(27, 24, 40, 255))
    he(frame, (x1 - 16 * s, y0 + 26 * s), 'מד הגובה של נועם', f2, (255, 214, 60), anchor='rm')
    he(frame, (x1 - 16 * s, y0 + 64 * s), lab, f, (255, 255, 255), anchor='rm')
    n = len(LEVELS); bx = x0 + 18 * s
    for k in range(n):
        hh = (n - k) / n * 60 * s; on = k >= level
        d.rectangle([bx + k * 11 * s, y0 + ph - 14 * s - hh, bx + k * 11 * s + 7 * s, y0 + ph - 14 * s], fill=(255, 107, 53) if on else (70, 66, 90))
    # subtitles
    if c['kind'] == 'say' and c.get('text'):
        fs = F(int((44 if T['fmt'] == 'long' else 50) * s), 'SemiBold')
        lines = wrap(c['text'], fs, W * (0.78 if T['fmt'] == 'long' else 0.86))
        lh = fs.size * 1.25; total = lh * len(lines)
        yb = H - (40 if T['fmt'] == 'long' else 330) * s
        y = yb - total
        maxw = max(d.textlength(l, font=fs, direction='rtl', language='he') for l in lines)
        nm = NAME.get(c['who'], '')
        d.rounded_rectangle([W / 2 - maxw / 2 - 30 * s, y - 14 * s, W / 2 + maxw / 2 + 30 * s, yb + 10 * s], radius=22 * s, fill=(27, 24, 40, 230))
        fn = F(int(28 * s), 'Bold')
        tw = d.textlength(nm, font=fn, direction='rtl', language='he')
        d.rounded_rectangle([W / 2 + maxw / 2 + 30 * s - tw - 36 * s, y - 52 * s, W / 2 + maxw / 2 + 30 * s, y - 8 * s], radius=14 * s, fill=SUBCOL.get(c['who'], (255, 255, 255)))
        he(frame, (W / 2 + maxw / 2 + 30 * s - 18 * s, y - 30 * s), nm, fn, INK, anchor='rm')
        for k, l in enumerate(lines):
            he(frame, (W / 2, y + lh * k + lh / 2), l, fs, (255, 255, 255))

def card(T, c, lt):
    W, H = T['W'], T['H']; s = min(W, H) / 1080
    img = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(img)
    sky(d, W, 0, H, 0.5)
    for k, (cx, cy) in enumerate([(0.2, 0.2), (0.8, 0.25), (0.15, 0.8), (0.85, 0.78)]):
        cloud(img, cx * W, cy * H, 360 * s, (30, 31, 42) if cx < 0.5 else (255, 255, 255), ink=False, seed=k)
    pop = elastic(lt / 0.6)
    ft = F(max(8, int(130 * s * pop)))
    he(img, (W / 2, H * 0.36), 'העולם של נועם', ft, (255, 214, 60), stroke=int(13 * s))
    if c['kind'] == 'title':
        fs = F(int(64 * s), 'SemiBold')
        for k, l in enumerate(wrap(c['text'], fs, W * 0.85)):
            he(img, (W / 2, H * 0.55 + k * 80 * s), l, fs, (255, 255, 255), stroke=int(8 * s))
    else:
        fs = F(int(70 * s), 'SemiBold')
        he(img, (W / 2, H * 0.55), 'נתראה מחר!', fs, (255, 255, 255), stroke=int(8 * s))
        he(img, (W / 2, H * 0.66), 'ואל תלחצו על הכפתור', F(int(48 * s), 'Medium'), (255, 255, 255), stroke=int(6 * s))
        d.ellipse([W / 2 - 55 * s, H * 0.76, W / 2 + 55 * s, H * 0.76 + 110 * s], fill=(229, 57, 53), outline=INK, width=int(8 * s))
    im, ox, oy = sprite('noam', 430 * s, 'happy', False, False, (0, 0), c['kind'] == 'end')
    img.alpha_composite(im, (int(W * 0.12 - ox), int(H * 0.95 - oy)) if T['fmt'] == 'long' else (int(W * 0.2 - ox), int(H * 0.97 - oy)))
    return img.convert('RGB')

def _worker(args):
    T, frames, outdir = args
    for fi in frames:
        render_frame(T, fi / FPS).save(f'{outdir}/f{fi:06d}.jpg', quality=90)
    return len(frames)

def mix(T, audio, mood='happy', seed=1):
    n = int((T['duration'] + 0.5) * A.SR); out = np.zeros(n)
    voice = np.zeros(n)
    for kind, t0, a, who in audio:
        o = int(t0 * A.SR); a = a[: max(0, n - o)]
        if kind == 'voice': voice[o:o + len(a)] += a
        else: out[o:o + len(a)] += a * 0.8
    m = A.music(T['duration'] + 0.5, seed=seed, mood=mood)[:n]
    duck = np.convolve((np.abs(voice) > 0.01).astype(float), np.ones(4000) / 4000, 'same')
    out += voice * 1.0 + m * (1 - 0.6 * np.minimum(1, duck * 3))
    return out / max(1, np.abs(out).max() / 0.95)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('ep'); ap.add_argument('--stills'); ap.add_argument('--out', default=os.path.join(ROOT, 'videos'))
    ap.add_argument('--jobs', type=int, default=os.cpu_count())
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location('ep', a.ep); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    ep = m.EP; eid = ep['id']; fmt = ep.get('format', 'long')
    T, audio, warns = build(ep, fmt)
    for w in warns: print('[tts]', w)
    if T['missing'] and not a.stills:
        print('MISSING TTS (push the episode so GitHub Actions makes it, then git pull):'); [print('  ', x) for x in T['missing']]
        sys.exit(2)
    print(f"{eid}: {T['duration']:.1f}s, {len(T['clips'])} clips, end level {T['end_level']}")
    os.makedirs(a.out, exist_ok=True); stills = os.path.join(ROOT, 'out'); os.makedirs(stills, exist_ok=True)
    if a.stills:
        for s in a.stills.split(','):
            render_frame(T, float(s)).save(f'{stills}/{eid}_{s}.png'); print(f'{stills}/{eid}_{s}.png')
        return
    n = int(T['duration'] * FPS)
    with tempfile.TemporaryDirectory() as td:
        chunks = [list(range(k, n, a.jobs * 4))for k in range(a.jobs * 4)]
        with Pool(a.jobs) as p: p.map(_worker, [(T, ch, td) for ch in chunks])
        A.write_wav(f'{td}/a.wav', mix(T, audio, ep.get('mood', 'happy'), ep.get('seed', 1)))
        outp = os.path.join(a.out, f'{eid}.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{td}/f%06d.jpg', '-i', f'{td}/a.wav',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                        '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', outp], check=True)
    json.dump(dict(id=eid, duration=T['duration'], end_level=T['end_level'], title=ep.get('title')), open(os.path.join(a.out, f'{eid}.json'), 'w'), ensure_ascii=False)
    print('done', outp)

if __name__ == '__main__':
    main()
