import cv2, subprocess, numpy as np, json, sys
src, out = sys.argv[1], sys.argv[2]
W,H = 1080,1920; sw,sh = 540,960
p = subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf',f'fps=10,scale={sw}:{sh}','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE)
casc = cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
res = []; i = 0
while True:
    b = p.stdout.read(sw*sh)
    if len(b) < sw*sh: break
    g = np.frombuffer(b, np.uint8).reshape(sh, sw)
    f = casc.detectMultiScale(g, 1.1, 6, minSize=(40,40))
    if len(f):
        x,y,w,h = max(f, key=lambda r: r[2]*r[3])
        res.append([round(i/10,2), (x+w/2)*W/sw, (y+h/2)*H/sh, w*W/sw])
    i += 1
json.dump(res, open(out,'w'))
a = np.array(res)
print(src.split('/')[-1], "n=%d" % len(a), "cx med %.0f [%.0f-%.0f]" % (np.median(a[:,1]), np.percentile(a[:,1],10), np.percentile(a[:,1],90)),
      "cy med %.0f [%.0f-%.0f]" % (np.median(a[:,2]), np.percentile(a[:,2],10), np.percentile(a[:,2],90)), "w med %.0f" % np.median(a[:,3]))
