# python3 thumb.py <video.mp4> <time> "<line1>" "<line2>" <out.jpg> [short]
import sys, subprocess, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from render import he, F
from chars import INK
v, t, l1, l2, out = sys.argv[1:6]; TX = float(sys.argv[6]) if len(sys.argv) > 6 else 0.62; short = False
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', t, '-i', v, '-frames:v', '1', '/tmp/_th.png'], check=True)
im = Image.open('/tmp/_th.png').convert('RGBA')
W, H = im.size
if not short:
    im = im.crop((0, 0, W, int(H * 0.86))).resize((1280, int(1280 * H * 0.86 / W)))
    canvas = Image.new('RGBA', (1280, 720), (27, 24, 40, 255)); canvas.alpha_composite(im, (0, 0)); im = canvas
    W, H = 1280, 720
d = ImageDraw.Draw(im)
s = W / 1280
he(im, (W * TX, H * 0.2), l1, F(int(96 * s)), (255, 214, 60), stroke=int(12 * s))
he(im, (W * TX, H * 0.36), l2, F(int(80 * s)), (255, 255, 255), stroke=int(10 * s))
im.convert('RGB').save(out, quality=92)
