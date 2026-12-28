import sys; sys.path.insert(0, '/mnt/project-files/noam-world')
from blocks import *
S = 2; W, H = 2560 * S, 1440 * S
img = Image.new('RGBA', (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(img)
X = lambda v: v * S
MID = X(1280)
DARK_SKY, LIGHT_SKY = (86, 90, 112), (150, 215, 255)
STEEL, STEEL_D = (196, 205, 216), (150, 160, 174)
# sky split
d.rectangle([0, 0, MID, X(800)], fill=DARK_SKY)
d.rectangle([MID, 0, W, X(800)], fill=LIGHT_SKY)
# clouds (some inside the safe band y 508-932)
for (cx, cy, w, sd) in [(180, 210, 420, 1), (620, 330, 520, 2), (1010, 170, 380, 4), (330, 560, 360, 6), (1120, 470, 300, 8), (930, 590, 300, 9)]:
    cloud(img, X(cx), X(cy), X(w), (30, 31, 42), ink=False, seed=sd)
for (cx, cy, w, sd) in [(1520, 190, 380, 11), (1960, 330, 520, 12), (2380, 170, 420, 14), (2230, 570, 360, 16), (1450, 470, 300, 18), (1880, 590, 300, 19)]:
    cloud(img, X(cx), X(cy), X(w), (255, 255, 255), ink=False, seed=sd)
# rain drops under dark clouds (sad), sparkles under white (happy)
for (x, y) in [(500, 430), (560, 470), (880, 680), (960, 700), (290, 680), (350, 700), (420, 670)]:
    d.rounded_rectangle([X(x), X(y), X(x + 10), X(y + 34)], radius=X(5), fill=(120, 170, 230))
for (x, y, r) in [(1900, 450, 16), (2010, 470, 12), (2300, 700, 14), (1560, 620, 10)]:
    d.polygon([(X(x), X(y - r)), (X(x + r * 0.35), X(y - r * 0.35)), (X(x + r), X(y)), (X(x + r * 0.35), X(y + r * 0.35)),
               (X(x), X(y + r)), (X(x - r * 0.35), X(y + r * 0.35)), (X(x - r), X(y)), (X(x - r * 0.35), X(y - r * 0.35))], fill=(255, 236, 120))
d.line([(MID, 0), (MID, X(800))], fill=INK, width=X(5))
# dishwasher ceiling + side walls
d.rectangle([0, 0, W, X(70)], fill=STEEL); d.rectangle([0, X(62), W, X(70)], fill=STEEL_D)
for i in range(0, 2560, 160):
    d.ellipse([X(i + 70), X(25), X(i + 90), X(45)], fill=STEEL_D)
d.rectangle([0, 0, X(60), H], fill=STEEL); d.rectangle([W - X(60), 0, W, H], fill=STEEL)
d.rectangle([X(56), X(70), X(64), H], fill=STEEL_D); d.rectangle([W - X(64), X(70), W - X(56), H], fill=STEEL_D)
# back wall below sky
d.rectangle([X(60), X(800), W - X(60), H], fill=(176, 188, 202))
for i in range(60, 2500, 90):
    d.line([(X(i), X(800)), (X(i), H)], fill=(166, 178, 192), width=X(3))
# mug houses on the upper rack
def mug_house(cx, base, w, h, col, door_col, seed):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = X(cx - w / 2), X(base - h), X(cx + w / 2), X(base)
    lw = X(6)
    # handle (side)
    side = 1 if seed % 2 else -1
    hx = x1 if side > 0 else x0
    d.rounded_rectangle([hx - X(30) if side < 0 else hx - X(6), y0 + X(h * 0.25), hx + X(6) if side < 0 else hx + X(30), y0 + X(h * 0.7)],
                        radius=X(14), outline=INK, width=lw, fill=None)
    d.rounded_rectangle([hx - X(24) if side < 0 else hx, y0 + X(h * 0.25 + 10), hx if side < 0 else hx + X(24), y0 + X(h * 0.7 - 10)],
                        radius=X(8), outline=col, width=X(6))
    d.rounded_rectangle([x0, y0, x1, y1], radius=X(18), fill=col, outline=INK, width=lw)
    # rim at bottom (upside-down mug)
    d.rounded_rectangle([x0 - X(6), y1 - X(20), x1 + X(6), y1], radius=X(6), fill=shade(col, 0.85), outline=INK, width=lw)
    # door + windows
    d.rounded_rectangle([X(cx - 22), y1 - X(20) - X(62), X(cx + 22), y1 - X(20)], radius=X(6), fill=door_col, outline=INK, width=X(5))
    for wx in (-w * 0.3, w * 0.3):
        if abs(wx) * 2 > w - 40: continue
        d.rounded_rectangle([X(cx + wx - 16), y0 + X(28), X(cx + wx + 16), y0 + X(60)], radius=X(4), fill=(255, 236, 150), outline=INK, width=X(5))
RACK = 925
houses = [(150, 150, 170, (255, 214, 102)), (330, 120, 140, (120, 200, 160)), (1040, 140, 150, (240, 120, 110)),
          (1520, 130, 160, (170, 140, 230)), (2090, 150, 175, (110, 180, 230)), (2420, 120, 140, (255, 170, 90))]
for i, (cx, w, h, col) in enumerate(houses):
    mug_house(cx, RACK, w, h, col, (110, 70, 45), i)
# wire rack
def rack(y, tines=True, step=70):
    if tines:
        for x in range(90, 2480, step):
            d.rounded_rectangle([X(x), X(y - 70), X(x + 9), X(y + 4)], radius=X(4), fill=(225, 230, 238), outline=INK, width=X(3))
    d.rounded_rectangle([X(60), X(y), W - X(60), X(y + 22)], radius=X(11), fill=(230, 234, 240), outline=INK, width=X(5))
    for x in range(100, 2480, 120):
        d.rounded_rectangle([X(x), X(y + 22), X(x + 12), X(y + 70)], radius=X(5), fill=(215, 220, 228), outline=INK, width=X(3))
    d.rounded_rectangle([X(60), X(y + 62), W - X(60), X(y + 80)], radius=X(9), fill=(220, 226, 234), outline=INK, width=X(4))
rack(RACK, tines=False)
# lower level: plate tower blocks on the bottom rack
LOW = 1330
for i, x in enumerate(range(140, 2440, 115)):
    col = [(255, 255, 255), (250, 235, 215), (220, 240, 255)][i % 3]
    pw, ph = 34, 230 + (i * 37) % 90
    d.rounded_rectangle([X(x), X(LOW - ph), X(x + pw), X(LOW)], radius=X(16), fill=col, outline=INK, width=X(5))
    for k in range(3):
        d.rectangle([X(x + 11), X(LOW - ph + 40 + k * 55), X(x + 23), X(LOW - ph + 62 + k * 55)], fill=(255, 220, 120))
rack(LOW, tines=True, step=115)
# spray arm hint at the very bottom
d.rounded_rectangle([X(900), X(1415), X(1660), X(1440)], radius=X(10), fill=(140, 150, 165), outline=INK, width=X(5))

# characters: Noam inside safe area, others in the desktop strip
draw_char(img, 'yoav', X(445), X(RACK), X(46), lw=X(5))
draw_char(img, 'maayan', X(320), X(RACK), X(38), lw=X(5), look=(0.6, 0))
draw_char(img, 'noam', X(700), X(RACK), X(56), lw=X(6), wave=True, look=(0.4, 0.2))
draw_char(img, 'roi', X(2250), X(RACK), X(48), lw=X(5), look=(-0.6, 0))

# title + tagline inside safe area
ft = font('/mnt/project-files/noam-world/fonts/Fredoka.ttf', X(150), 'Bold')
he_text(img, (X(1390), X(640)), 'העולם של נועם', ft, (255, 214, 60), stroke=X(14), shadow=(X(8), X(10), INK))
fs = font('/mnt/project-files/noam-world/fonts/Fredoka.ttf', X(50), 'SemiBold')
tag = 'עולם אחד. מדיח אחד. חוקים מוזרים בלי סוף.'
bb = d.textbbox((X(1390), X(790)), tag, font=fs, anchor='mm', direction='rtl', language='he')
d.rounded_rectangle([bb[0] - X(30), bb[1] - X(16), bb[2] + X(30), bb[3] + X(18)], radius=X(30), fill=INK)
he_text(img, (X(1390), X(790)), tag, fs, (255, 255, 255))

out = img.resize((2560, 1440), Image.LANCZOS).convert('RGB')
out.save('/mnt/project-files/noam-world/banner-2560x1440.png')
g = out.copy(); gd = ImageDraw.Draw(g)
gd.rectangle([507, 508, 2053, 931], outline=(255, 0, 0), width=4)
g.resize((1280, 720)).save('/tmp/banner_guide.png')
out.crop((507, 508, 2053, 931)).save('/tmp/banner_safe.png')
