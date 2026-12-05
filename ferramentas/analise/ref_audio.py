"""Análise de áudio de um vídeo de referência.
Uso: python ref_audio.py <video> <words.json> <shots.json> <saida.json>
Mede: loudness (LUFS/LRA/true peak), equilíbrio voz x trilha, bandas de frequência da voz,
largura estéreo, andamento (BPM) e alinhamento de cortes com batidas e transientes (SFX).
"""
import json, re, subprocess, sys
import numpy as np, librosa

src, words_p, shots_p, out = sys.argv[1:5]
SR = 44100
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                     capture_output=True, check=True).stdout
st = np.frombuffer(raw, np.float32).reshape(-1, 2)
mono = st.mean(1); dur = len(mono) / SR
R = {"dur": round(dur, 2)}

# EBU R128
e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-af", "ebur128=peak=true", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
summ = e[e.rfind("Summary:"):]
for k, pat in [("lufs_I", r"I:\s+(-?[\d.]+) LUFS"), ("LRA", r"LRA:\s+([\d.]+) LU"), ("true_peak_dBTP", r"Peak:\s+(-?[\d.]+) dBFS")]:
    m = re.search(pat, summ); R[k] = float(m.group(1)) if m else None
# loudness de curto prazo (3s) ao longo do vídeo
sl = [float(x) for x in re.findall(r"S:\s*(-?[\d.]+)", e)]
R["short_term_p10_p90"] = [round(float(np.percentile(sl, 10)), 1), round(float(np.percentile(sl, 90)), 1)] if sl else None

# máscara de fala a partir das palavras do whisper
W = [w for s in json.load(open(words_p)) for w in s["words"]]
speech = np.zeros(len(mono), bool)
for w in W:
    a, b = int(max(0, w["s"] - 0.02) * SR), int(min(dur, w["e"] + 0.02) * SR); speech[a:b] = True
def rms_db(x):
    return float(20 * np.log10(np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1e-9))
# lacunas entre palavras (>=0.18 s) dentro de trechos falados = onde só sobra trilha/ambiente
gaps = []
for w1, w2 in zip(W[:-1], W[1:]):
    if w2["s"] - w1["e"] >= 0.18:
        gaps.append((w1["e"] + 0.04, w2["s"] - 0.04))
gap_x = np.concatenate([mono[int(a * SR):int(b * SR)] for a, b in gaps]) if gaps else np.zeros(1)
R["speech_rms_dB"] = round(rms_db(mono[speech]), 1) if speech.any() else None
R["gaps_rms_dB"] = round(rms_db(gap_x), 1)
R["voice_minus_bed_dB"] = round(R["speech_rms_dB"] - R["gaps_rms_dB"], 1) if speech.any() else None
R["n_gaps"] = len(gaps)
# trechos sem fala nenhuma (>1 s): nível da trilha "sozinha"
nosp = ~speech; idx = np.flatnonzero(np.diff(np.r_[0, nosp.astype(np.int8), 0]))
runs = [(a / SR, b / SR) for a, b in zip(idx[::2], idx[1::2]) if (b - a) / SR > 1.0]
R["no_speech_runs"] = [[round(a, 2), round(b, 2), round(rms_db(mono[int(a * SR):int(b * SR)]), 1)] for a, b in runs]

# bandas espectrais na fala
def band_profile(x):
    if len(x) < SR // 2:
        return None
    S = np.abs(librosa.stft(x[: SR * 60], n_fft=4096, hop_length=1024)) ** 2
    f = librosa.fft_frequencies(sr=SR, n_fft=4096); tot = S.sum()
    bands = [(20, 100), (100, 250), (250, 800), (800, 2500), (2500, 6000), (6000, 10000), (10000, 16000), (16000, 22050)]
    return {f"{a}-{b}": round(float(10 * np.log10(S[(f >= a) & (f < b)].sum() / tot + 1e-12)), 1) for a, b in bands}
R["speech_bands_dB_rel"] = band_profile(mono[speech]) if speech.any() else None
R["gap_bands_dB_rel"] = band_profile(gap_x)
c = np.corrcoef(st[:, 0], st[:, 1])[0, 1]
R["stereo_corr"] = round(float(c), 3)
side = (st[:, 0] - st[:, 1]) / 2; mid = (st[:, 0] + st[:, 1]) / 2
R["side_minus_mid_dB"] = round(rms_db(side) - rms_db(mid), 1)

# andamento e batidas (no áudio inteiro; a percussão da trilha domina o tracker)
y = librosa.resample(mono, orig_sr=SR, target_sr=22050)
yp = librosa.effects.percussive(y, margin=3.0)
tempo, beats = librosa.beat.beat_track(y=yp, sr=22050, units="time")
R["tempo_bpm"] = round(float(np.atleast_1d(tempo)[0]), 1); R["n_beats"] = int(len(beats))
onset_env = librosa.onset.onset_strength(y=y, sr=22050, hop_length=256)
ot = librosa.times_like(onset_env, sr=22050, hop_length=256)
on = librosa.onset.onset_detect(onset_envelope=onset_env, sr=22050, hop_length=256, units="time")

sh = json.load(open(shots_p))["shots"]
cuts = [s["t0"] for s in sh[1:]]
rows = []
thr = np.percentile(onset_env, 90)
for ct in cuts:
    db = float(np.min(np.abs(beats - ct))) if len(beats) else None
    win = (ot > ct - 0.12) & (ot < ct + 0.12)
    pk = float(onset_env[win].max()) if win.any() else 0
    in_speech = bool(speech[min(len(speech) - 1, int(ct * SR))])
    # energia de altas frequências (whoosh/impacto) em volta do corte vs 0,5 s antes
    a, b = int((ct - 0.15) * SR), int((ct + 0.15) * SR); a0, b0 = int((ct - 0.8) * SR), int((ct - 0.5) * SR)
    hf = lambda x: rms_db(librosa.effects.preemphasis(x, coef=0.97)) if len(x) > 100 else -99
    rows.append({"t": ct, "beat_dist": round(db, 3) if db is not None else None,
                 "transient": round(pk / thr, 2), "in_speech": in_speech,
                 "hf_rise_dB": round(hf(mono[max(0, a):b]) - hf(mono[max(0, a0):max(1, b0)]), 1)})
R["cuts"] = rows
if rows and len(beats):
    bd = np.array([r["beat_dist"] for r in rows])
    # comparação com o acaso: distância média esperada para tempos aleatórios
    rnd = np.random.default_rng(0).uniform(0, dur, 2000)
    rd = np.array([np.min(np.abs(beats - t)) for t in rnd])
    R["cuts_on_beat_frac_<=80ms"] = round(float((bd <= 0.08).mean()), 2)
    R["random_on_beat_frac_<=80ms"] = round(float((rd <= 0.08).mean()), 2)
R["cuts_with_transient_frac"] = round(float(np.mean([r["transient"] >= 1 for r in rows])), 2) if rows else None
# ritmo de fala
if W:
    sp = sum(w["e"] - w["s"] for w in W)
    R["words"] = len(W); R["wpm_overall"] = round(len(W) / dur * 60, 1)
    span = W[-1]["e"] - W[0]["s"]; R["wpm_while_talking"] = round(len(W) / span * 60, 1)
    R["first_word_at"] = round(W[0]["s"], 2)
json.dump(R, open(out, "w"), ensure_ascii=False, indent=1, default=float)
print(json.dumps({k: v for k, v in R.items() if k not in ("cuts", "no_speech_runs")}, ensure_ascii=False, default=float))
