"""Síntese de trilha e efeitos sonoros em código (sem licença de terceiros: tudo é gerado aqui).

Tudo em float32, estéreo (n, 2), 48 kHz. Funções principais:
  Trilha:  kick, clap, hat, snare, bass_note, pluck, pad_chord, sub_thump, riser, reverse_swell, reverb
  Efeitos: whoosh, impact, boom, ding, pop, shimmer, swish, cash
  Mixagem: Track (place com ganho em dB e pan), sidechain, db, to_stereo
"""
import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi, fftconvolve

SR = 48000
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name):
    """'A4' -> 440.0 ; 'F#3' -> 185.0"""
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTE[n] + 12 * (o + 1) - 69) / 12)


def db(x):
    return 10 ** (x / 20)


def to_stereo(y, pan=0.0):
    """pan -1 (esq) .. 1 (dir), lei de potência constante."""
    a = (pan + 1) * np.pi / 4
    return np.stack([y * np.cos(a), y * np.sin(a)], 1).astype(np.float32) * np.sqrt(2)


def _t(dur):
    return np.arange(int(dur * SR)) / SR


def lp(x, fc, order=2):
    return sosfilt(butter(order, min(fc, SR * 0.45), "low", fs=SR, output="sos"), x, axis=0)


def hp(x, fc, order=2):
    return sosfilt(butter(order, fc, "high", fs=SR, output="sos"), x, axis=0)


def bp(x, f1, f2, order=2):
    return sosfilt(butter(order, [f1, min(f2, SR * 0.45)], "band", fs=SR, output="sos"), x, axis=0)


def sweep_filter(x, fc_curve, kind="low", block=256, q_order=2):
    """filtro com frequência de corte variável (processado em blocos, estado preservado)."""
    x = np.asarray(x, np.float64)
    mono = x.ndim == 1
    if mono:
        x = x[:, None]
    y = np.zeros_like(x)
    zi = None
    for i in range(0, len(x), block):
        fc = float(np.clip(fc_curve[min(i, len(fc_curve) - 1)], 30, SR * 0.45))
        if kind == "band":
            sos = butter(q_order, [fc / 1.35, min(fc * 1.35, SR * 0.45)], "band", fs=SR, output="sos")
        else:
            sos = butter(q_order, fc, kind, fs=SR, output="sos")
        if zi is None:
            zi = np.repeat(sosfilt_zi(sos)[:, :, None], x.shape[1], 2) * x[0]
        y[i:i + block], zi = sosfilt(sos, x[i:i + block], axis=0, zi=zi)
    return (y[:, 0] if mono else y).astype(np.float32)


def saw(freq, n, phase=0.0):
    """dente de serra com polyBLEP (sem aliasing audível). freq escalar ou array."""
    dt = np.broadcast_to(np.asarray(freq, np.float64) / SR, (n,))
    ph = (phase + np.cumsum(dt)) % 1.0
    y = 2 * ph - 1
    m = ph < dt
    u = ph[m] / dt[m]; y[m] -= u + u - u * u - 1
    m = ph > 1 - dt
    u = (ph[m] - 1) / dt[m]; y[m] -= u * u + u + u + 1
    return y


# ---------------------------------------------------------------- bateria
def kick(dur=0.42, f0=155, f1=46, decay=0.30, click=0.25, drive=1.6):
    t = _t(dur)
    f = f1 + (f0 - f1) * np.exp(-t / 0.035)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / decay)
    rng = np.random.default_rng(1)
    c = hp(rng.standard_normal(len(t)), 2500) * np.exp(-t / 0.004) * click
    y = np.tanh((y + c) * drive) / np.tanh(drive)
    y *= np.minimum(1, (dur - t) / 0.02)
    return to_stereo(y.astype(np.float32))


def clap(seed=2, dur=0.35):
    rng = np.random.default_rng(seed); t = _t(dur)
    n = rng.standard_normal(len(t))
    env = np.zeros(len(t))
    for k, off in enumerate([0, 0.011, 0.022]):
        tt = t - off; env += np.where(tt >= 0, np.exp(-np.maximum(tt, 0) / 0.006), 0) * (0.8 if k < 2 else 1)
    tt = t - 0.03; env += np.where(tt >= 0, 0.7 * np.exp(-np.maximum(tt, 0) / 0.11), 0)
    y = bp(n * env, 900, 3200)
    y /= np.abs(y).max() + 1e-9
    l = y; r = np.roll(y, int(0.0007 * SR))
    return np.stack([l, r], 1).astype(np.float32)


def hat(seed=3, dur=0.06, open_=False):
    rng = np.random.default_rng(seed); t = _t(0.35 if open_ else dur)
    y = hp(rng.standard_normal(len(t)), 7000, 4) * np.exp(-t / (0.12 if open_ else 0.018))
    y /= np.abs(y).max() + 1e-9
    return to_stereo(y.astype(np.float32))


def snare(seed=5, dur=0.25):
    rng = np.random.default_rng(seed); t = _t(dur)
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05)
    nz = bp(rng.standard_normal(len(t)), 1500, 9000) * np.exp(-t / 0.07)
    y = 0.6 * body + nz
    y /= np.abs(y).max() + 1e-9
    return to_stereo(y.astype(np.float32))


def sub_thump(f=58, dur=0.22):
    """batida grave tipo coração."""
    t = _t(dur)
    y = np.sin(2 * np.pi * (f + 25 * np.exp(-t / 0.02)) * t) * np.exp(-t / 0.07) * np.minimum(1, t / 0.004)
    rng = np.random.default_rng(int(f))
    knock = bp(rng.standard_normal(len(t)), 120, 420) * np.exp(-t / 0.018) * 0.5    # audível em celular
    return to_stereo((np.tanh(2.2 * y) / np.tanh(2.2) + knock).astype(np.float32))


# ---------------------------------------------------------------- tonais
def bass_note(f, dur=0.24, decay=0.16):
    t = _t(dur)
    y = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)
    env = np.minimum(1, t / 0.006) * np.exp(-t / decay) * np.minimum(1, (dur - t) / 0.015)
    y = np.tanh(1.5 * y * env) / np.tanh(1.5)
    return to_stereo(y.astype(np.float32))


def pluck(f, dur=0.55, bright=1.0, detune=0.08, pan=0.0):
    """pluck aditivo: harmônicos agudos decaem mais rápido (som de 'pluck' de pop eletrônico)."""
    t = _t(dur)
    y = np.zeros(len(t))
    for d, w in [(-detune, 0.5), (detune, 0.5)]:
        ff = f * 2 ** (d / 12)
        kmax = int(min(40, 11000 / ff))
        for k in range(1, kmax + 1):
            tau = 0.32 * bright / (1 + 0.55 * (k - 1))
            y += w * np.sin(2 * np.pi * k * ff * t + k) / k * np.exp(-t / tau)
    y *= np.minimum(1, t / 0.003) * np.minimum(1, (dur - t) / 0.03)
    return to_stereo((y / 1.6).astype(np.float32), pan)


def pad_chord(freqs, dur, cutoff=1400, attack=0.6, release=0.8, detune=0.11, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    L = np.zeros(n); R = np.zeros(n)
    for f in freqs:
        for d in (-detune, 0, detune):
            y = saw(f * 2 ** (d / 12), n, rng.random())
            p = rng.uniform(-0.7, 0.7)
            L += y * np.cos((p + 1) * np.pi / 4); R += y * np.sin((p + 1) * np.pi / 4)
    out = np.stack([L, R], 1) / (len(freqs) * 3) * 1.6
    if np.ndim(cutoff) == 0:
        out = lp(out, cutoff, 2)
    else:
        out = sweep_filter(out, cutoff, "low")
    env = np.minimum(1, t / attack) * np.minimum(1, np.maximum(0, dur - t) / release)
    return (out * env[:, None]).astype(np.float32)


# ---------------------------------------------------------------- efeitos
def whoosh(dur=0.5, peak=0.45, seed=7, f_lo=300, f_hi=3400, f_end=900, pan_from=-0.6, pan_to=0.6):
    """ruído com passa-faixa varrendo. Retorna (sinal, instante do pico em s)."""
    rng = np.random.default_rng(seed); n = int(dur * SR); x = np.arange(n) / n
    fc = np.where(x < peak, f_lo * (f_hi / f_lo) ** (x / peak), f_hi * (f_end / f_hi) ** ((x - peak) / (1 - peak)))
    y = sweep_filter(rng.standard_normal(n), fc, "band", block=128)
    env = np.where(x < peak, (x / peak) ** 2.2, np.exp(-(x - peak) / (1 - peak) * 5.5))
    y = y * env; y /= np.abs(y).max() + 1e-9
    pan = pan_from + (pan_to - pan_from) * x
    a = (pan + 1) * np.pi / 4
    return np.stack([y * np.cos(a), y * np.sin(a)], 1).astype(np.float32) * 1.2, peak * dur


def swish(seed=11, dur=0.22):
    """whoosh curto e leve, para cortes secos."""
    return whoosh(dur, 0.5, seed, 900, 5200, 2500, -0.3, 0.3)


def impact(dur=0.9, f_hi=105, f_lo=40, body=0.22):
    t = _t(dur)
    freq = f_lo + (f_hi - f_lo) * np.exp(-t / 0.07)
    sub = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t / body)
    rng = np.random.default_rng(3)
    click = lp(rng.standard_normal(len(t)), 4000) * np.exp(-t / 0.008)
    y = np.tanh((sub * 0.95 + click * 0.4) * 1.5) / np.tanh(1.5)
    return to_stereo(y.astype(np.float32))


def boom(dur=1.6):
    """grave cinematográfico com cauda (para palavra-chave)."""
    t = _t(dur)
    f = 38 + 30 * np.exp(-t / 0.15)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.55) * np.minimum(1, t / 0.006)
    rng = np.random.default_rng(9)
    tail = lp(rng.standard_normal(len(t)), 300) * np.exp(-t / 0.4) * 0.25
    y = np.tanh(1.4 * (y + tail))
    return to_stereo(y.astype(np.float32))


def ding(f=1568, dur=0.7):
    t = _t(dur)
    y = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.16) + 0.45 * np.sin(2 * np.pi * f * 1.5 * t) * np.exp(-t / 0.09)
         + 0.22 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / 0.06) + 0.12 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.03))
    y *= np.minimum(1, t / 0.002) / 1.7
    return to_stereo(y.astype(np.float32))


def pop(f0=480, f1=1300, dur=0.08):
    t = _t(dur)
    f = f0 + (f1 - f0) * (t / dur)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.022) * np.minimum(1, t / 0.0015)
    return to_stereo(y.astype(np.float32))


def shimmer(base=1760, dur=1.4, n=7, step=0.045, seed=4):
    """brilho: arpejo pentatônico agudo ascendente."""
    penta = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21]
    out = np.zeros((int(dur * SR), 2), np.float32)
    rng = np.random.default_rng(seed)
    for k in range(n):
        f = base * 2 ** (penta[k % len(penta)] / 12)
        s = ding(f, dur - k * step) * (0.85 ** k)
        s = s * np.array([np.cos((rng.uniform(-0.8, 0.8) + 1) * np.pi / 4), np.sin((rng.uniform(-0.8, 0.8) + 1) * np.pi / 4)]) * 1.4
        i = int(k * step * SR); out[i:i + len(s)] += s[: len(out) - i]
    return out


def cash(dur=0.9):
    """'plim-plim' de caixa registradora (dois sinos + chocalho curto de moedas)."""
    out = np.zeros((int(dur * SR), 2), np.float32)
    for k, (f, t0, g) in enumerate([(2637, 0.0, 1.0), (3520, 0.085, 0.9)]):
        s = ding(f, dur - t0) * g
        i = int(t0 * SR); out[i:i + len(s)] += s[: len(out) - i]
    rng = np.random.default_rng(21); t = _t(0.18)
    jing = hp(rng.standard_normal(len(t)), 6000) * (np.sin(2 * np.pi * 38 * t) ** 2) * np.exp(-t / 0.06)
    out[: len(t)] += to_stereo(0.35 * jing.astype(np.float32))
    return out


def riser(dur=1.6, f_lo=250, f_hi=6000, seed=8, tone=True):
    rng = np.random.default_rng(seed); n = int(dur * SR); x = np.arange(n) / n
    fc = f_lo * (f_hi / f_lo) ** (x ** 1.5)
    y = sweep_filter(rng.standard_normal(n), fc, "band", block=128)
    y /= np.abs(y).max() + 1e-9
    if tone:
        f = 110 * 2 ** (x * 2.0)
        y = y + 0.25 * saw(f, n) * 0.6
    env = x ** 2.2
    y = y * env * np.minimum(1, (1 - x) * n / (0.004 * SR))
    st = np.stack([y, np.roll(y, 37)], 1)
    return (st / (np.abs(st).max() + 1e-9)).astype(np.float32)


def reverb(x, decay=1.6, mix=0.25, predelay=0.02, lowcut=250, highcut=7000, seed=12):
    """reverb por convolução com ruído decaindo (estéreo descorrelacionado)."""
    rng = np.random.default_rng(seed)
    n = int(decay * 1.3 * SR); t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-t * 6.9 / decay)[:, None]
    ir = bp(ir, lowcut, highcut)
    ir[: int(predelay * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(0, keepdims=True))
    wet = np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], 1)
    return ((1 - mix) * x + mix * wet * 1.0).astype(np.float32)


def reverse_swell(dur=1.0, seed=13):
    """'sucção' antes do drop: cauda de reverb de um impacto, invertida."""
    imp = impact(0.25) * 0.6
    rng = np.random.default_rng(seed); t = _t(0.25)
    cr = to_stereo(hp(rng.standard_normal(len(t)), 3000) * np.exp(-t / 0.08)).astype(np.float32)
    x = np.zeros((int(dur * SR), 2), np.float32)
    x[: len(imp)] += imp + 0.5 * cr
    w = reverb(x, decay=dur * 0.9, mix=1.0, predelay=0.0, lowcut=200, highcut=9000)
    w = w[::-1].copy()
    return (w / (np.abs(w).max() + 1e-9)).astype(np.float32)


def crash(dur=2.2, seed=14):
    rng = np.random.default_rng(seed); t = _t(dur)
    y = hp(rng.standard_normal((len(t), 2)), 4500, 2) * np.exp(-t / 0.55)[:, None]
    ring = sum(np.sin(2 * np.pi * f * t + p) for f, p in [(3150, 0), (4720, 1), (6210, 2), (7830, 3)]) * np.exp(-t / 0.4) * 0.05
    y = y + ring[:, None]
    return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


# ---------------------------------------------------------------- mixagem
class Track:
    def __init__(self, dur):
        self.x = np.zeros((int(np.ceil(dur * SR)), 2), np.float32)

    def place(self, sig, t, gain_db=0.0, pan=None):
        if pan is not None:
            a = (pan + 1) * np.pi / 4
            sig = sig * np.array([np.cos(a), np.sin(a)], np.float32) * np.sqrt(2)
        i = int(round(t * SR)); g = db(gain_db)
        if i < 0:
            sig, i = sig[-i:], 0
        j = min(len(self.x), i + len(sig))
        if j > i:
            self.x[i:j] += sig[: j - i] * g
        return self


def envelope(x, attack=0.005, release=0.12):
    """envoltória de amplitude (seguidor de pico) de um sinal estéreo."""
    m = np.abs(x).max(1)
    hop = 48
    blocks = m[: len(m) // hop * hop].reshape(-1, hop).max(1)
    a = np.exp(-1 / (attack * SR / hop)); r = np.exp(-1 / (release * SR / hop))
    out = np.zeros_like(blocks); e = 0.0
    for i, v in enumerate(blocks):
        e = a * e + (1 - a) * v if v > e else r * e + (1 - r) * v
        out[i] = e
    env = np.repeat(out, hop)
    return np.concatenate([env, np.full(len(m) - len(env), env[-1] if len(env) else 0)])


def duck(music, key, depth_db=-10.0, thresh=0.02, attack=0.03, release=0.35):
    """abaixa 'music' quando 'key' (voz) está presente. Retorna a música processada e a curva de ganho."""
    e = envelope(key, attack, release)
    amt = np.clip((20 * np.log10(e + 1e-9) - 20 * np.log10(thresh)) / 12, 0, 1)
    from scipy.ndimage import gaussian_filter1d
    amt = gaussian_filter1d(amt, 0.02 * SR)
    g = db(depth_db * amt)
    return (music * g[:, None]).astype(np.float32), g


def pump(n, beat_times, depth=0.45, rel=0.22):
    """ganho tipo sidechain do bumbo (respiração da música)."""
    g = np.ones(n, np.float32)
    L = int(rel * 1.6 * SR); t = np.arange(L) / SR
    shape = 1 - depth * np.exp(-t / (rel / 2.2)) * np.minimum(1, t / 0.004 + 0.6)
    for bt in beat_times:
        i = int(bt * SR)
        if 0 <= i < n:
            j = min(n, i + L); g[i:j] = np.minimum(g[i:j], shape[: j - i])
    return g
