import json, sys, subprocess, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=4)
for spec in sys.argv[1:]:
    name, src, off = spec.split(":")
    off = float(off)
    raw = subprocess.run(['ffmpeg','-v','error','-ss',str(off),'-i',src,'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout
    a = np.frombuffer(raw, np.float32)
    segs, _ = m.transcribe(a, language="pt", word_timestamps=True, beam_size=5, condition_on_previous_text=False,
                           vad_filter=True, vad_parameters=dict(min_silence_duration_ms=150, speech_pad_ms=60))
    ws = [{"w": w.word.strip(), "s": round(w.start + off, 3), "e": round(w.end + off, 3), "p": round(w.probability, 2)} for s in segs for w in s.words]
    json.dump(ws, open(f"{name}_w.json", "w"), ensure_ascii=False, indent=0)
    print("==", name, "  ".join(f"{i}:{w['w']}[{w['s']:.2f}-{w['e']:.2f}]" for i, w in enumerate(ws)))
