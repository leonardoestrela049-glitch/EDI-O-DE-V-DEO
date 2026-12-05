"""Animação de cartões de avaliação sobre fundo chroma key (verde), com 'plim' a cada cartão.
Uso: python anim_reviews.py <reviews.json> <saida.mp4>
"""
import json, math, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

REV = json.load(open(sys.argv[1])); OUT = sys.argv[2]
FPS, W, H, SR = 30, 1080, 1920, 48000
GREEN = (0, 177, 64)
FD = "/usr/share/fonts/opentype/inter"
F = {k: f"{FD}/Inter-{k}.otf" for k in ("Regular", "SemiBold", "Bold", "ExtraBold")}
AV = [(66, 133, 244), (219, 68, 55), (15, 157, 88), (171, 71, 188), (255, 112, 67), (0, 137, 123),
      (92, 107, 192), (240, 98, 146), (124, 179, 66), (3, 155, 229)]

def star(d, cx, cy, r, fill):
    d.polygon([(cx + (r if i % 2 == 0 else r * 0.45) * math.cos(-math.pi / 2 + i * math.pi / 5),
                cy + (r if i % 2 == 0 else r * 0.45) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)], fill=fill)

def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + ([cur] if cur else [])

def make_card(i, rv):
    S, CW, pad = 2, 760 * 2, 34 * 2
    fn, fs, ft, fa, ftag = (ImageFont.truetype(F["Bold"], 34 * S), ImageFont.truetype(F["Regular"], 24 * S),
                            ImageFont.truetype(F["Regular"], 30 * S), ImageFont.truetype(F["SemiBold"], 34 * S),
                            ImageFont.truetype(F["ExtraBold"], 20 * S))
    tmp = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    lines = wrap(tmp, rv["text"], ft, CW - 2 * pad)
    lh, av = 42 * S, 76 * S
    ch = pad + av + 22 * S + 34 * S + 20 * S + len(lines) * lh + pad - 8 * S
    im = Image.new("RGBA", (CW, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, CW - 1, ch - 1], 28 * S, fill=(255, 255, 255, 255), outline=(218, 220, 224, 255), width=2 * S)
    d.ellipse([pad, pad, pad + av, pad + av], fill=AV[i % len(AV)])
    d.text((pad + av / 2, pad + av / 2 + S), rv["name"][0].upper(), font=fa, fill="white", anchor="mm")
    nx = pad + av + 22 * S
    d.text((nx, pad + 6 * S), rv["name"], font=fn, fill=(32, 33, 36), anchor="la")
    d.text((nx, pad + 50 * S), rv["sub"], font=fs, fill=(112, 117, 122), anchor="la")
    sy = pad + av + 22 * S + 17 * S
    for k in range(5):
        star(d, pad + 17 * S + k * 38 * S, sy, 16 * S, (251, 188, 4))
    # tarja SIMULAÇÃO no lugar da data
    tx = pad + 5 * 38 * S + 16 * S
    tw = d.textlength(rv["tag"], font=ftag)
    d.rounded_rectangle([tx, sy - 17 * S, tx + tw + 24 * S, sy + 17 * S], 17 * S, fill=(217, 48, 37))
    d.text((tx + 12 * S + tw / 2, sy + S), rv["tag"], font=ftag, fill="white", anchor="mm")
    ty = sy + 17 * S + 20 * S
    for k, ln in enumerate(lines):
        d.text((pad, ty + k * lh), ln, font=ft, fill=(60, 64, 67), anchor="la")
    im = im.resize((CW // S, ch // S), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    return np.concatenate([a[..., :3] * (a[..., 3:] / 255), a[..., 3:] / 255], axis=2)

CARDS = [make_card(i, r) for i, r in enumerate(REV)]
N = len(CARDS)
SLOTS = [(540, 800, -2.0, 0.92), (330, 430, 2.5, 0.84), (750, 1230, -3.0, 0.86), (330, 1560, 2.0, 0.84),
         (750, 540, 3.0, 0.84), (330, 1010, -2.6, 0.86), (750, 1650, -1.8, 0.84), (540, 1360, 1.5, 0.9),
         (760, 900, 2.2, 0.84), (560, 1080, -1.2, 0.95)]
T0, GAPS = 0.35, [0.60, 0.55, 0.50, 0.47, 0.44, 0.41, 0.39, 0.37, 0.36]
CT = [T0]
for g in GAPS[: N - 1]:
    CT.append(CT[-1] + g)
DUR = CT[-1] + 2.2
TOTAL = round(DUR * FPS)

def ease_out_back(u, s=1.6):
    u = min(max(u, 0), 1) - 1
    return u * u * ((s + 1) * u + s) + 1

# faixa superior fixa
def banner():
    S = 2
    f = ImageFont.truetype(F["ExtraBold"], 30 * S)
    txt = "SIMULAÇÃO · avaliações ilustrativas"
    tw = ImageDraw.Draw(Image.new("RGB", (8, 8))).textlength(txt, font=f)
    w, h = int(tw + 60 * S), 64 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=(217, 48, 37, 255))
    d.text((w / 2, h / 2 + S), txt, font=f, fill="white", anchor="mm")
    im = im.resize((w // S, h // S), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    return np.concatenate([a[..., :3] * (a[..., 3:] / 255), a[..., 3:] / 255], axis=2)
BAN = banner()

def frame(t):
    img = np.empty((H, W, 3), np.float32); img[:] = GREEN
    bh, bw = BAN.shape[:2]
    y0, x0 = 120 - bh // 2, (W - bw) // 2
    img[y0:y0 + bh, x0:x0 + bw] = img[y0:y0 + bh, x0:x0 + bw] * (1 - BAN[..., 3:]) + BAN[..., :3]
    for i in range(N):
        d = t - CT[i]
        if d < 0:
            continue
        sc = 0.62 + 0.38 * ease_out_back(d / 0.32); al = min(1, d / 0.12); dy = 26 * (1 - min(1, d / 0.3)) ** 2
        cx, cy, rot, base = SLOTS[i]
        c = CARDS[i]; ch, cw = c.shape[:2]
        M = cv2.getRotationMatrix2D((cw / 2, ch / 2), rot, base * sc)
        M[0, 2] += cx - cw / 2; M[1, 2] += cy + dy - ch / 2
        wp = cv2.warpAffine(c, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
        a = wp[..., 3:] * al
        img = img * (1 - a) + wp[..., :3] * al
    return np.clip(img + 0.5, 0, 255).astype(np.uint8)

def plim(f0, dur=1.1):
    t = np.arange(int(dur * SR)) / SR
    y = sum(a * np.sin(2 * np.pi * f0 * m * t) * np.exp(-t / dc) for m, a, dc in
            [(1, 1.0, 0.42), (2.0, 0.38, 0.22), (2.76, 0.22, 0.14), (5.4, 0.08, 0.06)])
    return (y * np.minimum(1, t / 0.002) / 1.7).astype(np.float32)

NOTES = [1046.5, 1174.66, 1318.51, 1567.98, 1760.0, 2093.0, 1760.0, 1567.98, 1760.0, 2093.0]
audio = np.zeros((TOTAL * SR // FPS, 2), np.float32)
for k, t in enumerate(CT):
    p = plim(NOTES[k % len(NOTES)]); pan = -0.35 if k % 2 else 0.35
    st = np.stack([p * math.cos((pan + 1) * math.pi / 4) * 1.414, p * math.sin((pan + 1) * math.pi / 4) * 1.414], 1)
    i = int((t + 0.01) * SR); j = min(len(audio), i + len(st)); audio[i:j] += st[: j - i] * 0.30
apath = OUT.rsplit(".", 1)[0] + "_audio.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", apath],
               input=audio.tobytes(), check=True)

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-i", apath, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
for j in range(TOTAL):
    enc.stdin.write(frame(j / FPS).tobytes())
enc.stdin.close(); enc.wait()
print("ok", OUT, TOTAL / FPS, "s")
