"""Turn the CAD model, the real card and the crate into triangle meshes for the renderer -> meshes.npz"""
import sys, json, base64, math, numpy as np
sys.path.insert(0, "/home/claude/d")
import tool_d as T
from build123d import *
REPO = T.REPO
def lin(h):
    if isinstance(h, str): h = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in h]
V, N, F, O, VO, META = [], [], [], [], [], []
nv = 0
def addmesh(name, v, n, f, **kw):
    global nv
    i = len(META); V.append(np.asarray(v, np.float32)); N.append(np.asarray(n, np.float32)); F.append(np.asarray(f, np.int32) + nv); O.append(np.full(len(f), i, np.int32)); VO.append(np.full(len(v), i, np.int32)); nv += len(v)
    META.append(dict(name=name, v0=nv - len(v), nv=len(v), nf=len(f), **kw))
def tess(shape, tol=0.03, ang=0.16):
    vs, ns, fs = [], [], []; k = 0
    for s in shape.solids():
        for fc in s.faces():
            v, t = fc.tessellate(tol, ang); v = np.array([(p.X, p.Y, p.Z) for p in v]); t = np.array(t, int)
            if len(t) == 0: continue
            fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v)
            for j in range(3): np.add.at(n, t[:, j], fn)
            n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
            vs.append(v); ns.append(n); fs.append(t + k); k += len(v)
    return np.concatenate(vs), np.concatenate(ns), np.concatenate(fs)
def flat(v, f):
    v = np.asarray(v, float)[np.asarray(f).ravel()]; f = np.arange(len(v)).reshape(-1, 3); n = np.cross(v[1::3] - v[0::3], v[2::3] - v[0::3]); n = np.repeat(n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12), 3, axis=0); return v, n, f
COL = {"Front bar": ("#b9c0c8", 1, .32), "Back bar": ("#b9c0c8", 1, .32), "Foot rail": ("#9aa7b4", 1, .4), "Body with fixed grip": ("#e07b1f", 0, .5), "Lever with twist hub": ("#f0b429", 0, .5), "Jaw block": ("#c9562a", 0, .5), "Latch slide with finger tab": ("#c62b2b", 0, .45)}
for n, p in T.PARTS.items():
    if n in ("Limiter springs (2)", "Latch spring", "Lift spring"): continue
    c, m, r = COL.get(n, (p["c"], 1 if p["mat"] in ("steel", "18-8", "A2", "Al", "brass", "302") else 0, .35 if p["mat"] in ("steel", "18-8", "A2", "Al", "brass") else .6))
    if p["mat"] == "ESD-PETG": c = "#2a2e35"
    sol = p["s"]
    if n in ("Body screws M4 x 16 flat head", "Hinge screws M4 x 25 flat head", "Jaw block screws M3 x 12 button head", "Foot rail screws M3 x 8 and washers", "Threaded inserts M4 x 8.1", "Anvil pad") and False: pass
    addmesh(n, *tess(sol), kind="tool", g=p["g"], col=lin(c), metal=m, rough=r)
# the card, real parts from KiCad
card = import_step(REPO + "/Source/card3d/sram_card_tool_frame.step")
CC = {"PCB": "#1e6b3c", "U1": "#23262b", "U2": "#23262b", "U3": "#23262b", "J1": "#1c1e22", "J2": "#1c1e22", "D1": "#d9d3b8"}
for ch in card.children:
    ref = ch.label
    sols = ch.solids()
    if ref in ("U1", "U2"):             # body dark, leads tin
        big = max(sols, key=lambda s: s.volume); rest = [s for s in sols if s is not big]
        addmesh("card " + ref, *tess(big, .02), kind="card", col=lin("#23262b"), metal=0, rough=.45)
        if rest: addmesh("card " + ref + " leads", *tess(Compound(rest), .03, .4), kind="card", col=lin("#c8ccd2"), metal=1, rough=.35)
        continue
    addmesh("card " + ref, *tess(ch, .03, .3), kind="card", col=lin(CC.get(ref, "#cfc7b0" if ref[0] == "R" else "#a98a63")), metal=0, rough=.5 if ref != "PCB" else .42)
# motherboard around the slot, for the close-ups
addmesh("mb board", *tess(T.box(0, 125, -45, 40, -T.T, 0)), kind="mb", col=lin("#1f5a33"), metal=0, rough=.45)
addmesh("mb plug", *tess(T.ENV["Motherboard plug"]), kind="mb", col=lin("#1a1c20"), metal=0, rough=.45)
addmesh("next board", *tess(T.box(0, 125, -45, 40, T.GAP, T.GAP + T.T)), kind="nb", col=lin("#1f5a33"), metal=0, rough=.45)
addmesh("mb scrod", *tess(T.box(-6, 92, 17.05, 18.65, 0.5, 12)), kind="mb", col=lin("#24508a"), metal=0, rough=.45)
addmesh("mb rhic", *tess(T.box(-40, 6, -45, -13.95, -1.6, 0.0) + T.box(-20, 6, -45, -13.95, -7, 8.5)), kind="mb", col=lin("#3a3f47"), metal=0, rough=.6)
addmesh("floor", [(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)], [(0, 0, 1)] * 4, [(0, 1, 2), (0, 2, 3)], kind="floor", col=lin("#eceff3"), metal=0, rough=.9)
# the crate
D = json.load(open(REPO + "/Source/crate/crate_data.json")); CV = np.frombuffer(base64.b64decode(D["verts"]), dtype="<i2").reshape(-1, 3) / 10.0
IT = D["idx"]; CI = np.frombuffer(base64.b64decode(IT), dtype="<u2"); 
if CI.size < sum(p[7] for p in D["parts"]) or CI.size != sum(p[7] for p in D["parts"]): CI = np.frombuffer(base64.b64decode(IT), dtype="<u4")
print("index count", CI.size, sum(p[7] for p in D["parts"]))
from collections import defaultdict
grp = defaultdict(list)
loc = CI.max() < max(p[5] for p in D["parts"]) + 1
for n, g, c, o, v0, k, i0, ni in D["parts"]:
    if n == "front_bar_top_rear": continue          # drawn in the crate model, not in the real crate (project notes)
    f = CI[i0:i0 + ni].reshape(-1, 3).astype(int) + (v0 if loc else 0)
    solo = g in ("Motherboards", "SRAM card (new)", "SCROD", "TARGETX cards", "RHIC")
    grp[n if solo else (g + "|" + str(c) + "|" + str(o))].append((f, g, c, o))
print("local indices", loc, "groups", len(grp))
for k, L in grp.items():
    f = np.concatenate([q[0] for q in L]); v, nn, ff = flat(CV[f].reshape(-1, 3), np.arange(3 * len(f)).reshape(-1, 3)); c = L[0][2]
    col = lin(c) if isinstance(c, str) else lin(["#888888"][0]); addmesh(k if "|" not in k else "crate " + k, v, nn, ff, kind="crate", cg=L[0][1], col=col, metal=0, rough=.55, op=L[0][3])
np.savez("meshes.npz", v=np.concatenate(V), n=np.concatenate(N), f=np.concatenate(F), o=np.concatenate(O), vo=np.concatenate(VO)); json.dump(META, open("meta.json", "w"))
print(len(META), "objects", nv, "vertices", sum(len(f) for f in F), "triangles; tool", sum(m["nf"] for m in META if m["kind"] == "tool"), "card", sum(m["nf"] for m in META if m["kind"] == "card"))
