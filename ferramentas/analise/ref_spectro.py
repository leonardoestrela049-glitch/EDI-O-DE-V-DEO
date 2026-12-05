"""Espectrograma com marcações de cortes (vermelho) e fala (faixa verde). Uso: ref_spectro.py <video> <words> <shots> <png>"""
import json, subprocess, sys, numpy as np, librosa
from PIL import Image, ImageDraw, ImageFont
src, wp, sp, out = sys.argv[1:5]
SR = 32000
y = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",src,"-f","f32le","-ac","1","-ar",str(SR),"-"],capture_output=True,check=True).stdout, np.float32)
H = 256; hop = 320  # 100 colunas/s
M = librosa.feature.melspectrogram(y=y, sr=SR, n_fft=2048, hop_length=hop, n_mels=H, fmax=16000)
D = librosa.power_to_db(M, ref=np.max); D = np.clip((D + 80) / 80, 0, 1)[::-1]
rgb = (np.stack([D**1.5, D**0.8, D**3], -1) * 255).astype(np.uint8)
W = [w for s in json.load(open(wp)) for w in s["words"]]
cuts = [s["t0"] for s in json.load(open(sp))["shots"]][1:]
f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 16)
seg = 3000  # 30 s por linha
rows = []
for a in range(0, rgb.shape[1], seg):
    im = Image.new("RGB", (seg, H + 40), (10, 10, 10)); im.paste(Image.fromarray(rgb[:, a:a + seg]), (0, 20))
    d = ImageDraw.Draw(im)
    for w in W:
        x0, x1 = w["s"] * 100 - a, w["e"] * 100 - a
        if x1 > 0 and x0 < seg: d.rectangle([x0, H + 22, x1, H + 32], fill=(40, 200, 90))
    for c in cuts:
        x = c * 100 - a
        if 0 <= x < seg: d.line([x, 0, x, H + 20], fill=(255, 40, 40), width=2)
    for s in range(0, 31):
        x = s * 100; d.line([x, 0, x, 8], fill="white"); d.text((x + 2, 0), f"{a/100+s:.0f}", font=f, fill="white")
    rows.append(im)
can = Image.new("RGB", (seg, len(rows) * (H + 46)), (0, 0, 0))
for i, r in enumerate(rows): can.paste(r, (0, i * (H + 46)))
can.save(out); print(out, can.size)
