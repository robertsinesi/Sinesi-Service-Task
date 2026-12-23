"""Interference checks of version C: every pose, sliding on and off, all eight crate slots."""
import sys, math, itertools, json, base64
import numpy as np
from build123d import *
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
import tool_c as T
import manifold3d as mf
_MC = {}
def mani(s):
    """fine triangle copy of one solid, for the thread (exact solids of two twisted surfaces take minutes)"""
    from build123d import Vector
    v, t = s.tessellate(0.004, 0.08); v = np.array([(p.X, p.Y, p.Z) for p in v]); t = np.array(t)
    k = np.round(v / 1e-4).astype(np.int64); _, i, j = np.unique(k, axis=0, return_index=True, return_inverse=True); t = j.ravel()[t]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    return mf.Manifold(mf.Mesh(vert_properties=v[i].astype(np.float32), tri_verts=t.astype(np.uint32)))
def m34(l): t = l.wrapped.Transformation(); return np.array([[t.Value(i, j) for j in (1, 2, 3, 4)] for i in (1, 2, 3)])
def thread(pose, dz=0.0):
    """overlap of the lever's and the jaw block's thread in a pose, mm3"""
    L, J = "Lever with twist hub", "Jaw block"
    for n in (L, J):
        if n not in _MC: _MC[n] = mani(T.PARTS[n]["s"]); assert _MC[n].status() == mf.Error.NoError and abs(_MC[n].volume() - T.PARTS[n]["s"].volume) < 1e-2 * T.PARTS[n]["s"].volume, (n, _MC[n].status(), _MC[n].volume(), T.PARTS[n]["s"].volume)
    a = _MC[L].transform(m34(T.moving(L, pose))); b = _MC[J].transform(m34(T.moving(J, pose))).translate([0, 0, dz])
    return (a ^ b).volume()
def vol(a, b):
    A, B = a.bounding_box(), b.bounding_box()
    for k in "XYZ":
        if getattr(A.max, k) <= getattr(B.min, k) + 1e-4 or getattr(B.max, k) <= getattr(A.min, k) + 1e-4: return 0.0
    v = 0.0
    for s in a.solids():
        for t in b.solids():
            c = BRepAlgoAPI_Common(s.wrapped, t.wrapped); c.Build()
            if c.IsDone() and not c.Shape().IsNull():
                g = GProp_GProps(); BRepGProp.VolumeProperties_s(c.Shape(), g); v += abs(g.Mass())
    return v
def phi_of(beta):
    l = (beta - T.BETA_S) / 360 * T.LEAD; return l / (T.HUB[0] - T.XR + (T.RTM if l > 0 else 0))
OKPAIR = {frozenset(p) for p in [("Front bar", "Jaw block screws M3 x 8 button head"), ("Back bar", "Hinge screws M4 x 25 flat head"), ("Back bar", "Foot rail screws M3 x 8 and washers"),
    ("Pivot standoff 6-32 x 3/8", "Pivot top screw 6-32 x 3/16 and washer"), ("Pivot standoff 6-32 x 3/8", "Pivot flat-head screw 6-32 x 1/2"),
    ("Body with fixed grip", "Threaded inserts M4 x 8.1"), ("Threaded inserts M4 x 8.1", "Body screws M4 x 16 flat head"), ("Jaw block", "Latch spring"), ("Front bar", "Latch screw M3 x 10 button head and washer"), ("Pivot top screw 6-32 x 3/16 and washer", "Pivot flat-head screw 6-32 x 1/2"), ("Latch slide with finger tab", "Latch spring")]}   # threads and heat-set inserts: meant to overlap
bad = []
def run(label, pose, deep=0.0, latch=0.0, card=None, env=True, dx=0.0, skip=(), only_env=False, tol=0.06):
    loc = {n: Pos(dx, 0, 0) * T.moving(n, pose, deep=deep, latch=latch) for n in T.PARTS}
    S = {n: loc[n] * p["s"] for n, p in T.PARTS.items() if n not in skip}
    out = []
    if not only_env:
        for a, b in itertools.combinations(S, 2):
            if frozenset((a, b)) in OKPAIR: continue
            if ("Limiter springs" in a + b or "Lift spring" in a + b) and "Front bar" in a + b: continue
            v = thread(pose) if {a, b} == {"Lever with twist hub", "Jaw block"} else vol(S[a], S[b])
            if v > tol: out.append((a, b, round(v, 2)))
    E = {}
    if card in ("jaw", "hooks"): E = {"card " + k: Pos(dx, 0, 0) * T.moving("card", pose, "hooks" if card == "hooks" else True, deep, 0) * s for k, s in T.CARD.items()}
    if card == "board": E = {"card " + k: s for k, s in T.CARD.items()}
    if label.startswith("seated"): E = {("card ") + k: s for k, s in T.CARD.items()}
    for k, e in E.items():
        for n, s in S.items():
            v = vol(s, e)
            if v > (12.0 if ('Push pads' in n and 'PCB' in k) else tol): out.append((n, k, round(v, 2)))      # the pads' taper, 0.15 mm, is meant
    if env:
        for k, e in T.ENV.items():
            for n, s in list(S.items()) + (list(E.items()) if card in ("jaw", "hooks") else []):
                if "J1" in n and pose == T.SEATED: continue
                if "J2" in n and pose == T.SEATED: continue
                v = vol(s, e)
                if v > tol: out.append((n, k, round(v, 2)))
    if out: bad.append((label, out))
    print(f"{label:58s} {'0 overlaps' if not out else out}", flush=True)

if __name__ == "__main__":
    run("open, card in the jaw, on the board", T.OPEN, card="jaw")
    run("open, card in the jaw, on the bench", T.OPEN, card="jaw", env=False)
    run("open, latch pulled, on the bench", T.OPEN, latch=1, env=False)
    for b in (49, 46, 43, 40):
        run(f"closing, lever at {b} deg", (phi_of(b), b), card="jaw", env=False)
    run("seated, card on the connector", T.SEATED, card="jaw")
    run("seated, latch pulled, pushed 2.5 mm deeper", T.SEATED, card="board", latch=1, deep=T.DEEP)
    run("open, latch pulled, 2.5 mm deeper, card on the board", T.OPEN, card="board", latch=1, deep=T.DEEP)
    run("squeezed shut with nothing in it", T.SHUT, env=False)
    run("squeezed shut on the bench with a card in it", T.SHUT, card="jaw", env=False)
    for d in (0, 2, 5, 10, 20, 30, 40, 60, 80, 100):
        run(f"sliding on, card resting on the hooks, {d} mm out", T.OPEN, card="hooks", dx=-d, only_env=True)
    for d in (0, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110):
        run(f"sliding on with a card, {d} mm out", T.OPEN, card="jaw", dx=-d, only_env=True)
    for d in (0, 3, 6, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110):
        run(f"sliding off, card stays, {d} mm out", T.OPEN, card="board", latch=1, deep=T.DEEP, dx=-d, only_env=True)
    print("\nposes with overlaps:", len(bad))

    # ------------------------------------------------ crate: the eight board slots, crate parts as boxes from the crate model
    D = json.load(open(T.REPO + "/Source/crate/crate_data.json")); V = np.frombuffer(base64.b64decode(D["verts"]), dtype="<i2").reshape(-1, 3) / 10.0
    CR = {}
    for n, g, c, o, v0, nv, i0, ni in D["parts"]:
        a = V[v0:v0 + nv]; CR[n] = (g, a.min(0), a.max(0))
    SL = {8: "MB1", 9: "MB2", 12: "MB3", 13: "MB4", 16: "MB5", 17: "MB6", 19: "MB7", 20: "MB8"}; NAME = {8: 93, 9: 94, 12: 95, 13: 97, 16: 98, 17: 99, 19: 101, 20: 102}
    tot = 0
    for slot, k in SL.items():
        mb, mz = CR[f"motherboard_{k}_s{slot}"], CR[f"{k}_mezz_conn"]; xs, yf, za = mb[1][0], mb[2][1], (mz[1][2] + mz[2][2]) / 2
        near = []
        for n, (g, lo, hi) in CR.items():
            if g in ("Ribbon & HV cables", "Network & fiber cables", "Harness (new)", "Fanout (new)") or "label" in n or n == "front_bar_top_rear" or n.startswith("SRAM_aux") or n == f"{k}_mezz_conn": continue
            a = np.array([yf - hi[1], lo[2] - za, xs - hi[0]]); b = np.array([yf - lo[1], hi[2] - za, xs - lo[0]])
            if b[0] < -260 or a[0] > 95 or b[1] < -30 or a[1] > 190 or b[2] < -40 or a[2] > 60 or min(b - a) < 0.01: continue
            near.append((n, Pos(*((a + b) / 2)) * Box(*(b - a))))
        beh = [q for q in SL if q == slot - 1]      # a card on the board behind (21.3 mm pitch) and on the board in front
        if beh:
            for cn_, cs_ in T.CARD.items(): near.append(("card behind: " + cn_, Pos(0, 0, -21.3) * cs_))
        hits = {}
        for pn, pose, deep, latch, dx in (("open", T.OPEN, 0, 0, 0), ("open deep", T.OPEN, T.DEEP, 1, 0), ("seated", T.SEATED, 0, 0, 0), ("seated deep", T.SEATED, T.DEEP, 1, 0), ("half out", T.OPEN, 0, 0, -50), ("out", T.OPEN, 0, 0, -100)):
            for n, p in T.PARTS.items():
                q = Pos(dx, 0, 0) * T.moving(n, pose, deep=deep, latch=latch) * p["s"]
                for cn, cb in near:
                    v = vol(q, cb)
                    if v > 0.05: hits[(cn, n, pn)] = round(v, 1)
        tot += len(hits)
        print(f"board {NAME[slot]:3d} (slot {slot:2d}): {len(near):3d} crate parts near, {'0 overlaps' if not hits else sorted({(k[0], k[1]) for k in hits})[:8]}", flush=True)
    print("crate overlaps:", tot)
