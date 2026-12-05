"""Rastreamento quadro a quadro de um vídeo bruto: rosto, movimento de câmera e máscara da pessoa.

Uso: python rastrear.py <video> <saida.npz> [--modnet caminho/model.onnx] [--max-lado 960]

Saída (npz):
  t            tempo de cada quadro (s)
  face         (n,4) caixa do rosto suavizada em coordenadas normalizadas 0–1 (cx, cy, w, h); NaN onde não há rosto
  cam          (n,3) movimento acumulado da câmera (dx, dy em fração da largura; ângulo em rad)
  mask         (n,h,w) uint8 máscara da pessoa (0–255), na resolução de trabalho (só com --modnet)
Movimento de câmera: features (Shi-Tomasi) + fluxo Lucas-Kanade + estimateAffinePartial2D com RANSAC,
o que privilegia o fundo (a maior parte do quadro) e ignora o movimento da pessoa.
"""
import json, subprocess, sys
import numpy as np, cv2

src, out = sys.argv[1], sys.argv[2]
args = sys.argv[3:]
modnet = args[args.index("--modnet") + 1] if "--modnet" in args else None
maxl = int(args[args.index("--max-lado") + 1]) if "--max-lado" in args else 960

probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=r_frame_rate", "-of", "json", src], capture_output=True, check=True).stdout)
num, den = map(int, probe["streams"][0]["r_frame_rate"].split("/")); fps = num / den
# descobre a resolução de trabalho (com rotação aplicada)
info = subprocess.run(["ffmpeg", "-hide_banner", "-v", "info", "-i", src, "-frames:v", "1", "-vf",
                       f"scale='if(gt(iw,ih),{maxl},-2)':'if(gt(iw,ih),-2,{maxl})',showinfo", "-f", "null", "-"],
                      capture_output=True, text=True).stderr
import re
m = re.search(r"s:(\d+)x(\d+)", info); W, H = int(m.group(1)), int(m.group(2))

sess = None
if modnet:
    import onnxruntime as ort
    sess = ort.InferenceSession(modnet, providers=["CPUExecutionProvider"])
    iname = sess.get_inputs()[0].name
    mh = 512 if H >= W else int(round(512 * H / W / 32) * 32)
    mw = int(round(512 * W / H / 32) * 32) if H >= W else 512

casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     stdout=subprocess.PIPE)
faces, cams, masks = [], [], []
prev_g = None; acc = np.eye(3)
k = 0
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3:
        break
    f = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
    # rosto
    fs = casc.detectMultiScale(g, 1.12, 5, minSize=(W // 18, W // 18))
    if len(fs):
        x, y, w, h = max(fs, key=lambda r: r[2] * r[3])
        faces.append([(x + w / 2) / W, (y + h / 2) / H, w / W, h / H])
    else:
        faces.append([np.nan] * 4)
    # câmera
    if prev_g is not None:
        pts = cv2.goodFeaturesToTrack(prev_g, 400, 0.01, 12)
        M = None
        if pts is not None and len(pts) > 20:
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev_g, g, pts, None, winSize=(21, 21), maxLevel=3)
            ok = st.ravel() == 1
            if ok.sum() > 15:
                M, _ = cv2.estimateAffinePartial2D(pts[ok], nxt[ok], method=cv2.RANSAC, ransacReprojThreshold=2.0)
        if M is None:
            M = np.array([[1, 0, 0], [0, 1, 0]], float)
        acc = acc @ np.vstack([cv2.invertAffineTransform(M), [0, 0, 1]])
    cams.append([acc[0, 2] / W, acc[1, 2] / W, np.arctan2(acc[1, 0], acc[0, 0])])
    # máscara
    if sess is not None:
        x = cv2.resize(f, (mw, mh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        x = ((x - 0.5) / 0.5).transpose(2, 0, 1)[None]
        masks.append((np.clip(sess.run(None, {iname: x})[0][0, 0], 0, 1) * 255).astype(np.uint8))
    prev_g = g; k += 1
p.wait()

faces = np.array(faces, float)
det_ratio = float(np.mean(~np.isnan(faces[:, 0])))
# preenche lacunas curtas do rosto e suaviza (mediana + média)
for c in range(4):
    v = faces[:, c]; ok = ~np.isnan(v)
    if ok.sum() > 2:
        idx = np.arange(len(v)); v[~ok] = np.interp(idx[~ok], idx[ok], v[ok])
        from scipy.ndimage import median_filter, gaussian_filter1d
        faces[:, c] = gaussian_filter1d(median_filter(v, 5), 2)
res = {"t": np.arange(k) / fps, "fps": fps, "size": np.array([W, H]), "face": faces, "cam": np.array(cams)}
if masks:
    res["mask"] = np.array(masks)
np.savez_compressed(out, **res)
print(f"{k} quadros @ {fps:.3f} fps | trabalho {W}x{H} | rosto detectado em {det_ratio * 100:.0f}% | máscaras {len(masks)}")
