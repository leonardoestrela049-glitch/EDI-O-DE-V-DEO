"""Muca Cell: os 3 cartões de check da edição de teste exportados em fundo verde (chroma key).

Uso: python edit4_muca_cartoes_chroma.py <saida.mp4> [--sem-audio]

Para chroma, o vidro fosco do vídeo (fundo desfocado visto através do cartão) vira cartão OPACO:
tudo o que é semitransparente sobre o verde sai esverdeado depois do recorte. Pelo mesmo motivo,
as entradas e saídas usam escala e deslize em vez de fade. Os tempos e posições são os da edição
(ritmo da fala), com o primeiro cartão entrando em 0,10 s. O áudio leva o pop e o "plim" de cada cartão.
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "editor"))
import sintese as S
import grafico as G

OUT = sys.argv[1]
COM_AUDIO = "--sem-audio" not in sys.argv
FPS, W, H = 30, 1080, 1920
VERDE = np.array([0, 255, 0], np.float32) / 255          # #00FF00: maior margem de recorte (ver manual/03)
GOLD, WHITE = "#F0BC45", "#FFFFFF"

# tempos relativos da edição: 7,507 / 9,527 / 11,537 s; saída 12,933 s -> deslocados para começar em 0,10 s
T0 = 0.10
CARD_W, CARD_H, CARD_R, CARD_CX = 820, 112, 28, 525
CARDS = [dict(txt=[("Explicamos tudo sobre o aparelho", WHITE)], t=T0, y=1150),
         dict(txt=[("Até ", WHITE), ("6 meses", GOLD), (" de garantia", WHITE)], t=T0 + 2.020, y=1282),
         dict(txt=[("Suporte mesmo depois da compra", WHITE)], t=T0 + 4.030, y=1414)]
CARD_OUT = T0 + 5.426
DUR = CARD_OUT + 0.10 + 0.20 + 0.35                     # última saída + respiro em verde
N = int(round(DUR * FPS))


def card_text(parts, maxw=CARD_W - 150):
    ss = 2; size = 44
    while True:
        f = G.font("Inter-Bold.otf", size * ss)
        tw = sum(f.getlength(p) for p, _ in parts)
        if tw <= maxw * ss or size <= 30:
            break
        size -= 1
    bb = f.getbbox("ÁgpÇ"); h = bb[3] - bb[1] + 8 * ss
    img = Image.new("RGBA", (int(tw) + 8, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = 0
    for p, col in parts:
        d.text((x, -bb[1] + 4 * ss), p, font=f, fill=G.hexrgb(col) + (255,)); x += f.getlength(p)
    return G.to_layer(img.resize((img.width // ss, img.height // ss), Image.LANCZOS))


def check_icon(prog, d=58):
    """círculo dourado com o 'check' desenhado progressivamente (prog 0–1)."""
    ss = 4; s = d * ss
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); dr = ImageDraw.Draw(img)
    dr.ellipse([0, 0, s - 1, s - 1], fill=G.hexrgb(GOLD) + (255,))
    pts = [(0.27, 0.53), (0.44, 0.69), (0.74, 0.36)]
    L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); tot = (L1 + L2) * prog
    seg = [pts[0]]
    if tot <= L1:
        u = tot / L1; seg.append((pts[0][0] + (pts[1][0] - pts[0][0]) * u, pts[0][1] + (pts[1][1] - pts[0][1]) * u))
    else:
        u = (tot - L1) / L2; seg += [pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * u, pts[1][1] + (pts[2][1] - pts[1][1]) * u)]
    if prog > 0.02:
        dr.line([(x * s, y * s) for x, y in seg], fill=(20, 16, 8, 255), width=int(0.11 * s), joint="curve")
        for x, y in (seg[0], seg[-1]):
            r = 0.055 * s; dr.ellipse([x * s - r, y * s - r, x * s + r, y * s + r], fill=(20, 16, 8, 255))
    return G.to_layer(img.resize((d, d), Image.LANCZOS))


def card_base():
    """cartão opaco no tom médio do vidro do vídeo: gradiente vertical leve + borda clara fina."""
    m = G.rrect_mask(CARD_W, CARD_H, CARD_R)
    inner = np.zeros_like(m); inner[2:-2, 2:-2] = G.rrect_mask(CARD_W - 4, CARD_H - 4, CARD_R - 2)
    edge = np.clip(m - inner, 0, 1)
    yy = np.linspace(0, 1, CARD_H, dtype=np.float32)[:, None, None]
    top, bot = np.array([46, 45, 50], np.float32) / 255, np.array([27, 26, 30], np.float32) / 255
    rgb = (top * (1 - yy) + bot * yy) * np.ones((1, CARD_W, 1), np.float32)
    rgb = rgb * (1 - edge[..., None] * 0.20) + edge[..., None] * 0.20
    return np.dstack([rgb * m[..., None], m]).astype(np.float32)


BASE = card_base()
CHECKS = [check_icon(p / 12) for p in range(13)]


def over_rgba(dst, L, cx, cy):
    """compõe camada pré-multiplicada sobre outra camada pré-multiplicada (canal alfa incluso)."""
    h, w = L.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    roi = dst[y0:y0 + h, x0:x0 + w]
    roi *= 1 - L[..., 3:4]
    roi += L


# G.over só mexe nos 3 canais de cor: o cartão tem alfa, então é montado com over_rgba
for c in CARDS:
    c["L"] = card_text(c["txt"])
for c in CARDS:
    c["F"] = []
    for k in range(13):
        L = BASE.copy()
        ic = CHECKS[k]
        over_rgba(L, ic, 30 + ic.shape[1] / 2, CARD_H / 2)
        over_rgba(L, c["L"], 110 + c["L"].shape[1] / 2, CARD_H / 2)
        c["F"].append(L)


def frame(t):
    img = np.ones((H, W, 3), np.float32) * VERDE
    for i, c in enumerate(CARDS):
        u = (t - c["t"]) / 0.32
        if u < 0:
            continue
        sc = 0.62 + 0.38 * G.ease_out_back(u, 1.6)      # entra crescendo (sem fade: opaco desde o 1º quadro)
        dx = -70 * (1 - G.ease_out_cubic(u))
        to = CARD_OUT + 0.05 * i
        if t > to:
            v = (t - to) / 0.20
            if v >= 1:
                continue
            sc *= 1 - G.ease_in_cubic(v) * 0.999        # sai encolhendo até sumir
            dx += 40 * G.ease_in_cubic(v)
        prog = min(1, max(0, (t - c["t"] - 0.12) / 0.22))
        L = c["F"][int(round(prog * 12))]
        if abs(sc - 1) > 1e-3:
            L = G.transform_layer(L, sc)
        G.over(img, L, CARD_CX + dx, c["y"])
    return img


def audio(path):
    tr = S.Track(DUR + 0.8)
    for c, f in zip(CARDS, (1760, 2217, 2637)):
        tr.place(S.pop(), c["t"], -20); tr.place(S.ding(f, 0.8), c["t"] + 0.13, -21)
    w, pk = S.whoosh(0.35, 0.5, seed=60, f_lo=500, f_hi=3000, f_end=1200)
    tr.place(w, CARD_OUT - 0.05, -24)
    x = tr.x[: int(round(DUR * S.SR))]
    x = x * (10 ** (-6 / 20) / max(1e-9, np.abs(x).max()))   # pico em -6 dBFS: sobra para mixar
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(S.SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s24le", path], input=np.ascontiguousarray(x).tobytes(), check=True)


if __name__ == "__main__":
    tmp_v = OUT + ".video.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-",
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "12",
                            "-profile:v", "high", "-level", "4.2", "-colorspace", "bt709",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                            "-movflags", "+faststart", tmp_v], stdin=subprocess.PIPE)
    for j in range(N):
        f = frame(j / FPS)
        enc.stdin.write((np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait()
    if COM_AUDIO:
        wav = OUT + ".sfx.wav"
        audio(wav)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp_v, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", OUT],
                       check=True)
        os.remove(wav); os.remove(tmp_v)
    else:
        os.replace(tmp_v, OUT)
    print(f"ok {OUT} ({N} quadros, {DUR:.2f} s)")
