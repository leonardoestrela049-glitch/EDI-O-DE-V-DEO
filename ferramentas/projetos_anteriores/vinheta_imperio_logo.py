"""Império Phones: vinheta de final de vídeo com o logo (1080x1920, 4 s, som sintetizado).

Uso: python vinheta_imperio_logo.py <logo.jpg> <trabalho/> <saida.mp4> [--frames 0,15,...] [--matte]
  --frames  só renderiza esses quadros em PNG (trabalho/prev/)
  --matte   só salva o recorte do logo sobre cores de teste (trabalho/matte_*.png)

Recorte: o logo veio como JPEG 640x640 sobre fundo cinza em degradê, com sombras. O fundo é ajustado por um
polinômio (resíduo < 1 nível) e a camada do logo é P = I − (1 − a)·B, com a ≥ alfa mínimo que explica o pixel.
Assim, composta sobre o mesmo fundo, a camada reproduz o original exatamente (sombras incluídas), e as
peças podem ser animadas separadamente: emblema, letras de IMPÉRIO, fios dourados e letras de PHONES.
"""
import os, subprocess, sys
import numpy as np, cv2
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "editor"))
import sintese as S
import grafico as G

SRC, WORK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ARGS = sys.argv[4:]
PREVIEW = [int(x) for x in ARGS[ARGS.index("--frames") + 1].split(",")] if "--frames" in ARGS else None
FPS, W, H = 30, 1080, 1920
DUR = 4.0
N = int(round(DUR * FPS))
UP = 2                                   # peças guardadas a 2x da fonte (master)
LOGO_C = (327.5, 325.0)                  # centro óptico do logo na fonte (texto e fios centrados aqui)
FRAME_C = (540.0, 880.0)                 # onde o centro do logo fica no quadro (acima do meio: livre da UI)
S_FINAL = 1.85                           # px do quadro por px da fonte (logo com ~700 px de largura)

# ============================================================== recorte
im = cv2.imread(SRC)[..., ::-1].astype(np.float32) / 255
h0, w0 = im.shape[:2]
lum = im @ np.array([.2126, .7152, .0722], np.float32)
chroma = im.max(2) - im.min(2)
core = ((chroma > 0.10) | (lum < 0.55)).astype(np.uint8)
core = cv2.morphologyEx(core, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))

far = cv2.dilate(core, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))) == 0
yy, xx = np.mgrid[0:h0, 0:w0].astype(np.float32)
X, Y = xx / w0 - .5, yy / h0 - .5
def basis(X, Y, d=4):
    return np.stack([X ** i * Y ** j for i in range(d + 1) for j in range(d + 1 - i)], -1)
A_, b_ = basis(X[far], Y[far]), lum[far]
for _ in range(3):
    coef, *_ = np.linalg.lstsq(A_, b_, rcond=None)
    r = A_ @ coef - b_
    keep = np.abs(r) < 3 * r.std() + 1e-4
    A_, b_ = A_[keep], b_[keep]
B = (basis(X, Y) @ coef).astype(np.float32)               # fundo cinza neutro (R = G = B)
Bc = B[..., None]

# fora do logo só há sombra (suave): o resíduo I − B é alisado ali para tirar os blocos e o ringing do JPEG
zona = cv2.dilate(core, np.ones((5, 5), np.uint8)).astype(np.float32)       # logo + 2 px
w_out = 1 - cv2.GaussianBlur(zona, (0, 0), 1.0)
R = im - Bc
num = cv2.GaussianBlur(R * (1 - zona)[..., None], (0, 0), 2.5)
den = cv2.GaussianBlur(1 - zona, (0, 0), 2.5)[..., None]
Rs = np.where(den > 0.05, num / np.maximum(den, 1e-4), R)
im = im * (1 - w_out[..., None]) + (Bc + Rs) * w_out[..., None]
dev = np.abs(im - Bc).max(2)
# só o lado escuro (sombra): reflexo mais claro que o fundo, fora do logo, vira fundo (poucos níveis);
# com 1 − B ≈ 0,07 ele viraria uma placa branca semiopaca quando a peça se mexe
a_min = np.clip((1 - im / Bc).max(2), 0, 1)
a_min *= np.clip((dev - 0.008) / 0.02, 0, 1)                                 # desvio < 2 níveis = fundo
core_in = cv2.erode(core, np.ones((3, 3), np.uint8)).astype(np.float32)
alpha = np.maximum(a_min, cv2.GaussianBlur(core_in, (0, 0), 0.8))

# componentes -> peças
n, lab, st, cen = cv2.connectedComponentsWithStats(core, 8)
emb, letters, phones, lines, accents = [], [], [], [], []
for i in range(1, n):
    x, y, w, h, a = st[i]
    if a < 15:
        continue
    if y + h < 410:
        emb.append(i)
    elif 405 <= y and y + h <= 431 and a < 300:
        accents.append(i)
    elif y >= 420 and 40 <= h <= 70:
        letters.append(i)
    elif y >= 495 and h < 12 and w > 40:
        lines.append(i)
    elif y >= 495 and 15 <= h <= 35:
        phones.append(i)
    else:
        emb.append(i)
letters.sort(key=lambda i: st[i, 0]); phones.sort(key=lambda i: st[i, 0]); lines.sort(key=lambda i: st[i, 0])
groups = {}                                                 # componente -> id da peça
PARTS = []
def new_part(kind, comps, k=0):
    pid = len(PARTS)
    PARTS.append(dict(kind=kind, k=k, comps=comps))
    for c in comps:
        groups[c] = pid
new_part("emb", emb)
for k, c in enumerate(letters):
    cs = [c] + [a for a in accents if abs(cen[a][0] - cen[c][0]) < st[c, 2] / 2 + 4]
    new_part("letra", cs, k)
for k, c in enumerate(lines):
    new_part("fio", [c], k)
for k, c in enumerate(phones):
    new_part("phones", [c], k)

pid_map = np.full(n, -1, np.int32)
for c, p in groups.items():
    pid_map[c] = p
lab_p = pid_map[lab]
dist, (iy, ix) = distance_transform_edt(lab_p < 0, return_indices=True)
assign = lab_p[iy, ix]
# acima da linha das letras (y < 429) tudo é do emblema (sombra da base do celular), menos o acento do É
topo = (yy < 429) & (assign > 0)
topo &= distance_transform_edt(~np.isin(lab, letters + accents)) > 2.5    # borda das letras fica com elas
assign[topo] = 0
alpha[dist > 28] = 0
P = np.clip(im - (1 - alpha[..., None]) * Bc, 0, alpha[..., None])  # camada pré-multiplicada
col = P / np.maximum(alpha[..., None], 1e-4)
gold = np.clip((col[..., 0] - col[..., 2] - 0.06) / 0.12, 0, 1) * (alpha > 0.5)

# o acento do É fica dentro da sombra do celular: o emblema recebe a sombra preenchida por baixo do acento
# e o acento é recalculado contra a parede já sombreada (B' = B·(1 − a_sh)), para o quadro final bater
SH_EMB = np.zeros_like(alpha)
if accents:
    zone = distance_transform_edt(~np.isin(lab, accents)) <= 2.5
    # sombra por baixo do acento: em cada linha, interpolação entre os vizinhos imediatos (3 px de cada lado)
    a_dark = np.clip((1 - im / Bc).max(2), 0, 1)
    SH_EMB = np.zeros_like(alpha)
    for y in np.nonzero(zone.any(1))[0]:
        if y >= 429:
            continue
        xs_ = np.nonzero(zone[y])[0]; xl, xr = xs_.min(), xs_.max()
        vl, vr = a_dark[y, xl - 4:xl - 1].mean(), a_dark[y, xr + 2:xr + 5].mean()
        SH_EMB[y, xs_] = np.interp(xs_, [xl - 2.5, xr + 3.5], [vl, vr])
    Bp = Bc * (1 - SH_EMB[..., None])
    dev2 = np.abs(im - Bp).max(2)
    a2 = np.clip((1 - im / Bp).max(2), 0, 1) * np.clip((dev2 - 0.008) / 0.02, 0, 1)
    a2 = np.maximum(a2, cv2.GaussianBlur(core_in, (0, 0), 0.8))
    P2 = np.clip(im - (1 - a2[..., None]) * Bp, 0, a2[..., None])
    alpha = np.where(zone, a2, alpha); P = np.where(zone[..., None], P2, P)
    assign[zone] = groups[accents[0]]

for p in PARTS:
    m = (assign == PARTS.index(p)) & (alpha > 0)
    extra = SH_EMB if p["kind"] == "emb" else np.zeros_like(alpha)
    ys, xs = np.nonzero(m | (extra > 0.003))
    x0, x1, y0, y1 = xs.min() - 6, xs.max() + 7, ys.min() - 6, ys.max() + 7
    L = np.dstack([P * m[..., None], np.maximum(alpha * m, extra)])[y0:y1, x0:x1]
    g = (gold * m)[y0:y1, x0:x1]
    sz = ((x1 - x0) * UP, (y1 - y0) * UP)
    L = cv2.resize(L, sz, interpolation=cv2.INTER_LANCZOS4)
    L[..., 3] = np.clip(L[..., 3], 0, 1); L[..., :3] = np.clip(L[..., :3], 0, L[..., 3:4])
    p["L"] = L.astype(np.float32)
    p["gold"] = np.clip(cv2.resize(g, sz, interpolation=cv2.INTER_LINEAR), 0, 1).astype(np.float32)
    p["pos"] = (x0 * UP, y0 * UP)                           # canto sup. esq. no master
    p["c"] = ((x0 + x1) / 2 * UP, (y0 + y1) / 2 * UP)
    p["bbox"] = (xs.min(), xs.max(), ys.min(), ys.max())
HM, WM = h0 * UP, w0 * UP

if "--matte" in ARGS:
    for nome, cor in (("azul", (0.20, 0.35, 0.60)), ("cinza_original", None)):
        bg = Bc * np.ones((1, 1, 3), np.float32) if cor is None else np.ones((h0, w0, 3), np.float32) * np.array(cor, np.float32)
        out = P + (1 - alpha[..., None]) * bg
        cv2.imwrite(f"{WORK}/matte_{nome}.png", (np.clip(out, 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8))
    vis = (np.stack([assign % 7 * 36, assign % 5 * 50, assign % 3 * 90], -1) * (alpha[..., None] > 0.05)).astype(np.uint8)
    cv2.imwrite(f"{WORK}/matte_pecas.png", vis)
    cv2.imwrite(f"{WORK}/matte_ouro.png", (gold * 255).astype(np.uint8))
    print("peças:", [(p["kind"], p["k"], p["bbox"]) for p in PARTS])
    im0 = cv2.imread(SRC)[..., ::-1].astype(np.float32) / 255
    print("diferença recomposto x original (níveis) p99/máx:", np.percentile(np.abs(P + (1 - alpha[..., None]) * Bc - im0) * 255, 99).round(1), float(np.abs(P + (1 - alpha[..., None]) * Bc - im0).max() * 255))
    sys.exit()

# ============================================================== animação
EMB_T0, EMB_D = 0.12, 0.60
LET_T0, LET_STEP, LET_D = 0.58, 0.05, 0.42
FIO_T0, FIO_D = 1.08, 0.50
PH_T0, PH_STEP, PH_D = 1.10, 0.04, 0.50
SH_T0, SH_T1 = 1.66, 2.32
T_IMPACT = 0.36
CLIP_Y = (488 + 8) * UP                  # linha de base de IMPÉRIO: as letras sobem de trás dela


def warp_into(canvas, L, s, cx, cy, alpha=1.0, blur=0.0, extra=None):
    """compõe L (pré-mult.) escalada por s em torno do seu centro, centrada em (cx, cy) do canvas."""
    if alpha <= 0.003:
        return
    h, w = L.shape[:2]
    if blur > 0.3:
        k = int(blur * 3) * 2 + 1
        L = cv2.GaussianBlur(L, (k, k), blur)
    if s < 1:
        sg = 0.42 * np.sqrt(1 / s ** 2 - 1)
        if sg > 0.25:
            L = cv2.GaussianBlur(L, (0, 0), sg)
    hw, hh = w * s / 2 + 2, h * s / 2 + 2
    X0, Y0 = int(np.floor(cx - hw)), int(np.floor(cy - hh))
    X1, Y1 = int(np.ceil(cx + hw)), int(np.ceil(cy + hh))
    X0c, Y0c, X1c, Y1c = max(0, X0), max(0, Y0), min(canvas.shape[1], X1), min(canvas.shape[0], Y1)
    if X1c <= X0c or Y1c <= Y0c:
        return
    M = np.array([[s, 0, cx - s * w / 2 - X0c], [0, s, cy - s * h / 2 - Y0c]], np.float32)
    sub = cv2.warpAffine(L, M, (X1c - X0c, Y1c - Y0c), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if extra is not None:
        sub = sub * extra(X0c, Y0c, X1c, Y1c)[..., None]
    sub *= alpha
    roi = canvas[Y0c:Y1c, X0c:X1c]
    roi *= 1 - sub[..., 3:4]
    roi += sub


def paste(canvas, L, pos, mul=None):
    x0, y0 = pos; h, w = L.shape[:2]
    sub = L if mul is None else L * mul[..., None]
    roi = canvas[y0:y0 + h, x0:x0 + w]
    roi *= 1 - sub[..., 3:4]
    roi += sub


GOLD_CANVAS = np.zeros((HM, WM), np.float32)
for p in PARTS:
    if p["kind"] in ("emb", "fio"):
        x0, y0 = p["pos"]; h, w = p["gold"].shape
        GOLD_CANVAS[y0:y0 + h, x0:x0 + w] = np.maximum(GOLD_CANVAS[y0:y0 + h, x0:x0 + w], p["gold"])
yyM, xxM = np.mgrid[0:HM, 0:WM].astype(np.float32)
PHI = np.radians(20)
SHINE = np.array([1.0, 0.93, 0.72], np.float32)
DPROJ = xxM * np.cos(PHI) + yyM * np.sin(PHI)


def logo_canvas(t):
    cv_ = np.zeros((HM, WM, 4), np.float32)
    for p in PARTS:
        L, (px, py), (cx, cy) = p["L"], p["pos"], p["c"]
        if p["kind"] == "emb":
            u = (t - EMB_T0) / EMB_D
            if u <= 0:
                continue
            if u >= 1:
                paste(cv_, L, (px, py)); continue
            s = 0.80 + 0.20 * G.ease_out_back(u, 1.25)
            bl = 16 * (1 - G.ease_out_cubic(min(1, u / 0.6)))
            dy = 46 * (1 - G.ease_out_cubic(u))
            warp_into(cv_, L, s, cx, cy + dy, G.ease_out_cubic(min(1, u / 0.35)), bl)
        elif p["kind"] == "letra":
            u = (t - LET_T0 - LET_STEP * p["k"]) / LET_D
            if u <= 0:
                continue
            if u >= 1:
                paste(cv_, L, (px, py)); continue
            e = G.ease_out_cubic(u)
            dy = 140 * (1 - e)
            clip = lambda X0, Y0, X1, Y1: np.broadcast_to(
                np.clip((CLIP_Y - np.arange(Y0, Y1, dtype=np.float32))[:, None] / 2.0, 0, 1), (Y1 - Y0, X1 - X0))
            warp_into(cv_, L, 1.0, cx, cy + dy, min(1, u / 0.5), 3 * (1 - e), extra=clip)
        elif p["kind"] == "fio":
            u = (t - FIO_T0) / FIO_D
            if u <= 0:
                continue
            f = G.ease_in_out(u) if u < 1 else 1.0
            h, w = L.shape[:2]
            xs = np.arange(w, dtype=np.float32)
            edge = w * (1 - f) if p["k"] == 0 else w * f        # esquerdo cresce para a esquerda; direito, para a direita
            m = np.clip((xs - edge) / 3 + 0.5, 0, 1) if p["k"] == 0 else np.clip((edge - xs) / 3 + 0.5, 0, 1)
            paste(cv_, L, (px, py), np.broadcast_to(m[None, :], (h, w)))
        else:                                                    # letras de PHONES: espaçamento fechando
            u = (t - PH_T0 - PH_STEP * p["k"]) / PH_D
            if u <= 0:
                continue
            if u >= 1:
                paste(cv_, L, (px, py)); continue
            e = G.ease_out_cubic(u)
            dx = (cx - LOGO_C[0] * UP) * 0.55 * (1 - e)
            warp_into(cv_, L, 1.0, cx + dx, cy, min(1, u / 0.6), 2.5 * (1 - e))
    # brilho passando no dourado
    if SH_T0 <= t <= SH_T1:
        v = G.ease_in_out((t - SH_T0) / (SH_T1 - SH_T0))
        d0, d1 = DPROJ[GOLD_CANVAS > 0].min() - 120, DPROJ[GOLD_CANVAS > 0].max() + 120
        dc = d0 + (d1 - d0) * v
        band = np.exp(-((DPROJ - dc) / 24) ** 2) + 0.15 * np.exp(-((DPROJ - dc) / 100) ** 2)
        s = 0.55 * band * GOLD_CANVAS                            # brilho quente (dourado claro), não branco
        cv_[..., :3] += s[..., None] * (cv_[..., 3:4] * SHINE - cv_[..., :3])
    return cv_


# fundo: cinza claro neutro como o do logo, luz vindo de cima/esquerda, vinheta suave
yyF, xxF = np.mgrid[0:H, 0:W].astype(np.float32)
rF = np.sqrt(((xxF - FRAME_C[0]) / 760) ** 2 + ((yyF - FRAME_C[1] + 60) / 1050) ** 2)
BG = 0.962 - 0.13 * rF ** 1.7 + 0.018 * (-(xxF / W - 0.5) - (yyF / H - 0.5))
BG = np.repeat(np.clip(BG, 0, 1)[..., None], 3, 2).astype(np.float32)
GOLD_LIGHT = np.array([1.0, 0.89, 0.66], np.float32)
DITHER = np.random.default_rng(1).normal(0, 0.45, (H, W, 1)).astype(np.float32)


def zoom(t):
    return 0.985 + 0.05 * G.ease_out_cubic(t / DUR)


def to_frame_xy(xm, ym, sF):
    return FRAME_C[0] + (xm - LOGO_C[0] * UP) * sF, FRAME_C[1] + (ym - LOGO_C[1] * UP) * sF


emb = PARTS[0]


def frame(t):
    sF = S_FINAL / UP * zoom(t)
    img = BG.copy()
    # brilho dourado atrás do emblema: acende no impacto e fica de leve
    gx, gy = to_frame_xy(*emb["c"], sF)
    gl = 0.30 * np.exp(-max(0, t - T_IMPACT) / 0.45) * np.clip((t - T_IMPACT + 0.12) / 0.12, 0, 1) \
        + 0.10 * np.clip((t - 0.2) / 0.6, 0, 1)
    if gl > 0.003:
        prof = np.exp(-(((xxF - gx) / 420) ** 2 + ((yyF - gy) / 420) ** 2))
        img += (gl * prof)[..., None] * (GOLD_LIGHT - img)
    cv_ = logo_canvas(t)
    sg = 0.42 * np.sqrt(max(0, 1 / sF ** 2 - 1))
    if sg > 0.25:
        cv_ = cv2.GaussianBlur(cv_, (0, 0), sg)
    M = np.array([[sF, 0, FRAME_C[0] - LOGO_C[0] * UP * sF], [0, sF, FRAME_C[1] - LOGO_C[1] * UP * sF]], np.float32)
    lay = cv2.warpAffine(cv_, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    lay[..., 3] = np.clip(lay[..., 3], 0, 1); lay[..., :3] = np.clip(lay[..., :3], 0, lay[..., 3:4])
    img = img * (1 - lay[..., 3:4]) + lay[..., :3]
    return img


def to8(img):
    return np.clip(img * 255 + DITHER + 0.5, 0, 255).astype(np.uint8)


# ============================================================== som (sintetizado, livre de licença)
def audio(path):
    tr = S.Track(DUR + 1.0); fx = S.Track(DUR + 1.0)
    sw = S.reverse_swell(0.42); fx.place(sw, T_IMPACT - len(sw) / S.SR, -14)
    w, pk = S.whoosh(0.45, 0.75, seed=21, f_lo=250, f_hi=4200, f_end=1500, pan_from=-0.3, pan_to=0.3)
    fx.place(w, T_IMPACT - pk, -16)
    tr.place(S.impact(1.1, 135, 58, 0.22), T_IMPACT, -8)
    tr.place(S.sub_thump(66, 0.40), T_IMPACT, -11)              # "knock" em 120–420 Hz: o impacto aparece no celular
    tr.place(S.boom(1.6), T_IMPACT, -24)
    fx.place(S.shimmer(1760, 1.6, n=6, step=0.04, seed=31), T_IMPACT + 0.02, -19)
    for k, f in enumerate((1174.7, 1760.0)):                      # sino em Ré: D6 + A6
        fx.place(S.ding(f, 1.6), T_IMPACT + 0.01, -21 - 3 * k)
    fx.place(S.swish(seed=33, dur=0.30)[0], LET_T0 - 0.04, -23)
    for pan, sd in ((-0.7, 41), (0.7, 42)):
        w, pk = S.whoosh(0.40, 0.45, seed=sd, f_lo=700, f_hi=5200, f_end=2400, pan_from=0, pan_to=pan)
        fx.place(w, FIO_T0 + 0.18 - pk, -26)
    fx.place(S.shimmer(2349.3, 1.4, n=7, step=0.05, seed=37), SH_T0 + 0.10, -22)
    # cama: acorde de Ré com nona, abre no impacto e some no fim
    pd = S.pad_chord([S.hz("D3"), S.hz("A3"), S.hz("D4"), S.hz("F#4"), S.hz("E5")], DUR - T_IMPACT + 0.2,
                     cutoff=np.linspace(900, 2600, int((DUR - T_IMPACT + 0.2) * S.SR)), attack=0.25, release=1.4, seed=5)
    tr.place(pd, T_IMPACT - 0.05, -17)
    x = tr.x + S.reverb(fx.x, decay=2.2, mix=0.32)
    x = S.reverb(x, decay=1.4, mix=0.12, seed=19)
    n = int(round(DUR * S.SR))
    x = x[:n]
    fade = np.minimum(1, (n - np.arange(n)) / (0.25 * S.SR))[:, None]
    x = (x * fade).astype(np.float32)
    raw = path + ".raw.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(S.SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_f32le", raw], input=np.ascontiguousarray(x).tobytes(), check=True)
    # alvo −16 LUFS (vinheta não pode pular acima do vídeo a −14) e pico −1,5 dBTP
    import json
    eq = "highpass=f=38:poles=2,lowshelf=f=75:g=-4"                  # manual/03: sem subgrave inútil no celular
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", eq + ",loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    js = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    gain = -16 - float(js["input_i"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", eq + f",volume={gain:.2f}dB,alimiter=limit=0.84:level=false",
                    "-ar", "48000", "-c:a", "pcm_s24le", path], check=True)
    os.remove(raw)
    print(f"áudio: entrada {js['input_i']} LUFS, ganho {gain:+.1f} dB")


# ============================================================== render
if __name__ == "__main__":
    if PREVIEW:
        os.makedirs(f"{WORK}/prev", exist_ok=True)
        for j in PREVIEW:
            cv2.imwrite(f"{WORK}/prev/q{j:03d}.png", to8(frame(j / FPS))[..., ::-1])
        print("prévias em", f"{WORK}/prev"); sys.exit()
    wav = f"{WORK}/vinheta_audio.wav"
    audio(wav)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", wav,
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-level", "4.2",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT],
                           stdin=subprocess.PIPE)
    for j in range(N):
        enc.stdin.write(to8(frame(j / FPS)).tobytes())
    enc.stdin.close(); enc.wait()
    print(f"ok {OUT} ({N} quadros, {DUR:.1f} s)")
