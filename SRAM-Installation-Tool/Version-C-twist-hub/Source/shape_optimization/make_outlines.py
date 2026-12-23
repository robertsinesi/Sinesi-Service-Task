"""density maps -> outlines.json (smooth rings, mm): what tool_c.py builds the lever and the body from"""
import json, sys, numpy as np, math, pickle
from outline import *; from dom2 import *; from topo import Grid
import lever3 as L3, body_setup as B2
from shapely.geometry import MultiPolygon
def rings(S): S = max(S.geoms, key=lambda p: p.area) if S.geom_type == "MultiPolygon" else S; S = Polygon(S.exterior, [r for r in S.interiors if Polygon(r).area > 45]); return [np.round(np.array(r.simplify(.01).coords)[:-1], 3).tolist() for r in [S.exterior, *S.interiors]]
def grid_field(npz, key="rb"):
    d = np.load(npz); return d["cols"], d[key]
def field2d(pkl):
    d = pickle.load(open(pkl, "rb")); A = np.zeros(d["act"].shape); A[d["act"]] = d["r"]; return A
def lever_outline(pkl):
    import lever_setup as L2; G, P, X = L2.lever(.7); A = field2d(pkl); hole = L2.HOLE; LV0 = X["LV0"]; bore = Point(0, 0).buffer(3.3); A[np.hypot(G.cx, G.cy) < 5] = 1
    env = Polygon([(-13, -13), (14, -13), (60, -7), (176, -7), (176, 7), (160, 34.5), (96, 34.5), (40, 30), (9, 19), (4, 14.4), (-13, 13)])
    seat = LV0.intersection(sbox(24, -20, 46, -3.5).intersection(Point(35, -9).buffer(9.5))); skin = hole.buffer(5.5).difference(hole.buffer(-.4)); solid = seat.buffer(.12).union(skin).union(sbox(159.5, -7.6, 173.5, -3.0)).union(Point(0, 0).buffer(12.7))
    S = smooth(density_polygon(A, G.x0, G.y0, G.h)); lim0, lim1 = lever_forbidden(0, .55), lever_forbidden(1, .55); ok = env.buffer(.3).difference(lim0.intersection(sbox(-60, -60, 60, 60))).difference(lim1.intersection(sbox(60, -60, 300, 60)))
    S = S.intersection(ok).union(solid.buffer(0)); S = rounded(S, 2.2, 1.8).union(solid); S = S.buffer(1.4, 32).buffer(-1.4, 32); S = S.difference(hole.buffer(-.4)); S = S.difference(sbox(58, -40, 200, -7.5)).buffer(0); return S
def body_outline(pkl):
    G, P, X0 = B2.body(.7); A = field2d(pkl)
    for q in X0["pockets"]: A[G.inside(q)] = 1
    S = smooth(density_polygon(A, G.x0, G.y0, G.h)); hole = B2.HOLE; sol = X0["keep"].union(hole.buffer(5.5).difference(hole.buffer(-.4))).union(X0["land"].buffer(.3))
    S = S.intersection(X0["env"].buffer(.2).union(X0["right"].buffer(.12))).difference(body_forbidden(1, .55).difference(X0["land"].buffer(1))).union(sol); S = rounded(S, 2.2, 1.8).union(sol); S = S.buffer(1.4, 32).buffer(-1.4, 32).difference(hole.buffer(-.4)); return S.buffer(0)
if __name__ == "__main__":
    import os; out = json.load(open("outlines.json")) if os.path.exists("outlines.json") else {}
    for a in sys.argv[1:]:
        k, f = a.split("="); S = lever_outline(f) if k == "lever" else body_outline(f); out[k] = rings(S); print(k, S.geom_type, "area", round(S.area), "holes", len(out[k]) - 1, [len(r) for r in out[k]])
    json.dump(out, open("outlines.json", "w"))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; fig, ax = plt.subplots(1, len(out), figsize=(11 * len(out), 9))
    for a, (k, R) in zip(np.atleast_1d(ax), out.items()):
        for r in R: r = np.array(r + r[:1]); a.plot(r[:, 0], r[:, 1], "k-", lw=1.4); q = ring_points(__import__("shapely").LinearRing(r)); a.plot(q[:, 0], q[:, 1], "r.", ms=3)
        a.set_aspect("equal"); a.grid(alpha=.3)
    plt.tight_layout(); plt.savefig("outlines.png", dpi=60)
