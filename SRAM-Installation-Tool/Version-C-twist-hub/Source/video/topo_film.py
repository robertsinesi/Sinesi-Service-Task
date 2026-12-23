"""the optimization, drawn into a film frame: same data as the slides"""
import json, base64, numpy as np, cv2
from draw2d import *
D = json.load(open("/home/claude/web/deck/topo_anim.json")); _C = {}
def part(k):
    if k not in _C:
        d = D[k]; idx = np.frombuffer(base64.b64decode(d["idx"]), "<u2").astype(int); b = np.frombuffer(base64.b64decode(d["d"]), np.uint8); q = np.empty(2 * len(b)); q[0::2] = b & 15; q[1::2] = b >> 4; m = len(idx); F = np.zeros((d["nf"], d["nx"] * d["ny"]), np.float32); F[:, idx] = q[:d["nf"] * m].reshape(d["nf"], m) / 15; _C[k] = F.reshape(d["nf"], d["nx"], d["ny"]).transpose(0, 2, 1)[:, ::-1], d
    return _C[k]
def put(p, k, f, x, y, sc, col, a):
    F, d = part(k); f = min(f * (d["nf"] - 1), d["nf"] - 1); i = int(f); u = f - i; A = F[i] * (1 - u) + F[min(i + 1, d["nf"] - 1)] * u; S = p.w / 1920; p.sf.flush(); w, h = int(A.shape[1] * sc * S), int(A.shape[0] * sc * S); B = cv2.resize(A, (w, h), interpolation=cv2.INTER_LINEAR); m = np.clip((B - .5) * d["sharp"][i] + .5, 0, 1)[..., None] * a; x, y = int(x * S), int(y * S); R = p.buf[y:y+h, x:x+w, :3]; R[:] = (R * (1 - m) + np.array(col[::-1], np.float32) * m * (255 if R.dtype == np.uint8 else 1)).astype(R.dtype); p.sf.mark_dirty()
def draw(p, q, a):
    put(p, "lever", q, 120, 190, 7.2, (.91, .67, .14), a); put(p, "body", q, 330, 520, 5.6, (.88, .48, .12), a); n = min(280, int(q * 36 * 8)); p.text(f"round {n}", 1800, 960, 34, GREY, a, True, "r")
