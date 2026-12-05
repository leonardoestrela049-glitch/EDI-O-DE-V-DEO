"""Resumo de cor/movimento + tom de pele por vídeo. Uso: ref_color.py <video> <frames.json>"""
import json, subprocess, sys, numpy as np, cv2
src, fp = sys.argv[1:3]
F = json.load(open(fp))["frames"]
a = lambda k: np.array([f[k] for f in F])
Y, S, A, B, p1, p99, Ys, fl, zm = a("Y"), a("S"), a("a"), a("b"), a("p1"), a("p99"), a("Ystd"), a("flow"), a("zoom")
print(f"luma média {np.median(Y):.0f}  preto p1 {np.median(p1):.0f}  branco p99 {np.median(p99):.0f}  contraste(std) {np.median(Ys):.0f}  sat {np.median(S):.0f}  a* {np.median(A):+.1f}  b* {np.median(B):+.1f}")
print(f"quadros com zoom-in contínuo (>0.15px/q): {np.mean(zm>0.15)*100:.0f}%  zoom-out: {np.mean(zm<-0.15)*100:.0f}%  movimento médio {np.median(fl):.2f}px/q")
# tom de pele: rostos Haar em amostras de 1 s
cc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
info = json.loads(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","json",src],capture_output=True).stdout)
dur = float(info["format"]["duration"]); hs, ss, vs, labs = [], [], [], []
# decodifica a 2 q/s em 720 de largura (qualquer resolução/rotação de origem)
raw = subprocess.run(["ffmpeg","-v","error","-i",src,"-vf","fps=2,scale=720:-2","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True).stdout
dims = subprocess.run(["ffmpeg","-v","error","-i",src,"-vf","scale=720:-2","-frames:v","1","-f","rawvideo","-pix_fmt","gray","-"],capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, len(dims) // 720, 720, 3)
for f in fr:
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    faces = cc.detectMultiScale(g, 1.15, 6, minSize=(60, 60))
    for (x, y, w, h) in faces[:1]:
        roi = f[y + int(h*.45):y + int(h*.75), x + int(w*.2):x + int(w*.8)]  # bochechas
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV).reshape(-1, 3); lab = cv2.cvtColor(roi, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(float)
        hs.append(np.median(hsv[:, 0]) * 2); ss.append(np.median(hsv[:, 1]) / 2.55); vs.append(np.median(hsv[:, 2]) / 2.55)
        labs.append([np.median(lab[:, 0]) / 2.55, np.median(lab[:, 1]) - 128, np.median(lab[:, 2]) - 128])
if hs:
    L = np.array(labs)
    print(f"pele (n={len(hs)}): matiz {np.median(hs):.0f}°  sat {np.median(ss):.0f}%  brilho {np.median(vs):.0f}%  L* {np.median(L[:,0]):.0f}  a* {np.median(L[:,1]):+.1f}  b* {np.median(L[:,2]):+.1f}  ângulo b/a {np.degrees(np.arctan2(np.median(L[:,2]),np.median(L[:,1]))):.0f}°")
