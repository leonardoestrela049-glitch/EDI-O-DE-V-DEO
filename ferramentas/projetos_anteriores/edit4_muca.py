"""Muca Cell: teste "medo de comprar seminovo?" (bruto único 4K vertical, apresentadora).

Uso: python edit4_muca.py <bruto.MOV> <trabalho/> <saida.mp4> [--frames 10,120,...] [--audio] [--ate SEG]
  --frames  só renderiza esses quadros de saída em JPG (trabalho/prev/)
  --audio   só gera a trilha final (trabalho/audio_final.wav)
  --ate S   renderiza só até S segundos (teste rápido)
Precisa de trabalho/rastreio.npz (ferramentas/editor/rastrear.py com --modnet) e trabalho/words.json.
"""
import json, math, os, subprocess, sys
import numpy as np, cv2
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "editor"))
import sintese as S
import grafico as G

SRC, WORK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ARGS = sys.argv[4:]
PREVIEW = [int(x) for x in ARGS[ARGS.index("--frames") + 1].split(",")] if "--frames" in ARGS else None
UNTIL = float(ARGS[ARGS.index("--ate") + 1]) if "--ate" in ARGS else None

FPS, W, H, SR = 30, 1080, 1920, 48000
DW, DH = 1620, 2880                      # decodificação (4K -> 1,5x a saída: zoom até 1,5 sem perda)

# ============================================================== EDL (quadros da fonte, fim exclusivo)
RAMP = (16.5, 10)                        # 0,55 s -> 1,10 s da fonte em 10 quadros de saída (1,65x)
SEGS = [(33, 247), (255, 371), (374, 428), (434, 540), (547, 651)]
o = RAMP[1]; SEG_O = []
for a, b in SEGS:
    SEG_O.append(o); o += b - a
END_O = o                                # 604: entra a cartela
TOTAL = 672
END_SRC0 = 651                           # fundo da cartela: vidro continuando em câmera lenta

def src_of(j):
    """quadro de saída -> tempo (em quadros) da fonte; None na cartela."""
    if j < RAMP[1]:
        return RAMP[0] + j * (33 - RAMP[0]) / RAMP[1]
    for (a, b), oo in zip(SEGS, SEG_O):
        if oo <= j < oo + b - a:
            return a + j - oo
    return None

def seg_of(j):
    for k, ((a, b), oo) in enumerate(zip(SEGS, SEG_O)):
        if oo <= j < oo + b - a:
            return k
    return -1 if j < RAMP[1] else len(SEGS)

def out_t(src_s):
    """tempo da fonte (s) -> tempo de saída (s)."""
    f = src_s * FPS
    for (a, b), oo in zip(SEGS, SEG_O):
        if f < a:                        # caiu num trecho cortado: vai para o início do próximo
            return oo / FPS
        if f < b + 0.5:
            return (oo + f - a) / FPS
    return END_O / FPS

# ============================================================== palavras (com ajuste de início pela energia)
def load_env():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vn", "-f", "f32le", "-ac", "1", "-ar", "48000", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32); win = 480; n = len(a) // win
    return 20 * np.log10(np.sqrt((a[:n * win].reshape(n, win) ** 2).mean(1)) + 1e-9)
ENV = load_env()

WORDS = []
for sg in json.load(open(os.path.join(WORK, "words.json"))):
    for w in sg["words"]:
        WORDS.append([w["w"].strip(), w["s"], w["e"]])
fixed = []
i = 0
while i < len(WORDS):
    t, s, e = WORDS[i]
    if t == "semi" and WORDS[i + 1][0] == "novo":
        fixed.append(["seminovo", s, WORDS[i + 1][2]]); i += 2; continue
    if t.startswith("Mucasel"):
        m = s + 0.45 * (e - s)
        fixed.append(["Muca", s, m]); fixed.append(["Cell" + t[7:], m, e]); i += 1; continue
    fixed.append([t, s, e]); i += 1
# o Whisper adianta a 1ª palavra de cada frase: início medido na envoltória (palavra, ocorrência) -> s
ONSET = {("Você", 0): 1.16, ("Aqui", 0): 4.52, ("Nós", 0): 8.52, ("e", 2): 12.54, ("todo", 0): 12.62,
         ("Você", 1): 14.51, ("Tá", 0): 18.28, ("esperando", 0): 18.42}
seen = {}
for w in fixed:
    k = (w[0].strip(".,?!"), seen.get(w[0].strip(".,?!"), 0)); seen[k[0]] = k[1] + 1
    if k in ONSET:
        w[1] = ONSET[k]; w[2] = max(w[2], w[1] + 0.12)
WORDS = fixed
for w in WORDS:
    w.append(out_t(w[1])); w.append(out_t(min(w[2], w[1] + 1.2)))     # [txt, s, e, os, oe]

def wo(txt, nth=0):
    """tempo de saída do início da n-ésima ocorrência da palavra."""
    c = 0
    for w in WORDS:
        if w[0].strip(".,?!").lower() == txt.lower():
            if c == nth:
                return w[3]
            c += 1
    raise KeyError(txt)

T_MEDO = wo("medo")
T_DROP = wo("Aqui")                      # revelação: cor + drop da música
T_COM = wo("com"); T_E1 = wo("e", 1)
T_EXPL = wo("Nós"); T_ATE = wo("até"); T_6 = wo("6"); T_TODO = wo("todo")
T_PRECO = wo("preço"); T_QUE = wo("que", 0)
T_QUE = [w[3] for w in WORDS if w[0] == "que" and w[3] > T_PRECO][0]
T_VEM1 = wo("Vem"); T_VEM2 = [w[3] for w in WORDS if w[0] == "vem"][0]
T_MUCA2 = [w[3] for w in WORDS if w[0] == "Muca"][1]
T_END = END_O / FPS
BEAT = (T_END - T_DROP) / 33             # 33 tempos entre a revelação e a cartela (~121 BPM)
def bt(k):
    return T_DROP + k * BEAT
T_BREAK, T_DROP2 = bt(26), bt(29)
T_WHIP = out_t(21.20)

# ============================================================== rastreio -> enquadramento
TR = np.load(os.path.join(WORK, "rastreio.npz"))
FACE, CAM, MASK = TR["face"], TR["cam"], TR["mask"]
NS = len(FACE)
MH, MW = MASK.shape[1:]

def head_from_mask():
    out = np.full((NS, 2), np.nan)
    for i in range(NS):
        mm = MASK[i] > 128
        rows = np.where(mm.sum(1) > MW * 0.04)[0]
        if len(rows) == 0:
            continue
        top = rows[0]; band = mm[top: top + int(0.09 * MH)]
        ys, xs = np.nonzero(band)
        out[i] = [xs.mean() / MW - 0.053, top / MH + 0.128]
    return out

def build_anchor():
    hd = head_from_mask()
    fx, fy = FACE[:, 0].copy(), FACE[:, 1].copy()
    agree = np.abs(fy - hd[:, 1]) < 0.035
    ax = np.where(agree, 0.5 * (fx + hd[:, 0]), hd[:, 0])
    ay = np.where(agree, 0.5 * (fy + hd[:, 1]), hd[:, 1])
    i0 = int(1.60 * FPS)                  # antes disso a câmera ainda está recuando
    for v in (ax, ay):
        v[:i0] = np.nan
        ok = ~np.isnan(v); idx = np.arange(NS)
        v[~ok] = np.interp(idx[~ok], idx[ok], v[ok])
    ax = gaussian_filter1d(median_filter(ax, 9), 14); ay = gaussian_filter1d(median_filter(ay, 9), 14)
    return ax, ay

AX, AY = build_anchor()
# tremor da câmera = trajetória - trajetória suavizada (só alta frequência; o balanço natural fica)
TX = CAM[:, 0].copy()
TY = CAM[:, 1] * (MW / MH)                 # dy veio em fração da largura -> fração da altura
JX = TX - gaussian_filter1d(TX, 7); JY = TY - gaussian_filter1d(TY, 7)
ts = np.arange(NS) / FPS
STAB_W = np.clip((ts - 1.60) / 0.2, 0, 1) * np.clip((21.18 - ts) / 0.12, 0, 1) * 0.85
JX = np.clip(JX, -0.035, 0.035) * STAB_W
# vertical desligado: a estimativa em y oscila (paralaxe da pintura no vidro x fundo) e piorava o tremor no teste
JY = np.zeros_like(JY)

def interp_src(arr, f):
    i = int(math.floor(f)); u = f - i
    i = min(max(i, 0), NS - 1); i2 = min(i + 1, NS - 1)
    return arr[i] * (1 - u) + arr[i2] * u

def pulse(t, tp, amp, rise=0.06, dec=0.28):
    d = t - tp
    if d < -rise:
        return 0.0
    if d < 0:
        return amp * G.ease_in_out((d + rise) / rise)
    return amp * math.exp(-d / dec)

def zoom_at(t):
    k = seg_of(int(round(t * FPS - 1e-6)))
    if t < T_DROP:                                         # gancho: aproximação contínua até a revelação
        u = np.clip((t - 0.55) / (T_DROP - 0.1 - 0.55), 0, 1)
        z = 1.0 + 0.21 * u ** 1.5
        z += pulse(t, T_MEDO, 0.025)
    elif k == 0:                                           # solta o zoom na revelação
        u = (t - T_DROP) / 0.30
        z_rel = 1.21 + (1.06 - 1.21) * G.ease_out_cubic(u)
        z = z_rel + 0.06 * max(0, (t - T_DROP - 0.3)) / (SEG_O[1] / FPS - T_DROP - 0.3)
    elif k == 1:
        u = (t - SEG_O[1] / FPS) / ((SEG_O[2] - SEG_O[1]) / FPS)
        z = 1.04 + 0.05 * u + pulse(t, T_6, 0.02)
    elif k == 2:
        u = (t - SEG_O[2] / FPS) / ((SEG_O[3] - SEG_O[2]) / FPS)
        z = 1.15 + 0.035 * u
    elif k == 3:
        u = (t - SEG_O[3] / FPS) / ((SEG_O[4] - SEG_O[3]) / FPS)
        z = 1.23 + 0.06 * u + pulse(t, T_PRECO, 0.03)
    else:                                                  # CTA
        z = 1.08 + 0.05 * np.clip((t - SEG_O[4] / FPS) / (T_DROP2 - SEG_O[4] / FPS), 0, 1)
        z += 0.12 * G.ease_out_cubic((t - T_DROP2 + 0.05) / 0.22)
        z += 0.06 * G.ease_in_out((t - T_VEM2) / 0.5)
        z -= 0.20 * G.ease_in_out((t - T_WHIP + 0.05) / 0.45)
    return max(1.0, float(z))

FACE_Y_OUT = 700                                            # rosto nessa altura da tela quando há folga
def view_at(t, f_src):
    """(z, cx, cy) em coordenadas normalizadas da fonte."""
    z = zoom_at(t)
    ax, ay = interp_src(AX, f_src), interp_src(AY, f_src)
    cx = 0.62 * ax + 0.38 * 0.5
    cy = ay + (960 - FACE_Y_OUT) / (1920 * z)
    cx -= interp_src(JX, f_src); cy -= interp_src(JY, f_src)
    hw, hh = 0.5 / z, 0.5 / z
    cx = min(max(cx, hw), 1 - hw); cy = min(max(cy, hh), 1 - hh)
    return z, cx, cy

def warp_matrix(z, cx, cy, sx=DW, sy=DH):
    k = (sx / W) / z
    return np.array([[k, 0, cx * sx - k * W / 2], [0, k, cy * sy - k * H / 2]], np.float32)

# ============================================================== cor
def curve_lut():
    xs = [0, 0.06, 0.25, 0.5, 0.75, 0.92, 1.0]
    ys = [0.028, 0.072, 0.236, 0.5, 0.768, 0.925, 0.978]
    return PchipInterpolator(xs, ys)(np.linspace(0, 1, 1024)).astype(np.float32)
LUT = curve_lut()
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
RR = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2 * 0.85) / math.sqrt(1.85)
VIGN_SOFT = (1 - 0.14 * np.clip(RR, 0, 1) ** 2.2)[..., None].astype(np.float32)
VIGN_HOOK = (1 - 0.34 * np.clip(RR, 0, 1) ** 1.8)[..., None].astype(np.float32)
del yy, xx

def grade(img, t):
    """img float32 RGB 0–1 (já enquadrada)."""
    if t < T_DROP + 0.7:
        a = G.ease_out_cubic((t - T_DROP + 0.04) / 0.32)        # 0 no gancho -> 1 depois da revelação
    else:
        a = 1.0
    gains = np.array([0.975, 1.0, 1.05], np.float32) * (1 - a) + np.array([0.988, 1.0, 1.028], np.float32) * a
    img = img * gains
    img = LUT[np.clip(img * 1023, 0, 1023).astype(np.int32)]
    L = img[..., 0:1] * 0.2126 + img[..., 1:2] * 0.7152 + img[..., 2:3] * 0.0722
    sat = 0.50 * (1 - a) + 1.04 * a
    sat += 0.16 * math.exp(-max(0, t - T_DROP) / 0.35) * a          # floresce um pouco acima e assenta
    img = L + (img - L) * sat
    flash = 0.10 * math.exp(-max(0, t - T_DROP) / 0.12) if t >= T_DROP - 0.02 else 0.0
    if flash > 0.002:
        img = img + flash * (1 - img)
    v = VIGN_HOOK if a <= 0 else (VIGN_SOFT if a >= 1 else VIGN_HOOK * (1 - a) + VIGN_SOFT * a)
    return np.clip(img * v, 0, 1)

# ============================================================== camadas de texto
CREAM, GOLD, WHITE = "#F6F1E7", "#F0BC45", "#FFFFFF"
GOLD_RGB = np.array(G.hexrgb(GOLD), np.float32) / 255

MEDO = G.text_layer([dict(txt="MEDO", font="Inter-Black.otf", size=300, fill=G.hexrgb(CREAM) + (255,), tracking=4)],
                    pad=60, shadow=(26, 0.45, 6))

def title_pair(l1, l2, gap=6):
    a = G.text_layer([l1], pad=50, shadow=(16, 0.65, 4))
    b = G.text_layer([l2], pad=50, shadow=(16, 0.65, 4))
    return a, b

T1 = title_pair(dict(txt="com qualidade", font="Inter-Black.otf", size=96, fill=G.hexrgb(CREAM) + (255,)),
                dict(txt="e tranquilidade", font="InterDisplay-LightItalic.otf", size=96, fill=G.hexrgb(GOLD) + (255,)))
T2 = title_pair(dict(txt="preço baixo", font="Inter-Black.otf", size=116, fill=G.hexrgb(GOLD) + (255,)),
                dict(txt="que cabe no seu bolso", font="InterDisplay-LightItalic.otf", size=74, fill=G.hexrgb(CREAM) + (255,)))
T3 = title_pair(dict(txt="vem pra", font="InterDisplay-LightItalic.otf", size=84, fill=G.hexrgb(CREAM) + (255,)),
                dict(txt="MUCA CELL", font="Inter-Black.otf", size=128, grad=("#FCE397", "#CB912B"), tracking=2))
PLATE = G.soft_plate(1300, 560, 0.62)

def title_anim(fr, pair, t0a, t0b, t_out, y1, y2, exit_kind="up", t_exit=0.16):
    for L, t0, y in ((pair[0], t0a, y1), (pair[1], t0b, y2)):
        u = (fr["t"] - t0) / 0.26
        if u < 0:
            continue
        e = G.ease_out_cubic(u)
        alpha = min(1, u * 1.6)
        sc = 0.94 + 0.06 * G.ease_out_back(u, 1.4)
        blur = 6 * (1 - e)
        dy = 34 * (1 - e)
        if fr["t"] > t_out - t_exit:
            v = (fr["t"] - (t_out - t_exit)) / t_exit
            alpha *= 1 - G.ease_in_cubic(v)
            if exit_kind == "up":
                dy -= 40 * G.ease_in_cubic(v); sc *= 1 + 0.08 * v
            else:
                blur += 14 * v
        if alpha > 0.003:
            Lt = G.transform_layer(L, sc, 0, blur)
            G.over(fr["img"], Lt, 540, y + dy, alpha)

def titles(fr):
    t = fr["t"]
    plate = 0.0
    for t0, t1 in ((T_COM, SEG_O[1] / FPS), (T_PRECO, SEG_O[4] / FPS), (T_VEM2, T_WHIP + 0.15)):
        if t0 - 0.1 <= t < t1:
            plate = max(plate, min(1, (t - t0 + 0.1) / 0.25, (t1 - t) / 0.15))
    if plate > 0:
        G.over(fr["img"], PLATE, 540, 1355, plate)
    if T_COM <= t < SEG_O[1] / FPS:
        title_anim(fr, T1, T_COM, T_E1, SEG_O[1] / FPS, 1300, 1410)
    if T_PRECO <= t < SEG_O[4] / FPS:
        title_anim(fr, T2, T_PRECO, T_QUE, SEG_O[4] / FPS, 1305, 1420)
    if T_VEM2 <= t < T_WHIP + 0.15:
        title_anim(fr, T3, T_VEM2, T_MUCA2, T_WHIP + 0.15, 1270, 1385, exit_kind="blur", t_exit=0.2)

# ---------------- legendas (caixa preta, palavra ativa em dourado)
CAP_GROUPS = ["Você tem", "medo", "de comprar", "o seu iPhone", "seminovo", "e acabar", "se arrependendo?",
              "Aqui na", "Muca Cell", "você encontra", "iPhones",
              None, "Você compra", "o seu iPhone", "com qualidade e",
              None, "Tá esperando", "o que pra", "fazer seu", "upgrade?", "Vem pra", "melhor,"]
HIDE = [(T_COM - 0.02, SEG_O[3] / FPS + 0.01), (T_PRECO - 0.02, SEG_O[4] / FPS + 0.01), (T_VEM2 - 0.02, 99)]

def build_caps():
    words = [w for w in WORDS]
    caps = []; wi = 0
    for g in CAP_GROUPS:
        if g is None:                                     # pula até a próxima frase visível
            continue
        toks = g.split()
        while wi < len(words) and words[wi][0].strip(".,?!").lower() != toks[0].strip(".,?!").lower():
            wi += 1
        grp = words[wi: wi + len(toks)]; wi += len(toks)
        caps.append(dict(toks=toks, times=[w[3] for w in grp], ends=[w[4] for w in grp]))
    for i, c in enumerate(caps):
        nxt = caps[i + 1]["times"][0] if i + 1 < len(caps) else 99
        c["t0"] = c["times"][0] - 0.03
        c["t1"] = min(nxt - 0.03, c["ends"][-1] + 0.35)
        for h0, h1 in HIDE:
            if c["t0"] < h0 < c["t1"]:
                c["t1"] = h0
    return caps
CAPS = build_caps()
CAP_FONT = ("Inter-ExtraBold.otf", 58)
_cap_cache = {}

def cap_layer(c, active):
    key = (" ".join(c["toks"]), active)
    if key in _cap_cache:
        return _cap_cache[key]
    from PIL import Image, ImageDraw
    ss = 2
    f = G.font(CAP_FONT[0], CAP_FONT[1] * ss)
    sp = f.getlength(" ")
    ws = [f.getlength(tk) for tk in c["toks"]]
    tw = sum(ws) + sp * (len(ws) - 1)
    padx, pady = 30 * ss, 18 * ss
    asc, desc = f.getmetrics()
    bb = f.getbbox("ÁgpÇ")
    th = bb[3] - bb[1]
    bw, bh = int(tw + 2 * padx), int(th + 2 * pady)
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], 22 * ss, fill=(12, 12, 14, 205))
    x = padx
    for k, (tk, w) in enumerate(zip(c["toks"], ws)):
        col = G.hexrgb(GOLD) + (255,) if k == active else (255, 255, 255, 255)
        d.text((x, pady - bb[1]), tk, font=f, fill=col)
        x += w + sp
    img = img.resize((bw // ss, bh // ss), Image.LANCZOS)
    L = G.to_layer(img)
    _cap_cache[key] = L
    return L

def captions(fr):
    t = fr["t"]
    for c in CAPS:
        if c["t0"] <= t < c["t1"]:
            act = max([k for k, tt in enumerate(c["times"]) if tt - 0.03 <= t] or [0])
            L = cap_layer(c, act)
            u = (t - c["t0"]) / 0.12
            sc = 0.9 + 0.1 * G.ease_out_back(u, 2.0)
            a = min(1, u * 2.5) * min(1, (c["t1"] - t) / 0.06)
            G.over(fr["img"], G.transform_layer(L, sc) if sc != 1 else L, 540, 1385, a)

# ---------------- cartões de vidro (S2/S3)
from PIL import Image, ImageDraw
CARD_W, CARD_H, CARD_R = 820, 112, 28
CARD_CX = 525                            # borda direita em 935: fora da coluna de botões do Reels
CARDS = [dict(txt=[("Explicamos tudo sobre o aparelho", WHITE)], t=T_EXPL + 0.02, y=1150),
         dict(txt=[("Até ", WHITE), ("6 meses", GOLD), (" de garantia", WHITE)], t=T_ATE - 0.02, y=1150 + 132),
         dict(txt=[("Suporte mesmo depois da compra", WHITE)], t=T_TODO + 0.05, y=1150 + 264)]
CARD_OUT = SEG_O[3] / FPS - 0.20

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
for c in CARDS:
    c["L"] = card_text(c["txt"])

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
CHECKS = [check_icon(p / 12) for p in range(13)]

def cards(fr):
    t = fr["t"]
    if not (CARDS[0]["t"] <= t < SEG_O[3] / FPS):
        return
    for i, c in enumerate(CARDS):
        u = (t - c["t"]) / 0.30
        if u < 0:
            continue
        e = G.ease_out_back(u, 1.5); alpha = min(1, u * 2.2)
        dx = -70 * (1 - G.ease_out_cubic(u))
        sc = 0.92 + 0.08 * e
        to = CARD_OUT + 0.05 * i
        if t > to:
            v = (t - to) / 0.16
            alpha *= 1 - G.ease_in_cubic(v); dx += 0; sc *= 1 - 0.06 * v
        if alpha <= 0.003:
            continue
        w, h = int(CARD_W * sc), int(CARD_H * sc)
        x0 = CARD_CX - w / 2 + dx; y0 = c["y"] - h / 2
        G.frosted(fr["img"], x0, y0, w, h, int(CARD_R * sc), alpha=alpha, tint_a=0.58, blur=16)
        prog = min(1, max(0, (t - c["t"] - 0.12) / 0.22))
        ic = CHECKS[int(round(prog * 12))]
        if sc != 1:
            ic = G.transform_layer(ic, sc)
        G.over(fr["img"], ic, x0 + 30 * sc + ic.shape[1] / 2, c["y"], alpha)
        L = c["L"] if sc == 1 else G.transform_layer(c["L"], sc)
        G.over(fr["img"], L, x0 + 110 * sc + L.shape[1] / 2, c["y"], alpha)

# ---------------- título "MEDO" atrás da cabeça
MEDO_Y = None
def medo(fr):
    t = fr["t"]
    if not (T_MEDO - 0.02 <= t < T_DROP + 0.02):
        return
    u = (t - T_MEDO + 0.02) / 0.28
    e = G.ease_out_cubic(u)
    sc = 1.14 - 0.14 * e + 0.035 * max(0, t - T_MEDO) / (T_DROP - T_MEDO)
    blur = 10 * (1 - e)
    alpha = min(1, u * 1.5)
    tx = T_DROP - 0.16
    if t > tx:
        v = (t - tx) / 0.17
        sc *= 1 + 0.35 * G.ease_in_cubic(v); alpha *= 1 - G.ease_in_cubic(v); blur += 12 * v
    L = G.transform_layer(MEDO, sc, 0, blur)
    G.over(fr["img"], L, 540, MEDO_Y, alpha, under=fr["mask"])

# ---------------- cartela final
END_LAYERS = dict(
    l1=G.text_layer([dict(txt="vem pra melhor,", font="InterDisplay-LightItalic.otf", size=82, fill=G.hexrgb(CREAM) + (255,))],
                    pad=40, shadow=(14, 0.5, 3)),
    muca=G.text_layer([dict(txt="MUCA", font="Inter-Black.otf", size=230, grad=("#FDE7A2", "#C98E26"), tracking=6)],
                      pad=60, shadow=(22, 0.55, 6), glow=("#F0BC45", 30, 0.35)),
    handle=G.text_layer([dict(txt="@mucacelloficial_", font="Inter-SemiBold.otf", size=44, fill=G.hexrgb(GOLD) + (255,),
                              tracking=1)], pad=30, shadow=(10, 0.5, 2)),
    tag=G.text_layer([dict(txt="iPhones com qualidade e tranquilidade", font="Inter-Medium.otf", size=40,
                           fill=G.hexrgb(CREAM) + (235,), tracking=1)], pad=30, shadow=(10, 0.5, 2)),
)
def cell_pill():
    ss = 3; f = G.font("Inter-Black.otf", 92 * ss)
    tw = f.getlength("CELL") + 3 * 6 * ss; bb = f.getbbox("CELL")
    w, h = int(tw + 70 * ss), int(bb[3] - bb[1] + 44 * ss)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=(250, 247, 240, 255))
    G.draw_text(d, (35 * ss, 22 * ss - bb[1]), "CELL", f, (22, 20, 18, 255), 6, ss)
    return G.to_layer(img.resize((w // ss, h // ss), Image.LANCZOS))
END_LAYERS["cell"] = cell_pill()
_gy = np.exp(-((np.arange(H)[:, None] - 900) / 520) ** 2 - ((np.arange(W)[None, :] - 540) / 480) ** 2)
END_GLOW = (GOLD_RGB * 0.20 * _gy[..., None]).astype(np.float32)

def end_card(fr, src_frames):
    t = fr["t"]; d = t - T_END
    img = fr["img"]
    # fundo: vidro em câmera lenta, desfocado e escurecido, com brilho dourado
    sig = 1 + 27 * min(1, d / 0.22)
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), sig / 4)
    blurred = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    m = min(1, d / 0.12)
    img[:] = img * (1 - m) + blurred * m
    img *= 0.42 + 0.58 * (1 - min(1, d / 0.25))
    img += END_GLOW * min(1, d / 0.3)
    img += 0.55 * math.exp(-max(0, d) / 0.10) * (1 - img)
    drift = 1 + 0.025 * max(0, d)
    def put(L, t0, y, kind="up", dur=0.32):
        u = (d - t0) / dur
        if u <= 0:
            return None
        e = G.ease_out_cubic(u); a = min(1, u * 1.8)
        if kind == "up":
            Lt = G.transform_layer(L, (0.96 + 0.04 * e) * drift, 0, 5 * (1 - e)); y = y + 30 * (1 - e)
        elif kind == "zoom":
            Lt = G.transform_layer(L, (1.25 - 0.25 * G.ease_out_back(u, 1.2)) * drift, 0, 10 * (1 - e))
        else:
            Lt = G.transform_layer(L, (0.6 + 0.4 * G.ease_out_back(u, 2.2)) * drift)
        G.over(img, Lt, 540, y, a)
        return Lt, y
    put(END_LAYERS["l1"], 0.08, 740)
    mu = put(END_LAYERS["muca"], 0.18, 900, "zoom", 0.36)
    put(END_LAYERS["cell"], 0.34, 1062, "pop", 0.30)
    u = (d - 0.50) / 0.35                                   # linha dourada que se abre
    if u > 0:
        lw = int(520 * G.ease_out_cubic(u) * drift)
        if lw > 2:
            y0 = 1158; img[y0:y0 + 4, 540 - lw // 2: 540 + lw // 2] = img[y0:y0 + 4, 540 - lw // 2: 540 + lw // 2] * 0.1 + GOLD_RGB * 0.9
    put(END_LAYERS["tag"], 0.62, 1222)
    put(END_LAYERS["handle"], 0.80, 1300)
    u = (d - 0.85) / 0.55                                   # brilho atravessando o MUCA
    if mu is not None and 0 < u < 1:
        Lt, y = mu
        h, w = Lt.shape[:2]
        x = -w * 0.3 + w * 1.6 * G.ease_in_out(u)
        xs = np.arange(w)[None, :] - x - (np.arange(h)[:, None] - h / 2) * 0.35
        band = np.exp(-(xs / 38) ** 2).astype(np.float32)
        hl = np.zeros_like(Lt); hl[..., :3] = (band * Lt[..., 3] * 0.6)[..., None]
        G.over(img, hl, 540, y, 1.0)
    np.clip(img, 0, 1, out=img)

# ============================================================== decodificação
class Reader:
    def __init__(self, start=0):
        ss = max(0.0, (start - 0.25) / FPS)
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ss:.4f}", "-i", SRC, "-vf",
                                   f"scale={DW}:{DH}:flags=lanczos:in_color_matrix=bt709:in_range=tv,format=rgb24",
                                   "-f", "rawvideo", "-"], stdout=subprocess.PIPE, bufsize=DW * DH * 3 * 2)
        self.i = start - 1; self.buf = {}

    def get(self, i):
        while self.i < i:
            b = self.p.stdout.read(DW * DH * 3)
            if len(b) < DW * DH * 3:
                return self.buf[max(self.buf)]
            self.i += 1
            self.buf[self.i] = np.frombuffer(b, np.uint8).reshape(DH, DW, 3)
            for k in [k for k in self.buf if k < self.i - 3]:
                del self.buf[k]
        return self.buf[i]

    def close(self):
        self.p.kill(); self.p.wait()

def prefiltered(fr, z):
    s = 1.5 / z                          # fator de redução fonte->saída
    if s <= 1.08:
        return fr
    sig = 0.42 * math.sqrt(s * s - 1)
    return cv2.GaussianBlur(fr, (0, 0), sig)

def frame_at(reader, j):
    t = j / FPS
    if j >= END_O:
        fs = END_SRC0 + (j - END_O) * 0.3
        a = reader.get(min(int(fs), NS - 1)); b = reader.get(min(int(fs) + 1, NS - 1)); u = fs - int(fs)
        img = (a.astype(np.float32) * (1 - u) + b.astype(np.float32) * u)
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA) / 255
        img = grade(img, t)
        fr = dict(t=t, img=img.astype(np.float32), mask=None)
        end_card(fr, None)
        return fr
    fsrc = src_of(j)
    # subamostras para desfoque de movimento (rampa inicial e liberação do zoom na revelação)
    subs = [0.0]
    if j < RAMP[1]:
        subs = [0.0]
    elif T_DROP - 0.01 <= t < T_DROP + 0.26:
        subs = [-0.4, -0.2, 0.0, 0.2, 0.4]
    acc = None
    for sdt in subs:
        tt = t + sdt / FPS
        if j < RAMP[1]:
            fs = RAMP[0] + (j + sdt) * (33 - RAMP[0]) / RAMP[1]
            src = reader.get(int(round(fs)))
        else:
            fs = fsrc; src = reader.get(int(fsrc))
        z, cx, cy = view_at(tt, fs)
        M = warp_matrix(z, cx, cy)
        im = cv2.warpAffine(prefiltered(src, z), M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                            borderMode=cv2.BORDER_REFLECT)
        acc = im.astype(np.float32) if acc is None else acc + im
    img = acc / (255.0 * len(subs))
    z, cx, cy = view_at(t, fsrc)
    mask = None
    if T_MEDO - 0.05 <= t < T_DROP + 0.05:
        Mm = warp_matrix(z, cx, cy, MW, MH)
        mi = int(round(fsrc))
        mask = cv2.warpAffine(MASK[min(mi, NS - 1)].astype(np.float32) / 255, Mm, (W, H),
                              flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        mask = np.clip((mask - 0.15) / 0.7, 0, 1)
    img = grade(img, t)
    return dict(t=t, img=img.astype(np.float32), mask=mask, z=z, cx=cx, cy=cy, fsrc=fsrc)

def place_medo():
    """altura do MEDO: a parte de baixo das letras fica escondida pela cabeça (topo da cabeça na tela)."""
    tops = []
    for j in range(int(T_MEDO * FPS), int(T_DROP * FPS)):
        fs = src_of(j); z, cx, cy = view_at(j / FPS, fs)
        top = interp_src(AY, fs) - 0.128                     # topo do cabelo (normalizado)
        tops.append((top - cy) * 1920 * z + 960)
    return float(np.median(tops))

def render(j, reader):
    fr = frame_at(reader, j)
    if j < END_O:
        medo(fr)
        cards(fr)
        titles(fr)
        captions(fr)
    return np.clip(fr["img"] * 255 + 0.5, 0, 255).astype(np.uint8)

# ============================================================== áudio
def write_wav(path, x):
    x = np.asarray(x, np.float32)
    ch = 1 if x.ndim == 1 else x.shape[1]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", "-",
                    "-c:a", "pcm_f32le", path], input=np.ascontiguousarray(x).tobytes(), check=True)

def read_wav(path, ch=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()

def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    s = r[r.rindex("Summary:"):]
    return float(s.split("I:")[1].split()[0])

def loudnorm_args(path, target, tp, lra=11):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", f"loudnorm=I={target}:TP={tp}:LRA={lra}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"): r.rindex("}") + 1])
    return (f"loudnorm=I={target}:TP={tp}:LRA={lra}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
            f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

def voice_track(n):
    raw = os.path.join(WORK, "voz_src_f32.wav"); proc = os.path.join(WORK, "voz_proc.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_f32le", raw], check=True)
    chain = ("adeclip,highpass=f=90,afftdn=nr=12:nf=-40:tn=1,"
             "equalizer=f=250:t=q:w=1.1:g=-2,equalizer=f=3200:t=q:w=0.9:g=2,equalizer=f=9000:t=q:w=0.8:g=1,"
             "deesser=i=0.45:m=0.5:f=0.5,acompressor=threshold=-24dB:ratio=2.6:attack=8:release=140:makeup=3dB:knee=4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", chain, "-c:a", "pcm_f32le", proc], check=True)
    a = read_wav(proc, 1)[:, 0]
    v = np.zeros(n, np.float32)
    fade = int(0.010 * SR); ramp = np.sin(np.linspace(0, np.pi / 2, fade)) ** 2
    spf = SR // FPS
    for (fa, fb), oo in zip(SEGS, SEG_O):
        x = a[fa * spf: fb * spf].copy()
        x[:fade] *= ramp; x[-fade:] *= ramp[::-1]
        v[oo * spf: oo * spf + len(x)] += x
    # fim da fala: some antes do chicote terminar
    e = END_O * spf; f0 = e - int(0.25 * SR)
    v[f0:e] *= np.linspace(1, 0, e - f0) ** 2; v[e:] = 0
    tmp = os.path.join(WORK, "voz_edl.wav"); write_wav(tmp, v)
    g = S.db(-16 - lufs(tmp))
    return S.to_stereo(v * g) / np.sqrt(2)

CH = {"A": ["A4", "C#5", "E5"], "E": ["G#4", "B4", "E5"], "F#m": ["A4", "C#5", "F#5"], "D": ["A4", "D5", "F#5"]}
PAD = {"A": ["A2", "E3", "A3", "C#4"], "E": ["E2", "B2", "E3", "G#3"], "F#m": ["F#2", "C#3", "F#3", "A3"], "D": ["D2", "A2", "D3", "F#3"]}
ROOT = {"A": "A2", "E": "E2", "F#m": "F#2", "D": "D2"}
PROG = [(0, 4, "A"), (4, 8, "E"), (8, 12, "F#m"), (12, 16, "D"), (16, 20, "A"), (20, 24, "E"), (24, 28, "F#m"),
        (28, 31, "D"), (31, 33, "E")]

def chord_at(k):
    for a, b, c in PROG:
        if a <= k < b:
            return c
    return "A"

def music(dur):
    drums, bass, keys, pad, fx = (S.Track(dur) for _ in range(5))
    n = len(drums.x)
    # ---- intro (gancho): pad escuro filtrado + batida de coração + riser
    for (c, k0, k1) in (("F#m", -8, -4), ("D", -4, 0)):
        t0, t1 = max(0, bt(k0)), bt(k1)
        L = t1 - t0 + 0.6
        cut = np.linspace(420 if c == "F#m" else 700, 700 if c == "F#m" else 1500, int(L * SR))
        pad.place(S.pad_chord([S.hz(x) for x in PAD[c]], L, cut, attack=0.25 if t0 == 0 else 0.5, release=0.6), t0, 3)
    for k in (-7, -5, -3, -2, -1):
        th = S.sub_thump(66, 0.26)
        drums.place(th, bt(k), 2.0); drums.place(th, bt(k) + 0.19, -3.0)
    r = S.riser(bt(0) - bt(-3), 300, 7000, seed=8)
    fx.place(r, bt(-3), -11)
    sw = S.reverse_swell(0.9)
    fx.place(sw, bt(0) - 0.9, -9)
    # ---- grooves
    def groove(k0, k1):
        for k in range(k0, k1):
            drums.place(S.kick(f1=52), bt(k), 0)
            if k % 2 == 1:
                drums.place(S.clap(seed=k), bt(k), -6)
            drums.place(S.hat(seed=k), bt(k + 0.5), -14)
            for s16 in (0.25, 0.75):
                drums.place(S.hat(seed=100 + k, dur=0.03), bt(k + s16), -24, pan=0.35)
            if k % 4 == 3:
                drums.place(S.hat(seed=200 + k, open_=True), bt(k + 0.5), -20)
            c = chord_at(k)
            bn = S.bass_note(S.hz(ROOT[c]), BEAT * 0.48)
            bass.place(bn, bt(k + 0.5), -4)
        # plucks em semicolcheias sincopadas
        for k in range(k0, k1, 4):
            c = chord_at(k)
            for st in (0, 3, 6, 8, 11, 14):
                kk = k + st / 4
                if kk >= k1:
                    continue
                for ni, nm in enumerate(CH[chord_at(kk)]):
                    keys.place(S.pluck(S.hz(nm), 0.42, bright=0.8, pan=(ni - 1) * 0.35), bt(kk), -12)
        for a, b, c in PROG:
            lo, hi = max(a, k0), min(b, k1)
            if hi > lo:
                pad.place(S.pad_chord([S.hz(x) for x in PAD[c]], (hi - lo) * BEAT + 0.3, 1600, attack=0.05, release=0.3),
                          bt(lo), -13)
    groove(0, 26)
    groove(29, 33)
    # ---- pausa (break): só pad abrindo + caixa acelerando + riser
    L = bt(29) - bt(26)
    cut = np.geomspace(600, 5000, int((L + 0.3) * SR))
    pad.place(S.pad_chord([S.hz(x) for x in PAD["F#m"]], bt(28) - bt(26) + 0.2, cut[: int((bt(28) - bt(26) + 0.2) * SR)],
                          attack=0.05, release=0.2), bt(26), -1)
    pad.place(S.pad_chord([S.hz(x) for x in PAD["D"]], bt(29) - bt(28) + 0.1, 4500, attack=0.05, release=0.1), bt(28), -1)
    roll = []
    for k in np.arange(27, 28, 0.5):
        roll.append(k)
    for k in np.arange(28, 28.5, 0.25):
        roll.append(k)
    for k in np.arange(28.5, 29, 0.125):
        roll.append(k)
    for i, k in enumerate(roll):
        drums.place(S.snare(seed=300 + i), bt(k), -12 + 12 * (k - 27) / 2)
    fx.place(S.riser(L, 400, 9000, seed=31), bt(26), -6)
    fx.place(S.reverse_swell(0.6, seed=17), bt(29) - 0.6, -10)
    # ---- acordes longos no break (fio musical da voz)
    for kk in (26, 27, 28):
        for ni, nm in enumerate(CH[chord_at(kk)]):
            keys.place(S.pluck(S.hz(nm), 0.9, bright=0.55, pan=(ni - 1) * 0.4), bt(kk), -9)
    # ---- final: acorde de Lá cheio na cartela
    T = bt(33)
    for ni, nm in enumerate(["A3", "E4", "A4", "C#5", "E5", "A5"]):
        keys.place(S.pluck(S.hz(nm), 2.2, bright=1.4, pan=(ni - 2.5) * 0.25), T + ni * 0.012, -11)
    pad.place(S.pad_chord([S.hz(x) for x in PAD["A"] + ["E4"]], dur - T, 2200, attack=0.02, release=1.6), T, -6)
    drums.place(S.kick(0.6, decay=0.45), T, 0)
    drums.place(S.crash(2.4), T, -10)
    bass.place(S.bass_note(S.hz("A2"), 1.2, 0.5), T, -3)
    drums.place(S.crash(1.8, seed=3), bt(0), -13)
    drums.place(S.crash(1.6, seed=5), bt(29), -14)
    # ---- bus: reverb, respiração (sidechain do bumbo)
    beats = [bt(k) for k in list(range(0, 26)) + list(range(29, 33)) + [33]]
    pmp = S.pump(n, beats, 0.42, 0.20)[:, None]
    keys_v = S.reverb(keys.x, 1.4, 0.28)
    pad_v = S.reverb(pad.x, 2.2, 0.35)
    drums_v = drums.x + 0.12 * (S.reverb(drums.x, 0.9, 1.0) - drums.x * 0)
    mus = drums_v + bass.x * pmp + keys_v * pmp + pad_v * pmp + fx.x
    return mus.astype(np.float32)

def sfx(dur):
    s = S.Track(dur)
    w, pk = S.whoosh(0.55, 0.45, seed=3, f_lo=250, f_hi=3000, f_end=700, pan_from=0.5, pan_to=-0.5)
    s.place(w, 0.18 - pk, -13)
    s.place(S.boom(1.6), T_MEDO - 0.01, -9)
    s.place(S.impact(0.9), T_DROP, -10)
    s.place(S.shimmer(1760, 1.4), T_DROP + 0.02, -19)
    w, pk = S.whoosh(0.4, 0.55, seed=12, f_lo=600, f_hi=4200, f_end=1500)
    s.place(w, T_DROP - pk + 0.05, -17)
    # títulos
    s.place(S.pop(), T_COM, -21); s.place(S.swish(seed=40)[0], T_E1 - 0.05, -24)
    s.place(S.cash(), T_PRECO + 0.02, -17); s.place(S.pop(560, 1500), T_QUE, -22)
    s.place(S.pop(), T_VEM2, -21); s.place(S.impact(0.6, 140, 55, 0.12), T_MUCA2, -17)
    s.place(S.ding(2637, 1.0), T_MUCA2 + 0.03, -22)
    # cortes secos: swish baixinho
    for k in range(1, len(SEGS)):
        w, pk = S.swish(seed=50 + k)
        s.place(w, SEG_O[k] / FPS - pk, -25)
    # cartões: pop + "plim" subindo (Lá pentatônico)
    for c, f in zip(CARDS, (1760, 2217, 2637)):
        s.place(S.pop(), c["t"], -20); s.place(S.ding(f, 0.8), c["t"] + 0.13, -21)
    w, pk = S.whoosh(0.35, 0.5, seed=60, f_lo=500, f_hi=3000, f_end=1200)
    s.place(w, CARD_OUT - 0.05, -24)
    # CTA e cartela
    s.place(S.impact(0.7), T_DROP2, -15)
    w, pk = S.whoosh(0.7, 0.5, seed=71, f_lo=200, f_hi=4800, f_end=900, pan_from=0.8, pan_to=-0.8)
    s.place(w, T_WHIP + 0.22 - pk, -11)
    s.place(S.impact(1.2, 120, 38, 0.3), T_END, -8)
    s.place(S.shimmer(2093, 1.6, n=8, seed=9), T_END + 0.18, -17)
    for k, d in enumerate((0.08, 0.34, 0.62)):
        s.place(S.pop(500 + 120 * k, 1300 + 200 * k), T_END + d, -24)
    return s.x

def build_audio():
    dur = TOTAL / FPS
    n = int(round(dur * SR))
    v = voice_track(n)
    m = music(dur)[:n]
    mw = os.path.join(WORK, "musica_raw.wav"); write_wav(mw, m)
    # abre espaço para a voz (corte suave 1–4 kHz) e nivela a música
    me = os.path.join(WORK, "musica_eq.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mw, "-af",
                    "highpass=f=38,lowshelf=f=75:g=-4,equalizer=f=2500:t=q:w=1.0:g=-3.5,equalizer=f=350:t=q:w=1.0:g=-1.5,alimiter=limit=0.9:level=false",
                    "-c:a", "pcm_f32le", me], check=True)
    m = read_wav(me)[:n]
    m *= S.db(-25.5 - lufs(me))
    m, gcurve = S.duck(m, v, depth_db=-8.0, thresh=0.015, attack=0.04, release=0.30)
    t = np.arange(n) / SR
    auto = np.where(t < T_END - 0.05, 1.0, S.db(6.0))      # cartela: música sobe
    m *= auto[:, None].astype(np.float32)
    x = sfx(dur)[:n]
    mix = v + m + x
    tail = int(0.08 * SR); mix[-tail:] *= np.linspace(1, 0, tail)[:, None]
    mx = os.path.join(WORK, "mix.wav"); write_wav(mx, mix)
    write_wav(os.path.join(WORK, "stem_voz.wav"), v); write_wav(os.path.join(WORK, "stem_musica.wav"), m)
    write_wav(os.path.join(WORK, "stem_sfx.wav"), x)
    fin = os.path.join(WORK, "audio_final.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mx, "-af",
                    loudnorm_args(mx, -14, -1.5) + ",alimiter=limit=0.89:attack=3:release=60:level=false,aresample=48000",
                    "-ar", "48000", "-c:a", "pcm_s24le", fin], check=True)
    return fin

# ============================================================== main
def info():
    print(f"saída {TOTAL} quadros ({TOTAL / FPS:.2f} s) | cartela em {T_END:.3f} s | BPM {60 / BEAT:.2f}")
    for nm in ("T_MEDO", "T_DROP", "T_COM", "T_E1", "T_EXPL", "T_ATE", "T_6", "T_TODO", "T_PRECO", "T_QUE",
               "T_BREAK", "T_VEM1", "T_DROP2", "T_VEM2", "T_MUCA2", "T_WHIP", "CARD_OUT"):
        print(f"  {nm:9s} {globals()[nm]:.3f}")
    for c in CAPS:
        print(f"  leg {c['t0']:6.2f}-{c['t1']:6.2f}  {' '.join(c['toks'])}")

def main():
    global MEDO_Y
    MEDO_Y = place_medo() - 0.0
    MEDO_Y = min(max(MEDO_Y + 42, 300), 580)
    info(); print("MEDO_Y", round(MEDO_Y))
    if "--audio" in ARGS:
        print(build_audio()); return
    if PREVIEW is not None:
        pdir = os.path.join(WORK, "prev"); os.makedirs(pdir, exist_ok=True)
        for j in PREVIEW:
            need = src_of(j)
            start = int(need) - 1 if need is not None else END_SRC0
            r = Reader(max(0, start)); img = render(j, r); r.close()
            cv2.imwrite(os.path.join(pdir, f"o{j:04d}.jpg"), img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        print("prévia ok"); return
    audio = os.path.join(WORK, "audio_final.wav")
    if not os.path.exists(audio) or "--novo-audio" in ARGS:
        audio = build_audio()
    last = TOTAL if UNTIL is None else int(UNTIL * FPS)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio,
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "10M", "-bufsize", "20M",
                            "-profile:v", "high", "-level", "4.2", "-g", "60", "-bf", "2",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT],
                           stdin=subprocess.PIPE)
    r = Reader(0)
    for j in range(last):
        enc.stdin.write(render(j, r).tobytes())
        if j % 60 == 0:
            print("quadro", j, "/", last, flush=True)
    r.close(); enc.stdin.close(); enc.wait()
    print("ok", OUT)

if __name__ == "__main__":
    main()
