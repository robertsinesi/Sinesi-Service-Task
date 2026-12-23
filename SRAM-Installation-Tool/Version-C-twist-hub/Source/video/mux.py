"""Join the scenes and lay the narration under them.  VER=D or VER=C, first argument: the file to write"""
import sys, json, subprocess, numpy as np, soundfile as sf
import video as V
v = V.V; open(f"list_{v}.txt", "w").write("".join(f"file 'clips_{v}/{k}.mp4'\n" for k in V.ORDER))
sr = 24000; T0 = 0.0; END = 0.0; mix = np.zeros(int(sr * (sum(round(V.SCN[k].D * V.FPS) for k in V.ORDER) / V.FPS + .1)), np.float32)
for k in V.ORDER:
    for key, t in V.SCN[k].v.items():
        a, r = sf.read(V.TTS + key + ".wav", dtype="float32"); assert r == sr; i = int((T0 + t) * sr); assert T0 + t >= END + .15, f"line {key} starts before the one before it ends"; END = T0 + t + len(a) / sr; mix[i:i + len(a)] += a
    T0 += round(V.SCN[k].D * V.FPS) / V.FPS
mix *= .89 / np.abs(mix).max(); sf.write(f"voice_{v}.wav", mix, sr); print("length", T0)
out = sys.argv[1]; tmp = f"/tmp/film_{v}.mp4"
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"list_{v}.txt", "-i", f"voice_{v}.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp]); subprocess.check_call(["cp", tmp, out])
print(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height,avg_frame_rate", "-of", "compact", out]).decode())
