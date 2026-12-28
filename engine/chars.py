# Blocky character + scene drawing for "העולם של נועם" (PIL, supersampled)
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, random

INK = (27, 24, 40, 255)

CAST = {
    'noam':   dict(skin=(244,199,155), shirt=(255,107,53), pants=(38,62,120), hair=(84,52,30),
                   shoes=(255,255,255), head=(2.6,2.4), torso=(2.2,2.0), legs=1.6, hairstyle='tuft', eyes='wide'),
    'yoav':   dict(skin=(198,139,89), shirt=(59,178,115), pants=(107,114,128), hair=(30,30,36),
                   shoes=(255,200,60), head=(2.3,2.5), torso=(1.9,2.4), legs=2.0, hairstyle='curls', eyes='glasses'),
    'maayan': dict(skin=(250,210,170), shirt=(166,108,255), pants=(166,108,255), hair=(150,95,50),
                   shoes=(255,105,180), head=(2.4,2.2), torso=(2.0,1.6), legs=1.0, hairstyle='pigtails', eyes='normal', dress=True),
    'roi':    dict(skin=(232,180,140), shirt=(192,40,48), pants=(44,62,80), hair=(20,20,24),
                   shoes=(40,40,40), head=(2.5,2.4), torso=(3.0,2.5), legs=2.1, hairstyle='flat', eyes='smug', bighand=True),
    'dad':    dict(skin=(236,190,150), shirt=(90,120,160), pants=(60,60,70), hair=(70,70,75),
                   shoes=(30,30,30), head=(2.5,2.5), torso=(2.8,2.8), legs=2.4, hairstyle='bald', eyes='normal', mustache=True),
    'mom':    dict(skin=(240,196,160), shirt=(20,160,150), pants=(20,160,150), hair=(120,40,30),
                   shoes=(240,240,240), head=(2.4,2.4), torso=(2.4,2.6), legs=2.2, hairstyle='cube_bun', eyes='normal', dress=True),
}

def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)

class Pen:
    def __init__(self, img, ox, oy, u, lw):
        self.d = ImageDraw.Draw(img); self.ox, self.oy, self.u, self.lw = ox, oy, u, lw
    def P(self, x, y):
        return (self.ox + x * self.u, self.oy + y * self.u)
    def rect(self, x, y, w, h, fill, r=0.12, outline=True):
        x0, y0 = self.P(x, y); x1, y1 = self.P(x + w, y + h)
        self.d.rounded_rectangle([x0, y0, x1, y1], radius=r * self.u, fill=fill,
                                 outline=INK if outline else None, width=int(self.lw) if outline else 0)
    def poly(self, pts, fill, outline=True):
        pp = [self.P(x, y) for x, y in pts]
        self.d.polygon(pp, fill=fill)
        if outline: self.d.line(pp + [pp[0]], fill=INK, width=int(self.lw), joint='curve')
    def line(self, pts, w=1.0, col=INK):
        self.d.line([self.P(x, y) for x, y in pts], fill=col, width=int(self.lw * w), joint='curve')

def draw_char(img, name, x, y, u, lw=None, look=(0, 0), expr=None, wave=False, mouth_open=False, blink=False, button=False):
    """Front view. (x,y) = bottom centre of feet in pixels. u = pixels per unit."""
    c = CAST[name]; lw = lw or max(2, u * 0.09)
    p = Pen(img, x, y, u, lw)
    hw, hh = c['head']; tw_, th = c['torso']; L = c['legs']
    # legs + shoes
    lg = 0.8 if name != 'roi' else 1.0
    gap = 0.18
    for s in (-1, 1):
        lx = (gap / 2) if s > 0 else -(gap / 2) - lg
        p.rect(lx, -L, lg, L, c['pants'], r=0.08)
        p.rect(lx - 0.08, -0.38, lg + 0.16, 0.38, c['shoes'], r=0.12)
    # torso
    ty = -L - th
    if c.get('dress'):
        p.poly([(-tw_ / 2 + 0.25, ty), (tw_ / 2 - 0.25, ty), (tw_ / 2 + 0.25, -L + 0.25), (-tw_ / 2 - 0.25, -L + 0.25)], c['shirt'])
    elif name == 'roi':
        p.poly([(-tw_ / 2, ty), (tw_ / 2, ty), (tw_ / 2 - 0.35, -L), (-tw_ / 2 + 0.35, -L)], c['shirt'])
        p.line([(-0.5, ty + 0.05), (-0.35, ty + 0.9)], 0.7); p.line([(0.5, ty + 0.05), (0.35, ty + 0.9)], 0.7)
    else:
        p.rect(-tw_ / 2, ty, tw_, th, c['shirt'], r=0.12)
    if name == 'noam':
        p.rect(0.25, ty + 0.45, 0.55, 0.5, shade(c['shirt'], 0.8), r=0.06)   # pocket
    if name == 'yoav':
        p.rect(-0.55, ty + th * 0.55, 1.1, 0.55, shade(c['shirt'], 0.82), r=0.08)  # hoodie pouch
    # arms
    aw, ah = 0.62, th * 0.95
    for s in (-1, 1):
        ax = tw_ / 2 + 0.04 if s > 0 else -tw_ / 2 - 0.04 - aw
        if name == 'roi': ax += (-0.12 if s > 0 else 0.12)
        if wave and s > 0:
            p.rect(ax - 0.02, ty - ah * 0.62 - 0.58, aw + 0.04, 0.62, c['skin'], r=0.12)
            p.rect(ax, ty - ah * 0.62, aw, ah * 0.62 + 0.45, c['shirt'], r=0.1)
            continue
        p.rect(ax, ty + 0.05, aw, ah * 0.72, c['shirt'], r=0.1)
        big = c.get('bighand') and s < 0
        hs = 1.35 if big else 0.66
        p.rect(ax + aw / 2 - hs / 2, ty + 0.05 + ah * 0.72 - 0.08, hs, hs, c['skin'], r=0.14)
        if big:
            for i in range(3):
                p.line([(ax + aw / 2 - hs / 2 + 0.3 + i * 0.36, ty + ah * 0.72 + 0.35),
                        (ax + aw / 2 - hs / 2 + 0.3 + i * 0.36, ty + ah * 0.72 + 0.75)], 0.5)
    if button:
        p.d.ellipse([p.P(tw_ / 2 - 0.1, ty + 0.5), p.P(tw_ / 2 + 0.4, ty + 1.0)], fill=(229, 57, 53), outline=INK, width=int(lw))
    # neck + head
    hy = ty - hh + 0.12
    p.rect(-hw / 2, hy, hw, hh, c['skin'], r=0.22)
    # hair
    hs_ = c['hairstyle']; H = c['hair']
    if hs_ == 'tuft':
        p.poly([(-hw / 2 - 0.08, hy + 0.66), (-hw / 2 - 0.08, hy - 0.12), (hw / 2 + 0.08, hy - 0.12), (hw / 2 + 0.08, hy + 0.5),
                (0.55, hy + 0.5), (0.55, hy + 0.3), (-0.1, hy + 0.3), (-0.1, hy + 0.48), (-0.75, hy + 0.48), (-0.75, hy + 0.66)], H)
        p.rect(-0.15, hy - 0.62, 0.36, 0.56, H, r=0.06)
        p.rect(-0.15, hy - 0.86, 0.72, 0.32, H, r=0.06)
    elif hs_ == 'curls':
        for i in range(6):
            p.rect(-hw / 2 - 0.12 + i * (hw + 0.24 - 0.5) / 5, hy - 0.45 + (0.12 if i % 2 else 0), 0.5, 0.55, H, r=0.08)
        p.rect(-hw / 2 - 0.08, hy - 0.05, hw + 0.16, 0.42, H, r=0.06)
    elif hs_ == 'pigtails':
        p.rect(-hw / 2 - 0.08, hy - 0.12, hw + 0.16, 0.6, H, r=0.08)
        for s in (-1, 1):
            p.rect((hw / 2 + 0.02) if s > 0 else (-hw / 2 - 0.62), hy + 0.1, 0.6, 0.6, H, r=0.08)
            p.rect((hw / 2 - 0.1) if s > 0 else (-hw / 2 - 0.08), hy + 0.22, 0.18, 0.3, (255, 105, 180), r=0.04)
    elif hs_ == 'flat':
        p.rect(-hw / 2 - 0.1, hy - 0.3, hw + 0.2, 0.62, H, r=0.04)
        p.poly([(-hw / 2 - 0.1, hy + 0.3), (-0.2, hy + 0.3), (-0.6, hy + 0.62), (-hw / 2 - 0.1, hy + 0.62)], H)
    elif hs_ == 'cube_bun':
        p.rect(-0.45, hy - 0.95, 0.9, 0.8, H, r=0.08)
        p.rect(-hw / 2 - 0.08, hy - 0.2, hw + 0.16, 0.55, H, r=0.08)
    elif hs_ == 'bald':
        for s in (-1, 1):
            p.rect((hw / 2 - 0.08) if s > 0 else (-hw / 2 - 0.12), hy + 0.45, 0.2, 0.6, H, r=0.04)
    # face
    lx_, ly_ = look
    ey = hy + hh * 0.56
    e = expr or 'happy'
    eyes = c['eyes']
    es, ps = (0.78, 0.34) if eyes == 'wide' else ((0.5, 0.24) if eyes == 'glasses' else (0.62, 0.27))
    if e == 'shock': es, ps = es * 1.12, ps * 0.8
    for s in (-1, 1):
        ex = s * hw * 0.22 - es / 2
        if blink:
            p.line([(ex, ey + 0.05), (ex + es, ey + 0.05)], 1.0)
        else:
            p.rect(ex, ey - es / 2, es, es, (255, 255, 255), r=0.08)
            p.rect(ex + es / 2 - ps / 2 + lx_ * (es - ps) / 2, ey - ps / 2 + ly_ * (es - ps) / 2, ps, ps, INK, r=0.05, outline=False)
            if eyes == 'wide':
                p.rect(ex + es / 2 - ps / 2 + lx_ * (es - ps) / 2 + 0.05, ey - ps / 2 + ly_ * (es - ps) / 2 + 0.05, 0.1, 0.1, (255, 255, 255), r=0.02, outline=False)
            if eyes == 'smug' and e not in ('shock',):
                p.rect(ex - 0.02, ey - es / 2 - 0.02, es + 0.04, es * 0.42, c['skin'], r=0.04, outline=False)
                p.line([(ex - 0.02, ey - es / 2 + es * 0.4), (ex + es + 0.02, ey - es / 2 + es * 0.4)], 0.9)
        by = ey - es / 2 - 0.2
        inner = (ex + es) if s < 0 else ex
        outer = ex if s < 0 else (ex + es)
        if e == 'angry':
            p.line([(outer, by - 0.12), (inner, by + 0.12)], 1.3)
        elif e == 'sad':
            p.line([(outer, by + 0.1), (inner, by - 0.12)], 1.3)
        elif e == 'shock':
            p.rect(ex, by - 0.28, es, 0.14, INK, r=0.04, outline=False)
        else:
            p.rect(ex, by - 0.06, es, 0.14, INK, r=0.04, outline=False)
        if eyes == 'glasses':
            p.d.rectangle([p.P(ex - 0.2, ey - es / 2 - 0.2), p.P(ex + es + 0.2, ey + es / 2 + 0.2)], outline=INK, width=int(lw * 0.8))
    if eyes == 'glasses':
        p.line([(-hw * 0.22 + es / 2 + 0.2, ey), (hw * 0.22 - es / 2 - 0.2, ey)], 0.8)
    if name in ('noam', 'maayan') or e == 'blush':
        for s in (-1, 1):
            p.rect(s * hw * 0.36 - 0.17, ey + 0.42, 0.34, 0.2, (255, 150, 150), r=0.06, outline=False)
    if c.get('mustache'):
        p.rect(-0.55, ey + 0.55, 1.1, 0.28, c['hair'], r=0.08)
    my = ey + 0.56 + (0.2 if c.get('mustache') else 0)
    red = (140, 30, 40)
    if mouth_open:
        if e == 'shock':
            p.rect(-0.28, my - 0.05, 0.56, 0.5, red, r=0.1)
        else:
            p.poly([(-0.42, my), (0.42, my), (0.3, my + 0.36), (-0.3, my + 0.36)], red)
            p.rect(-0.3, my, 0.6, 0.1, (255, 255, 255), r=0.02, outline=False)
    elif e == 'shock':
        p.rect(-0.2, my, 0.4, 0.34, red, r=0.1)
    elif e in ('sad', 'angry'):
        p.line([(-0.35, my + 0.25), (-0.2, my + 0.1), (0.2, my + 0.1), (0.35, my + 0.25)], 1.0)
    elif e == 'smug' or (eyes == 'smug' and e == 'happy'):
        p.line([(-0.35, my + 0.12), (0.25, my + 0.12), (0.45, my - 0.04)], 1.0)
    elif e == 'meh':
        p.line([(-0.3, my + 0.15), (0.3, my + 0.15)], 1.0)
    else:
        p.poly([(-0.4, my), (0.4, my), (0.28, my + 0.22), (-0.28, my + 0.22)], red)
        p.rect(-0.28, my, 0.56, 0.08, (255, 255, 255), r=0.02, outline=False)
    return p

def font(path, size, var=None):
    f = ImageFont.truetype(path, size)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f

def he_text(img, xy, s, f, fill, stroke=0, stroke_fill=INK, anchor='mm', shadow=None):
    d = ImageDraw.Draw(img)
    kw = dict(font=f, anchor=anchor, direction='rtl', language='he')
    if shadow:
        dx, dy, col = shadow
        d.text((xy[0] + dx, xy[1] + dy), s, fill=col, stroke_width=stroke, stroke_fill=col, **kw)
    d.text(xy, s, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, **kw)

def cloud(img, cx, cy, w, col, ink=True, lw=6, seed=0):
    """Blocky cloud built from rounded squares."""
    d = ImageDraw.Draw(img); rnd = random.Random(seed)
    blocks = []
    n = 5
    for i in range(n):
        bw = w * rnd.uniform(0.28, 0.38)
        bx = cx - w / 2 + i * (w - bw) / (n - 1)
        bh = bw * rnd.uniform(0.75, 1.05) * (1.25 if 0 < i < n - 1 else 0.85)
        blocks.append((bx, cy - bh * 0.6, bx + bw, cy + bw * 0.35))
    if ink:
        for b in blocks:
            d.rounded_rectangle([b[0] - lw, b[1] - lw, b[2] + lw, b[3] + lw], radius=w * 0.06 + lw, fill=INK)
    for b in blocks:
        d.rounded_rectangle(b, radius=w * 0.06, fill=col)
