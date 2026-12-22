"""Finite elements of version C's printed parts and the back bar (quadratic tets, linear elastic, refined at the peaks).
python3 fea_c.py lever|jaw|hook|latch|body|backbar"""
import sys, os, json, math, numpy as np
import tool_c as T
from build123d import export_step
CASE = sys.argv[1]
A = json.load(open("analysis_c.json"))
USE = len(sys.argv) > 2 and sys.argv[2] == "use"      # 'use': a normal full squeeze with a dry thread, no more
F_D = A["FULL"] if USE else A["high1"]                               # design load: full squeeze on a card that sits 1 mm high
import analysis_c as S
FH = S.hand(F_D, 0.15)[2]
NAMES = dict(hub="Lever with twist hub", lever="Lever with twist hub", jaw="Jaw block", hook="Push pads with far hook", latch="Latch slide with finger tab", body="Body with fixed grip", backbar="Back bar")
H = dict(hub=1.5, lever=3.0, jaw=1.5, hook=0.8, latch=1.0, body=3.2, backbar=2.4)[CASE]
E, NU = (2100.0, 0.38) if CASE != "backbar" else (205e3, 0.29)
sol = T.PARTS[NAMES[CASE]]["s"]
if CASE == "hub":                              # the hub alone, cut out of the lever, with a finer mesh
    sol = (sol & T.cylz(*T.HUB, -1.5, 10, 26.0)).solids()[0]
if CASE == "jaw":                              # the threaded ring and its four screws; the guide in front carries only the latch
    sol = max((sol & T.box(-60, -20.0, -20, 20, 0, 10)).solids(), key=lambda q: q.volume)
STEP = f"/tmp/c_{CASE}.step"; export_step(sol, STEP)
import gmsh, skfem, pypardiso
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import sym_grad, trace, eye
from scipy.spatial import cKDTree
hx, hy = T.HUB
LOADS, FIXES = [], []
def near(v, a, t=0.05): return np.abs(v - a) < t
if CASE == "lever":
    R = lambda c: np.hypot(c[0] - hx, c[1] - hy)
    a = math.radians(T.BETA_S); d = np.array([-math.cos(a), math.sin(a), 0]); n = np.array([math.sin(a), math.cos(a), 0])
    U = lambda c: (c[0] - hx) * d[0] + (c[1] - hy) * d[1]; V = lambda c: (c[0] - hx) * n[0] + (c[1] - hy) * n[1]
    us = 168.0; Tq = S.hand(F_D, 0.35)[1]; SQ = Tq / S.UH if USE else 150.0; C = (SQ * S.UH - Tq) / us + 1e-6
    LOADS.append((lambda c, m: near(V(c), T.HG) & (n @ m > .9) & (np.abs(U(c) - S.UH) < 12), -SQ * n, "thumb"))
    LOADS.append((lambda c, m: near(V(c), -T.HG) & (n @ m < -.9) & (np.abs(U(c) - us) < 5), C * n, "stop post"))
    LOADS.append((lambda c, m: (R(c) > T.R_ROOT - .05) & (R(c) < T.R_TIP + .1) & (c[2] > T.ZRH) & (c[2] < T.ZH1 - .6) & (m[2] < -.12), ("p", 2, FH, Tq), "jaw block's thread, normal pressure"))
    FIXES += [(lambda c, m: near(R(c), 3.3, .12) & (c[2] < 5.2), "bore on the standoff"), (lambda c, m: near(c[2], T.ZSEAT - .08) & (R(c) < 4.8), "washer")]
elif CASE == "hub":
    R = lambda c: np.hypot(c[0] - hx, c[1] - hy)
    LOADS.append((lambda c, m: (R(c) > T.R_ROOT - .05) & (R(c) < T.R_TIP + .1) & (c[2] > T.ZRH) & (c[2] < T.ZH1 - .6) & (m[2] < -.12), ("p", 2, FH, S.hand(F_D, 0.35)[1]), "jaw block's thread, normal pressure"))
    FIXES += [(lambda c, m: near(c[2], T.ZSEAT - .08) & (R(c) < 4.8), "washer"), (lambda c, m: near(c[2], -1.5) & (m[2] < -.9), "cut from the lever")]
elif CASE == "jaw":
    R = lambda c: np.hypot(c[0] - hx, c[1] - hy)
    LOADS.append((lambda c, m: (R(c) > T.R_ROOT + .2) & (R(c) < T.R_TIP + .5) & (c[2] < 6.9) & (c[2] > T.ZRH + .6) & (m[2] > .12), ("p", 2, -FH, S.hand(F_D, 0.35)[1]), "hub's thread, normal pressure"))
    FIXES.append((lambda c, m: near(c[2], T.ZSCR) & (np.min([np.hypot(c[0] - x, c[1] - y) for x, y in T.SCR3], axis=0) < 3.1), "screw heads"))
elif CASE == "hook":
    Fh = 40 * (64 - 13.4) / (84.6 - 13.4)
    LOADS.append((lambda c, m: near(c[2], T.LEDGE) & (m[2] > .9) & (c[0] > 84), (0, 0, -Fh), "card's far end, 40 N pull-off"))
    FIXES.append((lambda c, m: near(c[2], T.ZF0) & (m[2] > .9), "glued to the front bar"))
elif CASE == "latch":
    LOADS.append((lambda c, m: near(c[2], 4.54) & (m[2] > .9) & (c[0] > 12.65), (0, 0, -40 * (84.6 - 64) / (84.6 - 13.4)), "card's near end"))
    FIXES += [(lambda c, m: near(c[2], 4.7) & (m[2] < -.9) & (c[0] > 3.5) & (c[0] < 5.2), "floor's edge"), (lambda c, m: near(c[2], T.ZF0 - .3) & (m[2] > .9) & (c[0] < -3) & (c[0] > -5.1), "under the bar")]
elif CASE == "body":
    a = math.radians(T.GF); d = np.array([-math.cos(a), math.sin(a), 0]); n = np.array([math.sin(a), math.cos(a), 0])
    Sg = lambda c: (c[0] - T.G0[0]) * d[0] + (c[1] - T.G0[1]) * d[1]; V = lambda c: (c[0] - T.G0[0]) * n[0] + (c[1] - T.G0[1]) * n[1]
    C = (150 * S.UH - S.hand(F_D, .35)[1]) / 168.0
    LOADS.append((lambda c, m: near(V(c), -T.HG) & (n @ m < -.9) & (np.abs(Sg(c) - 60) < 18), 150 * n, "fingers, 150 N squeeze"))
    b = math.radians(T.BETA_C); nl = np.array([math.sin(b), math.cos(b), 0])
    LOADS.append((lambda c, m: (Sg(c) > 93) & (nl @ m > .98) & (V(c) > 12), -C * nl, "lever on the stop post"))
    FIXES += [(lambda c, m: near(c[2], T.ZB1) & (m[2] < -.9) & (c[0] > T.BAR_X0) & (c[1] < T.YB1), "on the back bar"), (lambda c, m: np.min([np.abs(np.hypot(c[0] - x, c[1] - y) - 2.8) for x, y in T.BODY_SCR], axis=0) < .1, "inserts")]
elif CASE == "backbar":
    LOADS.append((lambda c, m: near(c[2], T.ZB1) & (m[2] > .9) & (np.abs(c[0] - 64.65) < 21.6), (0, 0, -F_D), "board on the anvil"))
    FIXES += [(lambda c, m: near(c[2], T.ZB1) & (m[2] > .9) & (np.hypot(c[0] - hx, c[1] - hy) < 3.2), None), (lambda c, m: near(c[2], T.ZB1) & (m[2] > .9) & (np.min([np.hypot(c[0] - T.XR, c[1] - y) for y in T.YH], axis=0) < 5), "hinge")]
    FIXES[0] = (lambda c, m: (np.hypot(c[0] - hx, c[1] - hy) < 4.0) & (c[2] < T.ZB0 + 2.25) & (np.abs(m[2]) > .2) & (c[2] > T.ZB0 + .05), "flat-head screw's cone")
def run(h, balls=()):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.occ.importShapes(STEP); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", h); gmsh.option.setNumber("Mesh.MeshSizeMin", .45); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 9 if CASE not in ("jaw", "lever") else 7)
    if balls:
        fs = []
        for (x, y, z), r, hs in balls:
            f = gmsh.model.mesh.field.add("Ball")
            for k, v in dict(XCenter=x, YCenter=y, ZCenter=z, Radius=r, VIn=hs, VOut=h, Thickness=r).items(): gmsh.model.mesh.field.setNumber(f, k, v)
            fs.append(f)
        q = gmsh.model.mesh.field.add("Min"); gmsh.model.mesh.field.setNumbers(q, "FieldsList", fs); gmsh.model.mesh.field.setAsBackgroundMesh(q)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    nt, X, _ = gmsh.model.mesh.getNodes(); _, _, co = gmsh.model.mesh.getElements(3); gmsh.finalize()
    X = X.reshape(-1, 3); idx = np.zeros(int(max(nt)) + 1, int); idx[nt.astype(int)] = np.arange(len(nt)); t10 = idx[co[0].astype(int)].reshape(-1, 10); t = t10[:, :4].copy()
    XA = X; MID = {}
    for (i, j), k in zip(((0, 1), (1, 2), (0, 2), (0, 3), (2, 3), (1, 3)), range(4, 10)):
        MID.update(zip(map(tuple, np.sort(t10[:, [i, j]], axis=1)), t10[:, k]))
    used = np.unique(t); rm = -np.ones(len(X), int); rm[used] = np.arange(len(used)); X = X[used]; t = rm[t]
    v = np.einsum("ij,ij->i", np.cross(X[t[:, 1]] - X[t[:, 0]], X[t[:, 2]] - X[t[:, 0]]), X[t[:, 3]] - X[t[:, 0]]); t[v < 0] = t[v < 0][:, [0, 2, 1, 3]]
    m = skfem.MeshTet(X.T.copy(), t.T.copy())
    ed = np.sort(used[m.edges], axis=0); mids = XA[[MID[tuple(q)] for q in ed.T]].T                    # curved elements: rounds are met as rounds, not as facets
    m2 = skfem.MeshTet2.from_mesh(m); dl = m2.doflocs.copy(); mm = dl[:, dl.shape[1] - mids.shape[1]:]
    assert np.abs(mm - m.p[:, m.edges].mean(axis=1)).max() < 1e-6
    cur = mids - mm; ok = np.ones(m.t.shape[1], bool)
    for s_ in (1.0,):
        dl[:, dl.shape[1] - mids.shape[1]:] = mm + s_ * cur
    m2 = skfem.MeshTet2(dl, m2.t); mc = m2
    dj = skfem.MappingIsoparametric(m2, skfem.ElementTetP2()).detDF(skfem.quadrature.get_quadrature(skfem.refdom.RefTet, 2)[0]); badel = np.where((dj <= 0).any(axis=1))[0]
    if len(badel):                                # the few inside-out ones go back to straight edges
        be = np.unique(m.t2e[:, badel]); dl[:, dl.shape[1] - mids.shape[1] + be] = mm[:, be]; mc = skfem.MeshTet2(dl, m2.t)
    print(f"{len(badel)} straightened", end="; ")
    print(f"{CASE}: h {h}{' refined' if balls else ''}: {m.p.shape[1]} nodes, {m.t.shape[1]} tets", flush=True)
    e = skfem.ElementVector(skfem.ElementTetP2()); ib = skfem.Basis(m, e, intorder=2); form = linear_elasticity(*lame_parameters(E, NU)); K = None
    for ch in np.array_split(np.arange(m.t.shape[1]), max(1, m.t.shape[1] // 12000)):
        Kc = skfem.asm(form, skfem.Basis(mc, e, intorder=2, elements=ch)).tocsr(); K = Kc if K is None else K + Kc
    bf = m.boundary_facets(); P = m.p[:, m.facets[:, bf]]; cen = P.mean(axis=1); nr = np.cross((P[:, 1] - P[:, 0]).T, (P[:, 2] - P[:, 0]).T).T
    ar = .5 * np.linalg.norm(nr, axis=0); nr = nr / np.linalg.norm(nr, axis=0); ins = m.p[:, m.t[:, m.f2t[0, bf]]].mean(axis=1); nr[:, np.einsum("ij,ij->j", nr, cen - ins) < 0] *= -1
    f = np.zeros(K.shape[0]); uf = []; info = []
    for sel, F, lab in LOADS:
        s = sel(cen, nr); fi = bf[s]; assert len(fi), lab; uf.append(fi)
        fb = skfem.FacetBasis(m, e, facets=fi, intorder=3)
        if F[0] == "p":                           # normal pressure with the given resultant along an axis
            p = F[2] / -(nr[F[1], s] * ar[s]).sum(); assert p > 0, (lab, p)
            f += skfem.asm(skfem.LinearForm(lambda v, w: -p * (w.n[0] * v[0] + w.n[1] * v[1] + w.n[2] * v[2])), fb)
            rx, ry = cen[0, s] - hx, cen[1, s] - hy; t0 = (-p * (rx * nr[1, s] - ry * nr[0, s]) * ar[s]).sum()      # torque of the pressure alone; friction adds the rest
            q = (math.copysign(F[3], t0) - t0) / (np.hypot(rx, ry) * ar[s]).sum()
            f += skfem.asm(skfem.LinearForm(lambda v, w: q * (-(w.x[1] - hy) * v[0] + (w.x[0] - hx) * v[1]) / np.hypot(w.x[0] - hx, w.x[1] - hy)), fb)
            info.append((lab, f"{abs(F[2]):.0f} N, {p:.1f} MPa over {ar[s].sum():.0f} mm2, torque {t0/1e3:.2f} -> {math.copysign(F[3], t0)/1e3:.2f} N m"))
        else:
            q = np.asarray(F, float) / ar[s].sum()
            f += skfem.asm(skfem.LinearForm(lambda v, w: q[0] * v[0] + q[1] * v[1] + q[2] * v[2]), fb); info.append((lab, f"{np.linalg.norm(F):.0f} N"))
    D = []
    for sel, lab in FIXES:
        fi = bf[sel(cen, nr)]; assert len(fi), lab; uf.append(fi); D.append(ib.get_dofs(facets=fi).all())
    A_, b, u, I = skfem.condense(K, f, D=np.unique(np.concatenate(D))); u[I] = pypardiso.spsolve(A_.tocsr(), b)
    lam, mu = lame_parameters(E, NU); ep = sym_grad(skfem.Basis(mc, e, intorder=2).interpolate(u)); sg = 2 * mu * ep + lam * eye(trace(ep), 3)
    vq = np.sqrt(.5 * ((sg[0, 0] - sg[1, 1])**2 + (sg[1, 1] - sg[2, 2])**2 + (sg[2, 2] - sg[0, 0])**2) + 3 * (sg[0, 1]**2 + sg[1, 2]**2 + sg[0, 2]**2))
    s1 = skfem.Basis(mc, skfem.ElementTetP1(), intorder=2); M1 = skfem.asm(skfem.BilinearForm(lambda a, b, w: a * b), s1).tocsr()
    pr = lambda q: pypardiso.spsolve(M1, skfem.asm(skfem.LinearForm(lambda b, w: w["s"] * b), s1, s=q))
    vm, sz = pr(vq), pr(np.array(sg[2, 2])); nn = np.unique(np.concatenate([m.facets[:, x].ravel() for x in uf]))
    aw = cKDTree(m.p[:, nn].T).query(m.p.T)[0] > (1.0 if CASE != "backbar" else 2.0)
    dp = np.linalg.norm(np.stack([u[ib.nodal_dofs[k]] for k in range(3)]), axis=0)
    return m, vm, sz, aw, dp, info
m, vm, sz, aw, dp, info = run(H)
o = np.argsort(-np.where(aw, vm, -1)); si = []
for i in o:
    p = m.p[:, i]
    if all(np.linalg.norm(p - q) > 7 for q in si): si.append(p)
    if len(si) == 4: break
m, vm, sz, aw, dp, info = run(H, [(tuple(map(float, p)), 3.5, max(H / 2.5, .4)) for p in si])
ia, iz = int(np.argmax(np.where(aw, vm, -1))), int(np.argmax(np.where(aw, sz, -1e9)))
YS = dict(xy=36.0, z=20.0) if CASE != "backbar" else dict(xy=370.0, z=370.0)
res = dict(case=CASE, loads=info, peak=float(vm.max()), away=float(vm[ia]), at=[round(float(x), 1) for x in m.p[:, ia]], across=float(sz[iz]), across_at=[round(float(x), 1) for x in m.p[:, iz]], disp=float(dp.max()), f_in=YS["xy"] / float(vm[ia]), f_across=YS["z"] / max(float(sz[iz]), 1e-9), nodes=int(m.p.shape[1]))
print(json.dumps(res, indent=1)); json.dump(res, open(f"fea_{CASE}{"_use" if USE else ""}.json", "w"), indent=1); np.savez_compressed(f"fea_{CASE}{"_use" if USE else ""}.npz", p=m.p, t=m.t, vm=vm, sz=sz, dp=dp)
