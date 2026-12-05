"""Vídeo 01 — versão suave + mural de avaliações.

Uso: python edit3.py <01.mov> <workdir> <saida.mp4> [--reviews reviews.json] [--frames 10,50,...]
reviews.json: lista de {"name":..., "text":..., "stars":5, "when":"há 2 dias"} ou {"image": "print.png"}
Sem --reviews, usa cartões de PRÉVIA (marcadores, não avaliações).
"""
import json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, WORK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
PREVIEW = [int(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")] if "--frames" in sys.argv else None
REVIEWS = json.load(open(sys.argv[sys.argv.index("--reviews") + 1])) if "--reviews" in sys.argv else None
IS_PLACEHOLDER = REVIEWS is None

FPS, W, H, SR = 25, 1080, 1920, 48000
SPF = SR // FPS
SRC_START = 7                     # 0.28 s: primeiro frame nítido
SRC_LAST = 544                    # último frame da fonte
SHOT_CUT = 8.70                   # troca close -> aberto (fonte, s)
FONTDIR = "/usr/share/fonts/opentype/inter"
F = {k: f"{FONTDIR}/Inter-{k}.otf" for k in ("Regular", "SemiBold", "Bold", "ExtraBold", "Black")}

def src_t(t_out):
    return t_out + SRC_START / FPS

def out_t(t_src):
    return t_src - SRC_START / FPS

# ------------------------------------------------------------------ palavras
words = [w for s in json.load(open(os.path.join(WORK, "transcript_large.json"))) for w in s["words"]]
for i, t in {13: 3.98, 17: 6.46, 26: 8.98, 35: 12.04}.items():
    words[i]["s"] = t
WEND = {43: 14.40, 16: 6.06, 25: 8.62, 34: 11.66, 21: 7.50}

# ------------------------------------------------------------------ mural: tempos
N_CARDS = 12
T_REV0 = out_t(14.48)
GAPS = [0.62, 0.56, 0.52, 0.48, 0.45, 0.42, 0.40, 0.38, 0.37, 0.36, 0.36]
CARD_T = [T_REV0]
for g in GAPS:
    CARD_T.append(CARD_T[-1] + g)
T_END = CARD_T[-1] + 1.15                 # entra a cartela final
END_LEN = 2.6
TOTAL = round((T_END + END_LEN) * FPS)

# posições (centro x, centro y, rotação graus, escala) — preenchendo a tela
SLOTS = [(540, 820, -2.0, 0.92), (330, 470, 2.5, 0.84), (750, 1230, -3.0, 0.86), (330, 1560, 2.0, 0.84),
         (750, 560, 3.2, 0.84), (330, 1020, -2.6, 0.86), (750, 1660, -1.8, 0.84), (540, 1360, 1.5, 0.9),
         (340, 760, -3.4, 0.82), (740, 900, 2.2, 0.84), (330, 1300, 3.0, 0.82), (560, 1080, -1.2, 0.95)]

# ------------------------------------------------------------------ cartões (PIL, 2x supersample)
AV_COLORS = [(66, 133, 244), (219, 68, 55), (15, 157, 88), (171, 71, 188), (255, 112, 67), (0, 137, 123),
             (92, 107, 192), (240, 98, 146), (124, 179, 66), (3, 155, 229), (141, 110, 99), (255, 167, 38)]

def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)

def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

def make_card(i, rv):
    S = 2
    CW = 700 * S
    if rv.get("image"):
        im = Image.open(rv["image"]).convert("RGBA")
        sc = CW / im.width
        im = im.resize((CW, int(im.height * sc)), Image.LANCZOS)
        body = Image.new("RGBA", im.size, (0, 0, 0, 0))
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 26 * S, fill=255)
        body.paste(im, (0, 0), mask)
    else:
        pad = 34 * S
        f_name = ImageFont.truetype(F["Bold"], 33 * S)
        f_sub = ImageFont.truetype(F["Regular"], 23 * S)
        f_txt = ImageFont.truetype(F["Regular"], 29 * S)
        f_av = ImageFont.truetype(F["SemiBold"], 34 * S)
        tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        lines = wrap(tmp, rv["text"], f_txt, CW - 2 * pad)
        lh = 40 * S
        ch = pad + 74 * S + 20 * S + 34 * S + 18 * S + len(lines) * lh + pad - 6 * S
        body = Image.new("RGBA", (CW, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(body)
        d.rounded_rectangle([0, 0, CW - 1, ch - 1], 26 * S, fill=(255, 255, 255, 255))
        # avatar
        av = 74 * S
        col = (189, 189, 189) if rv.get("placeholder") else AV_COLORS[i % len(AV_COLORS)]
        d.ellipse([pad, pad, pad + av, pad + av], fill=col)
        ini = rv.get("initial") or rv["name"].strip()[0].upper()
        d.text((pad + av / 2, pad + av / 2 + 1 * S), ini, font=f_av, fill=(255, 255, 255), anchor="mm")
        nx = pad + av + 22 * S
        d.text((nx, pad + 6 * S), rv["name"], font=f_name, fill=(32, 33, 36), anchor="la")
        d.text((nx, pad + 48 * S), rv.get("sub", "Avaliação no Google"), font=f_sub, fill=(112, 117, 122), anchor="la")
        # estrelas
        sy = pad + av + 20 * S + 17 * S
        n = rv.get("stars", 5)
        for k in range(5):
            on = (k < n) and not rv.get("placeholder")
            star(d, pad + 17 * S + k * 38 * S, sy, 16 * S, (251, 188, 4) if on else (218, 220, 224))
        d.text((pad + 5 * 38 * S + 14 * S, sy), rv.get("when", ""), font=f_sub, fill=(112, 117, 122), anchor="lm")
        ty = sy + 17 * S + 18 * S
        for k, ln in enumerate(lines):
            d.text((pad, ty + k * lh), ln, font=f_txt, fill=(60, 64, 67), anchor="la")
    # sombra suave
    m = 40 * S
    full = Image.new("RGBA", (body.width + 2 * m, body.height + 2 * m), (0, 0, 0, 0))
    sh = Image.new("RGBA", full.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([m, m + 12 * S, m + body.width, m + body.height + 12 * S], 26 * S, fill=(0, 0, 0, 95))
    sh = sh.filter(ImageFilter.GaussianBlur(18 * S))
    full = Image.alpha_composite(sh, full)
    full.alpha_composite(body, (m, m))
    full = full.resize((full.width // S, full.height // S), Image.LANCZOS)
    a = np.asarray(full).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3:] / 255.0
    return np.concatenate([rgb * al, al], axis=2)        # pré-multiplicado

PLACEHOLDER = {"name": "Nome do cliente", "initial": "?", "placeholder": True, "sub": "Avaliação no Google",
               "when": "PRÉVIA", "text": "Aqui entra uma avaliação real da loja no Google — mande os prints que eu coloco."}
CARDS = [make_card(i, (REVIEWS[i % len(REVIEWS)] if REVIEWS else PLACEHOLDER)) for i in range(N_CARDS)]

def ease_out_back(u, s=1.6):
    u = min(max(u, 0), 1); u -= 1
    return u * u * ((s + 1) * u + s) + 1

def card_state(i, t):
    """(visível, escala, alpha, dy) do cartão i no tempo t."""
    d = t - CARD_T[i]
    if d < 0:
        return None
    sc = 0.62 + 0.38 * ease_out_back(d / 0.32)
    al = min(1, d / 0.12)
    dy = 26 * (1 - min(1, d / 0.3)) ** 2
    e = t - (T_END - 0.15)                              # sai antes da cartela
    if e > 0:
        al *= max(0, 1 - e / 0.45)
        sc *= 1 - 0.05 * min(1, e / 0.45)
        dy -= 40 * min(1, e / 0.45) ** 2
    return (sc, al, dy) if al > 0.003 else None

def composite_cards(img, t):
    f = img.astype(np.float32)
    for i in range(N_CARDS):
        st = card_state(i, t)
        if st is None:
            continue
        sc, al, dy = st
        cx, cy, rot, base = SLOTS[i]
        card = CARDS[i]
        ch, cw = card.shape[:2]
        M = cv2.getRotationMatrix2D((cw / 2, ch / 2), rot, base * sc)
        M[0, 2] += cx - cw / 2; M[1, 2] += cy + dy - ch / 2
        warped = cv2.warpAffine(card, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        a = warped[..., 3:] * al
        f = f * (1 - a) + warped[..., :3] * al
    return f

# ------------------------------------------------------------------ vídeo de fundo
faces = json.load(open(os.path.join(WORK, "faces.json")))
def anchor(shot):
    pts = [(cx, cy) for f, cx, cy, w in faces if (shot == "close" and f < 215 and 330 <= w <= 650 and cy < 1100)
           or (shot == "wide" and f > 222 and 150 <= w <= 420 and cy < 1000)]
    return tuple(np.median(np.array(pts), axis=0))
A_CLOSE, A_WIDE = anchor("close"), anchor("wide")

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rr = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2 * 0.8) / math.sqrt(1.8)
VIGN = (1 - 0.24 * np.clip(rr, 0, 1) ** 2.4)[..., None].astype(np.float32)

def smooth(u):
    u = min(max(u, 0), 1); return u * u * (3 - 2 * u)

def render(frame, j):
    t = j / FPS; ts = src_t(t)
    if ts < SHOT_CUT:
        u = (ts - SRC_START / FPS) / (SHOT_CUT - SRC_START / FPS)
        z, a = 1.0 + 0.05 * u, A_CLOSE
    else:
        u = (ts - SHOT_CUT) / (21.8 - SHOT_CUT)
        z, a = 1.07 + 0.07 * smooth(u), A_WIDE
    # transição suave de foco entre os planos
    sig, lift = 0.0, 0.0
    d = ts - SHOT_CUT
    if -0.22 <= d < 0:
        v = smooth((d + 0.22) / 0.22); sig, lift = 11 * v, 0.06 * v; z *= 1 + 0.03 * v
    elif 0 <= d < 0.40:
        v = 1 - smooth(d / 0.40); sig, lift = 11 * v, 0.06 * v; z *= 1 + 0.03 * v
    # mural: fundo escurece e desfoca de leve
    w = smooth((t - (T_REV0 - 0.2)) / 0.9)
    e = smooth((t - (T_END - 0.3)) / 0.6)
    sig = max(sig, 4.5 * w + 6 * e)
    dim = 0.30 * w + 0.32 * e
    M = np.array([[z, 0, a[0] * (1 - z)], [0, z, a[1] * (1 - z)]], np.float32)
    img = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    if sig > 0.3:
        img = cv2.GaussianBlur(img, (0, 0), sig)
    else:
        img = img + 0.35 * (img - cv2.GaussianBlur(img, (0, 0), 1.2))
    img = img * VIGN
    if lift:
        img = img * (1 - lift) + 255 * lift
    if dim:
        img = img * (1 - dim)
    img = composite_cards(img, t)
    return np.clip(img + 0.5, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ ASS
def T(t):
    cs = max(0, int(round(t * 100))); h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def rrect(w, h, r):
    k = r * 0.5523
    P = lambda x, y: f"{x:.0f} {y:.0f}"
    return " ".join(["m " + P(r, 0), "l " + P(w - r, 0), "b " + P(w - r + k, 0) + " " + P(w, r - k) + " " + P(w, r),
                     "l " + P(w, h - r), "b " + P(w, h - r + k) + " " + P(w - r + k, h) + " " + P(w - r, h),
                     "l " + P(r, h), "b " + P(r - k, h) + " " + P(0, h - r + k) + " " + P(0, h - r),
                     "l " + P(0, r), "b " + P(0, r - k) + " " + P(r - k, 0) + " " + P(r, 0)])

EV = []
def ev(t0, t1, layer, tags, text, style="Cap"):
    if t1 - t0 > 0.005:
        EV.append(f"Dialogue: {layer},{T(t0)},{T(t1)},{style},,0,0,0,,{{{tags}}}{text}")

ACCENT = "&H007CC2&"           # âmbar #C27C00
DARK = "&H1A1A1A&"
CAP_FS, LINE_H, PADX, PADY = 55, 67, 40, 25
fcap = ImageFont.truetype(F["ExtraBold"], CAP_FS)

# frases: lista de tokens (texto, nº de palavras, destaque) e "/" = quebra de linha
PHRASES = [
    [("Eu", 1), ("sei", 1), ("que", 1), ("você", 1), ("tá", 1), "/", ("cansado", 1, 1), ("de", 1), ("ouvir", 1)],
    [("que", 1), ("após", 1), ("a", 1), ("pré-black", 2, 1), ("os", 1), "/", ("preços", 1, 1), ("são", 1), ("imperdíveis.", 1, 1)],
    [("Então,", 1), ("ao", 1), ("invés", 1), ("de", 1), ("falar,", 1)],
    [("eu", 1), ("vou", 1), ("te", 1), ("provar.", 1, 1)],
    [("Então,", 1), ("pra", 1), ("não", 1), ("ficar", 1), ("só", 1), "/", ("de", 1), ("conversa", 1), ("de", 1), ("vendedor,", 1, 1)],
    [("eu", 1), ("vou", 1), ("deixar", 1), ("quem", 1, 1), ("mais", 1, 1), "/", ("entende", 1, 1), ("do", 1), ("assunto", 1), ("falar.", 1)],
]

def build_captions():
    wi = 0; spans = []
    for ph in PHRASES:
        toks, first = [], wi
        for tk in ph:
            if tk == "/":
                toks.append("/"); continue
            toks.append((tk[0], words[wi]["s"], len(tk) > 2)); wi += tk[1]
        spans.append((toks, words[first]["s"], WEND.get(wi - 1, words[wi - 1]["e"])))
    assert wi == len(words)
    Y = 1310
    for k, (toks, s0, s1) in enumerate(spans):
        t0 = max(0.0, out_t(s0) - 0.14)
        t_next = out_t(spans[k + 1][1]) - 0.14 if k + 1 < len(spans) else 99
        t1 = min(out_t(s1) + 0.45, t_next - 0.02)
        lines = [[]]
        for tk in toks:
            if tk == "/":
                lines.append([])
            else:
                lines[-1].append(tk)
        widths = [fcap.getlength(" ".join(x[0] for x in ln)) for ln in lines]
        bw, bh = max(widths) + 2 * PADX, len(lines) * LINE_H + 2 * PADY
        mv = f"\\move(540,{Y + 22},540,{Y},0,260)\\fad(200,160)"
        # sombra + caixa
        ev(t0, t1, 1, f"\\an5{mv}\\p1\\bord0\\shad0\\1c&H000000&\\1a&HB4&\\blur12", rrect(bw, bh, 30) + "{\\p0}", "Gfx")
        ev(t0, t1, 2, f"\\an5{mv}\\p1\\bord0\\shad0\\1c&HFFFFFF&\\1a&H08&", rrect(bw, bh - 0, 30) + "{\\p0}", "Gfx")
        body = []
        for li, ln in enumerate(lines):
            parts = []
            for txt, ws, hl in ln:
                ms = max(0, int((out_t(ws) - t0) * 1000))
                col = ACCENT if hl else DARK
                parts.append(f"{{\\1c{col}\\alpha&HA0&\\t({ms},{ms + 110},\\alpha&H00&)}}{txt}")
            body.append(" ".join(parts))
        ev(t0, t1, 3, f"\\an5{mv}\\fs{CAP_FS}\\bord0\\shad0", "\\N".join(body))

GOLD = "&H0AD6FF&"
def build_overlays():
    if IS_PLACEHOLDER:
        ev(T_REV0, T_END, 6, "\\an8\\pos(540,150)\\fs30\\1c&HFFFFFF&\\bord0\\shad0\\3c&H000000&\\fad(200,200)",
           "PRÉVIA — os cartões recebem as avaliações reais", "Gfx")
    t0, t1 = T_END + 0.15, TOTAL / FPS
    a = "\\alpha&HFF&\\t(%d,%d,\\alpha&H00&)\\move(540,%d,540,%d,%d,%d)"
    ev(t0, t1, 7, "\\an5\\fs40\\1c&HFFFFFF&\\bord0\\shad0\\fsp6" + a % (0, 300, 790, 770, 0, 400), "AFTER THE BLACK", "Gfx")
    ev(t0, t1, 7, "\\an5\\fs150\\1c" + GOLD + "\\bord0\\shad3\\4a&H80&\\fsp2" + a % (150, 500, 920, 890, 150, 600), "IMPÉRIO", "Gfx")
    ev(t0, t1, 7, "\\an5\\fs64\\1c&HFFFFFF&\\bord0\\shad0\\fsp26" + a % (280, 620, 1030, 1010, 280, 700), "PHONES", "Gfx")
    pp = "\\fscx0\\fscy0\\t(650,820,\\fscx108\\fscy108)\\t(820,920,\\fscx100\\fscy100)"
    ev(t0, t1, 7, f"\\an5\\pos(540,1170){pp}\\p1\\bord0\\shad0\\1c{GOLD}", rrect(560, 104, 52) + "{\\p0}", "Gfx")
    ev(t0, t1, 8, f"\\an5\\pos(540,1171){pp}\\fs46\\1c&H000000&\\bord0\\shad0", "Vem conferir!", "Gfx")

def build_ass(path):
    build_captions(); build_overlays()
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: None

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter ExtraBold,55,&H001A1A1A,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Gfx,Inter Black,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open(path, "w").write(head + "\n".join(EV) + "\n")

# ------------------------------------------------------------------ áudio
def write_wav(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", path],
                   input=np.ascontiguousarray(x, np.float32).tobytes(), check=True)

def read_wav(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def loudnorm_args(path, target, tp):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", f"loudnorm=I={target}:TP={tp}:LRA=9:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"): r.rindex("}") + 1])
    return (f"loudnorm=I={target}:TP={tp}:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
            f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

def plim(f0, dur=1.1):
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.zeros(n)
    for mult, amp, dec in [(1, 1.0, 0.42), (2.0, 0.38, 0.22), (2.76, 0.22, 0.14), (5.4, 0.08, 0.06)]:
        y += amp * np.sin(2 * np.pi * f0 * mult * t) * np.exp(-t / dec)
    y *= np.minimum(1, t / 0.002) / 1.7
    return y.astype(np.float32)

def pad(dur, fade_in=1.4, fade_out=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for k, f in enumerate([130.81, 196.0, 329.63, 493.88, 587.33]):
        for ch, det in ((0, -0.0018), (1, 0.0018)):
            ff = f * (1 + det)
            v = np.sin(2 * np.pi * ff * t + k) + 0.18 * np.sin(4 * np.pi * ff * t)
            y[:, ch] += v * (0.55 if k < 2 else 0.35) * (1 + 0.12 * np.sin(2 * np.pi * (0.13 + 0.05 * k) * t))
    env = np.minimum(1, t / fade_in) * np.minimum(1, (dur - t) / fade_out)
    y *= env[:, None] / 6
    return y.astype(np.float32)

NOTES = [1046.5, 1174.66, 1318.51, 1567.98, 1760.0, 2093.0, 1760.0, 1567.98, 1760.0, 2093.0, 2349.32, 2637.02]

def build_audio():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vn", "-af",
                          "aresample=48000:resampler=soxr,highpass=f=85,afftdn=nr=8:nf=-48,"
                          "equalizer=f=250:t=q:w=1.1:g=-2,equalizer=f=3200:t=q:w=0.9:g=2,equalizer=f=9000:t=q:w=0.8:g=1,"
                          "deesser=i=0.45:m=0.5:f=0.5,acompressor=threshold=-24dB:ratio=2.6:attack=8:release=140:makeup=3dB:knee=4",
                          "-ac", "2", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2)
    i0 = SRC_START * SPF
    v = np.zeros((TOTAL * SPF, 2), np.float32)
    seg = a[i0: i0 + len(v)]
    v[: len(seg)] = seg
    fi = int(0.03 * SR); v[:fi] *= np.linspace(0, 1, fi)[:, None]
    vp = os.path.join(WORK, "v3_voice.wav"); write_wav(vp, v[: int(out_t(14.6) * SR)])
    g = 10 ** ((-16 - float(subprocess.run(["ffmpeg", "-hide_banner", "-i", vp, "-af", "ebur128", "-f", "null", "-"],
                capture_output=True, text=True).stderr.split("I:")[-1].split()[0])) / 20)
    v *= g
    sfx = np.zeros_like(v)
    def place(sig, t, db, pan=0.0):
        if sig.ndim == 1:
            sig = np.stack([sig * math.cos((pan + 1) * math.pi / 4) * 1.414, sig * math.sin((pan + 1) * math.pi / 4) * 1.414], 1)
        i = int(t * SR); j = min(len(sfx), i + len(sig))
        sfx[i:j] += sig[: j - i] * 10 ** (db / 20)
    for k, t in enumerate(CARD_T):
        place(plim(NOTES[k]), t + 0.01, -15, pan=(-0.35 if k % 2 else 0.35))
    p = pad(TOTAL / FPS - (T_REV0 - 0.6))
    place(p, T_REV0 - 0.6, -15)
    for k, f0 in enumerate([1046.5, 1318.51, 1567.98, 2093.0]):
        place(plim(f0, 1.6), T_END + 0.35 + k * 0.09, -19, pan=-0.3 + 0.2 * k)
    mix = v + sfx
    tail = int(0.6 * SR); mix[-tail:] *= np.linspace(1, 0, tail)[:, None]
    mx = os.path.join(WORK, "v3_mix.wav"); write_wav(mx, mix)
    fin = os.path.join(WORK, "v3_audio.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mx, "-af",
                    loudnorm_args(mx, -14, -1.0) + ",alimiter=limit=0.89:attack=3:release=50:level=false,aresample=48000",
                    "-ar", "48000", fin], check=True)
    return fin

# ------------------------------------------------------------------ main
def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf",
                          "scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int,format=rgb24",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    size = W * H * 3; i = 0; last = None
    while True:
        b = p.stdout.read(size)
        if len(b) < size:
            break
        last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if i >= SRC_START:
            yield i - SRC_START, last
        i += 1
    p.wait()
    j = i - SRC_START
    while j < TOTAL:                     # segura o último frame (fica desfocado sob a cartela)
        yield j, last
        j += 1

GRADE = ("huesaturation=saturation=0.12:colors=g+c:strength=1,colorbalance=rs=-0.01:bs=0.015,"
         "curves=master='0/0.01 0.25/0.24 0.5/0.5 0.75/0.765 1/0.995'")

def main():
    ass = os.path.join(WORK, "caps3.ass"); build_ass(ass)
    sub = ass.replace(":", "\\:")
    if PREVIEW is not None:
        pdir = os.path.join(WORK, "prev3"); os.makedirs(pdir, exist_ok=True)
        for f in os.listdir(pdir):
            os.remove(os.path.join(pdir, f))
        want = set(PREVIEW)
        for j, fr in frames():
            if j in want:
                img = render(fr, j)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-",
                                "-frames:v", "1", "-vf", f"setpts={j}/{FPS}/TB,{GRADE},format=rgb24,subtitles='{sub}':fontsdir={FONTDIR}",
                                os.path.join(pdir, f"f{j:04d}.jpg")], input=img.tobytes(), check=True)
            if j >= max(want):
                break
        print("preview ok", TOTAL / FPS)
        return
    audio = build_audio()
    vf = (f"{GRADE},format=rgb24,subtitles='{sub}':fontsdir={FONTDIR},"
          "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-vf", vf,
                            "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "12M", "-bufsize", "24M",
                            "-profile:v", "high", "-level", "4.2", "-g", "50",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT],
                           stdin=subprocess.PIPE)
    n = 0
    for j, fr in frames():
        if j >= TOTAL:
            break
        enc.stdin.write(render(fr, j).tobytes()); n += 1
    enc.stdin.close(); enc.wait()
    print("done", OUT, n, "frames", n / FPS, "s")

if __name__ == "__main__":
    main()
