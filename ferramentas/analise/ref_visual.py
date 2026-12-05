"""Análise visual quadro a quadro de um vídeo de referência.
Uso: python ref_visual.py <video> <saida_prefixo>
Gera: <prefixo>_frames.json (métricas por quadro), <prefixo>_shots.json (planos detectados)
"""
import json, subprocess, sys
import numpy as np, cv2

src, pre = sys.argv[1], sys.argv[2]
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                  "stream=width,height,r_frame_rate", "-of", "json", src],
                                 capture_output=True, check=True).stdout)["streams"][0]
num, den = map(int, info["r_frame_rate"].split("/")); fps = num / den
w, h = 270, 480
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo",
                      "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
rows, prev_g, prev_h = [], None, None
k = 0
while True:
    b = p.stdout.read(w * h * 3)
    if len(b) < w * h * 3:
        break
    f = np.frombuffer(b, np.uint8).reshape(h, w, 3)
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(np.float32)
    hist = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256]); cv2.normalize(hist, hist, 1, 0, cv2.NORM_L1)
    r = {"i": k, "t": k / fps, "Y": float(g.mean()), "Ystd": float(g.std()),
         "p1": float(np.percentile(g, 1)), "p99": float(np.percentile(g, 99)),
         "S": float(hsv[..., 1].mean()), "a": float(lab[..., 1].mean() - 128), "b": float(lab[..., 2].mean() - 128),
         "sharp": float(cv2.Laplacian(g, cv2.CV_32F).var())}
    if prev_g is not None:
        r["hdiff"] = float(cv2.compareHist(prev_h, hist, cv2.HISTCMP_BHATTACHARYYA))
        r["mad"] = float(np.abs(g.astype(np.int16) - prev_g.astype(np.int16)).mean())
        fl = cv2.calcOpticalFlowFarneback(cv2.resize(prev_g, (135, 240)), cv2.resize(g, (135, 240)), None,
                                          0.5, 3, 15, 3, 5, 1.2, 0)
        mag = np.linalg.norm(fl, axis=2)
        yy, xx = np.mgrid[0:240, 0:135].astype(np.float32)
        rx, ry = xx - 67, yy - 120
        rr = np.sqrt(rx ** 2 + ry ** 2) + 1e-3
        r["flow"] = float(mag.mean()) * 2
        r["dx"], r["dy"] = float(fl[..., 0].mean()) * 2, float(fl[..., 1].mean()) * 2
        # componente radial média (>0 = expandindo = zoom in)
        r["zoom"] = float(((fl[..., 0] * rx + fl[..., 1] * ry) / rr).mean()) * 2
    else:
        r.update(hdiff=0, mad=0, flow=0, dx=0, dy=0, zoom=0)
    rows.append(r); prev_g, prev_h = g, hist; k += 1
p.wait()

# detecção de cortes: hdiff e mad altos em relação à vizinhança
hd = np.array([r["hdiff"] for r in rows]); md = np.array([r["mad"] for r in rows])
cuts = [0]
for i in range(1, len(rows)):
    lo, hi = max(1, i - 8), min(len(rows), i + 9)
    nb = np.r_[hd[lo:i], hd[i + 1:hi]]; nm = np.r_[md[lo:i], md[i + 1:hi]]
    base_h = np.median(nb) if len(nb) else 0; base_m = np.median(nm) if len(nm) else 0
    if (hd[i] > 0.28 and hd[i] > 2.5 * base_h + 0.08) or (md[i] > 22 and md[i] > 3 * base_m + 8):
        if i - cuts[-1] >= 3:
            cuts.append(i)
cuts.append(len(rows))
shots = []
for a, b_ in zip(cuts[:-1], cuts[1:]):
    seg = rows[a:b_]
    shots.append({"n": len(shots) + 1, "f0": a, "f1": b_ - 1, "t0": round(a / fps, 3), "t1": round(b_ / fps, 3),
                  "dur": round((b_ - a) / fps, 3),
                  "Y": round(np.mean([s["Y"] for s in seg]), 1), "S": round(np.mean([s["S"] for s in seg]), 1),
                  "a": round(np.mean([s["a"] for s in seg]), 2), "b": round(np.mean([s["b"] for s in seg]), 2),
                  "flow": round(np.mean([s["flow"] for s in seg]), 2),
                  "zoom": round(np.mean([s["zoom"] for s in seg]), 3),
                  "dx": round(np.mean([s["dx"] for s in seg]), 2), "dy": round(np.mean([s["dy"] for s in seg]), 2)})
json.dump({"fps": fps, "frames": rows}, open(pre + "_frames.json", "w"))
json.dump({"fps": fps, "n_frames": len(rows), "shots": shots}, open(pre + "_shots.json", "w"), indent=1)
d = np.array([s["dur"] for s in shots])
print(f"{src}: {len(rows)} quadros @ {fps:.3f} | {len(shots)} planos | média {d.mean():.2f}s | mediana {np.median(d):.2f}s | min {d.min():.2f} | max {d.max():.2f}")
