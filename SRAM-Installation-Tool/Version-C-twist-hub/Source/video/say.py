import sys, json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
K = Kokoro("kokoro-v1.0.int8.onnx", "voices-v1.0.bin")
LINES = json.load(open("lines.json")); out = {}
only = sys.argv[1:]
for k, t in LINES.items():
    if only and k not in only: continue
    a, sr = K.create(t, voice="af_heart", speed=1.0, lang="en-us"); a = np.trim_zeros(a); sf.write(f"{k}.wav", a, sr); out[k] = round(len(a) / sr, 2)
old = {}
try: old = json.load(open("dur.json"))
except Exception: pass
old.update(out); json.dump(old, open("dur.json", "w"), indent=0); print(old, sum(old.values()))
