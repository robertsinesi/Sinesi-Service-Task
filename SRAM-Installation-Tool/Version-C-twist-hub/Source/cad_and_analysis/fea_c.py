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
MU = float(os.environ.get("MU", 0.35)); LC = os.environ.get("LC", ""); TAG = os.environ.get("OUT", "") + ("_use" if USE else "") + ("_greased" if MU < .3 else "") + ("_" + LC if LC else "")      # LC: other ways to load the two grips (in, out, stroke, open, side, jam)
NAMES = dict(foot="Foot rail", guide="Jaw block", hub="Lever with twist hub", lever="Lever with twist hub", jaw="Jaw block", hook="Push pads with far hook", latch="Latch slide with finger tab", body="Body with fixed grip", backbar="Back bar", frontbar="Front bar")
H = dict(foot=1.0, guide=1.2, hub=1.5, lever=3.0, jaw=1.5, hook=0.8, latch=1.0, body=3.2, backbar=2.4, frontbar=2.4)[CASE]
E, NU = (2100.0, 0.38) if CASE not in ("frontbar", "backbar", "foot") else (205e3, 0.29)
sol = T.PARTS[NAMES[CASE]]["s"]
if CASE == "hub":                              # the hub alone, cut out of the lever, with a finer mesh
    sol = (sol & T.cylz(*T.HUB, -1.5, 10, 26.0)).solids()[0]
if CASE == "jaw":                              # the threaded ring and its four screws; the guide in front carries only the latch
    sol = max((sol & T.box(-60, -20.0, -20, 20, 0, 10)).solids(), key=lambda q: q.volume)
if CASE == "guide": sol = max((sol & T.box(-26, 20.0, -20, 20, 0, 10)).solids(), key=lambda q: q.volume)      # the latch's channel in front of the ring
if CASE == "hook" and os.environ.get("CUT"): sol = max((sol & T.box(76, 95, -20, 20, 0, 20)).solids(), key=lambda q: q.volume)        # the hook's end only: the rest is glued to the bar anyway
if CASE == "latch" and os.environ.get("CUT"): sol = max((sol & T.box(-22, 20, -20, 40, -10, 20)).solids(), key=lambda q: q.volume)
STEP = f"/tmp/c_{CASE}{os.getpid()}.step"; export_step(sol, STEP)
import gmsh, skfem, pypardiso, scipy.sparse as sps
def SPD(A, b):                                    # symmetric positive definite: half the memory
    q = pypardiso.PyPardisoSolver(mtype=2); U = sps.triu(A, format="csr"); U.sort_indices(); x = q.solve(U, b); q.free_memory(everything=True)
    e = np.linalg.norm(A @ x - b) / np.linalg.norm(b); assert e < 1e-6, e; return x
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import sym_grad, trace, eye
from scipy.spatial import cKDTree
hx, hy = T.HUB
LOADS, FIXES = [], []
def carries(c):                                   # hub teeth whose working flank meets a ring tooth
    q = np.degrees(np.arctan2(c[1] - hy, c[0] - hx)) - T.PH0 - 360 * c[2] / T.LEAD
    r = np.hypot(c[0] - hx, c[1] - hy); mouth = T.ZRH + T.MOUTH * (T.R_TIP + T.CLR + .25 - r) / (T.R_TIP - T.R_ROOT + .35)      # the ring's bevelled mouth touches nothing
    return ~np.isin(np.round(q / (360 / T.NT)).astype(int) % T.NT, T.SKIP) & (c[2] > mouth)
def near(v, a, t=0.05): return np.abs(v - a) < t
if CASE == "lever":
    R = lambda c: np.hypot(c[0] - hx, c[1] - hy)
    a = math.radians(T.BETA_S); d = np.array([-math.cos(a), math.sin(a), 0]); n = np.array([math.sin(a), math.cos(a), 0])
    U = lambda c: (c[0] - hx) * d[0] + (c[1] - hy) * d[1]; V = lambda c: (c[0] - hx) * n[0] + (c[1] - hy) * n[1]
    us = 168.0; Tq = S.hand(F_D, MU)[1]; SQ = 150.0; C = (SQ * S.UH - Tq) / us + 1e-6
    LOADS.append((lambda c, m: near(V(c), T.HG) & (n @ m > .9) & (np.abs(U(c) - S.UH) < 12), -SQ * n, "thumb"))
    LOADS.append((lambda c, m: near(V(c), -T.HG) & (n @ m < -.9) & (np.abs(U(c) - us) < 5), C * n, "stop post"))
    LOADS.append((lambda c, m: (R(c) > T.R_ROOT - .05) & (R(c) < T.R_TIP + .1) & (c[2] > T.ZRH) & (c[2] < T.ZH1 - .45) & (m[2] < -.12) & carries(c), ("p", 2, FH, Tq), "jaw block's thread, normal pressure"))
    if LC in ("in", "out"):                       # thumb 12 mm nearer to the hub, or further out
        uc = S.UH + (12 if LC == "out" else -12); C = (SQ * uc - Tq) / us; LOADS[0] = (lambda c, m: near(V(c), T.HG) & (n @ m > .9) & (np.abs(U(c) - uc) < 12), -SQ * n, "thumb"); LOADS[1] = (LOADS[1][0], C * n, "stop post")
    if LC == "stroke": LOADS[0] = (LOADS[0][0], -40.0 * n, "thumb, sticky thread, not yet on the stop"); LOADS[2] = (LOADS[2][0], ("p", 2, FH, 40.0 * S.UH), LOADS[2][2]); del LOADS[1]
    if LC == "jam":
        h_, T_, F_ = S.hand(S.card_force(T.OVER, 4), MU); LOADS[0] = (LOADS[0][0], -h_ * n, "thumb, 4 mm in the way"); LOADS[2] = (LOADS[2][0], ("p", 2, F_, T_), LOADS[2][2]); LOADS[1] = (lambda c, m: (np.hypot(U(c) - T.RS_U, V(c) - T.RS_V) < 6) & (np.abs(m[2]) < .3) & (n @ m < -.5) & (c[2] < T.ZLEV), n * (h_ * S.UH - T_) / T.RS_U, "return spring")
    if LC in ("open", "side"):
        top = lambda c, m: near(V(c), 28.5) & (n @ m < -.9) & (np.abs(U(c) - S.UH) < 12)
        ao = math.radians(T.BETA_O); X_, Y_ = T.XE_, 15.3; us_ = -(X_ - hx) * math.cos(ao) + (Y_ - hy) * math.sin(ao); vs_ = (X_ - hx) * math.sin(ao) + (Y_ - hy) * math.cos(ao); e_ = np.array([math.cos(ao), -math.sin(ao)]); arm = us_ * e_[1] - vs_ * e_[0]; Fo = -30.0 * S.UH / arm
        LOADS[:] = [(top, 30.0 * n, "pulled open, 30 N"), (lambda c, m: (np.hypot(U(c) - us_, V(c) - vs_) < 1.8) & (c[2] < T.ZLEV + .05) & (np.abs(m[2]) < .3), Fo * (e_[0] * d + e_[1] * n), "open stop on the foot rail's end")] if LC == "open" else [(top, (0, 0, -10.0), "10 N sideways")]
    FIXES += [(lambda c, m: near(R(c), 3.3, .12) & (c[2] < 5.2), "bore on the standoff"), (lambda c, m: near(c[2], T.ZSEAT - .08) & (R(c) < 4.8), "washer")]
    if LC == "side" and os.environ.get("REST"): FIXES.append((lambda c, m: near(c[2], T.ZH0) & (m[2] < -.9) & (c[1] > 11.5) & (c[1] < 14.4) & (R(c) > 10), "underside on the back bar's edge"))
elif CASE == "hub":
    R = lambda c: np.hypot(c[0] - hx, c[1] - hy)
    LOADS.append((lambda c, m: (R(c) > T.R_ROOT - .05) & (R(c) < T.R_TIP + .1) & (c[2] > T.ZRH) & (c[2] < T.ZH1 - .45) & (m[2] < -.12) & carries(c), ("p", 2, FH, S.hand(F_D, MU)[1]), "jaw block's thread, normal pressure"))
    FIXES += [(lambda c, m: near(c[2], T.ZSEAT - .08) & (R(c) < 4.8), "washer"), (lambda c, m: near(c[2], -1.5) & (m[2] < -.9), "cut from the lever")]
elif CASE == "jaw":
    R = lambda c: np.hypot(c[0] - hx, c[1] - hy)
    LOADS.append((lambda c, m: (R(c) > T.R_ROOT + .2) & (R(c) < T.R_TIP + .5) & (c[2] < T.ZH1 - .45) & (c[2] > T.ZRH + .6) & (m[2] > .12), ("p", 2, -(S.hand(S.card_force(T.OVER, 4), MU)[2] if LC == "jam" else FH), S.hand(S.card_force(T.OVER, 4) if LC == "jam" else F_D, MU)[1]), "hub's thread, normal pressure"))
    FIXES.append((lambda c, m: near(c[2], T.ZSCR) & (np.min([np.hypot(c[0] - x, c[1] - y) for x, y in T.SCR3], axis=0) < 2.86), "screw heads"))
elif CASE == "hook":
    Fh = 40 * (64 - 13.4) / (84.6 - 13.4)
    LOADS.append((lambda c, m: near(c[2], T.LEDGE) & (m[2] > .9) & (c[0] > 84), (0, 0, -Fh), "card's far end, 40 N pull-off"))
    FIXES.append((lambda c, m: near(c[2], T.ZF0) & (m[2] > .9), "glued to the front bar"))
elif CASE == "latch":
    LOADS.append((lambda c, m: near(c[2], 4.54) & (m[2] > .9) & (c[0] > 12.65), (0, 0, -40 * (84.6 - 64) / (84.6 - 13.4)), "card's near end"))
    FIXES += [(lambda c, m: near(c[2], T.SLZ) & (m[2] < -.9) & (np.hypot(c[0] - T.LSX, c[1] - T.LSY) < 3.5) & (c[0] > T.LSX), "washer under the screw's head"), (lambda c, m: near(c[2], T.ZF0 - .3) & (m[2] > .9) & (c[0] < T.SLX + 1.5) & (c[0] > T.SLX - .1), "under the bar")]
elif CASE == "foot":
    LOADS.append((lambda c, m: (m[2] < -.9) & (c[2] > 1.0) & (c[2] < 3.0) & (c[0] > 46.6) & (c[0] < 83.0) & (c[1] > 4.0), (0, 0, 40.0), "the board pushes on the shoe, 40 N pull-off"))
    FIXES.append((lambda c, m: (np.abs(m[1]) > .9) & (np.min([np.hypot(c[0] - x, c[2] - T.ZEDGE) for x in T.RAIL_X], axis=0) < 3.4), "clamped by its two screws"))
elif CASE == "body":
    a = math.radians(T.GF); d = np.array([-math.cos(a), math.sin(a), 0]); n = np.array([math.sin(a), math.cos(a), 0])
    Sg = lambda c: (c[0] - T.G0[0]) * d[0] + (c[1] - T.G0[1]) * d[1]; V = lambda c: (c[0] - T.G0[0]) * n[0] + (c[1] - T.G0[1]) * n[1]
    C = (150 * S.UH - S.hand(F_D, MU)[1]) / 168.0
    LOADS.append((lambda c, m: near(V(c), -T.HG) & (n @ m < -.9) & (np.abs(Sg(c) - 60) < 18), 150 * n, "fingers, 150 N squeeze"))
    b = math.radians(T.BETA_C); nl = np.array([math.sin(b), math.cos(b), 0])
    LOADS.append((lambda c, m: (Sg(c) > 93) & (nl @ m > .98) & (V(c) > 12), -C * nl, "lever on the stop post"))
    if LC in ("in", "out"): sc = 60 + (12 if LC == "out" else -12); C = (150 * (S.UH + sc - 60) - S.hand(F_D, MU)[1]) / 168.0; LOADS[0] = (lambda c, m: near(V(c), -T.HG) & (n @ m < -.9) & (np.abs(Sg(c) - sc) < 14), 150 * n, "fingers"); LOADS[1] = (LOADS[1][0], -C * nl, LOADS[1][2])
    if LC in ("open", "side"): LOADS[:] = [(lambda c, m: near(V(c), -29.5) & (n @ m > .9) & (np.abs(Sg(c) - 60) < 14), (-30.0 * n) if LC == "open" else (0, 0, -10.0), "pulled open, 30 N" if LC == "open" else "10 N sideways")]
    FIXES += [(lambda c, m: near(c[2], T.ZB1) & (m[2] < -.9) & (c[0] > T.BAR_X0) & (c[1] < T.YB1), "on the back bar"), (lambda c, m: np.min([np.abs(np.hypot(c[0] - x, c[1] - y) - 2.8) for x, y in T.BODY_SCR], axis=0) < .1, "inserts")]
elif CASE == "backbar":
    LOADS.append((lambda c, m: near(c[2], T.ZB1) & (m[2] > .9) & (np.abs(c[0] - 64.65) < 21.6), (0, 0, -F_D), "board on the anvil"))
    FIXES += [(lambda c, m: near(c[2], T.ZB1) & (m[2] > .9) & (np.hypot(c[0] - hx, c[1] - hy) < 3.2), None), (lambda c, m: near(c[2], T.ZB1) & (m[2] > .9) & (np.min([np.hypot(c[0] - T.XR, c[1] - y) for y in T.YH], axis=0) < 5), "hinge")]
    FIXES[0] = (lambda c, m: (np.hypot(c[0] - hx, c[1] - hy) < 4.0) & (c[2] < T.ZB0 + 2.25) & (np.abs(m[2]) > .2) & (c[2] > T.ZB0 + .05), "flat-head screw's cone")
elif CASE == "frontbar":
    for (x0, x1, y0, y1, _), w in ((( *T.PAD_A, 0), S.fA), ((*T.PAD_B, 0), S.fB)):
        LOADS.append((lambda c, m, x0=x0, x1=x1, y0=y0, y1=y1: near(c[2], T.ZF0) & (m[2] < -.9) & (c[0] > x0) & (c[0] < x1) & (c[1] > y0) & (c[1] < y1), (0, 0, F_D * w), "card's push on a pad"))
    FIXES += [(lambda c, m: (np.min([np.hypot(c[0] - x, c[1] - y) for x, y in T.SCR3[:4]], axis=0) < 1.6) & (np.abs(m[2]) < .3), "threads of the block's screws"), (lambda c, m: (np.min([np.hypot(c[0] - T.XR, c[1] - y) for y in T.YH], axis=0) < 4.6) & (np.abs(m[2]) > .3) & (np.abs(m[2]) < .95), "hinge screws' cones")]
def run(h, balls=()):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.occ.importShapes(STEP); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", h); gmsh.option.setNumber("Mesh.MeshSizeMin", float(os.environ.get("HMIN", .45))); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 9 if CASE not in ("jaw", "lever") else 7)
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
        s = sel(cen, nr); fi = bf[s]; assert len(fi), lab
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
        fi = bf[sel(cen, nr)]; assert len(fi), lab; uf.append(fi)
        if lab == "screw heads":                  # held by stiff springs (as 0.1 mm of plastic), not nailed: no false peak at the edge of the head
            K = K + skfem.asm(skfem.BilinearForm(lambda a, b, w: E / .1 * (a[0] * b[0] + a[1] * b[1] + a[2] * b[2])), skfem.FacetBasis(m, e, facets=fi, intorder=4)).tocsr(); D.append(np.array([], int)); continue
        D.append(ib.get_dofs(facets=fi).all())
    D0 = np.unique(np.concatenate(D)).astype(int); act = np.array([], int)
    if CASE == "jaw":                             # the block's top face can press on the steel bar, not pull: contact found by iteration
        cf_ = bf[near(cen[2], T.ZF0) & (nr[2] > .9)]; cd = np.setdiff1d(ib.get_dofs(facets=cf_).all(["u^3"]), D0); act = cd
    for it in range(25):
        A_, b, u, I = skfem.condense(K, f, D=np.union1d(D0, act)); u[I] = SPD(A_, b)
        if CASE != "jaw": break
        r_ = (K @ u - f); new = np.union1d(act[r_[act] < 0], np.setdiff1d(cd[u[cd] > 1e-6], act))
        if len(np.setxor1d(new, act)) <= 2: break
        act = new
    if CASE == "jaw": print(f"contact: {len(act)} of {len(cd)} points press on the bar with {-(K @ u - f)[act].sum():.0f} N, {it + 1} rounds"); global CONTACT; CONTACT = float(-(K @ u - f)[act].sum())
    lam, mu = lame_parameters(E, NU); ep = sym_grad(skfem.Basis(mc, e, intorder=2).interpolate(u)); sg = 2 * mu * ep + lam * eye(trace(ep), 3)
    vq = np.sqrt(.5 * ((sg[0, 0] - sg[1, 1])**2 + (sg[1, 1] - sg[2, 2])**2 + (sg[2, 2] - sg[0, 0])**2) + 3 * (sg[0, 1]**2 + sg[1, 2]**2 + sg[0, 2]**2))
    s1 = skfem.Basis(mc, skfem.ElementTetP1(), intorder=2); M1 = skfem.asm(skfem.BilinearForm(lambda a, b, w: a * b), s1).tocsr()
    pr = lambda q: pypardiso.spsolve(M1, skfem.asm(skfem.LinearForm(lambda b, w: w["s"] * b), s1, s=q))
    vm, sz = pr(vq), pr(np.array(sg[2, 2])); nn = np.unique(np.concatenate([m.facets[:, x].ravel() for x in uf]))
    aw = cKDTree(m.p[:, nn].T).query(m.p.T)[0] > (1.0 if CASE not in ("frontbar", "backbar", "foot") else 2.0)
    dp = np.linalg.norm(np.stack([u[ib.nodal_dofs[k]] for k in range(3)]), axis=0)
    return m, vm, sz, aw, dp, info
m, vm, sz, aw, dp, info = run(H)
o = np.argsort(-np.where(aw, vm, -1)); si = []
for i in o:
    p = m.p[:, i]
    if all(np.linalg.norm(p - q) > 7 for q in si): si.append(p)
    if len(si) == 4: break
if not os.environ.get("QUICK"): m, vm, sz, aw, dp, info = run(H, [(tuple(map(float, p)), float(os.environ.get("RB", 3.5)), float(os.environ.get("HS", max(H / 2.5, .4)))) for p in si])
ia, iz = int(np.argmax(np.where(aw, vm, -1))), int(np.argmax(np.where(aw, sz, -1e9)))
YS = dict(xy=36.0, z=20.0) if CASE not in ("frontbar", "backbar", "foot") else (dict(xy=370.0, z=370.0) if CASE != "foot" else dict(xy=517.0, z=517.0))
res = dict(case=CASE, loads=info, peak=float(vm.max()), away=float(vm[ia]), at=[round(float(x), 1) for x in m.p[:, ia]], across=float(sz[iz]), across_at=[round(float(x), 1) for x in m.p[:, iz]], disp=float(dp.max()), f_in=YS["xy"] / float(vm[ia]), f_across=YS["z"] / max(float(sz[iz]), 1e-9), nodes=int(m.p.shape[1]))
print(json.dumps(res, indent=1)); json.dump(res, open(f"fea_{CASE}{TAG}.json", "w"), indent=1); np.savez_compressed(f"fea_{CASE}{TAG}.npz", p=m.p, t=m.t, vm=vm, sz=sz, dp=dp)
