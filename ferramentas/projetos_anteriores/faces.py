import cv2, subprocess, numpy as np, json, sys
src, out = sys.argv[1], sys.argv[2]
W,H = 1080,1920; sw,sh = 360,640
p = subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf',f'scale={sw}:{sh}','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE)
casc = cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
res = []; i = 0
while True:
    b = p.stdout.read(sw*sh)
    if len(b) < sw*sh: break
    if i % 2 == 0:
        g = np.frombuffer(b, np.uint8).reshape(sh, sw)
        f = casc.detectMultiScale(g, 1.1, 5, minSize=(40,40))
        if len(f):
            x,y,w,h = max(f, key=lambda r: r[2]*r[3])
            res.append([i, (x+w/2)*W/sw, (y+h/2)*H/sh, w*W/sw])
    i += 1
json.dump(res, open(out,'w'))
for r in res[::6]: print(f"f{r[0]:3d} t={r[0]/25:5.2f} cx={r[1]:6.0f} cy={r[2]:6.0f} w={r[3]:5.0f}")
print("frames", i, "detections", len(res))
