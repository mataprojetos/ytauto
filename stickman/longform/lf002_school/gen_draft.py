import sys, re, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro("ttsm/kokoro-v1.0.onnx", "ttsm/voices-v1.0.bin")
sr = 24000
out = []; words = 0; marks = []
t = 0.0
def sil(s):
    global t
    out.append(np.zeros(int(sr*s), dtype=np.float32)); t += s
first = True
for line in open(sys.argv[1]):
    line = line.strip()
    if not line: continue
    if line.startswith("## "):
        if not first: sil(1.4)
        first = False
        marks.append((t, line[3:])); continue
    m = re.match(r"\[SILENCE ([\d.]+)\]", line)
    if m: sil(float(m.group(1))); continue
    words += len(line.split())
    a, _ = k.create(line, voice="am_michael", speed=0.95, lang="en-us")
    out.append(a.astype(np.float32)); t += len(a)/sr
    sil(0.5)
sf.write(sys.argv[2], np.concatenate(out), sr)
print("palavras", words, "duração %.1f s = %d:%02d" % (t, int(t)//60, int(t)%60))
for tm, name in marks: print("%d:%02d  %s" % (int(tm)//60, int(tm)%60, name))
