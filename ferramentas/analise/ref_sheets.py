"""Folhas de contato com carimbo de tempo. Uso: ref_sheets.py <video> <shots.json> <prefixo> <passo_s> [t_ini t_fim]"""
import json, subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
src, shots_p, pre, step = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
sh = json.load(open(shots_p)); fps = sh["fps"]; nf = sh["n_frames"]
cut_t = [s["t0"] for s in sh["shots"]][1:]
t_ini = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
t_fim = float(sys.argv[6]) if len(sys.argv) > 6 else nf / fps
TW, TH, COLS, ROWS = 240, 427, 6, 4
f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 22)
ts = list(np.arange(t_ini, t_fim - 1e-6, step))
w, h = 720, 1280
# decodifica tudo uma vez
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={TW}:{TH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, TH, TW, 3)
per = COLS * ROWS
for si in range(0, len(ts), per):
    can = Image.new("RGB", (COLS * TW, ROWS * (TH + 30)), (20, 20, 20)); d = ImageDraw.Draw(can)
    for j, t in enumerate(ts[si:si + per]):
        i = min(len(fr) - 1, int(round(t * fps)))
        x, y = (j % COLS) * TW, (j // COLS) * (TH + 30)
        can.paste(Image.fromarray(fr[i]), (x, y + 30))
        newcut = any(t - step < c <= t + 1e-6 for c in cut_t)
        d.rectangle([x, y, x + TW - 1, y + 29], fill=(200, 30, 30) if newcut else (45, 45, 45))
        d.text((x + 6, y + 3), f"{t:5.2f}s  q{i}", font=f, fill="white")
    can.save(f"{pre}_{si // per:02d}.jpg", quality=88)
    print(f"{pre}_{si // per:02d}.jpg", ts[si], ts[min(len(ts) - 1, si + per - 1)])
