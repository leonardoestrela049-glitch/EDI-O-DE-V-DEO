"""Tira de quadros consecutivos (recorte) para estudar animações. Uso: ref_strip.py <video> <t0> <n> <passo_q> <y0> <y1> <png>"""
import subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
src, t0, n, st, y0, y1, out = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
raw = subprocess.run(["ffmpeg","-v","error","-ss",str(t0),"-i",src,"-frames:v",str(n*st),"-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True,check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, 1280, 720, 3)[::st]
f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 20)
cols = 4; h = y1 - y0; rows = (len(fr) + cols - 1) // cols
can = Image.new("RGB", (cols * 360, rows * (h // 2 + 26)), (20, 20, 20)); d = ImageDraw.Draw(can)
for i, x in enumerate(fr):
    im = Image.fromarray(x[y0:y1]).resize((360, h // 2))
    cx, cy = (i % cols) * 360, (i // cols) * (h // 2 + 26)
    can.paste(im, (cx, cy + 26)); d.text((cx + 4, cy + 2), f"+{i*st} q ({t0 + i*st/30:.2f}s)", font=f, fill="white")
can.save(out); print(out, can.size)
