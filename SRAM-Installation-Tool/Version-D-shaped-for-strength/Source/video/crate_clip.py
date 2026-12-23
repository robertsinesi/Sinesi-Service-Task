"""short silent loop for the slides: the tool working on board 97 in the crate, cables hidden"""
import sys, subprocess, math, numpy as np, cv2
import video as V, scene as S, tool_d as T, crate as C
W, H, FPS, D = 1180, 664, 24, 13.0; OP, CL, SE = V.OP, V.CL, V.SE
F = S.Frame(W, H)
def frame(t):
    out = -150.0; dx = V.path(t, [(.4, out), (3.4, 0.0), (6.4, 0.0), (7.4, T.DEEP), (9.0, T.DEEP), (12.4, out)]); latch = V.path(t, [(5.8, 0.0), (6.4, 1.0), (30, 1.0)]); beta = V.path(t, [(3.7, OP), (5.4, CL), (5.7, CL), (6.3, SE - .4), (7.7, SE - .4), (8.8, OP)]); f = max(0, V.force_of(beta)) if 3.7 < t < 6.4 and beta < SE else 0.0
    F.board(False); C.place(F, 13); F.c[0]["ao_r"] = 14
    for n in S.CRATE:
        g = S.META[S.IDX[n]]["cg"]
        if g in ("Ribbon & HV cables", "Network & fiber cables", "Harness (new)", "Fanout (new)", "Fiber tray & patch panel"): F.O[S.IDX[n]]["visible"] = 0
        if g == "SRAM card (new)" and not n.endswith("s13"): F.show(n, True, col="#ff8a1f", emis=.35)
    F.pose(beta=beta, dx=dx, latch=latch, force=f, card="board" if t > 5.2 else "jaw"); a = math.radians(5 * math.sin(2 * math.pi * t / D)); e = np.array([-335., 0, 260.]); e = np.array([e[0] * math.cos(a) - e[2] * math.sin(a), 0, e[0] * math.sin(a) + e[2] * math.cos(a)])
    F.cam((5 + e[0], 500, 18 + e[2]), (-5, 40, 18), fov=31, lr=330, world=False); im = F.draw(); k = min(1, t / .35, (D - t) / .35); return im if k >= 1 else cv2.addWeighted(im, k, np.full_like(im, 246), 1 - k, 0)
if sys.argv[1] == "still": cv2.imwrite("/tmp/cc.jpg", np.vstack([np.hstack([cv2.resize(frame(t), (590, 332)) for t in r]) for r in ((1.5, 3.6, 5.5), (7.6, 10.0, 11.4))]))
else:
    n = round(D * FPS); ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "/tmp/crate.tmp.mp4"], stdin=subprocess.PIPE)
    for i in range(n): ff.stdin.write(frame(i / FPS).tobytes())
    ff.stdin.close(); assert ff.wait() == 0; subprocess.check_call(["mv", "/tmp/crate.tmp.mp4", "/home/claude/web/deck/crate.mp4"]); print("ok")
