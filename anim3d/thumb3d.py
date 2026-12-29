# python3 anim3d/thumb3d.py <video.mp4> <time> "<line1>" "<line2>" <out.jpg> [text_x 0..1]
import sys, subprocess, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
from PIL import Image
from render import he, F
v, t, l1, l2, out = sys.argv[1:6]; TX = float(sys.argv[6]) if len(sys.argv) > 6 else 0.7
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', t, '-i', v, '-frames:v', '1', '/tmp/_th3.png'], check=True)
im = Image.open('/tmp/_th3.png').convert('RGBA').resize((1280, 720))
he(im, (1280 * TX, 720 * 0.18), l1, F(100), (255, 214, 60), stroke=13)
he(im, (1280 * TX, 720 * 0.35), l2, F(84), (255, 255, 255), stroke=11)
im.convert('RGB').save(out, quality=92)
