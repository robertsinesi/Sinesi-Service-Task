"""Finite-element check of the main printed parts of version B (16 Dec 2026): lever, moving grip, frame.

python3 fea/printed_fea.py lever|grip|frame [mesh_mm]   (run from the model folder; gmsh, scikit-fem, pypardiso)
-> fea/printed_fea_<part>.json   peak von Mises (anywhere, and away from loads and supports), peak stress across the layers
-> fea/printed_vm_<part>.npz      nodes, tets, von Mises per node (drawn by fea/printed_figure.py)

Linear elastic PETG (E 2100 MPa, nu 0.38), quadratic tetrahedra, two passes: a first mesh, then the same part meshed again with
elements half the size around the places where the first pass found the highest stress (away from loads and supports).
The parts print flat (x-y plane on the bed), so the layers lie in x-y and sigma_zz is the stress across them. Loads are the force
analysis's design cases (docs/fa_calc.py), each spread uniformly over the face it acts on; a pin pushes on the half of its hole
that faces the load.
  lever: highest limiter preload, full give, dry: limiter spring down on the pocket floor, return spring up under the arm,
         slider pin on the short arm's slot; held at the pivot hole.
  grip:  150 N squeeze at the grips' middle after the grip has landed: hand down on the grip, limiter spring up under the
         insert, landing force up at the stop; held at the two hinge-plate holes.
  frame: the same squeeze (fingers up under the fixed grip, landing down on the stop boss, return spring down on the grip,
         pivot pin on the ears) with the card seated at 84.4 N (slider pushing the channel's wall; the rail tipping on the tower's face:
         its two screws pull, its end presses, and the block pulls it off the tower by the slider's push); held where it is clamped
         to the back jaw. What is left over (the slider's friction) is taken by the clamp."""
import sys, os, json, math, io, contextlib
os.environ.setdefault("SRAM_THREADS", "0"); os.environ["SRAM_VARIANT"] = "limiter"
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "docs")); os.chdir(ROOT)
PART = sys.argv[1]
H = float(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] != "--export" else {"lever": 1.4, "grip": 1.8, "frame": 3.6}[PART]
STEP = f"/tmp/printed_{PART}.step"; CONST = f"/tmp/printed_{PART}_const.json"
if "--export" in sys.argv:                       # child process: build the model, write the part's STEP and the model's constants, and quit
    sys.argv = ["x", "/tmp/fea_model_B"]; os.makedirs("/tmp/fea_model_B", exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        import sram_tool as ST
    from build123d import export_step
    name = {"lever": "Lever (", "grip": "Moving grip", "frame": "Frame +"}[PART]
    solid = next(p["solid"] for p in ST.PARTS if p["name"].startswith(name) and p["group"] == "d2")
    export_step(solid.clean(), STEP)
    NAMES = "CLAMP FG_Y0 FG_Y1 GP_KD GS_X GS_YBOT MG_Y0 MG_Y1 PIV RAILZ RAIL_Y RAIL_Z1 RS_OD RS_X RS_YT SS_INS_BOT STOP_X STOP_Y SZ1 TONGUE TOWER_X ZM"
    K = {k: getattr(ST, k) for k in NAMES.split()}
    K["_ZMIN"] = solid.bounding_box().min.Z
    json.dump(K, open(CONST, "w")); sys.exit(0)
import subprocess, types
subprocess.run([sys.executable, os.path.abspath(__file__), PART, "--export"], check=True)   # the model stays out of this process's memory
_K = json.load(open(CONST)); ST = types.SimpleNamespace(**{k: tuple(tuple(x) if isinstance(x, list) else x for x in v) if isinstance(v, list) else v for k, v in _K.items()})
from fa_calc import calc
C = calc(); IN = C["IN"]; G = C["geo"]
import numpy as np, gmsh, skfem, pypardiso
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import sym_grad, trace, eye
from scipy.spatial import cKDTree
E, NU = 2100.0, 0.38
BIG = int(os.environ.get('FEA_BIG', 10 ** 9))
CURV = {"lever": 10, "grip": 10, "frame": 5}[PART]                                          # elements per full circle on curved edges          # unknowns above which the iterative solver is used

# ------------------------------------------------------------------ loads and supports (selectors on boundary facets: centroid cc, outward normal nn)
LOADS, FIXES = [], []
def load(sel, F, label, half=False):
    F = np.asarray(F, float)
    if half:
        base = sel; sel = lambda cc, nn, b=base, d=F / np.linalg.norm(F): b(cc, nn) & (np.einsum("ij,i->j", nn, d) < -0.3)
    LOADS.append((sel, F, label))
def fix(sel, label):
    FIXES.append((sel, label))
def hole(ax, c, r, lo, hi, tol=0.3):
    k = "xyz".index(ax); o = [i for i in range(3) if i != k]
    return lambda cc, nn: (np.abs(np.hypot(cc[o[0]] - c[0], cc[o[1]] - c[1]) - r) < tol) & (cc[k] > lo) & (cc[k] < hi) & (np.abs(nn[k]) < 0.3)

piv = ST.PIV; zm = ST.ZM
if PART == "lever":
    c = C["case"]["B_lever"]; S = c["S"]; Frs = C["springs"]["rs"]["F_seat"]
    load(lambda cc, nn: (np.abs(cc[1] - ST.GS_YBOT) < 0.05) & (nn[1] > 0.9) & (np.hypot(cc[0] - ST.GS_X, cc[2] - zm) < ST.GP_KD / 2), (0, -S, 0), "limiter spring on the pocket floor")
    load(lambda cc, nn: (np.abs(cc[1] - ST.RS_YT) < 0.05) & (nn[1] < -0.9) & (np.hypot(cc[0] - ST.RS_X, cc[2] - zm) < ST.RS_OD / 2 + 0.2), (0, Frs, 0), "return spring under the arm")
    load(lambda cc, nn: (np.hypot(cc[0] - G["spin"][0], cc[1] - G["spin"][1]) < 3.2) & (np.abs(nn[2]) < 0.3) & (np.hypot(cc[0] - piv[0], cc[1] - piv[1]) > 15), (-c["Ftx"], -c["Fty"], 0), "slider pin on the arm's slot", half=True)
    fix(hole("z", piv, 2.65, -50, 50), "pivot hole")
elif PART == "grip":
    h = [r for r in C["B"]["hands"] if abs(r["xh"] - G["xH"]) < 1e-6][0]; F = IN["F_sq"]; q = h["sq"][F]; S1 = C["B"]["S1"]
    load(lambda cc, nn: (np.abs(cc[1] - ST.MG_Y1) < 0.05) & (nn[1] > 0.9) & (np.abs(cc[0] - G["xH"]) < 10), (0, -F, 0), "hand on the grip")
    load(lambda cc, nn: (np.abs(cc[1] - ST.SS_INS_BOT) < 0.05) & (nn[1] < -0.9) & (np.hypot(cc[0] - ST.GS_X, cc[2] - zm) < 5.5), (0, S1, 0), "limiter spring, through the insert")
    load(lambda cc, nn: (np.abs(cc[1] - ST.MG_Y0) < 0.05) & (nn[1] < -0.9) & (cc[0] > ST.STOP_X[0]) & (cc[0] < ST.STOP_X[1]), (0, q["C"], 0), "landing on the stop boss")
    fix(hole("z", piv, 2.65, -50, 50), "hinge-plate holes on the pivot pin")
else:
    h = [r for r in C["B"]["hands"] if abs(r["xh"] - G["xH"]) < 1e-6][0]; F = IN["F_sq"]; q = h["sq"][F]; S1 = C["B"]["S1"]
    cl = C["case"]["B_lever"]; Frs = C["springs"]["rs"]["F_seat"]; Fc = C["B"]["Fc1"]; gB = C["guide"]["rows"]["B"]
    load(lambda cc, nn: (np.abs(cc[1] - ST.FG_Y0) < 0.05) & (nn[1] < -0.9) & (np.abs(cc[0] - G["xH"]) < 10), (0, F, 0), "fingers under the fixed grip")
    load(lambda cc, nn: (np.abs(cc[1] - ST.STOP_Y) < 0.05) & (nn[1] > 0.9) & (cc[0] > ST.STOP_X[0]) & (cc[0] < ST.STOP_X[1]), (0, -q["C"], 0), "grip landing on the stop boss")
    load(lambda cc, nn: (np.abs(cc[1] - ST.FG_Y1) < 0.05) & (nn[1] > 0.9) & (np.hypot(cc[0] - ST.RS_X, cc[2] - zm) < ST.RS_OD / 2 + 0.2) & (np.hypot(cc[0] - ST.RS_X, cc[2] - zm) > 2.9), (0, -Frs, 0), "return spring on the fixed grip")
    pin_on_lever = np.array([cl["Ftx"], S1 - Frs + cl["Fty"], 0.0]); pin_on_grip = np.array([0.0, q["RG"], 0.0])
    load(hole("z", piv, 2.45, -50, 50), -(pin_on_lever + pin_on_grip), "pivot pin on the ears", half=True)
    zw = ST.SZ1 + 0.3
    load(lambda cc, nn: (np.abs(cc[2] - zw) < 0.05) & (nn[2] < -0.9) & (np.abs(cc[0] - ST.TONGUE[0]) < 6), (0, 0, Fc), "slider on the guide channel's wall")
    T = C["guide"]; d = T["rail_d"]; MP = gB["MP"] * 1000; MY = gB["MY"] * 1000; sd2 = d[0] ** 2 + d[1] ** 2
    rz = ST.RAILZ; ry = ST.RAIL_Y; tx = ST.TOWER_X[1]
    if os.environ.get("RAIL", "tip") == "tip":    # the rail tips on its end (the force analysis's method, the worst case)
        for zi, di in zip(rz, d):
            load(hole("x", (ry, zi), 2.0, tx - 12, tx + 0.01), (MP * di / sd2, MY / (rz[1] - rz[0]) * (1 if zi == rz[0] else -1), 0), f"rail screw insert at z {zi:g}")
        push = MP * (d[0] + d[1]) / sd2 - gB["Fx"]      # the screws pull MP d / sum d^2 each; the block also pulls the rail off the tower by Fx
        load(lambda cc, nn: (np.abs(cc[0] - tx) < 0.05) & (nn[0] > 0.9) & (cc[2] > ST.RAIL_Z1 - 6) & (cc[2] < ST.RAIL_Z1) & (np.abs(cc[1] - ry) < 4.5), (-push, 0, 0), "rail's end pressing on the tower")
    else:                                          # RAIL=flat: the rail's moment as a pressure varying linearly along its seat (no tipping), screws in shear only
        z0r, z1r = 1.0, ST.RAIL_Z1; n = 12; zc = (z0r + z1r) / 2; edges = np.linspace(z0r, z1r, n + 1); mids = (edges[:-1] + edges[1:]) / 2
        w = mids - zc; kk = MP / np.sum(w * (mids - zc))
        for k_ in range(n):
            Fk = kk * w[k_] + gB["Fx"] / n
            load(lambda cc, nn, a_=edges[k_], b_=edges[k_ + 1]: (np.abs(cc[0] - tx) < 0.05) & (nn[0] > 0.9) & (cc[2] >= a_) & (cc[2] < b_) & (np.abs(cc[1] - ry) < 4.5), (Fk, 0, 0), f"rail seat strip {k_}")
        for zi in rz:
            load(hole("x", (ry, zi), 2.0, tx - 12, tx + 0.01), (0, MY / (rz[1] - rz[0]) * (1 if zi == rz[0] else -1), 0), f"rail screw insert at z {zi:g} (shear)")
    for cx, cy, _ in ST.CLAMP:
        fix(hole("z", (cx, cy), 2.25, -50, 50), f"clamp screw hole at x {cx:g}")
    fix(lambda cc, nn: (cc[2] < ST._ZMIN + 0.05) & (nn[2] < -0.9), "underside of the base on the back jaw")


def run(h, balls=()):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.occ.importShapes(STEP); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", h); gmsh.option.setNumber("Mesh.MeshSizeMin", min(h / 4, 0.3))
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", CURV)
    if balls:
        fs = []
        for (bx, by, bz), r, hs in balls:
            f_ = gmsh.model.mesh.field.add("Ball")
            for k, v in dict(XCenter=bx, YCenter=by, ZCenter=bz, Radius=r, VIn=hs, VOut=h, Thickness=r).items():
                gmsh.model.mesh.field.setNumber(f_, k, v)
            fs.append(f_)
        mn = gmsh.model.mesh.field.add("Min"); gmsh.model.mesh.field.setNumbers(mn, "FieldsList", fs)
        gmsh.model.mesh.field.setAsBackgroundMesh(mn)
    gmsh.model.mesh.generate(3)
    nt, xyz, _ = gmsh.model.mesh.getNodes(); _, _, conn = gmsh.model.mesh.getElements(3); gmsh.finalize()
    xyz = xyz.reshape(-1, 3); idx = {t: i for i, t in enumerate(nt)}
    tets = np.array([idx[t] for t in conn[0]]).reshape(-1, 4)
    used = np.unique(tets); remap = -np.ones(len(xyz), int); remap[used] = np.arange(len(used)); xyz = xyz[used]; tets = remap[tets]
    v = np.einsum("ij,ij->i", np.cross(xyz[tets[:, 1]] - xyz[tets[:, 0]], xyz[tets[:, 2]] - xyz[tets[:, 0]]), xyz[tets[:, 3]] - xyz[tets[:, 0]])
    tets[v < 0] = tets[v < 0][:, [0, 2, 1, 3]]
    m = skfem.MeshTet(xyz.T.copy(), tets.T.copy())
    print(f"{PART}: mesh {h} mm{' + refined' if balls else ''}: {m.p.shape[1]} nodes, {m.t.shape[1]} tets", flush=True)
    e = skfem.ElementVector(skfem.ElementTetP2()); ib = skfem.Basis(m, e, intorder=2)
    form = linear_elasticity(*lame_parameters(E, NU)); K = None
    for ch in np.array_split(np.arange(m.t.shape[1]), max(1, m.t.shape[1] // 12000)):
        Kc = skfem.asm(form, skfem.Basis(m, e, intorder=2, elements=ch)).tocsr(); K = Kc if K is None else K + Kc; del Kc
    bf = m.boundary_facets(); P_ = m.p[:, m.facets[:, bf]]; cen = P_.mean(axis=1)
    nrm = np.cross((P_[:, 1] - P_[:, 0]).T, (P_[:, 2] - P_[:, 0]).T).T
    area = 0.5 * np.linalg.norm(nrm, axis=0); nrm = nrm / np.linalg.norm(nrm, axis=0)
    inside = m.p[:, m.t[:, m.f2t[0, bf]]].mean(axis=1); nrm[:, np.einsum("ij,ij->j", nrm, cen - inside) < 0] *= -1
    f = np.zeros(K.shape[0]); used_f = []; info = []
    for sel, F, label in LOADS:
        s = sel(cen, nrm); fi = bf[s]; a = area[s].sum(); assert len(fi) and a > 0, label
        t = F / a
        f += skfem.asm(skfem.LinearForm(lambda v, w: t[0] * v[0] + t[1] * v[1] + t[2] * v[2]), skfem.FacetBasis(m, e, facets=fi, intorder=3))
        used_f.append(fi); info.append(dict(label=label, F=[round(float(x), 2) for x in F], area=round(float(a), 1)))
    Dl = []
    for sel, label in FIXES:
        s = sel(cen, nrm); fi = bf[s]; assert len(fi), label; used_f.append(fi); Dl.append(ib.get_dofs(facets=fi).all())
    D = np.unique(np.concatenate(Dl))
    A, bb, u, I = skfem.condense(K, f, D=D)
    if A.shape[0] < BIG:                                                                    # direct solve
        u[I] = pypardiso.spsolve(A.tocsr(), bb)
    else:                                                                                   # too big to factor in memory: CG with smoothed-aggregation AMG
        import pyamg                                                                        # (3 x 3 blocks per point, rigid-body modes as the near null space)
        X = ib.doflocs; c = np.arange(X.shape[1]) % 3; Bf = np.zeros((X.shape[1], 6))
        for k in range(3):
            Bf[c == k, k] = 1.0
        x_, y_, z_ = X
        Bf[c == 0, 3], Bf[c == 1, 3] = -y_[c == 0], x_[c == 1]
        Bf[c == 1, 4], Bf[c == 2, 4] = -z_[c == 1], y_[c == 2]
        Bf[c == 0, 5], Bf[c == 2, 5] = z_[c == 0], -x_[c == 2]
        del K
        ml = pyamg.smoothed_aggregation_solver(A.tobsr(blocksize=(3, 3)), B=Bf[I], symmetry="hermitian", strength=("symmetric", {"theta": 0.0}), smooth=("energy", {"krylov": "cg", "maxiter": 2}), presmoother=("block_gauss_seidel", {"sweep": "symmetric"}), postsmoother=("block_gauss_seidel", {"sweep": "symmetric"}), max_coarse=600)
        res = []; u[I] = ml.solve(bb, tol=1e-10, accel="cg", maxiter=1500, residuals=res)
        print(f"  AMG-CG: {len(res)} iterations, residual {res[-1] / res[0]:.1e}", flush=True)
        assert res[-1] / res[0] < 1e-8
    del A
    lam, mu = lame_parameters(E, NU)
    eps = sym_grad(ib.interpolate(u)); sig = 2 * mu * eps + lam * eye(trace(eps), 3)
    vmq = np.sqrt(0.5 * ((sig[0, 0] - sig[1, 1]) ** 2 + (sig[1, 1] - sig[2, 2]) ** 2 + (sig[2, 2] - sig[0, 0]) ** 2) + 3 * (sig[0, 1] ** 2 + sig[1, 2] ** 2 + sig[0, 2] ** 2))
    s1 = skfem.Basis(m, skfem.ElementTetP1(), intorder=2)
    M1 = skfem.asm(skfem.BilinearForm(lambda a, b, w: a * b), s1).tocsr()
    proj = lambda q: pypardiso.spsolve(M1, skfem.asm(skfem.LinearForm(lambda b, w: w["s"] * b), s1, s=q))
    vm = proj(vmq); szz = proj(np.array(sig[2, 2]))
    near = np.unique(np.concatenate([m.facets[:, fi].ravel() for fi in used_f]))
    away = cKDTree(m.p[:, near].T).query(m.p.T)[0] > 1.5
    disp = np.linalg.norm(np.stack([u[ib.nodal_dofs[k]] for k in range(3)]), axis=0)
    return m, vm, szz, away, disp, info


m, vm, szz, away, disp, info = run(H)
# second pass: refine around the four highest-stress places away from loads and supports (at least 8 mm apart)
order = np.argsort(-np.where(away, vm, -1)); sites = []
for i in order:
    p = m.p[:, i]
    if all(np.linalg.norm(p - q) > 8 for q in sites):
        sites.append(p)
    if len(sites) == 4:
        break
first = dict(nodes=int(m.p.shape[1]), peak_vm_away=float(np.max(np.where(away, vm, 0))))
m, vm, szz, away, disp, info = run(H, [(tuple(map(float, p)), 4.0, max(H / 2, 0.5)) for p in sites])
i_all = int(np.argmax(vm)); i_away = int(np.argmax(np.where(away, vm, -1))); i_z = int(np.argmax(np.where(away, szz, -1e9)))
res = dict(part=PART, mesh_mm=H, refined=[[round(float(x), 1) for x in p] for p in sites], first_pass=first,
           nodes=int(m.p.shape[1]), tets=int(m.t.shape[1]), E=E, nu=NU, loads=info,
           peak_vm=float(vm[i_all]), peak_at=[round(float(x), 2) for x in m.p[:, i_all]],
           peak_vm_away=float(vm[i_away]), peak_away_at=[round(float(x), 2) for x in m.p[:, i_away]],
           peak_szz_away=float(szz[i_z]), peak_szz_at=[round(float(x), 2) for x in m.p[:, i_z]],
           max_disp=float(disp.max()), max_disp_at=[round(float(x), 2) for x in m.p[:, int(np.argmax(disp))]])
print(json.dumps({k: v for k, v in res.items() if k != "loads"}, indent=1))
SUF = "" if os.environ.get("RAIL", "tip") == "tip" else "_" + os.environ["RAIL"]
json.dump(res, open(os.path.join(HERE, f"printed_fea_{PART}{SUF}.json"), "w"), indent=1)
np.savez_compressed(os.path.join(HERE, f"printed_vm_{PART}{SUF}.npz"), p=m.p, t=m.t, vm=vm, szz=szz, away=away)
