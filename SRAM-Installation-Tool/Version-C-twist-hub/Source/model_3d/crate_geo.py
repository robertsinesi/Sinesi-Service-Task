"""Detailed crate from the measured box model: softened edges, real sockets, pins, screws and textures. Room axes, mm (x right, y front, z up)."""
import json, base64, math, numpy as np
from collections import defaultdict
from cables import smooth, tube
SRC = "/home/claude/robertsinesi/sinesi-service-task/SRAM-Installation-Tool/Source/crate/crate_data.json"
D = json.load(open(SRC)); CV = np.frombuffer(base64.b64decode(D["verts"]), dtype="<i2").reshape(-1, 3) / 10.0; _i = base64.b64decode(D["idx"]); NI = sum(p[7] for p in D["parts"]); CI = np.frombuffer(_i, dtype="<u2") if len(_i) == 2 * NI else np.frombuffer(_i, dtype="<u4")
PT = {p[0]: p for p in D["parts"]}; LOC = CI.max() < max(p[5] for p in D["parts"]) + 1
def bb(n): p = PT[n]; v = CV[p[4]:p[4] + p[5]]; return v.min(0), v.max(0)
def raw(n): p = PT[n]; f = CI[p[6]:p[6] + p[7]].reshape(-1, 3).astype(int); return CV[p[4]:p[4] + p[5]].copy(), f - (0 if LOC else p[4])
TILES = json.load(open("/home/claude/show/tex/tiles.json")); TW = dict(alu="alu", panel="alu", zinc="zinc", ribbon="ribbon", perf="perf", vent="perf", plastic="grain")
class Node:
    """triangles collected per material"""
    def __init__(s, name, group, **kw): s.name, s.group, s.kw = name, group, kw; s.m = defaultdict(list); NODES.append(s)
    def tri(s, mat, v, n, uv, f): s.m[mat].append((np.asarray(v, float), np.asarray(n, float), np.asarray(uv, float), np.asarray(f, int)))
    def box(s, lo, hi, mat, c=.4, face=None, grain=None, seg=None):
        """softened box; face = {'+x': (material, (u axis, sign), (v axis, sign))} puts a picture on one side; grain = axis of the brushing"""
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); d = hi - lo; c = min(c, d.min() * .3); face = face or {}; tw = TILES.get(TW.get(mat, ""), (100, 100)); g = int(np.argmax(d)) if grain is None else grain; off = np.random.default_rng(abs(hash((round(lo[0]), round(lo[1]), round(lo[2])))) % 2 ** 32).uniform(0, 9, 2)
        V, N, U, F, k = [], [], [], [], 0; ring = {}
        def uvf(p, ax): a = [i for i in range(3) if i != ax]; a = a if a[0] == g or a[1] != g else a[::-1]; return np.stack([p[:, a[0]] / tw[0] + off[0], p[:, a[1]] / tw[1] + off[1]], 1)
        for ax in range(3):
            u, w = (ax + 1) % 3, (ax + 2) % 3
            for sg in (-1, 1):
                q = np.zeros((4, 3)); q[:, ax] = hi[ax] if sg > 0 else lo[ax]
                for i, (a, b) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): q[i, u] = (lo[u] + c, hi[u] - c)[a]; q[i, w] = (lo[w] + c, hi[w] - c)[b]
                n = np.zeros((4, 3)); n[:, ax] = sg; ring[(ax, sg)] = q; key = ("+" if sg > 0 else "-") + "xyz"[ax]; f = np.array([(0, 1, 2), (0, 2, 3)]); f = f if sg > 0 else f[:, ::-1]
                if key in face:
                    mt, (ua, us), (va, vs) = face[key]; t = (q - lo) / d; s.tri(mt, q, n, np.stack([t[:, ua] if us > 0 else 1 - t[:, ua], 1 - t[:, va] if vs > 0 else t[:, va]], 1), f)
                else: V.append(q); N.append(n); U.append(uvf(q, ax)); F.append(f + k); k += 4
        def P(ax, sg, m): return next(p for p in ring[(ax, sg)] if all((p[a] > (lo[a] + hi[a]) / 2) == (m[a] > 0) for a in range(3) if a != ax))
        for a in range(3):
            b, e = (a + 1) % 3, (a + 2) % 3
            for sb in (-1, 1):
                for se in (-1, 1):
                    m0, m1 = [0] * 3, [0] * 3; m0[b] = m1[b] = sb; m0[e] = m1[e] = se; m0[a], m1[a] = -1, 1; q = np.array([P(b, sb, m0), P(b, sb, m1), P(e, se, m1), P(e, se, m0)]); nb, ne = np.zeros(3), np.zeros(3); nb[b] = sb; ne[e] = se; f = np.array([(0, 1, 2), (0, 2, 3)]); 
                    if np.cross(q[1] - q[0], q[2] - q[0]) @ (nb + ne) < 0: f = f[:, ::-1]
                    V.append(q); N.append(np.array([nb, nb, ne, ne])); U.append(np.repeat(uvf(q[:1], b), 4, 0) + np.stack([(q[:, a] - q[0, a]) / tw[0], np.zeros(4)], 1)); F.append(f + k); k += 4
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    m = (sx, sy, sz); q = np.array([P(0, sx, m), P(1, sy, m), P(2, sz, m)]); n = np.diag(np.array(m, float)); f = np.array([(0, 1, 2)]); f = f if np.cross(q[1] - q[0], q[2] - q[0]) @ np.array(m) > 0 else f[:, ::-1]; V.append(q); N.append(n); U.append(uvf(q, 2)); F.append(f + k); k += 3
        if F: s.tri(mat, np.concatenate(V), np.concatenate(N), np.concatenate(U), np.concatenate(F))
    def plate(s, mat, ax, at, lo, hi, u, v, sg=1):
        """one picture rectangle: normal axis ax, u and v = (axis, sign)"""
        o = [i for i in range(3) if i != ax]; q = np.zeros((4, 3)); q[:, ax] = at
        for i, (a, b) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): q[i, o[0]] = (lo, hi)[a][o[0]]; q[i, o[1]] = (lo, hi)[b][o[1]]
        n = np.zeros((4, 3)); n[:, ax] = sg; f = np.array([(0, 1, 2), (0, 2, 3)]); f = f if np.cross(q[1] - q[0], q[2] - q[0])[ax] * sg > 0 else f[:, ::-1]; t = np.zeros((4, 2))
        for j, (a, z) in enumerate((u, v)): w = (q[:, a] - min(lo[a], hi[a])) / abs(hi[a] - lo[a]); t[:, j] = w if (z > 0) == (j == 0) else 1 - w
        s.tri(mat, q, n, t, f)
    def cyl(s, p, ax, r, L, mat, n=20, r2=None, cap=(1, 1), dome=0):
        """cylinder from p along axis ax (signed length)"""
        r2 = r if r2 is None else r2; a = np.linspace(0, 2 * np.pi, n + 1); u, w = (ax + 1) % 3, (ax + 2) % 3; R0, R1 = np.zeros((n + 1, 3)), np.zeros((n + 1, 3)); R0[:, u] = r * np.cos(a); R0[:, w] = r * np.sin(a); R1[:, u] = r2 * np.cos(a); R1[:, w] = r2 * np.sin(a); R1[:, ax] = L; N = np.zeros((n + 1, 3)); N[:, u] = np.cos(a); N[:, w] = np.sin(a); N[:, ax] = (r - r2) / L if L else 0; N /= np.linalg.norm(N, axis=1)[:, None]; f = [t for i in range(n) for t in ((i, i + 1, n + 2 + i), (i, n + 2 + i, n + 1 + i))]; f = np.array(f); f = f if L > 0 else f[:, ::-1]; uv = np.zeros((2 * n + 2, 2)); uv[:, 0] = np.tile(a / 6.28 * .3, 2); uv[n + 1:, 1] = abs(L) / 100; s.tri(mat, np.concatenate([R0, R1]) + p, np.concatenate([N, N]), uv, f)
        for on, R, z in ((cap[0], R0, -np.sign(L)), (cap[1], R1, np.sign(L))):
            if not on: continue
            c = R[:-1].mean(0); h = np.zeros(3); h[ax] = dome * np.sign(L) if z == np.sign(L) else 0; q = np.concatenate([[c + h], R]); nn = np.zeros_like(q); nn[:, ax] = z
            if dome and z == np.sign(L): nn[1:] += N * .8; nn /= np.linalg.norm(nn, axis=1)[:, None]
            f = np.array([(0, i + 1, i + 2) for i in range(n)]); f = f if z > 0 else f[:, ::-1]; s.tri(mat, q + p, nn, q[:, [u, w]] / 100, f)
    def mesh(s, name, mat, crease=.5, k=100):
        """a mesh of the box model with its normals smoothed below a crease angle"""
        v, f = raw(name); K = np.round(v, 2); _, inv = np.unique(K, axis=0, return_inverse=True); inv = inv.reshape(-1); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); L = np.linalg.norm(fn, axis=1); ok = L > 1e-9; f, fn = f[ok], fn[ok] / L[ok][:, None]; ar = L[ok]; at = defaultdict(list)
        for i, t in enumerate(inv[f]): [at[q].append(i) for q in t]
        N = np.zeros((len(f), 3, 3))
        for i, t in enumerate(inv[f]):
            for j, q in enumerate(t): z = np.array(at[q]); w = fn[z] @ fn[i] > crease; m = (fn[z[w]] * ar[z[w]][:, None]).sum(0); N[i, j] = m / (np.linalg.norm(m) + 1e-12)
        s.tri(mat, v[f].reshape(-1, 3), N.reshape(-1, 3), v[f].reshape(-1, 3)[:, [0, 2]] / k, np.arange(3 * len(f)).reshape(-1, 3))
    def prims(s):
        for mt, L in s.m.items():
            V, N, U, F, k = [], [], [], [], 0
            for v, n, u, f in L: V.append(v); N.append(n); U.append(u); F.append(f + k); k += len(v)
            V, N, U, F = map(np.concatenate, (V, N, U, F)); K = np.round(np.concatenate([V * 500, N * 200, U * 4000], 1)).astype(np.int64); _, ix, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); yield mt, V[ix], N[ix], U[ix], inv.reshape(-1)[F]
CUT = 930
NODES = []; SLOT = {8: ("MB1", 1, 93), 9: ("MB2", 2, 94), 12: ("MB3", 3, 95), 13: ("MB4", 4, 97), 16: ("MB5", 5, 98), 17: ("MB6", 6, 99), 19: ("MB7", 7, 101), 20: ("MB8", 8, 102)}
XY, XZ, YZ = ((0, 1), (1, 1)), ((0, 1), (2, 1)), ((1, 1), (2, 1))
names = list(PT); INST = []
def slab(P, z0, z1):
    """flat outline to a thin solid (ear clipping)"""
    Q = []; [Q.append(tuple(p)) for p in P if not Q or math.dist(p, Q[-1]) > .02]; Q = Q[:-1] if math.dist(Q[0], Q[-1]) < .02 else Q; A = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(Q, Q[1:] + Q[:1])); Q = Q if A > 0 else Q[::-1]; Q = np.array(Q); I = list(range(len(Q))); T = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(I) > 3:
        for k in range(len(I)):
            a, b, c = I[k - 1], I[k], I[(k + 1) % len(I)]
            if cr(Q[a], Q[b], Q[c]) <= 1e-9: continue
            if any(cr(Q[a], Q[b], Q[p]) >= 0 and cr(Q[b], Q[c], Q[p]) >= 0 and cr(Q[c], Q[a], Q[p]) >= 0 for p in I if p not in (a, b, c)): continue
            T.append((a, b, c)); I.pop(k); break
        else: break
    T.append(tuple(I[:3])); T = np.array(T); n = len(Q); V = [np.c_[Q, np.full(n, z1)], np.c_[Q, np.full(n, z0)]]; N = [np.tile([0, 0, 1.0], (n, 1)), np.tile([0, 0, -1.0], (n, 1))]; F = [T, T[:, ::-1] + n]; k = 2 * n
    for i in range(n): a, b = Q[i], Q[(i + 1) % n]; d = b - a; m = np.array([d[1], -d[0], 0]) / np.hypot(*d); V.append(np.array([(*a, z0), (*b, z0), (*b, z1), (*a, z1)])); N.append(np.tile(m, (4, 1))); F.append(np.array([(0, 1, 2), (0, 2, 3)]) + k); k += 4
    return np.concatenate(V), np.concatenate(N), np.concatenate(F)
def anchor(slot):
    k = SLOT[slot][0]; m, z = bb(f"motherboard_{k}_s{slot}"), bb(f"{k}_mezz_conn"); return np.array([m[0][0], m[1][1], (z[0][2] + z[1][2]) / 2])
def screw(N, p, ax, sg, r=3.0, mat="stainless"): N.cyl(p, ax, r, sg * r * .55, mat, 18, r * .8, (0, 1), r * .15); a, b = (ax + 1) % 3, (ax + 2) % 3
for i in range(1):
    # ---- rack
    N = Node("Rack posts", "Rack")
    for n in names:
        if n.startswith("rack_") and "hole" not in n: lo, hi = bb(n); N.box(lo, [hi[0], hi[1], min(hi[2], CUT)], "panel", 1.5, grain=2)
        if n.startswith("rack_") and "hole" in n and bb(n)[1][2] < CUT - 6: lo, hi = bb(n); hi = hi.copy(); lo = lo.copy(); lo[1] = -.2 ; hi[1] = .12; N.box(lo, hi, "black", .02)
    # ---- front frame
    N = Node("Front frame", "Front section")
    for n in names:
        if n.startswith("front_side") and "rivet" not in n: N.box(*bb(n), "panel", .5, grain=1)
        if "rivet" in n: lo, hi = bb(n); c = (lo + hi) / 2; ax = 0; sg = -1 if c[0] < 242 else 1; N.cyl([lo[0] if sg > 0 else hi[0], c[1], c[2]], 0, 3, sg * 1.6, "alu", 14, 2.2, (0, 1), .5)
        if n.startswith(("front_post", "front_bar")) and "screw" not in n and n != "front_bar_top_rear": N.box(*bb(n), "alu", 1.0)
        if n.startswith("front_bar_screw"): lo, hi = bb(n); c = (lo + hi) / 2; N.cyl([c[0], c[1], lo[2]], 2, 4, 2.4, "stainless", 18, 3.4, (0, 1), .4)
    N = Node("Ribbon combs", "Ribbon & HV cables")
    for n in names:
        if n.startswith("ribbon_comb"): N.box(*bb(n), "alu", .7, grain=1); lo, hi = bb(n); c = (lo + hi) / 2; N.cyl([c[0], hi[1], c[2]], 1, 2.4, 5, "stainless", 14); [N.cyl([lo[0], lo[1] + q * (hi[1] - lo[1]), c[2]], 0, 1.8, -1.0, "stainless", 12, 1.4, (0, 1)) for q in (.1, .5, .9) if "False" in n]
    # ---- rear crate
    N = Node("Rear crate shell", "Rear crate"); T = Node("Top cover", "Rear crate", cover=1)
    for n in names:
        if n in ("rear_floor", "rear_flange_left", "rear_flange_right", "rear_top_over_psu"): N.box(*bb(n), "panel", .5, grain=0)
        if n.startswith("rear_side_") and "vent" not in n: Node("Side wall " + n.split("_")[-1], "Rear crate", wall=1 if "left" in n else 2).box(*bb(n), "panel", .5, grain=1)
        if "vent" in n and n.startswith("rear"): lo, hi = bb(n); W = next(q for q in NODES if q.name == "Side wall " + ("left" if "left" in n else "right")); W.box(lo, hi, "black", .1); [W.box([lo[0] - .5, lo[1] + 2, z], [hi[0] + .5, hi[1] - 2, z + 2.2], "panel", .3) for z in np.arange(lo[2] + 2, hi[2] - 2, 5.5)]
        if n == "rear_top_cover_perf":
            lo, hi = bb(n); tw = TILES["perf"]
            for z, sg in ((hi[2], 1), (lo[2], -1)): q = np.array([(lo[0], lo[1], z), (hi[0], lo[1], z), (hi[0], hi[1], z), (lo[0], hi[1], z)]); T.tri("perf", q, [(0, 0, sg)] * 4, q[:, :2] / np.array(tw), [(0, 1, 2), (0, 2, 3)] if sg > 0 else [(0, 2, 1), (0, 3, 2)])
    R = Node("Card rails", "Rear crate")
    for n in names:
        if n.startswith("cage_rail"): lo, hi = bb(n); R.box(lo, [hi[0], -35.4 if n == "cage_rail_front_top" else hi[1], hi[2]], "alu", .6, grain=0)
        if n == "rear_top_front_rail": lo, hi = bb(n); R.box(lo, [hi[0], hi[1] - 12, hi[2]], "alu", .6, grain=0)
        if n == "front_rail_strip": lo, hi = bb(n); R.box(lo, hi, "alu", .4, grain=0)
        if n == "front_rail_extrusion":
            lo, hi = bb(n); R.box(lo, hi, "alu", .3, grain=0); [R.box([lo[0], y, hi[2] - .1], [hi[0], y + 1.6, hi[2] + 1.6], "alu", .3, grain=0) for y in np.arange(lo[1] + 1, hi[1] - 1, 4.2)]; [R.box([lo[0], hi[1] - .2, z], [hi[0], hi[1] + .6, z + .6], "alu", .2, grain=0) for z in (lo[2] + .2, lo[2] + 1.2)]
        if n.startswith("rail_hole"): lo, hi = bb(n); c = (lo + hi) / 2; R.cyl([c[0], hi[1] - .35, c[2]], 1, 1.25, .1, "black", 12)
    G = Node("Card guides", "Rear crate")
    for n in names:
        if n.startswith("card_guide"): lo, hi = bb(n); s = 1 if "bot" in n else -1; c = (lo[0] + hi[0]) / 2; G.box(lo, hi, "red plastic", .5); z = hi[2] if s > 0 else lo[2]; [G.box([c + a, lo[1], z - .3], [c + a + 1.4, hi[1] + .4, z + s * 5], "red plastic", .3) for a in (-3.2, 1.8)]
    # ---- backplane with its connectors and pins
    B = Node("Backplane", "Backplane"); lo, hi = bb("backplane"); B.box(lo, hi, "fr4", .3, {"-y": ("backplane", (0, 1), (2, 1)), "+y": ("backplane", (0, -1), (2, 1))})
    C = Node("Backplane connectors", "Backplane")
    for n in names:
        if n.startswith("bp_conn"): lo, hi = bb(n); C.box(lo, hi, "gold plastic" if n.endswith("J0") else "cream", .5); m = (lo + hi) / 2; C.box([m[0] - 3.4, hi[1] - .2, lo[2] + 3], [m[0] + 3.4, hi[1] + .05, hi[2] - 3], "black", .02)
        if n.startswith("bp_rearpins"):
            lo, hi = bb(n); m = (lo + hi) / 2; k = int((hi[2] - lo[2] - 2) / 2.54); z0 = m[2] - (k - 1) * 1.27; Q, NN, FF, c = [], [], [], 0; r = .32
            for a in (-2.54, 0, 2.54):
                for j in range(k):
                    x, z = m[0] + a, z0 + j * 2.54; P = np.array([(x - r, 0, z - r), (x + r, 0, z - r), (x + r, 0, z + r), (x - r, 0, z + r)], float); A = P.copy(); A[:, 1] = hi[1]; E = P.copy(); E[:, 1] = lo[1] - 1; E[:, 0] = x + (E[:, 0] - x) * .6; E[:, 2] = z + (E[:, 2] - z) * .6; d = (P - [x, 0, z]) / r / 2 ** .5; Q += [A, E]; NN += [d, d]; [FF.extend([(c + i_, c + 4 + i_, c + 4 + (i_ + 1) % 4), (c + i_, c + 4 + (i_ + 1) % 4, c + (i_ + 1) % 4)]) for i_ in range(4)]; FF.extend([(c + 4, c + 6, c + 5), (c + 4, c + 7, c + 6)]); c += 8
            Q = np.concatenate(Q); C.tri("gold", Q, np.concatenate(NN), np.zeros((len(Q), 2)), FF); w = m[0]; [C.box([w + a, lo[1] - 1.5, lo[2] - 2], [w + a + 1.3, hi[1], hi[2] + 2], "cream", .25) for a in (-4.9, 3.6)] if not n.endswith("J0") else None
        if n.startswith("RTM_slot") and "hole" not in n: C.mesh(n, "cream" if "lug" in n else "stainless")
    # ---- power supplies
    U = Node("Power supplies", "Power supplies")
    for n in names:
        if n.startswith("PSU_shelf"): U.box(*bb(n), "panel", .4, grain=0)
        if n in ("PSU_Cosel_ACE900F", "PSU_Cosel_ACE650F_AC6", "PSU_small_mesh"):
            lo, hi = bb(n); U.box(lo, hi, "alu", .8, grain=0); r = 2.2
            for x in np.linspace(lo[0] + 8, hi[0] - 8, 5): [U.cyl([x, lo[1], z], 1, r, -1.2, "stainless", 14, r * .8, (0, 1), .3) for z in (lo[2] + 6, hi[2] - 6)]
        if n == "PSU_Cosel_ACE900F_label": lo, hi = bb(n); U.plate("psu", 1, lo[1], lo, hi, (0, 1), (2, 1), -1)
        if n == "PSU_Cosel_ACE900F_warn": lo, hi = bb(n); U.plate("warn", 1, lo[1], lo, hi, (0, 1), (2, 1), -1)
        if n == "PSU_Cosel_ACE650F_label": U.box(*bb(n), "white plastic", .1)
        if n == "PSU_Cosel_ACE650F_back_fittings": U.box(*bb(n), "zinc", .6)
        if n == "AC_switch_box": U.box(*bb(n), "white plastic", 1.6)
        if n.startswith("AC_switch_box_conn"): lo, hi = bb(n); c = (lo + hi) / 2; U.cyl([c[0], hi[1], c[2]], 1, 10, -(hi[1] - lo[1]), "black plastic", 28, 9.2)
        if n.startswith("PSU_lead"): U.mesh(n, "cable red" if PT[n][2] == "#c62828" else "cable grey")
    # ---- fibre tray, patch panel, cables
    F = Node("Fiber tray and patch panel", "Fiber tray & patch panel")
    for n in names:
        if n in ("fiber_tray_shelf", "fiber_patch_panel_BL"): F.box(*bb(n), "black paint", .6)
        if n.startswith("patch_port"): lo, hi = bb(n); F.box(lo, hi, "black plastic", .4); c = (lo + hi) / 2; F.box([c[0] - 4.5, hi[1] - .2, c[2] - 5], [c[0] + 4.5, hi[1] + .1, c[2] + 5], "aqua plastic", .1)
        if n.startswith("fiber_tray_clip"): lo, hi = bb(n); F.box([lo[0], lo[1], lo[2]], [hi[0], lo[1] + 3, hi[2]], "white plastic", .8); F.box([lo[0], hi[1] - 3, lo[2]], [hi[0], hi[1], hi[2]], "white plastic", .8); F.box([lo[0], lo[1], hi[2] - 3], [hi[0], hi[1] - 8, hi[2]], "white plastic", .8); F.box(lo, [hi[0], hi[1], lo[2] + 2.5], "white plastic", .6)
        if n in ("blank_panel_label_plate",): F.box(*bb(n), "panel", .6, grain=0)
        if n in ("board_map_label", "patch_panel_name_label"): F.box(*bb(n), "white plastic", .1)
    K = Node("Network and fiber cables", "Network & fiber cables")
    def run(N, P, r, mat, R=45, m=12): V, NN, UV, FF = tube(smooth(np.array(P, float), R)[0], r, m); N.tri(mat, V, NN, UV, FF)
    for i, (s, (k, r, n)) in enumerate(sorted(SLOT.items(), key=lambda q: q[1][2])):
        for j, (nm, mat) in enumerate((("JTAG", "cable blue"), ("TTD", "cable burgundy"))):
            a, b = bb(f"SCROD_{n}_RJ45_{nm}"); c = (a + b) / 2; x0, z0 = c[0], c[2]; h = i * 2 + j; u, w = (h % 4 - 1.5) * 6.6, (h // 4 - 1.5) * 6.4; w0 = 6 * (j - .5)
            K.box([x0 - 5.6, b[1] - 9, z0 - 5], [x0 + 5.6, b[1] + 17, z0 + 5], mat, 1.2); K.cyl([x0, b[1] + 17, z0], 1, 4.6, 9, mat, 16, 3.4, (0, 0))
            run(K, [(x0, b[1] + 14, z0), (x0, 48, z0 - 3), (x0 + 6, 92 + u, z0 - 6 + w0), (x0 + 60, 116 + u, 590 + w), (470, 112 + u, 660 + w), (520, 104 + u, 656 + w), (536 + w * .6, 96 + u, 560), (536 + w * .6, 96 + u, -214)], 3.0, mat, 60)
        xp = 77 + 31 * [93, 94, 95, 97, 98, 99, 101, 102].index(n); a, b = bb(f"SCROD_{n}_fiber_SFP"); c = (a + b) / 2
        for q in (-1, 1): run(K, [(c[0], 34, c[2] + q * 2.9), (c[0], 62, c[2] + 6 + q * 2), (c[0] + 3, 74, 580 + q), (c[0] + 2, 40, 676 + q), (c[0] + (xp - c[0]) * .12, 16 + i * 3.2, 700 + i * 2.5 + q), (c[0] + (xp - c[0]) * .88, 16 + i * 3.2, 712 + i * 2.5 + q), (xp + q * 2, 30, 752), (xp + q * 2, 5, 776)], 1.0, "cable aqua", 40, 8)
    Q = Node("Conduits", "Network & fiber cables")
    for n in names:
        if n.startswith("conduit"):
            lo, hi = bb(n); c = (lo + hi) / 2; r = (hi[0] - lo[0]) / 2; zs = np.arange(-212, CUT, 7.0); n_ = 16; a = np.linspace(0, 2 * np.pi, n_ + 1); V, NN, FF = [], [], []; rows = [(z + dz, r * f, s) for z in zs for dz, f, s in ((0, .87, -.6), (1.6, 1, -.5), (4.4, 1, .5), (6, .87, .6))]
            for z, rr, s in rows: V.append(np.stack([c[0] + rr * np.cos(a), c[1] + rr * np.sin(a), np.full(n_ + 1, z)], 1)); q = np.stack([np.cos(a), np.sin(a), np.full(n_ + 1, s)], 1); NN.append(q / np.linalg.norm(q, axis=1)[:, None])
            for j in range(len(rows) - 1): [FF.extend([(j * (n_ + 1) + i_, j * (n_ + 1) + i_ + 1, (j + 1) * (n_ + 1) + i_ + 1), (j * (n_ + 1) + i_, (j + 1) * (n_ + 1) + i_ + 1, (j + 1) * (n_ + 1) + i_)]) for i_ in range(n_)]
            V = np.concatenate(V); Q.tri("black plastic", V, np.concatenate(NN), V[:, [0, 2]] / 30, FF)
    # ---- new parts: RTM, fanout, harness
    M = Node("RTM supply board", "RTM (new)"); lo, hi = bb("RTM_5V_supply"); M.box(lo, hi, "fr4", .15, {"-y": ("rtm_b", (0, -1), (2, 1)), "+y": ("rtm_f", (0, -1), (2, 1))}); M.box(*bb("RTM_DIN41612_J1"), "cream", .4)
    lo, hi = bb("fanout_board"); X = Node("Fanout board", "Fanout (new)"); FP = [(108.5, 94.25), (110, 92.75), (138.25, 92.75), (139.75, 94.25), (139.75, 116), (137.25, 118.5), (130, 118.5), (128.5, 120), (128.5, 124.75), (127, 126.25), (120.5, 126.25), (119, 124.75), (119, 120), (117.5, 118.5), (110, 118.5), (108.5, 117)]
    v, nn, f = slab([(x - 108.5, 92.75 - y) for x, y in FP], 0, 1.6); q = np.stack([hi[0] - v[:, 0], lo[1] + v[:, 2], 606 + v[:, 1]], 1); m = np.stack([-nn[:, 0], nn[:, 2], nn[:, 1]], 1); t = np.stack([v[:, 0] / 31.25, -v[:, 1] / 33.5], 1); z = nn[f[:, 0], 2]
    for mt, w in (("fan_f", z > .5), ("fan_b", z < -.5), ("fr4", np.abs(z) < .5)): X.tri(mt, q, m, t, f[w])
    for n in names:
        if n.startswith("fanout_F") and n[8:].isdigit(): X.box(*bb(n), "chip", .3)
    H = Node("Power harness", "Harness (new)")
    run(H, [(28, -447, 415), (26, -468, 390), (26, -468, 215), (24, -400, 197), (24, -70, 197), (22, -10, 215), (22, -6, 590), (40, 4, 630), (140, 12, 634), (167, 13, 604)], 4.2, "cable grey", 40)
    for i, (s, (k, r, n)) in enumerate(sorted(SLOT.items(), key=lambda q: q[1][2])):
        a = anchor(s); xf = 156 + 3.4 * i
        for q in (-1, 1): run(H, [(a[0] - 1.8, a[1] + 8, a[2] - 7.3 + q * 1.5), (a[0] - 1.8, a[1] + 34, a[2] - 9 + q * 1.4), (a[0] - 3 + q, a[1] + 66, a[2] + 22), (a[0] - 6 + q, a[1] + 60, a[2] + 110), (a[0] - 8 + q * 1.2, a[1] + 38, 622 + i * .8), (a[0] + (xf - a[0]) * .3, 20 + i * 1.2, 627 + i * .9 + q), (a[0] + (xf - a[0]) * .9, 18 + i * 1.2, 627 + i * .9 + q), (xf, 13, 612 + q), (xf, 7, 598 + q * 3)], 1.05, "cable black", 26, 8)
# ---------- one slot in full detail (slot 16), repeated for the other seven
S0 = 16; K0, R0, N0 = SLOT[S0]; mb0 = bb(f"motherboard_{K0}_s{S0}")
Mb = Node("Motherboard", "Motherboards", proto=1); lo, hi = mb0; Mb.box(lo, hi, "fr4 blue", .2, {"-x": ("mb", (1, -1), (2, 1)), "+x": ("mb", (1, 1), (2, 1))})
for n in (f"{K0}_guide_top", f"{K0}_guide_bot", f"{K0}_stiffener_1", f"{K0}_stiffener_2"): Mb.box(*bb(n), "alu", .5)
for i in range(1, 5): lo, hi = bb(f"{K0}_RHIC_edgeconn_{i}"); Mb.box(lo, hi, "black plastic", .5)
Mb.box(*bb(f"{K0}_mezz_conn"), "cream", .3)
Dc = Node("Readout cards", "TARGETX cards", proto=1)
for i in range(1, 11):
    lo, hi = bb(f"TARGETX_{K0}_s{S0}_{i}"); Dc.box(lo, hi, "fr4 blue", .15, {"-x": ("dc", (1, -1), (2, 1)), "+x": ("dc", (1, 1), (2, 1))}); a, b = bb(f"TARGETX_{K0}_s{S0}_{i}_asic"); Dc.box(a, b, "chip", .25)
    c = (a + b) / 2; nl = 24
    for j in range(nl): t = -8.6 + j * .75; Dc.box([lo[0] - .25, c[1] + t - .15, a[2] - 1.4], [lo[0] - .02, c[1] + t + .15, b[2] + 1.4], "tin", .01); 
    [Dc.box([hi[0], y, lo[2] + 4], [mb0[0][0], y + 5.6, hi[2] - 4], "cream", .3) for y in (lo[1] + 3, hi[1] - 9)]
Sc = Node("SCROD", "SCROD", proto=1); lo, hi = bb(f"SCROD_{N0}"); Sc.box(lo, hi, "fr4 blue", .15, {"-x": ("scrod_b", (1, -1), (2, 1)), "+x": ("scrod_a", (1, 1), (2, 1))})
for k_ in ("RJ45_TTD", "RJ45_JTAG"):
    a, b = bb(f"SCROD_{N0}_{k_}"); w = 1.2; y1 = b[1]; Sc.box([a[0], a[1], a[2]], [b[0], y1 - 11, b[2]], "tin", .3); Sc.box([a[0], y1 - 11, a[2]], [a[0] + w, y1, b[2]], "tin", .2); Sc.box([b[0] - w, y1 - 11, a[2]], [b[0], y1, b[2]], "tin", .2); Sc.box([a[0], y1 - 11, a[2]], [b[0], y1, a[2] + w], "tin", .2); Sc.box([a[0], y1 - 11, b[2] - w], [b[0], y1, b[2]], "tin", .2); Sc.box([a[0] + w, y1 - 11, a[2] + w], [b[0] - w, y1 - 10.6, b[2] - w], "black plastic", .05); [Sc.box([a[0] + 2, y1 - 10.6, a[2] + 3.2 + j * 1.1], [a[0] + 4.5, y1 - 3, a[2] + 3.6 + j * 1.1], "gold", .08) for j in range(8)]
a, b = bb(f"SCROD_{N0}_fiber_SFP"); Sc.box([a[0], a[1], a[2]], [b[0], b[1] - 6, b[2]], "tin", .3); Sc.box([a[0] + 1, b[1] - 8, a[2] + 2], [b[0] - 1, b[1] + 1, b[2] - 2], "black plastic", .4)
for z in (.3, .7): c = a[2] + z * (b[2] - a[2]); Sc.box([a[0] + 3, b[1], c - 2.7], [b[0] - 3, b[1] + 13, c + 2.7], "white plastic", .5); Sc.cyl([(a[0] + b[0]) / 2, b[1] + 13, c], 1, 2.4, 9, "white plastic", 14, 1.6); Sc.cyl([(a[0] + b[0]) / 2, b[1] + 22, c], 1, 1.7, 5, "yellow plastic", 14, 1.7)
a, b = bb(f"SCROD_{N0}_hdr"); w = 1.0; Sc.box(a, [b[0], b[1] - 7, b[2]], "black plastic", .3); [Sc.box(p, q, "black plastic", .2) for p, q in (([a[0], b[1] - 7, a[2]], [a[0] + w, b[1], b[2]]), ([b[0] - w, b[1] - 7, a[2]], [b[0], b[1], b[2]]), ([a[0], b[1] - 7, a[2]], [b[0], b[1], a[2] + w]), ([a[0], b[1] - 7, b[2] - w], [b[0], b[1], b[2]]))]
for i in range(5): [Sc.box([a[0] + 2.2 + i * 2.2, b[1] - 7, z], [a[0] + 2.7 + i * 2.2, b[1] - 1, z + .5], "gold", .08) for z in (a[2] + 2.6, a[2] + 4.9)]
a, b = bb(f"SCROD_{N0}_parts"); c = (a + b) / 2; Sc.box([a[0] + 1.6, c[1] - 11.5, c[2] - 11.5], [b[0], c[1] + 11.5, c[2] + 11.5], "chip", .3); [Sc.box([a[0] + 1.6 - 2.2, c[1] - 10.5 + j * 3.1, c[2] - 10.5], [a[0] + 2.0, c[1] - 9.2 + j * 3.1, c[2] + 10.5], "black paint", .25) for j in range(7)]
Lb = Node("Slot label", "SCROD", proto=1, label=1); a, b = bb(f"SCROD_label_{N0}"); Lb.box(a, b, "label grey", 1.6); Lb.plate("num98", 1, b[1] + .03, [a[0] + 1.8, 0, a[2] + 1.8], [b[0] - 1.8, 0, b[2] - 1.8], (0, -1), (2, 1), 1); a, b = bb(f"SCROD_label_{N0}_screw"); c = (a + b) / 2; Lb.cyl([c[0], a[1], c[2]], 1, 3, 1.3, "copper", 20, 2.5, (0, 1), .5); [Lb.box(np.array([c[0], b[1] + .55, c[2]]) - q, np.array([c[0], b[1] + .75, c[2]]) + q, "black", .02) for q in (np.array([1.5, 0, .32]), np.array([.32, 0, 1.5]))]
Rh = Node("Front module", "RHIC", proto=1); lo, hi = bb(f"RHIC_{R0}_s{S0}"); Rh.box(lo, hi, "fr4 blue", .2, {"-x": ("rhic", (1, -1), (2, 1)), "+x": ("rhic", (1, 1), (2, 1))}); a, b = bb(f"RHIC_{R0}_plate"); Rh.box(a, b, "zinc", .35, grain=1)
for y in np.linspace(a[1] + 14, b[1] - 14, 5): [(Rh.cyl([b[0], y, z], 0, 2.6, 1.5, "stainless", 16, 1.9, (0, 1), .4), Rh.cyl([hi[0], y, z], 0, 2.4, a[0] - hi[0], "alu", 12, None, (0, 0)), Rh.cyl([bb(f"RHIC_{R0}_frame_top")[1][0], y, z], 0, 2.4, lo[0] - bb(f"RHIC_{R0}_frame_top")[1][0], "alu", 12, None, (0, 0))) for z in (a[2] + 5, b[2] - 5)]
for n in names:
    if n.startswith(f"RHIC_{R0}_frame"): Rh.box(*bb(n), "alu", .3)
    if n.startswith(f"RHIC_{R0}_ribbon_hdr"): a, b = bb(n); Rh.box(a, b, "black plastic", .5); [Rh.box([a[0] + 2, y, a[2] - 5], [b[0] - 2, y + 2, a[2] + 5], "black plastic", .4) for y in (a[1] - 1.4, b[1] - .6)]
Rh.box(*bb(f"RHIC_{R0}_barcode"), "white plastic", .1); a, b = bb(f"RHIC_{R0}_HV_conn"); Rh.cyl([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2]], 2, 6, b[2] - a[2], "stainless", 24, 5.4)
Rb = Node("Ribbon cables", "Ribbon & HV cables", proto=1); tw = TILES["ribbon"]
for n in names:
    if n.startswith(f"RHIC_{R0}_ribbon_bundle"):
        a, b = bb(n); a[2] = -211; _, _, _, _, i, j = n.split("_"); i, j = int(i), int(j); r = np.random.default_rng(i * 10 + j); zs = np.linspace(a[2], b[2], 46); ph = r.uniform(0, 6.3, 4); am = np.clip((b[2] - zs) / 90, 0, 1); dx = am * (1.5 * np.sin(zs / 61 + ph[0]) + .9 * np.sin(zs / 27 + ph[1])); dy = am * (3.5 * np.sin(zs / 97 + ph[2]) + 1.4 * np.sin(zs / 39 + ph[3])); xm = (a[0] + b[0]) / 2; t = 1.15; V, NN, UV, FF, c = [], [], [], [], 0; sx = np.gradient(dx, zs)
        for sg in (-1, 1):
            for y, u in ((a[1], 0), (b[1], 1)): V.append(np.stack([xm + sg * t + dx, y + dy, zs], 1)); q = np.stack([np.full(46, float(sg)), np.zeros(46), -sg * sx], 1); NN.append(q); UV.append(np.stack([np.full(46, float(u)), zs / tw[1] + j * .37], 1))
            for q in range(45): f = [(c + q, c + 46 + q, c + 47 + q), (c + q, c + 47 + q, c + 1 + q)]; FF += f if sg > 0 else [z[::-1] for z in f]
            c += 92
        for y, yi, sg in ((a[1], 0, -1), (b[1], 1, 1)):
            for x in (-t, t): V.append(np.stack([xm + x + dx, y + dy, zs], 1)); NN.append(np.tile([0, float(sg), 0], (46, 1))); UV.append(np.stack([np.full(46, .02 * (x > 0) + yi * .95), zs / tw[1]], 1))
            for q in range(45): f = [(c + q, c + 47 + q, c + 46 + q), (c + q, c + 1 + q, c + 47 + q)]; FF += f if sg > 0 else [z[::-1] for z in f]
            c += 92
        V, NN, UV = map(np.concatenate, (V, NN, UV)); NN /= np.linalg.norm(NN, axis=1)[:, None]; Rb.tri("ribbon", V, NN, UV, FF)
    if n.startswith(f"RHIC_{R0}_ribbon_tag") or n == f"RHIC_{R0}_HV_tag": a, b = bb(n); Rb.box(a - [.4, 1, 0], b + [.4, 1, 0], "yellow plastic", .5)
Hv = Node("High-voltage cables", "Ribbon & HV cables")
for i, (s, (k, r, n)) in enumerate(sorted(SLOT.items(), key=lambda q: -q[0])):
    a, b = bb(f"RHIC_{r}_HV_conn"); c = (a + b) / 2; Hv.tri("cable black", *tube(smooth(np.array([(c[0], c[1], b[2] - 2), (c[0], c[1], b[2] + 20), (c[0] - 16, c[1] - 10, 506 + (i % 4) * 7), (20, 452 - (i // 4) * 7, 506 + (i % 4) * 7), (-20 - (i // 4) * 7, 444 - (i % 4) * 7, 480), (-20 - (i // 4) * 7, 440 - (i % 4) * 7, -214)], float), 34)[0], 3.0)); Hv.cyl([c[0], c[1], b[2] - 1], 2, 4.4, 15, "cable black", 16, 3.4)
# ---- a light copy of the SRAM card, same place as the close-up card
def light_card():
    j = json.load(open("/home/claude/robertsinesi/sinesi-service-task/SRAM-Installation-Tool/Source/card3d/sram_card_tool_frame_parts.json")); 
    Y = Node("SRAM card", "SRAM card (new)", proto=1, card=1); B = [-5.9, -12.9, 85.1, 12.1838]; pts = j["outline"]; v, nn, f = slab(pts, 5.0, 6.6); M = np.array([[0, 0, -1.0], [-1, 0, 0], [0, 1, 0]]); t = anchor(S0); g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); d = np.abs(g[:, 2]) > .7 * np.linalg.norm(g, axis=1); uv = np.stack([(v[:, 0] - B[0]) / (B[2] - B[0]), 1 - (v[:, 1] - B[1]) / (B[3] - B[1])], 1)
    for m, q in (("card top", d & (g[:, 2] > 0)), ("card bottom", d & (g[:, 2] < 0)), ("fr4", ~d)): Y.tri(m, v @ M.T + t, nn @ M.T, uv if m != "fr4" else v[:, :2] / 30, f[q])
    def b(x0, x1, y0, y1, z0, z1, mat, c=.2): p = np.array([(x0, y0, z0), (x1, y1, z1)], float) @ M.T + t; Y.box(p[0], p[1], mat, c)
    b(61.5, 73.7, -9.8, 8.8, 6.7, 7.79, "chip"); b(60.9, 74.3, -10.6, 9.6, 6.6, 6.75, "tin", .03); b(17.6, 21.5, -9.73, -4.83, 6.7, 8.35, "chip"); b(16.5, 22.5, -9.5, -5.1, 6.6, 6.8, "tin", .03); b(36.2, 39.3, -9.5, -6.5, 6.65, 7.6, "chip", .15); b(45.1, 82.9, -3, 3, 1.25, 5, "cream"); b(-12.8, -3.2, -12.3, -2.3, -1.35, 5, "white plastic", .4)
    for y in (-3.5, -6.04, -8.58, -11.12): b(-.55, .1, y - .32, y + .32, 4, 7.6, "tin", .1)
    for r_ in ((17.2, 19.2, 1.5, 2.6), (22.6, 24.4, -3.9, -2.1)): pass
light_card()
for s, (k, r, n) in SLOT.items():
    a = anchor(s) - anchor(S0); INST.append((s, n, a.round(3).tolist())); d = bb(f"motherboard_{k}_s{s}")[0] - mb0[0]; e = bb(f"RHIC_{r}_s{s}")[0] - bb(f"RHIC_{R0}_s{S0}")[0]; q = bb(f"SCROD_{n}")[0] - bb(f"SCROD_{N0}")[0]; print(s, n, a.round(2), d.round(2), e.round(2), q.round(2))
if __name__ == "__main__":
    tot = 0
    for N in NODES: q = sum(len(f) for L in N.m.values() for *_, f in L); tot += q * (8 if N.kw.get("proto") else 1); print(N.name, "|", N.group, q, len(N.m))
    print("shown triangles", tot, "own", sum(len(f) for N in NODES for L in N.m.values() for *_, f in L))
