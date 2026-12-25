"""Geometry of the 3D asset: tool, SRAM card, motherboard detail and crate -> build/geo.json + geo.bin
Every part gets softened edges, texture coordinates in millimetres and its true CAD edges (for the drawing view)."""
import sys, json, math, time, re, base64, os, numpy as np
VER = os.environ.get("VER", "D"); sys.path.insert(0, {"C": "/home/claude/c_before", "D": "/home/claude/c"}[VER])
import tool_c as T
from build123d import *
OUT = "/home/claude/show/build" + ("" if VER == "D" else VER); os.makedirs(OUT, exist_ok=True)
BUF = bytearray(); PARTS = []
def put(a, t):
    a = np.ascontiguousarray(a, t); 
    while len(BUF) % 4: BUF.append(0)
    o = len(BUF); BUF.extend(a.tobytes()); return [o, a.size]
# ---------- softened edges
def soften(s, r, keep=None, budget=60):
    """chamfer as many edges as the kernel accepts"""
    t0 = time.time(); E = [e for e in s.edges() if keep is None or keep(e)]; good = []
    def ok(L):
        try:
            q = s.chamfer(r, None, L); return q if q.is_valid and abs(q.volume - s.volume) < .06 * s.volume and len(q.solids()) == 1 else None
        except Exception: return None
    def rec(L):
        nonlocal good
        if not L or time.time() - t0 > budget: return
        if ok(good + L): good += L; return
        if len(L) == 1: return
        rec(L[:len(L) // 2]); rec(L[len(L) // 2:])
    rec(E); q = ok(good) if good else None; print("   soft", len(good), "of", len(E), round(time.time() - t0, 1), "s", flush=True); return q.solids()[0] if q is not None else s
# ---------- tessellation
def tess(shape, tol, ang):
    vs, ns, fs, k = [], [], [], 0
    for s in shape.solids():
        for fc in s.faces():
            try: v, t = fc.tessellate(tol, ang)
            except AttributeError:
                try: v, t = fc.tessellate(tol * 2.3, ang * 1.7)
                except AttributeError: print("   face without mesh, area %.4f at" % fc.area, tuple(round(q, 1) for q in fc.center()), flush=True); continue
            v = np.array([(p.X, p.Y, p.Z) for p in v]); t = np.array(t, int)
            if len(t) == 0: continue
            fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v)
            for j in range(3): np.add.at(n, t[:, j], fn)
            n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; vs.append(v); ns.append(n); fs.append(t + k); k += len(v)
    return np.concatenate(vs), np.concatenate(ns), np.concatenate(fs)
def boxuv(v, f):
    """texture coordinates in mm from the side the triangle faces: z faces (x, y), y faces (x, z), x faces (y, z)"""
    P = v[f]; g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-12; a = np.abs(g); d = np.where(a[:, 2] > .72, 2, np.where(a[:, 0] > a[:, 1], 0, 1))
    uv = np.empty((len(f), 3, 2)); uv[d == 2] = P[d == 2][..., [0, 1]]; uv[d == 1] = P[d == 1][..., [0, 2]]; uv[d == 0] = P[d == 0][..., [1, 2]]; return uv, d
def add(name, group, v, n, f, mat, edges=None, split=None, uv=None, **kw):
    """split(d) -> material per triangle from the direction it faces"""
    if uv is None: uv, d = boxuv(v, f)
    else: _, d = boxuv(v, f)
    m = np.full(len(f), 0) if split is None else split(v, n, f, d); mats = mat if isinstance(mat, list) else [mat]; prims = []
    for i, mt in enumerate(mats):
        q = m == i
        if not q.any(): continue
        A = np.concatenate([v[f[q]].reshape(-1, 3), n[f[q]].reshape(-1, 3), uv[q].reshape(-1, 2)], 1).astype(np.float32); K = np.round(A / np.array([1e-3] * 3 + [4e-3] * 3 + [1e-3] * 2)).astype(np.int64)
        _, ix, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); B = A[ix]; prims.append(dict(mat=mt, v=put(B[:, :3], np.float32), n=put(B[:, 3:6], np.float32), uv=put(B[:, 6:8], np.float32), i=put(inv.reshape(-1), np.uint32)))
    e = None
    if edges is not None and len(edges): e = put(np.asarray(edges, np.float32).reshape(-1, 3), np.float32)
    PARTS.append(dict(name=name, group=group, prims=prims, edges=e, tris=int(len(f)), **kw))
def edge_lines(shape, tol=.25, skip=None):
    L = []
    for e in shape.edges():
        if skip and skip(e): continue
        k = 1 if e.geom_type == GeomType.LINE else max(4, min(48, int(e.length / 1.2) + 4)); P = [e.position_at(i / k) for i in range(k + 1)]; P = np.array([(p.X, p.Y, p.Z) for p in P]); L += [np.stack([P[i], P[i + 1]]) for i in range(k)]
    return np.array(L) if L else np.zeros((0, 2, 3))
if __name__ == "__main__":
    PET = lambda c: ([f"petg {c} side", f"petg {c} face"], lambda v, n, f, d: np.where(d == 2, 1, 0))
    KIND = {"1018": "steel", "4130": "sheet", "Al": "aluminium", "steel": "zinc", "18-8": "stainless", "A2": "stainless", "brass": "brass"}
    PC = {"Body with fixed grip": "orange", "Lever with twist hub": "yellow", "Jaw block": "red orange", "Latch slide with finger tab": "red"}
    for n, p in T.PARTS.items():
        if n in ("Limiter springs (2)", "Lift spring", "Latch spring"): continue
        s = p["s"]; t0 = time.time(); print(n, flush=True); ln = edge_lines(s); q = s
        if p["mat"] in ("1018",): q = soften(s, .2)
        elif p["mat"] == "4130": q = soften(s, .2 if VER == "C" else .22, keep=(lambda e: e.length > 1.7) if VER == "C" else None)
        elif p["mat"] == "PETG": q = soften(s, .3, keep=(lambda e: e.length > 3 and not (abs(e.center().X - T.HUB[0]) < 15 and abs(e.center().Y) < 15) and not (VER == "C" and abs(e.center().X + 110) < 24 and abs(e.center().Y - 39.5) < 24)) if n in ("Lever with twist hub", "Jaw block") else (lambda e: e.length > .8))
        elif p["mat"] == "ESD-PETG" and "cover" not in n and "shoe" not in n: q = soften(s, .25)
        fine = n in ("Lever with twist hub", "Jaw block"); v, nn, f = tess(q, *((.012, .10) if VER == "C" else (.02 if fine else .015, .14 if fine else .12)))
        if p["mat"] == "PETG": m, sp = PET(PC[n])
        elif p["mat"] == "ESD-PETG": m, sp = PET("black")
        else: m, sp = KIND[p["mat"]], None
        add(n, p["g"], v, nn, f, m, ln, sp); print("   ", len(f), "triangles", len(ln), "edges", round(time.time() - t0, 1), "s", flush=True)
    # ---- the real SRAM card
    card = import_step(T.REPO + "/Source/card3d/sram_card_tool_frame.step"); bb = None
    for ch in card.children:
        r = ch.label; sols = ch.solids()
        if r == "PCB":
            v, nn, f = tess(ch, .02, .3); bb = [float(v[:, 0].min()), float(v[:, 1].min()), float(v[:, 0].max()), float(v[:, 1].max())]; uv = np.stack([(v[f][..., 0] - bb[0]) / (bb[2] - bb[0]), 1 - (v[f][..., 1] - bb[1]) / (bb[3] - bb[1])], -1)
            def sp(v, n, f, d): z = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 2]; return np.where(d == 2, np.where(z > 0, 0, 1), 2)
            uv2, _ = boxuv(v, f); k = sp(v, nn, f, _) == 2; uv[k] = uv2[k]; add("card PCB", "card", v, nn, f, ["card top", "card bottom", "fr4"], edge_lines(ch, skip=lambda e: e.length < 2.2 and e.geom_type != GeomType.LINE), sp, uv, bb=bb)
            continue
        big = max(sols, key=lambda s: s.volume); rest = [s for s in sols if s is not big]
        if r in ("U1", "U2", "U3"):
            add("card " + r, "card", *tess(big, .01, .25), "ic", edge_lines(big))
            if rest: add("card " + r + " leads", "card", *tess(Compound(rest), .02, .4), "tin", None)
        elif r in ("J1", "J2"):
            add("card " + r, "card", *tess(big, .02, .3), "connector black", edge_lines(big, skip=lambda e: e.length < 1.5))
            if rest: add("card " + r + " contacts", "card", *tess(Compound(rest), .02, .4), "gold", None)
        else:
            v, nn, f = tess(ch, .01, .3); x = v[:, 0]; y = v[:, 1]; ax = 0 if np.ptp(x) > np.ptp(y) else 1; lo, hi = v[:, ax].min(), v[:, ax].max(); c = v[f].mean(1)[:, ax]; u = (c - lo) / (hi - lo); body = {"R": "resistor", "C": "ceramic", "D": "led"}.get(r[0], "resistor"); add("card " + r, "card", v, nn, f, [body, "tin"], None, lambda v, n, f, d, u=u: np.where((u < .2) | (u > .8), 1, 0))
    # ---- motherboard, close up
    def board(name, g, x0, x1, y0, y1, z0, z1, mat):
        b = T.box(x0, x1, y0, y1, z0, z1); v, nn, f = tess(b, .1, .5); add(name, g, v, nn, f, [mat, "fr4 blue"], edge_lines(b), lambda v, n, f, d: np.where(d == 2, 0, 1))
    board("Motherboard", "mb", 0, 125, -45, 40, -T.T, 0, "motherboard"); pl = soften(T.ENV["Motherboard plug"].solids()[0], .15); add("Motherboard plug", "mb", *tess(pl, .02, .3), "connector black", edge_lines(pl))
    json.dump(dict(parts=PARTS, bb=bb), open(OUT + "/geo_tool.json", "w")); open(OUT + "/geo_tool.bin", "wb").write(BUF); print("tool, card:", sum(p["tris"] for p in PARTS), "triangles", len(BUF) / 1e6, "MB")
