"""frames of the optimization for the slides and the film -> web/deck/topo_anim.json"""
import sys, json, base64, pickle, numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from topo import Grid
import lever_setup as L2, body_setup as B2
from shapely.geometry import Polygon; from shapely import contains_xy
def frames(pk, P2, x0, y0, G, step, flip):
    d = pickle.load(open(pk, "rb")); act = d["act"]; F, pkk, sh = [], [], []; sn, h = d["snaps"], d["hist"]; mk = getattr(P2, "mask", np.ones(P2.n))
    for i in list(range(0, len(sn), step)):
        r = sn[i] / 255.0; it = min(4 * i, len(h) - 1); vm, _ = P2.stress(P2.solve(np.maximum(r, 1e-3))); pkk.append(round(float((mk[:, None] * np.sqrt(r)[:, None] * vm).max()), 2)); A = np.zeros(act.shape); A[act] = r; F.append(gaussian_filter(map_coordinates(A, [(G.cx - x0) / d["h"] - .5, (G.cy - y0) / d["h"] - .5], order=1, mode="constant"), .5)); sh.append(min(3.2, 1.2 + 5 * min(1, it / 200) ** 1.5))
    R = json.load(open("outlines.json"))["lever" if flip else "body"]; pg = Polygon(R[0], [q for q in R[1:] if not flip or Polygon(q).area > 150]); k = 5; xx = G.x0 + (np.arange(G.nx * k) + .5) * G.h / k; yy = G.y0 + (np.arange(G.ny * k) + .5) * G.h / k; A = contains_xy(pg, *np.meshgrid(xx, yy, indexing="ij")).reshape(G.nx, k, G.ny, k).mean((1, 3))
    if flip: A[np.hypot(G.cx, G.cy) < 3.3] = 0
    F += [gaussian_filter(A, .45)]; sh += [3.2]; pkk += [pkk[-1]]; F = np.array(F)
    if flip: F = F[:, ::-1]
    on = np.where(F.max(0).ravel() > .03)[0]; Q = np.clip(np.round(F.reshape(len(F), -1)[:, on] * 15), 0, 15).astype(np.uint8).ravel(); Q = np.r_[Q, np.zeros(len(Q) % 2, np.uint8)]; by = (Q[0::2] | (Q[1::2] << 4)).astype(np.uint8)
    b = lambda a: base64.b64encode(a.tobytes()).decode(); return dict(nx=G.nx, ny=G.ny, nf=len(F), idx=b(on.astype("<u2")), d=b(by), sharp=[round(s, 2) for s in sh], pk=pkk)
out = {}
G2, P2, _ = L2.lever(.7); out["lever"] = frames("lever_58.pkl", P2, G2.x0, G2.y0, Grid(-15, -16.8, 175.8, 36.0, 1.2), 2, True)
G2, P2, _ = B2.body(.7); out["body"] = frames("body_50.pkl", P2, G2.x0, G2.y0, Grid(-195.4, -12.9, -72.0, 77.1, 1.2), 2, False)
for k, v in out.items(): print(k, v["nf"], v["pk"])
m = max(max(v["pk"]) for v in out.values()); print(m); out["max"] = float(np.ceil(m / 10) * 10 + 2); out["ticks"] = list(range(0, int(m) + 10, 10)); json.dump(out, open("/home/claude/web/deck/topo_anim.json", "w"), separators=(",", ":"))
