"""Edição do vídeo 01.mov -> versão final vertical com cortes, zooms, transição, legendas e SFX.

Uso: python edit.py <src.mov> <workdir> <out.mp4> [--frames 10,50,120]  (--frames = só prévias JPG)
"""
import json, math, subprocess, sys, os
import numpy as np, cv2

SRC, WORK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
PREVIEW = None
if "--frames" in sys.argv:
    PREVIEW = [int(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]
FPS, W, H, SR = 25, 1080, 1920, 48000

# ---------------------------------------------------------------- EDL (frames da fonte, [in, out))
# zoom z0->z1 (push lento), anchor = ponto que fica fixo na tela durante o zoom
SEGS = [
    dict(a=8,   b=102, z0=1.00, z1=1.05, shot="close"),   # "Eu sei que você tá cansado ... pré-black os"
    dict(a=108, b=153, z0=1.15, z1=1.19, shot="close"),   # "preços são imperdíveis"   (punch-in)
    dict(a=161, b=216, z0=1.03, z1=1.08, shot="close"),   # "Então, ao invés de falar, eu vou te provar"
    dict(a=224, b=293, z0=1.10, z1=1.15, shot="wide"),    # "Então pra não ficar só de conversa de vendedor"
    dict(a=300, b=378, z0=1.26, z1=1.32, shot="wide"),    # "eu vou deixar quem mais entende do assunto falar"
]
o = 0
for s in SEGS:
    s["o"] = o; s["n"] = s["b"] - s["a"]; o += s["n"]
TOTAL = o
CUT_T = SEGS[3]["o"] / FPS          # transição close -> wide (saída, segundos)

def src_to_out(t):
    """tempo na fonte (s) -> tempo na saída (s). Se cair num trecho removido, vai pro início do próximo."""
    for s in SEGS:
        a, b = s["a"] / FPS, s["b"] / FPS
        if t < a:
            return s["o"] / FPS
        if t < b:
            return s["o"] / FPS + (t - a)
    return TOTAL / FPS

# ---------------------------------------------------------------- âncoras (rosto)
faces = json.load(open(os.path.join(WORK, "faces.json")))
def anchor_for(seg):
    pts = []
    for f, cx, cy, w in faces:
        if not (seg["a"] <= f < seg["b"]):
            continue
        if seg["shot"] == "close" and 330 <= w <= 650 and cy < 1100:
            pts.append((cx, cy))
        if seg["shot"] == "wide" and 150 <= w <= 420 and cy < 1000:
            pts.append((cx, cy))
    cx, cy = np.median(np.array(pts), axis=0)
    if seg["shot"] == "wide":           # puxa a âncora pro corpo pra não cortar as mãos
        cx, cy = cx + 110, cy + 100
    return float(cx), float(cy)
for s in SEGS:
    s["anchor"] = anchor_for(s)

# ---------------------------------------------------------------- palavras / momentos-chave
words = [w for seg in json.load(open(os.path.join(WORK, "transcript_large.json"))) for w in seg["words"]]
# ajustes finos de início pela energia do áudio (whisper erra perto de pausas)
FIX = {13: 3.98, 17: 6.46, 26: 8.98, 35: 12.04}
for i, t in FIX.items():
    words[i]["s"] = t
T_IMPERD = src_to_out(words[16]["s"])
T_PROVAR = src_to_out(words[25]["s"])
T_PREBLK = src_to_out(words[11]["s"])

# pulsos de zoom (tempo, amplitude) e tremida
PULSES = [(T_PREBLK, 0.035), (T_IMPERD, 0.07), (T_PROVAR, 0.06)]
SHAKES = [(T_IMPERD, 9.0), (T_PROVAR, 6.0)]
TR_OUT, TR_IN, TR_AMP = 0.16, 0.22, 0.38   # zoom-through

def seg_at(j):
    for k, s in enumerate(SEGS):
        if s["o"] <= j < s["o"] + s["n"]:
            return k, s
    return len(SEGS) - 1, SEGS[-1]

def zoom_at(t, k, s):
    u = min(max((t - s["o"] / FPS) / (s["n"] / FPS), 0), 1)
    z = s["z0"] + (s["z1"] - s["z0"]) * u
    for tp, amp in PULSES:
        d = t - tp
        if d >= -0.08:
            z *= 1 + amp * (min(1, (d + 0.08) / 0.08) if d < 0 else math.exp(-d / 0.20))
    if k == 2:                                   # acelera pra dentro no fim do close
        d = t - (CUT_T - TR_OUT)
        if d > 0:
            z *= 1 + TR_AMP * (d / TR_OUT) ** 2
    if k == 3:                                   # chega desacelerando no plano aberto
        d = t - CUT_T
        if d < TR_IN:
            z *= 1 + TR_AMP * (1 - max(d, 0) / TR_IN) ** 2
    return z

def shake_at(t):
    dx = dy = 0.0
    for tp, amp in SHAKES:
        d = t - tp
        if 0 <= d < 0.45:
            e = amp * math.exp(-d / 0.12)
            dx += e * math.sin(2 * math.pi * 19 * d)
            dy += e * math.cos(2 * math.pi * 23 * d + 0.7)
    return dx, dy

def flash_at(t):
    d = t - CUT_T
    if -0.045 <= d < 0.16:
        return 0.42 * math.exp(-max(d, 0) / 0.05)
    return 0.0

# ---------------------------------------------------------------- acabamento (nitidez + vinheta)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2 * 0.80) / math.sqrt(1.8)
VIGN = (1 - 0.30 * np.clip(r, 0, 1) ** 2.4)[..., None].astype(np.float32)

def finish(img):
    f = img.astype(np.float32)
    blur = cv2.GaussianBlur(f, (0, 0), 1.3)
    f = f + 0.45 * (f - blur)
    f *= VIGN
    return np.clip(f, 0, 255)

def render(frame, t, k, s):
    ax, ay = s["anchor"]
    # motion blur: amostra o movimento dentro do frame quando o zoom muda rápido
    zs = [zoom_at(t + dt, k, s) for dt in (-0.5 / FPS, 0, 0.5 / FPS)]
    speed = abs(zs[2] - zs[0])
    n = 1 if speed < 0.004 else (5 if speed < 0.03 else 9)
    offs = [0.0] if n == 1 else list(np.linspace(-0.5 / FPS, 0.5 / FPS, n))
    acc = None
    for dt in offs:
        z = zoom_at(t + dt, k, s)
        dx, dy = shake_at(t + dt)
        M = np.array([[z, 0, ax * (1 - z) + dx], [0, z, ay * (1 - z) + dy]], np.float32)
        w = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        acc = w.astype(np.float32) if acc is None else acc + w
    img = finish(acc / len(offs))
    fl = flash_at(t)
    if fl > 0:
        img = img * (1 - fl) + 255 * fl
    return np.clip(img + 0.5, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- legendas (ASS)
YEL, WHT = "&H0AD6FF&", "&HFFFFFF&"
CHUNKS = [  # (texto com *palavra* destacada, índices de palavras, grande?)
    ("EU SEI QUE", [0, 1, 2], False),
    ("VOCÊ TÁ", [3, 4], False),
    ("*CANSADO*", [5], True),
    ("DE OUVIR QUE", [6, 7, 8], False),
    ("APÓS A", [9, 10], False),
    ("*PRÉ-BLACK*", [11, 12], True),
    ("OS *PREÇOS*", [13, 14], False),
    ("SÃO", [15], False),
    ("*IMPERDÍVEIS*", [16], True),
    ("ENTÃO", [17], False),
    ("AO INVÉS", [18, 19], False),
    ("DE FALAR", [20, 21], False),
    ("EU VOU TE", [22, 23, 24], False),
    ("*PROVAR*", [25], True),
    ("ENTÃO PRA", [26, 27], False),
    ("NÃO FICAR SÓ", [28, 29, 30], False),
    ("DE CONVERSA", [31, 32], False),
    ("DE *VENDEDOR*", [33, 34], False),
    ("EU VOU DEIXAR", [35, 36, 37], False),
    ("QUEM MAIS", [38, 39], False),
    ("*ENTENDE*", [40], True),
    ("DO ASSUNTO", [41, 42], False),
    ("*FALAR*", [43], True),
]

def ass_time(t):
    cs = int(round(t * 100)); h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s_, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s_:02d}.{cs:02d}"

def build_ass(path):
    starts = []
    for i, (_, idx, _) in enumerate(CHUNKS):
        t = src_to_out(words[idx[0]]["s"]) - 0.04
        starts.append(max(0.0, t) if i else 0.0)
    lines = []
    for i, (txt, idx, big) in enumerate(CHUNKS):
        t0 = starts[i]
        t1 = starts[i + 1] if i + 1 < len(CHUNKS) else TOTAL / FPS
        if i == 13:
            t1 = max(t1, CUT_T)
        if i == 14:
            t0 = max(t0, CUT_T)               # primeira legenda do plano aberto entra no corte
        x = 570 if i < 14 else 540
        y = 1265
        body = ""
        for part_i, part in enumerate(txt.split("*")):
            if part:
                body += ("{\\c" + YEL + "}" if part_i % 2 else "{\\c" + WHT + "}") + part
        if big:
            anim = "\\fscx50\\fscy50\\frz-4\\t(0,90,\\fscx114\\fscy114\\frz-2)\\t(90,170,\\fscx100\\fscy100)"
            style = "Big"
        else:
            anim = "\\fscx78\\fscy78\\t(0,70,\\fscx105\\fscy105)\\t(70,130,\\fscx100\\fscy100)"
            style = "Cap"
        lines.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(t1)},{style},,0,0,0,,{{\\an5\\pos({x},{y}){anim}}}{body}")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: None

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,98,&H00FFFFFF,&H00FFFFFF,&H00000000,&H70000000,0,0,0,0,100,100,0,0,1,8,4,5,40,40,40,1
Style: Big,Inter Black,128,&H000AD6FF,&H00FFFFFF,&H00000000,&H70000000,0,0,0,0,100,100,0,0,1,10,5,5,40,40,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open(path, "w").write(head + "\n".join(lines) + "\n")

# ---------------------------------------------------------------- áudio
def decode_audio():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vn", "-af", "aresample=48000:resampler=soxr",
                          "-ac", "2", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def cut_voice(a):
    out = []
    fade = int(0.006 * SR)
    ramp = np.sin(np.linspace(0, np.pi / 2, fade)) ** 2
    for s in SEGS:
        i0 = round(s["a"] / FPS * SR); i1 = i0 + round(s["n"] / FPS * SR)
        x = a[i0:i1].copy()
        x[:fade] *= ramp[:, None]; x[-fade:] *= ramp[::-1, None]
        out.append(x)
    v = np.concatenate(out)
    tail = int(0.12 * SR)                        # fade final curtinho
    v[-tail:] *= np.linspace(1, 0, tail)[:, None]
    return v

def whoosh(dur=0.55, peak=0.40):
    rng = np.random.default_rng(7)
    n = int(dur * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    # filtro passa-banda com centro varrendo 300 Hz -> 3.2 kHz -> 900 Hz (state-variable)
    pk = peak / dur
    x = t / dur
    fc = np.where(x < pk, 300 * (3200 / 300) ** (x / pk), 3200 * (900 / 3200) ** ((x - pk) / (1 - pk)))
    q = 1.6
    y = np.zeros(n, np.float32); low = band = 0.0
    f = 2 * np.sin(np.pi * fc / SR)
    for i in range(n):
        high = noise[i] - low - band / q
        band += f[i] * high; low += f[i] * band
        y[i] = band
    env = np.where(x < pk, (x / pk) ** 2.2, np.exp(-(x - pk) / (1 - pk) * 5.5))
    y = y * env; y /= np.abs(y).max()
    pan = np.clip(x / 1.0, 0, 1)                 # esquerda -> direita
    return np.stack([y * np.cos(pan * np.pi / 2), y * np.sin(pan * np.pi / 2)], 1) * 1.25, peak

def impact(dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR
    freq = 42 + 58 * np.exp(-t / 0.07)
    ph = 2 * np.pi * np.cumsum(freq) / SR
    sub = np.sin(ph) * np.exp(-t / 0.16)
    rng = np.random.default_rng(3)
    click = rng.standard_normal(n) * np.exp(-t / 0.006)
    click = np.convolve(click, np.ones(12) / 12, mode="same")
    y = sub * 0.9 + click * 0.35
    y = np.tanh(y * 1.4) / np.tanh(1.4)
    return np.stack([y, y], 1).astype(np.float32)

def build_sfx(n):
    sfx = np.zeros((n, 2), np.float32)
    def place(sig, t, gain):
        i = int(t * SR)
        j = min(n, i + len(sig))
        if i < 0:
            sig, i = sig[-i:], 0
        sfx[i:j] += sig[: j - i] * gain
    w, pk = whoosh()
    place(w, CUT_T - pk * 0.55, 10 ** (-17 / 20))     # pico do whoosh exatamente no corte
    imp = impact()
    place(imp, T_IMPERD, 10 ** (-15 / 20))
    place(imp, T_PROVAR, 10 ** (-18 / 20))
    return sfx

def loudnorm_args(path, target, tp):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af",
                        f"loudnorm=I={target}:TP={tp}:LRA=9:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"): r.rindex("}") + 1])
    return (f"loudnorm=I={target}:TP={tp}:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
            f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

def write_wav(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", path],
                   input=np.ascontiguousarray(x, np.float32).tobytes(), check=True)

def read_wav(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def build_audio():
    v = cut_voice(decode_audio())
    vc = os.path.join(WORK, "voice_cut.wav"); write_wav(vc, v)
    chain = ("highpass=f=85,afftdn=nr=8:nf=-48,"
             "equalizer=f=250:t=q:w=1.1:g=-2.5,equalizer=f=3200:t=q:w=0.9:g=2.5,equalizer=f=9000:t=q:w=0.8:g=1.0,deesser=i=0.5:m=0.5:f=0.5,"
             "acompressor=threshold=-24dB:ratio=3:attack=6:release=120:makeup=3dB:knee=4")
    vp = os.path.join(WORK, "voice_proc.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vc, "-af", chain, vp], check=True)
    vn = os.path.join(WORK, "voice_norm.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vp, "-af", loudnorm_args(vp, -15, -2.0) + ",aresample=48000", vn], check=True)
    voice = read_wav(vn)[: len(v)]
    mix = voice + build_sfx(len(voice))
    mx = os.path.join(WORK, "mix.wav"); write_wav(mx, mix)
    fin = os.path.join(WORK, "audio_final.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mx, "-af",
                    loudnorm_args(mx, -14, -1.0) + ",alimiter=limit=0.89:attack=3:release=50:level=false,aresample=48000",
                    "-ar", "48000", fin], check=True)
    return fin

# ---------------------------------------------------------------- vídeo
def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf",
                          "scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int,format=rgb24",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    size = W * H * 3
    i = 0
    while True:
        b = p.stdout.read(size)
        if len(b) < size:
            break
        yield i, np.frombuffer(b, np.uint8).reshape(H, W, 3)
        i += 1

def out_jobs():
    for j in range(TOTAL):
        k, s = seg_at(j)
        yield j, k, s, s["a"] + (j - s["o"])

GRADE_RGB = ("huesaturation=saturation=0.14:colors=g+c:strength=1,colorbalance=rs=-0.012:bs=0.018,"
             "curves=master='0/0.01 0.25/0.236 0.5/0.5 0.75/0.768 1/0.995'")

def main():
    ass = os.path.join(WORK, "caps.ass"); build_ass(ass)
    jobs = list(out_jobs())
    need = {}
    for j, k, s, f in jobs:
        if PREVIEW is None or j in PREVIEW:
            need.setdefault(f, []).append((j, k, s))
    if PREVIEW is not None:
        pdir = os.path.join(WORK, "prev"); os.makedirs(pdir, exist_ok=True)
        raw_path = os.path.join(pdir, "raw.rgb")
        with open(raw_path, "wb") as fh:
            order = []
            for i, fr in frames():
                for j, k, s in need.get(i, []):
                    fh.write(render(fr, j / FPS, k, s).tobytes()); order.append(j)
        n = len(order)
        sub = ass.replace("\\", "/").replace(":", "\\:")
        # mesmos filtros do render final, mas com timestamps dos frames escolhidos
        for idx, j in enumerate(order):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-ss", str(idx / FPS), "-r", str(FPS), "-i", raw_path, "-frames:v", "1",
                            "-vf", f"setpts=PTS-STARTPTS+{j}/{FPS}/TB,{GRADE_RGB},format=rgb24,subtitles='{sub}':fontsdir=/usr/share/fonts/opentype/inter,setpts=PTS-STARTPTS",
                            os.path.join(pdir, f"f{j:03d}.jpg")], check=True)
        print("preview", order)
        return
    audio = build_audio()
    sub = ass.replace("\\", "/").replace(":", "\\:")
    vf = (f"{GRADE_RGB},format=rgb24,subtitles='{sub}':fontsdir=/usr/share/fonts/opentype/inter,"
          "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-vf", vf,
                            "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-profile:v", "high", "-level", "4.2",
                            "-g", "50", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-color_range", "tv", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    for i, fr in frames():
        for j, k, s in need.get(i, []):
            enc.stdin.write(render(fr, j / FPS, k, s).tobytes())
    enc.stdin.close(); enc.wait()
    print("done", OUT, "frames", TOTAL, "dur", TOTAL / FPS)

if __name__ == "__main__":
    main()
