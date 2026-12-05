"""Edição 'Checklist do upgrade perfeito' — Império Phones.

Uso: python edit2.py <dir_clipes> <workdir> <saida.mp4> [--plan] [--frames 10,50,...]
  --plan    só mostra o plano de cortes / tempos
  --frames  renderiza só esses frames de saída como JPG (prévia)
"""
import json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import ImageFont

CLIPDIR, WORK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
PLAN_ONLY = "--plan" in sys.argv
PREVIEW = [int(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")] if "--frames" in sys.argv else None

FPS, W, H, SR = 30, 1080, 1920, 48000
DW, DH = 1620, 2880                     # resolução de decodificação (4K -> 1.5x a saída, zoom sem perda)
SPF = SR // FPS                          # amostras de áudio por frame
GOLD, WHITE, BLACK = "&H0AD6FF&", "&HFFFFFF&", "&H000000&"
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
_fonts = {}
def text_w(txt, size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT, size)
    return _fonts[size].getlength(txt)

# ======================================================================= clipes
CLIPS = [
    dict(id="C033", file="A001_11301255_C033.MOV", tin=1.10, tout=9.35, speech_end=8.95,
         zooms=(1.00, 1.10), denoise=12, cap_y=1310, keep=[], cuts=[]),
    dict(id="C040", file="A001_11301353_C040.MOV", tin=2.80, tout=11.00, speech_end=10.95,
         zooms=(1.04, 1.17), denoise=6, cap_y=1310, keep=[(9.25, 9.80)], cuts=[], anchor_x=1080),
    dict(id="C042", file="A001_11301356_C042.MOV", tin=2.62, tout=11.72, speech_end=11.70,
         zooms=(1.00, 1.14), denoise=6, cap_y=1330, keep=[], cuts=[(8.26, 9.96)]),   # tira "como metade da forma de pagamento"
    dict(id="C044", file="A001_11301400_C044.MOV", tin=1.98, tout=10.45, speech_end=10.40,
         zooms=(1.10, 1.20), denoise=6, cap_y=1300, keep=[], cuts=[], anchor_y=150, anchor_x=1000),
    dict(id="C046", file="A001_11301402_C046.MOV", tin=1.86, tout=15.00, speech_end=13.95,
         zooms=(1.04, 1.16), denoise=6, cap_y=1320, keep=[], cuts=[], anchor_x=900),
]
# transição entre clipe i e i+1: (tipo, dur_saida, dur_entrada)
TRANS = [("whip_in", 0.0, 0.24), ("zoom", 0.17, 0.22), ("whip", 0.17, 0.22), ("zoom", 0.17, 0.22)]
END_DUR = 2.5                         # cartela final

def load_env(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32); win = 160
    n = len(a) // win
    return 20 * np.log10(np.sqrt((a[: n * win].reshape(n, win) ** 2).mean(1)) + 1e-9)   # 10 ms

def plan_clip(c):
    env = load_env(os.path.join(WORK, c["id"] + ".wav"))
    i0, i1 = int(c["tin"] * 100), int(c["speech_end"] * 100)
    floor = np.percentile(env[i0:i1], 10)
    thr = floor + 17
    quiet = env < thr
    cuts = []
    k = i0
    while k < i1:
        if quiet[k]:
            j = k
            while j < i1 and quiet[j]:
                j += 1
            s, e = k / 100, j / 100
            if e - s >= 0.22 and s > c["tin"] + 0.05:
                pad = 0.07
                for ks, ke in c["keep"]:
                    if s < ke and e > ks:
                        pad = 0.16
                if e - s - 2 * pad >= 0.08:
                    cuts.append((s + pad, e - pad))
            k = j
        else:
            k += 1
    cuts += c["cuts"]
    cuts.sort()
    # segmentos mantidos, alinhados a frames
    segs, t = [], c["tin"]
    for s, e in cuts:
        if s > t:
            segs.append((t, s))
        t = max(t, e)
    segs.append((t, c["tout"]))
    out = []
    for a, b in segs:
        fa, fb = round(a * FPS), round(b * FPS)
        if fb - fa >= 3:
            out.append([fa, fb])
    c["segs"] = out
    c["thr"] = thr

for c in CLIPS:
    plan_clip(c)

# linha do tempo de saída
o = 0
for ci, c in enumerate(CLIPS):
    c["o"] = o
    for k, sg in enumerate(c["segs"]):
        sg.append(o); o += sg[1] - sg[0]
    c["n"] = o - c["o"]
END_O = o
TOTAL = o + round(END_DUR * FPS)

def src_to_out(c, t):
    f = t * FPS
    for a, b, oo in c["segs"]:
        if f < a:
            return oo / FPS
        if f < b:
            return (oo + f - a) / FPS
    return (c["o"] + c["n"]) / FPS

# palavras / rosto
for c in CLIPS:
    c["words"] = json.load(open(os.path.join(WORK, c["id"] + "_w.json")))
    fs = json.load(open(os.path.join(WORK, f"faces_{c['id']}.json")))
    pts = np.array([[x, y] for t, x, y, w in fs if c["tin"] <= t <= c["tout"] and 150 < w < 450])
    ax, ay = np.median(pts, axis=0)
    c["anchor"] = (float(c.get("anchor_x", ax)), float(c.get("anchor_y", ay)))

def wt(ci, wi, end=False):
    c = CLIPS[ci]; w = c["words"][wi]
    return src_to_out(c, w["e"] if end else w["s"])

if PLAN_ONLY:
    for c in CLIPS:
        print(c["id"], "thr %.0f dB" % c["thr"], "anchor", tuple(round(v) for v in c["anchor"]))
        for a, b, oo in c["segs"]:
            print(f"   src {a/FPS:6.2f}-{b/FPS:6.2f}  -> out {oo/FPS:6.2f}-{(oo+b-a)/FPS:6.2f}")
    print("total", TOTAL / FPS, "s  (cartela em", END_O / FPS, ")")
    sys.exit()

# ======================================================================= movimento (zoom / whip / pulsos)
CUTS_T = [CLIPS[i + 1]["o"] / FPS for i in range(len(CLIPS) - 1)]
PULSES = [(wt(0, 8), 0.05), (wt(0, 15), 0.05), (wt(1, 21), 0.07), (wt(4, 37), 0.06)]
SHAKES = [(wt(1, 21), 8.0), (wt(4, 37), 7.0)]
FINAL_ZOOM = 0.30                       # acelera pra dentro do iPhone no fim

def seg_info(j):
    for ci, c in enumerate(CLIPS):
        for k, (a, b, oo) in enumerate(c["segs"]):
            if oo <= j < oo + (b - a):
                return ci, k, a + (j - oo)
    return None

def transform(t, ci, k):
    """(zoom, dx, dy) no tempo de saída t (s) dentro do clipe ci, subsegmento k."""
    c = CLIPS[ci]
    a, b, oo = c["segs"][k]
    u = min(max((t - oo / FPS) / ((b - a) / FPS), 0), 1)
    z0 = c["zooms"][k % 2]
    z = z0 + 0.03 * u
    dx = dy = 0.0
    for tp, amp in PULSES:
        d = t - tp
        if d >= -0.07:
            z *= 1 + amp * (min(1, (d + 0.07) / 0.07) if d < 0 else math.exp(-d / 0.2))
    for tp, amp in SHAKES:
        d = t - tp
        if 0 <= d < 0.4:
            e = amp * math.exp(-d / 0.11)
            dx += e * math.sin(2 * math.pi * 19 * d); dy += e * math.cos(2 * math.pi * 23 * d + 0.7)
    cs, ce = c["o"] / FPS, (c["o"] + c["n"]) / FPS
    if ci > 0:                                            # entrada
        typ, _, din = TRANS[ci - 1]
        d = t - cs
        if d < din:
            v = (1 - max(d, 0) / din) ** 2
            if typ == "zoom":
                z *= 1 + 0.40 * v
            else:
                dx += W * 0.75 * v
    if ci < len(CLIPS) - 1:                               # saída
        typ, dout, _ = TRANS[ci]
        d = t - (ce - dout)
        if dout > 0 and d > 0:
            v = (d / dout) ** 2
            if typ == "zoom":
                z *= 1 + 0.40 * v
            else:
                dx -= W * 0.75 * v
    else:                                                 # último clipe: entra no iPhone
        d = t - (ce - 0.30)
        if d > 0:
            z *= 1 + FINAL_ZOOM * 3 * (d / 0.30) ** 2
    return z, dx, dy

def flash_at(t):
    f = 0.0
    for i, ct in enumerate(CUTS_T):
        if TRANS[i][0] == "zoom":
            d = t - ct
            if -0.04 <= d < 0.2:
                f = max(f, 0.38 * math.exp(-max(d, 0) / 0.05))
    return f

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rr = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2 * 0.8) / math.sqrt(1.8)
VIGN = (1 - 0.26 * np.clip(rr, 0, 1) ** 2.4)[..., None].astype(np.float32)

def prefilter(src, z):
    s = z * W / DW
    sig = 0.42 * math.sqrt(max(1 / s ** 2 - 1, 0))
    return cv2.GaussianBlur(src, (0, 0), sig) if sig > 0.15 else src

def anchor_at(t, ci):
    c = CLIPS[ci]
    if ci == len(CLIPS) - 1:
        ce = (c["o"] + c["n"]) / FPS
        u = min(max((t - (ce - 0.7)) / 0.6, 0), 1)
        u = u * u * (3 - 2 * u)
        return (c["anchor"][0] + (540 - c["anchor"][0]) * u, c["anchor"][1] + (1120 - c["anchor"][1]) * u)
    return c["anchor"]

def warp(img, z, dx, dy, anchor):
    s = z * W / DW                                        # escala fonte(1620) -> saída(1080)
    ax, ay = anchor                                       # âncora em coords de saída 1080x1920
    sax, say = ax * DW / W, ay * DH / H
    M = np.array([[s, 0, ax - s * sax + dx], [0, s, ay - s * say + dy]], np.float32)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)

def render(src, j, ci, k):
    t = j / FPS
    c = CLIPS[ci]
    tr = [transform(t + dt, ci, k) for dt in (-0.5 / FPS, 0.5 / FPS)]
    motion = abs(tr[1][0] - tr[0][0]) * 1100 + abs(tr[1][1] - tr[0][1]) + abs(tr[1][2] - tr[0][2])
    n = int(min(24, max(1, math.ceil(motion / 10))))
    offs = [0.0] if n == 1 else np.linspace(-0.5 / FPS, 0.5 / FPS, n)
    acc = None
    pre = prefilter(src, transform(t, ci, k)[0])
    for dt in offs:
        z, dx, dy = transform(t + dt, ci, k)
        w = warp(pre, z, dx, dy, anchor_at(t + dt, ci)).astype(np.float32)
        acc = w if acc is None else acc + w
    f = acc / len(offs)
    blur = cv2.GaussianBlur(f, (0, 0), 1.2)
    f = (f + 0.40 * (f - blur)) * VIGN
    fl = flash_at(t)
    if ci == len(CLIPS) - 1:                              # flash branco entrando na cartela
        d = t - END_O / FPS
        if d > -0.12:
            fl = max(fl, min(1.0, (d + 0.12) / 0.12) ** 2)
    if fl > 0:
        f = f * (1 - fl) + 255 * fl
    return np.clip(f + 0.5, 0, 255).astype(np.uint8)

def end_card_bg(j):
    t = (j - END_O) / FPS
    cx, cy = W / 2, H * 0.46
    d = np.sqrt(((xx - cx) / W) ** 2 + ((yy - cy) / (H * 0.75)) ** 2)
    glow = np.exp(-(d / (0.42 + 0.02 * t)) ** 2)[..., None]
    base = np.array([10, 9, 8], np.float32)
    gold = np.array([255, 196, 20], np.float32)         # RGB
    img = base + glow * gold * 0.22
    # faixa de luz diagonal atravessando
    sweep = np.exp(-(((xx - yy * 0.35) - (-700 + 1900 * min(t / 1.6, 1.2))) / 90.0) ** 2)[..., None]
    img = img + sweep * 18
    fl = max(0.0, 1 - t / 0.22) ** 1.5                  # sai do branco
    img = img * (1 - fl) + 255 * fl
    return np.clip(img, 0, 255).astype(np.uint8)

# ======================================================================= ASS (legendas + gráficos)
def T(t):
    cs = max(0, int(round(t * 100))); h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def rrect(w, h, r):
    return _rrect(w, h, r, w / 2, h / 2)

def _rrect(w, h, r, ox, oy):
    w2, h2, k = w / 2, h / 2, r * 0.5523
    P = lambda x, y: f"{x + ox:.0f} {y + oy:.0f}"
    p = ["m " + P(-w2 + r, -h2), "l " + P(w2 - r, -h2),
         "b " + P(w2 - r + k, -h2) + " " + P(w2, -h2 + r - k) + " " + P(w2, -h2 + r),
         "l " + P(w2, h2 - r),
         "b " + P(w2, h2 - r + k) + " " + P(w2 - r + k, h2) + " " + P(w2 - r, h2),
         "l " + P(-w2 + r, h2),
         "b " + P(-w2 + r - k, h2) + " " + P(-w2, h2 - r + k) + " " + P(-w2, h2 - r),
         "l " + P(-w2, -h2 + r),
         "b " + P(-w2, -h2 + r - k) + " " + P(-w2 + r - k, -h2) + " " + P(-w2 + r, -h2)]
    return " ".join(p)

def check_path(s):
    pts = [(-0.34, 0.02), (-0.12, 0.25), (0.36, -0.24), (0.25, -0.34), (-0.12, 0.04), (-0.24, -0.09)]
    return "m " + " l ".join(f"{(x + 0.4) * s:.0f} {(y + 0.4) * s:.0f}" for x, y in pts)

EV = []
def ev(t0, t1, layer, tags, text, style="Cap"):
    if t1 - t0 > 0.005:
        EV.append(f"Dialogue: {layer},{T(t0)},{T(t1)},{style},,0,0,0,,{{{tags}}}{text}")

def shape(t0, t1, layer, x, y, path, fill, alpha="&H00&", bord=0, bcol=BLACK, extra=""):
    ev(t0, t1, layer, f"\\an5\\pos({x:.0f},{y:.0f})\\p1\\bord{bord}\\shad0\\1c{fill}\\1a{alpha}\\3c{bcol}{extra}", path + "{\\p0}", "Gfx")

def label(t0, t1, layer, x, y, txt, size, col, extra="", bord=0, bcol=BLACK):
    ev(t0, t1, layer, f"\\an5\\pos({x:.0f},{y:.0f})\\fs{size}\\1c{col}\\bord{bord}\\3c{bcol}\\shad0{extra}", txt, "Gfx")

POP = "\\fscx0\\fscy0\\t(0,140,\\fscx112\\fscy112)\\t(140,220,\\fscx100\\fscy100)"

# ---- legendas
CAPS = {
    0: [("ESTÁ PENSANDO", 2), ("EM *TROCAR*", 2), ("DE *iPHONE?*", 2), ("ENTÃO JÁ", 2), ("!*SALVA*", 1), ("ESSE VÍDEO", 2),
        ("PORQUE EU", 2), ("PREPAREI UM", 2), ("!*CHECKLIST*", 1), ("PRA VOCÊ", 2), ("FAZER O SEU", 3), ("*UPGRADE*", 1),
        ("!*PERFEITO*", 1)],
    1: [("!*PRIMEIRO*", 1), ("VOCÊ VAI", 2), ("ESCOLHER O", 2), ("*MODELO IDEAL*", 2), ("PRA VOCÊ", 2), ("DEPOIS PENSAR", 2),
        ("NO *TAMANHO*", 2), ("DE *TELA*", 2), ("!*ARMAZENAMENTO*", 1), ("E O", 2), ("*PRINCIPAL*", 1), ("NO SEU", 2),
        ("!*ORÇAMENTO*", 1)],
    2: [("!*SEGUNDO*", 1), ("ESCOLHA A", 2), ("*FORMA DE*", 2), ("*PAGAMENTO*", 1), ("AQUI NA", 2), ("!*IMPÉRIO*", 1),
        ("NÓS TAMBÉM", 2), ("RECOLHEMOS", 1), ("O SEU", 2), ("*iPHONE ANTIGO*", 2), (None, 6), ("E FAZEMOS", 2),
        ("O SEU", 2), ("!*UPGRADE*", 1)],
    3: [("E NÃO PRECISA", 3), ("SE *PREOCUPAR*", 2), ("COM A", 2), ("!*CONFIGURAÇÃO*", 1), ("DO SEU", 2),
        ("NOVO APARELHO", 2), ("AQUI A", 2), ("NOSSA *EQUIPE*", 2), ("TE AUXILIA", 2), ("NAS", 1),
        ("*TRANSFERÊNCIAS*", 1), ("DO SEU", 2), ("NOVO APARELHO", 2), ("E DO SEU", 3), ("!*CHIP*", 1)],
    4: [("E POR", 2), ("!*ÚLTIMO*", 1), ("E NÃO MENOS", 3), ("IMPORTANTE", 1), ("COMPRE EM UMA", 2), ("*LOJA*", 1),
        ("QUE TE", 2), ("OFEREÇA", 1), ("!*GARANTIA*", 2), ("!*CONFIANÇA*", 1), ("!E *SEGURANÇA*", 2),
        ("SEU PRÓXIMO", 2), ("*iPHONE*", 1), ("ESTÁ TE", 2), ("ESPERANDO", 1), ("PRA VIR FAZER", 3), ("O SEU", 2),
        ("!*UPGRADE*", 1), ("POR ISSO", 2), ("CORRE PRA", 2), ("!*MELHOR*", 1), ("CORRE PRA", 2),
        ("!*IMPÉRIO PHONES*", 1)],
}

def build_captions():
    for ci, c in enumerate(CLIPS):
        chunks, wi = [], 0
        for txt, n in CAPS[ci]:
            if txt is not None:
                chunks.append((txt, wi, wi + n - 1))
            wi += n
        assert wi == len(c["words"]), (c["id"], wi, len(c["words"]))
        cs, ce = c["o"] / FPS, (c["o"] + c["n"]) / FPS
        starts = [max(cs, wt(ci, a) - 0.04) for _, a, _ in chunks]
        for i, (txt, a, b) in enumerate(chunks):
            t0 = starts[i]
            t1 = starts[i + 1] if i + 1 < len(chunks) else min(ce, wt(ci, b, True) + 0.5)
            t1 = min(t1, wt(ci, b, True) + 0.6, ce)
            big = txt.startswith("!")
            txt = txt.lstrip("!")
            plain = txt.replace("*", "")
            size = 124 if big else 92
            size = int(min(size, size * 900 / max(1, text_w(plain, size))))
            body = ""
            for pi, part in enumerate(txt.split("*")):
                if part:
                    body += ("{\\c" + (GOLD if pi % 2 else WHITE) + "}") + part
            if big:
                anim = f"\\fs{size}\\bord10\\shad5\\fscx45\\fscy45\\frz-4\\t(0,90,\\fscx114\\fscy114\\frz-2)\\t(90,170,\\fscx100\\fscy100)"
            else:
                anim = f"\\fs{size}\\fscx78\\fscy78\\t(0,70,\\fscx105\\fscy105)\\t(70,130,\\fscx100\\fscy100)"
            ev(t0, t1, 5, f"\\an5\\pos(540,{c['cap_y']}){anim}", body)

# ---- barra do checklist
ITEMS = ["MODELO IDEAL", "FORMA DE PAGAMENTO", "CONFIGURAÇÃO", "LOJA DE CONFIANÇA"]
BAR_Y, BOX, GAP, PILL_H, PILL_FS = 272, 74, 14, 80, 46

def bar_layout(title):
    pw = text_w(title, PILL_FS) + 60
    total = 4 * BOX + 3 * GAP + 20 + pw
    x0 = (W - total) / 2
    boxes = [x0 + BOX / 2 + i * (BOX + GAP) for i in range(4)]
    px = x0 + 4 * BOX + 3 * GAP + 20 + pw / 2
    return boxes, px, pw

def draw_bar(t0, t1, title, states, pop_boxes=False, pop_pill=True, check_at=None, check_idx=None, cur_idx=None):
    """states[i] in {'empty','cur','done'}; check_at: tempo em que check_idx vira 'done'."""
    boxes, px, pw = bar_layout(title)
    box_path = rrect(BOX, BOX, 16)
    for i, x in enumerate(boxes):
        st = states[i]
        d = i * 70
        pop = (f"\\fscx0\\fscy0\\t({d},{d + 140},\\fscx112\\fscy112)\\t({d + 140},{d + 220},\\fscx100\\fscy100)"
               if pop_boxes else "")
        def box_state(a, b, st, extra=""):
            if st == "done":
                shape(a, b, 10, x, BAR_Y, box_path, GOLD, bord=0, extra=extra)
                shape(a, b, 11, x, BAR_Y, check_path(BOX * 0.82), BLACK, extra=extra)
            elif st == "cur":
                shape(a, b, 10, x, BAR_Y, box_path, BLACK, alpha="&H30&", bord=5, bcol=GOLD, extra=extra)
                label(a, b, 11, x, BAR_Y + 1, str(i + 1), 42, GOLD, extra=extra)
            else:
                shape(a, b, 10, x, BAR_Y, box_path, BLACK, alpha="&H50&", bord=3, bcol="&HDDDDDD&", extra=extra)
                label(a, b, 11, x, BAR_Y + 1, str(i + 1), 38, "&HDDDDDD&", extra=extra)
        if check_at is not None and i == check_idx:
            box_state(t0, check_at, st, pop)
            bump = "\\fscx70\\fscy70\\t(0,110,\\fscx125\\fscy125)\\t(110,240,\\fscx100\\fscy100)"
            box_state(check_at, t1, "done", bump)
        else:
            box_state(t0, t1, st, pop)
    pp = "\\fscx60\\fscy60\\alpha&HFF&\\t(0,120,\\fscx106\\fscy106\\alpha&H00&)\\t(120,200,\\fscx100\\fscy100)" if pop_pill else ""
    shape(t0, t1, 10, px, BAR_Y, rrect(pw, PILL_H, PILL_H / 2), GOLD, extra=pp)
    label(t0, t1, 11, px, BAR_Y + 1, title, PILL_FS, BLACK, extra=pp)

CHECK_T = []
def build_bar():
    c0 = CLIPS[0]
    t_ck = wt(0, 15) - 0.05
    draw_bar(t_ck, (c0["o"] + c0["n"]) / FPS, "CHECKLIST", ["empty"] * 4, pop_boxes=True)
    check_words = [(1, 21), (2, 26), (3, 27), (4, 17)]
    for s in range(4):
        c = CLIPS[s + 1]
        cs, ce = c["o"] / FPS, (c["o"] + c["n"]) / FPS
        ck = min(wt(*check_words[s], end=True) + 0.08, ce - 0.12)
        CHECK_T.append(ck)
        st = ["done"] * s + ["cur"] + ["empty"] * (3 - s)
        if s < 3:
            draw_bar(cs, ce, ITEMS[s], st, check_at=ck, check_idx=s)
        else:
            sw = wt(4, 18) - 0.05                     # "Seu próximo iPhone..." -> UPGRADE PERFEITO
            draw_bar(cs, sw, ITEMS[s], st, check_at=ck, check_idx=s)
            draw_bar(sw, ce, "UPGRADE PERFEITO", ["done"] * 4, pop_pill=True)

# ---- chips laterais e banner
def chip(t0, t1, y, txt, gold=False):
    fs = 36
    tw = text_w(txt, fs)
    cw = tw + 70
    xr = 1040
    cx = xr - cw / 2
    pop = "\\fscx40\\fscy40\\alpha&HFF&\\t(0,110,\\fscx108\\fscy108\\alpha&H00&)\\t(110,190,\\fscx100\\fscy100)"
    shape(t0, t1, 8, cx, y, rrect(cw, 68, 20), GOLD if gold else BLACK, alpha="&H00&" if gold else "&H38&",
          bord=0 if gold else 2, bcol=GOLD, extra=pop)
    ix = xr - cw + 32
    shape(t0, t1, 9, ix, y, check_path(34), BLACK if gold else GOLD, extra=pop)
    label(t0, t1, 9, ix + 22 + tw / 2, y + 1, txt, fs, BLACK if gold else WHITE, extra=pop)

CHIP_T = []
def build_extras():
    # 1) modelo ideal: tela / armazenamento / orçamento
    c = CLIPS[1]; ce = (c["o"] + c["n"]) / FPS
    for k, (wi, txt, g) in enumerate([(14, "TELA", False), (15, "ARMAZENAMENTO", False), (21, "ORÇAMENTO", True)]):
        t0 = wt(1, wi); CHIP_T.append(t0); chip(t0, ce, 480 + k * 84, txt, g)
    # 2) pagamento: banner
    c = CLIPS[2]; ce = (c["o"] + c["n"]) / FPS
    t0 = wt(2, 11) - 0.05
    CHIP_T.append(t0)
    bw, bh = 900, 168
    anim = "\\fscx50\\fscy50\\alpha&HFF&\\t(0,140,\\fscx104\\fscy104\\alpha&H00&)\\t(140,230,\\fscx100\\fscy100)"
    shape(t0, ce, 8, 540, 490, rrect(bw, bh, 28), GOLD, extra=anim)
    label(t0, ce, 9, 540, 448, "USE SEU iPHONE ANTIGO", 52, BLACK, extra=anim)
    label(t0, ce, 9, 540, 528, "COMO PARTE DO PAGAMENTO", 52, BLACK, extra=anim)
    # 3) configuração: dados / atualizações / eSIM
    c = CLIPS[3]; ce = (c["o"] + c["n"]) / FPS
    for k, (wi, txt, g) in enumerate([(19, "DADOS", False), (22, "ATUALIZAÇÕES", False), (27, "eSIM", True)]):
        t0 = wt(3, wi); CHIP_T.append(t0); chip(t0, ce, 480 + k * 84, txt, g)
    # 4) loja: garantia / confiança / segurança
    c = CLIPS[4]
    tend = wt(4, 18) + 1.2
    for k, (wi, txt) in enumerate([(14, "GARANTIA"), (15, "CONFIANÇA"), (17, "SEGURANÇA")]):
        t0 = wt(4, wi); CHIP_T.append(t0); chip(t0, tend, 500 + k * 84, txt, True)

def build_end_card():
    t0, t1 = END_O / FPS, TOTAL / FPS
    a = "\\alpha&HFF&\\fscx135\\fscy135\\blur12\\t(%d,%d,\\alpha&H00&\\fscx100\\fscy100\\blur0)"
    label(t0, t1, 12, 540, 770, "SEU PRÓXIMO iPHONE TÁ AQUI", 44, WHITE, extra=a % (120, 380))
    label(t0, t1, 12, 540, 900, "IMPÉRIO", 200, GOLD, extra="\\fsp4" + a % (220, 520), bord=0)
    label(t0, t1, 12, 540, 1050, "PHONES", 92, WHITE, extra="\\fsp34" + a % (330, 620))
    shape(t0, t1, 12, 540, 1132, rrect(300, 6, 3), GOLD, extra="\\fscx0\\t(450,750,\\fscx100)")
    pp = "\\fscx0\\fscy0\\t(700,860,\\fscx110\\fscy110)\\t(860,960,\\fscx100\\fscy100)"
    shape(t0, t1, 12, 540, 1250, rrect(760, 112, 56), GOLD, extra=pp)
    label(t0, t1, 13, 540, 1252, "VEM FAZER SEU UPGRADE!", 52, BLACK, extra=pp)

def build_ass(path):
    build_captions(); build_bar(); build_extras(); build_end_card()
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: None

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H70000000,0,0,0,0,100,100,0,0,1,8,4,5,40,40,40,1
Style: Gfx,Inter Black,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open(path, "w").write(head + "\n".join(EV) + "\n")

# ======================================================================= áudio
def write_wav(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", path],
                   input=np.ascontiguousarray(x, np.float32).tobytes(), check=True)

def read_wav(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def loudnorm_args(path, target, tp, lra=9):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", f"loudnorm=I={target}:TP={tp}:LRA={lra}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"): r.rindex("}") + 1])
    return (f"loudnorm=I={target}:TP={tp}:LRA={lra}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
            f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

def voice_track():
    parts = []
    fade = int(0.008 * SR); ramp = np.sin(np.linspace(0, np.pi / 2, fade)) ** 2
    for c in CLIPS:
        src = os.path.join(CLIPDIR, c["file"])
        raw_p = os.path.join(WORK, f"v_{c['id']}_raw.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "2", "-ar", str(SR), raw_p], check=True)
        proc_p = os.path.join(WORK, f"v_{c['id']}_proc.wav")
        chain = (f"highpass=f=85,afftdn=nr={c['denoise']}:nf=-45,"
                 "equalizer=f=250:t=q:w=1.1:g=-2,equalizer=f=3200:t=q:w=0.9:g=2,equalizer=f=9000:t=q:w=0.8:g=1,"
                 "deesser=i=0.45:m=0.5:f=0.5,"
                 "acompressor=threshold=-24dB:ratio=3:attack=6:release=120:makeup=3dB:knee=4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw_p, "-af", chain, proc_p], check=True)
        # normaliza cada clipe pelo trecho usado
        a = read_wav(proc_p)
        used = np.concatenate([a[round(fa / FPS * SR): round(fb / FPS * SR)] for fa, fb, _ in c["segs"]])
        tmp = os.path.join(WORK, f"v_{c['id']}_used.wav"); write_wav(tmp, used)
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        I = float(r[r.rindex("I:"):].split()[1])
        g = 10 ** ((-17 - I) / 20)
        for fa, fb, oo in c["segs"]:
            x = a[fa * SPF: fb * SPF].copy() * g
            x[:fade] *= ramp[:, None]; x[-fade:] *= ramp[::-1, None]
            parts.append(x)
    v = np.concatenate(parts)
    return np.concatenate([v, np.zeros((TOTAL * SPF - len(v), 2), np.float32)])

def svf(noise, fc, q):
    y = np.zeros(len(noise), np.float32); low = band = 0.0
    f = 2 * np.sin(np.pi * np.minimum(fc, SR / 6) / SR)
    for i in range(len(noise)):
        high = noise[i] - low - band / q
        band += f[i] * high; low += f[i] * band; y[i] = band
    return y

def whoosh(dur=0.5, peak=0.42, seed=7, f_lo=300, f_hi=3400, f_end=900):
    rng = np.random.default_rng(seed); n = int(dur * SR); x = np.arange(n) / n
    fc = np.where(x < peak, f_lo * (f_hi / f_lo) ** (x / peak), f_hi * (f_end / f_hi) ** ((x - peak) / (1 - peak)))
    y = svf(rng.standard_normal(n).astype(np.float32), fc, 1.6)
    env = np.where(x < peak, (x / peak) ** 2.2, np.exp(-(x - peak) / (1 - peak) * 5.5))
    y = y * env; y /= np.abs(y).max() + 1e-9
    pan = np.clip(x, 0, 1)
    return np.stack([y * np.cos(pan * np.pi / 2), y * np.sin(pan * np.pi / 2)], 1) * 1.2, peak * dur

def impact(dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR
    freq = 42 + 60 * np.exp(-t / 0.07)
    sub = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t / 0.18)
    rng = np.random.default_rng(3)
    click = np.convolve(rng.standard_normal(n) * np.exp(-t / 0.006), np.ones(12) / 12, mode="same")
    y = np.tanh((sub * 0.9 + click * 0.35) * 1.4) / np.tanh(1.4)
    return np.stack([y, y], 1).astype(np.float32)

def ding():
    n = int(0.5 * SR); t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * 1568 * t) * np.exp(-t / 0.12) + 0.5 * np.sin(2 * np.pi * 2349 * t) * np.exp(-t / 0.08)
         + 0.25 * np.sin(2 * np.pi * 3136 * t) * np.exp(-t / 0.05))
    att = np.minimum(1, t / 0.003)
    y = y * att / 1.6
    return np.stack([y, y], 1).astype(np.float32)

def pop():
    n = int(0.09 * SR); t = np.arange(n) / SR
    f = 520 + 900 * (t / 0.09)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.025) * np.minimum(1, t / 0.002)
    return np.stack([y, y], 1).astype(np.float32)

def sfx_track(n):
    s = np.zeros((n, 2), np.float32)
    def place(sig, t, db):
        i = int(t * SR); g = 10 ** (db / 20)
        if i < 0:
            sig, i = sig[-i:], 0
        j = min(n, i + len(sig)); s[i:j] += sig[: j - i] * g
    for k, ct in enumerate(CUTS_T):
        w, pk = whoosh(seed=10 + k, f_hi=3400 if TRANS[k][0] == "zoom" else 2600)
        place(w, ct - pk, -16)
    w, pk = whoosh(dur=0.45, peak=0.7, seed=99, f_lo=500, f_hi=4500, f_end=2000)
    place(w, END_O / FPS - pk, -15)
    place(impact(), END_O / FPS + 0.02, -13)
    place(impact(), wt(1, 21), -16)
    place(impact(), wt(4, 37), -16)
    t_ck = wt(0, 15) - 0.05
    for i in range(4):
        place(pop(), t_ck + i * 0.07, -24)
    for ck in CHECK_T:
        place(ding(), ck, -19)
    for t in CHIP_T:
        place(pop(), t, -26)
    place(ding(), END_O / FPS + 0.75, -21)
    return s

def build_audio():
    v = voice_track()
    vn = os.path.join(WORK, "voice_all.wav"); write_wav(vn, v)
    mix = v + sfx_track(len(v))
    tail = int(0.25 * SR); mix[-tail:] *= np.linspace(1, 0, tail)[:, None]
    mx = os.path.join(WORK, "mix.wav"); write_wav(mx, mix)
    fin = os.path.join(WORK, "audio_final.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mx, "-af",
                    loudnorm_args(mx, -14, -1.0) + ",alimiter=limit=0.89:attack=3:release=50:level=false,aresample=48000",
                    "-ar", "48000", fin], check=True)
    return fin

# ======================================================================= vídeo
def clip_frames(c):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(CLIPDIR, c["file"]), "-vf",
                          f"scale={DW}:{DH}:flags=lanczos:in_color_matrix=bt709:in_range=tv,format=rgb24",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    size = DW * DH * 3; i = 0
    try:
        while True:
            b = p.stdout.read(size)
            if len(b) < size:
                break
            yield i, np.frombuffer(b, np.uint8).reshape(DH, DW, 3)
            i += 1
    finally:
        p.stdout.close(); p.kill(); p.wait()

def all_frames(wanted=None):
    """gera (j, frame_rgb_1080x1920) na ordem de saída."""
    for ci, c in enumerate(CLIPS):
        need = {}
        for k, (a, b, oo) in enumerate(c["segs"]):
            for f in range(a, b):
                j = oo + f - a
                if wanted is None or j in wanted:
                    need[f] = (j, k)
        if not need:
            continue
        last = max(need)
        for f, fr in clip_frames(c):
            if f in need:
                j, k = need[f]
                yield j, render(fr, j, ci, k)
            if f >= last:
                break
    for j in range(END_O, TOTAL):
        if wanted is None or j in wanted:
            yield j, end_card_bg(j)

GRADE = ("huesaturation=saturation=0.07:strength=1,"
         "curves=master='0/0.012 0.25/0.238 0.5/0.5 0.75/0.765 1/0.995'")

def main():
    ass = os.path.join(WORK, "caps2.ass"); build_ass(ass)
    sub = ass.replace(":", "\\:")
    if PREVIEW is not None:
        pdir = os.path.join(WORK, "prev"); os.makedirs(pdir, exist_ok=True)
        for f in os.listdir(pdir):
            os.remove(os.path.join(pdir, f))
        for j, img in all_frames(set(PREVIEW)):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-",
                            "-frames:v", "1", "-vf",
                            f"setpts={j}/{FPS}/TB,{GRADE},format=rgb24,subtitles='{sub}':fontsdir=/usr/share/fonts/opentype/inter",
                            os.path.join(pdir, f"f{j:04d}.jpg")], input=img.tobytes(), check=True)
        print("preview ok", sorted(PREVIEW))
        return
    audio = build_audio()
    vf = (f"{GRADE},format=rgb24,subtitles='{sub}':fontsdir=/usr/share/fonts/opentype/inter,"
          "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-vf", vf,
                            "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M",
                            "-profile:v", "high", "-level", "4.2", "-g", "60",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT],
                           stdin=subprocess.PIPE)
    n = 0
    for j, img in all_frames():
        assert j == n, (j, n)
        enc.stdin.write(img.tobytes()); n += 1
        if n % 150 == 0:
            print("frames", n, "/", TOTAL, flush=True)
    enc.stdin.close(); enc.wait()
    print("done", OUT, "frames", n, "dur", n / FPS)

if __name__ == "__main__":
    main()
