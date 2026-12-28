import sys; sys.path.insert(0, '/mnt/project-files/noam-world')
from blocks import *
S = 3; W = 800 * S
img = Image.new('RGBA', (W, W), (255, 255, 255, 255))
d = ImageDraw.Draw(img)
# split sky: dark left, light right
d.rectangle([0, 0, W // 2, W], fill=(86, 90, 112))
d.rectangle([W // 2, 0, W, W], fill=(150, 215, 255))
cloud(img, W * 0.22, W * 0.17, W * 0.42, (30, 31, 42), ink=False, seed=3)
cloud(img, W * 0.8, W * 0.17, W * 0.42, (255, 255, 255), ink=False, seed=5)
d.line([(W // 2, 0), (W // 2, W)], fill=INK, width=4 * S)
# Noam, big bust: head fills upper-centre
u = W / 5.4
draw_char(img, 'noam', W / 2, W * 1.47, u, lw=u * 0.09, look=(0, 0.1))
out = img.resize((800, 800), Image.LANCZOS).convert('RGB')
out.save('/mnt/project-files/noam-world/profile-800.png')
# circle preview at small size
m = Image.new('L', (800, 800), 0); ImageDraw.Draw(m).ellipse([0, 0, 799, 799], fill=255)
prev = Image.new('RGB', (800, 800), (255, 255, 255)); prev.paste(out, (0, 0), m)
prev.resize((98, 98), Image.LANCZOS).save('/tmp/prev_small.png')
prev.save('/tmp/prev_circle.png')
