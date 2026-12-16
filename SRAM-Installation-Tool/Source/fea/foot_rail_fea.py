"""Finite-element check of the foot rail under a card pull-off (linear elastic, 304 stainless).

python3 fea/foot_rail_fea.py [F_newton] [mesh_mm]      (run from the model folder; needs gmsh, scikit-fem, meshio)
-> fea/foot_rail_fea.json   peak von Mises stress and where, reactions, tip lift
-> fea/foot_rail_vm.npz      nodes, P2 tets (corner nodes), von Mises per node: drawn by the force analysis

Model: the foot rail solid exactly as sram_tool.py builds it. Supports, all one-sided (contact iterations):
  - frame base under the tail (x <= -12.5): pushes up only;
  - the two clamp nuts (x = -36, -23.5) and the tower over the tail (x -66..-52): push down only, on their footprints;
  - the three clamp screws hold the rail in x and y at their holes.
Load: the board pushes up on the underside of the flange over the length of the connector (x 45.1..82.9), uniform, F in total."""
import sys, os, json, math
os.environ.setdefault("SRAM_THREADS", "0")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); os.chdir(ROOT)
F = float(sys.argv[1]) if len(sys.argv) > 1 else 40.0
H = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
_argv = sys.argv; sys.argv = ["x", "/tmp/fea_model"]; os.makedirs("/tmp/fea_model", exist_ok=True)
import sram_tool as ST
sys.argv = _argv
from build123d import export_step
import numpy as np, gmsh, meshio
import skfem
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import sym_grad, trace, ddot, eye

foot = next(p["solid"] for p in ST.PARTS if p["name"].startswith("Foot rail"))
step = "/tmp/foot_rail.step"; export_step(foot, step)
gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
gmsh.model.occ.importShapes(step); gmsh.model.occ.synchronize()
gmsh.option.setNumber("Mesh.MeshSizeMax", H); gmsh.option.setNumber("Mesh.MeshSizeMin", H / 3)
gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 12)
# finer near the critical corner (the bridge leaving the frame edge): FEA_FINE = size there (mm)
if os.environ.get("FEA_FINE"):
    hf = float(os.environ["FEA_FINE"])
    fb_ = gmsh.model.mesh.field.add("Box")
    for k_, v_ in dict(VIn=hf, VOut=H, XMin=-17, XMax=-8, YMin=5, YMax=14.5, ZMin=0, ZMax=8, Thickness=4).items():
        gmsh.model.mesh.field.setNumber(fb_, k_, v_)
    gmsh.model.mesh.field.setAsBackgroundMesh(fb_)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    gmsh.option.setNumber("Mesh.MeshSizeMin", hf / 2)
import time as _t; _t0 = _t.time()
gmsh.model.mesh.generate(3)
print("meshed", round(_t.time() - _t0, 1), "s", flush=True)
nt, xyz, _ = gmsh.model.mesh.getNodes()
et, tags, conn = gmsh.model.mesh.getElements(3)
gmsh.finalize()
xyz = xyz.reshape(-1, 3); idx = {t: i for i, t in enumerate(nt)}
tets = np.array([idx[t] for t in conn[0]]).reshape(-1, 4)
# drop unused nodes
used = np.unique(tets); remap = -np.ones(len(xyz), int); remap[used] = np.arange(len(used))
xyz = xyz[used]; tets = remap[tets]
# positive orientation
v = np.einsum("ij,ij->i", np.cross(xyz[tets[:, 1]] - xyz[tets[:, 0]], xyz[tets[:, 2]] - xyz[tets[:, 0]]), xyz[tets[:, 3]] - xyz[tets[:, 0]])
tets[v < 0] = tets[v < 0][:, [0, 2, 1, 3]]
m = skfem.MeshTet(xyz.T.copy(), tets.T.copy())
print(f"mesh: {m.p.shape[1]} nodes, {m.t.shape[1]} tets", flush=True)
E, nu = 193e3, 0.29
e = skfem.ElementVector(skfem.ElementTetP2())
ib = skfem.Basis(m, e, intorder=4)
_t0 = _t.time(); K = skfem.asm(linear_elasticity(*lame_parameters(E, nu)), ib); print("assembled", K.shape, round(_t.time() - _t0, 1), "s", flush=True)
ndof = K.shape[0]
# component of every dof (corner and edge-midpoint dofs)
comp = np.zeros(ndof, int)
for k in range(3):
    comp[ib.nodal_dofs[k]] = k; comp[ib.edge_dofs[k]] = k
loc = ib.doflocs                                  # (3, ndof): location of each dof
vert = np.zeros(ndof, bool); vert[ib.nodal_dofs.ravel()] = True     # corner-node dofs
x, y, z = loc
tol = 1e-3
bottom = np.abs(z - ST.FOOT_Z0) < tol                 # 15 Dec evening: the wall's lower edge and the flange's underside are at FOOT_Z0 (was 0.3)
top = np.abs(z - (ST.FOOT_Z0 + ST.FOOT_T)) < tol
# load: upward pressure on the flange underside over the connector length
fb = skfem.FacetBasis(m, e, facets=m.facets_satisfying(lambda p: (np.abs(p[2] - ST.FOOT_Z0) < tol) & (p[0] > 45.1) & (p[0] < 82.9) & (p[1] > 4.0 - tol), boundaries_only=True), intorder=4)
area = skfem.asm(skfem.Functional(lambda w: 1.0 + 0 * w.x[0]), fb)
q = F / area
@skfem.LinearForm
def press(v, w):
    return q * v[2]
f = skfem.asm(press, fb)
# supports: two bounding cases, no contact iteration (a one-sided contact set on P2 elements chatters)
#   clamped: the rail is held completely where it enters the frame (every node with x <= BX), the stiffest possible root;
#   nuts:    it is held only where it is clamped through: under the two nuts and under the tower (top and bottom faces of
#            their footprints), and nowhere else on the frame base, so the tail between them bends freely: the softest root.
CASE = os.environ.get("FEA_CASE", "nuts")
import pypardiso
def SOLVER(A, b, **kw):
    return pypardiso.spsolve(A.tocsr(), b)
XB = -23.5 - 3.5                                 # rear edge of the front nut's footprint
if CASE == "clamped":
    fix = x <= ST.BX + tol
    for tx, tz in getattr(ST, "TAB_SCREWS", ()):
        fix |= (np.abs(y - ST.WALL_Y0) < tol) & (np.hypot(x - tx, z - tz) <= 3.5)
elif CASE == "contact":
    # the realistic case: under the two nuts, the two hold-down heads and the tower the rail is clamped on both faces (preloaded screws:
    # the clamp does not open); everywhere else on the frame base it lies on a PETG bed that can only push (Winkler foundation,
    # k = E / h = 2100 / 6.4 N/mm3 over the area each corner node carries), switched off wherever the rail lifts (iterated).
    foot_pr = np.zeros(ndof, bool)
    for (nx, ny) in [(-36.0, -4.0), (-23.5, -4.0)]:
        foot_pr |= (top | bottom) & (np.hypot(x - nx, y - ny) <= 3.5) & (np.hypot(x - nx, y - ny) >= 2.25 - tol)
    for (nx, ny) in getattr(ST, "HOLD", ()):
        foot_pr |= (top | bottom) & (np.hypot(x - nx, y - ny) <= 2.85) & (np.hypot(x - nx, y - ny) >= 1.7 - tol)
    foot_pr |= (top | bottom) & (x >= -66 - tol) & (x <= -52 + tol)
    holes = np.zeros(ndof, bool)
    for hx, hy, _ in ST.CLAMP:
        holes |= (np.abs(np.hypot(x - hx, y - hy) - 2.25) < 0.05) & (comp < 2)
    fix = (foot_pr & (comp == 2)) | holes
    # 15 Dec: the tab bolted to the back jaw's edge: clamped (all three directions) under the washers, held in x and z at the hole walls
    for tx, tz in getattr(ST, "TAB_SCREWS", ()):
        rr = np.hypot(x - tx, z - tz)
        fix |= (np.abs(y - ST.WALL_Y0) < tol) & (rr <= 3.5) & (rr >= 1.7 - tol)
        fix |= (np.abs(rr - 1.7) < 0.05) & (comp != 1)
    # nodal areas of the base contact (P1 lumping on the bottom facets behind the frame edge)
    vb = vert & (comp == 2) & bottom & (x <= ST.BX + tol) & ~foot_pr
    fbb = skfem.FacetBasis(m, skfem.ElementTetP1(), facets=m.facets_satisfying(lambda p: (np.abs(p[2] - ST.FOOT_Z0) < tol) & (p[0] <= ST.BX + tol), boundaries_only=True))
    area_n = skfem.asm(skfem.LinearForm(lambda v, w: v), fbb)          # per mesh node
    node_of = {}                                                         # z dof of a vertex -> its mesh node
    for k_node in range(m.p.shape[1]):
        node_of[ib.nodal_dofs[2][k_node]] = k_node
    cand = np.where(vb)[0]
    kspr = np.array([2100.0 / 6.4 * area_n[node_of[d]] for d in cand])
    import scipy.sparse as sp
    act = np.ones(len(cand), bool)
    D = np.where(fix)[0]
    for it in range(40):
        Kc = K + sp.csr_matrix((kspr * act, (cand, cand)), shape=K.shape)
        u = skfem.solve(*skfem.condense(Kc, f, D=D), solver=SOLVER)
        new = u[cand] < 0                                                # pressed into the bed
        print(f"  contact iteration {it + 1}: {int(act.sum())} -> {int(new.sum())} nodes on the bed", flush=True)
        if np.array_equal(new, act):
            break
        act = new
    r = Kc @ u - f
    BASE_CHECK = dict(on_bed=int(act.sum()), bed_force=float((kspr * act * -u[cand]).sum()), iterations=it + 1)
elif CASE == "seated":
    # the realistic case: in front of the front nut the rail lifts off the frame base (free); under the nut footprints and the
    # tower it is clamped; behind the front nut it is pressed onto the base (held in z). The base reactions are checked afterwards:
    # they must all push up (compression), else the assumption is wrong.
    foot_pr = np.zeros(ndof, bool)
    for (nx, ny) in [(-36.0, -4.0), (-23.5, -4.0)]:
        foot_pr |= (top | bottom) & (np.hypot(x - nx, y - ny) <= 3.5) & (np.hypot(x - nx, y - ny) >= 2.25 - tol)
    foot_pr |= top & (x >= -66 - tol) & (x <= -52 + tol)
    base_s = bottom & (x <= XB + tol)
    holes = np.zeros(ndof, bool)
    for hx, hy, _ in ST.CLAMP:
        holes |= (np.abs(np.hypot(x - hx, y - hy) - 2.25) < 0.05) & (comp < 2)
    fix = ((foot_pr | base_s) & (comp == 2)) | holes
else:
    foot_pr = np.zeros(ndof, bool)
    for (nx, ny) in [(-36.0, -4.0), (-23.5, -4.0)]:
        foot_pr |= (top | bottom) & (np.hypot(x - nx, y - ny) <= 3.5) & (np.hypot(x - nx, y - ny) >= 2.25 - tol)
    for (nx, ny) in getattr(ST, "HOLD", ()):                       # hold-down screws: head (dk 5.7) on top, frame base below
        foot_pr |= (top | bottom) & (np.hypot(x - nx, y - ny) <= 2.85) & (np.hypot(x - nx, y - ny) >= 1.7 - tol)
    foot_pr |= (top | bottom) & (x >= -66 - tol) & (x <= -52 + tol)
    holes = np.zeros(ndof, bool)
    for hx, hy, _ in ST.CLAMP:
        holes |= (np.abs(np.hypot(x - hx, y - hy) - 2.25) < 0.05) & (comp < 2)
    fix = (foot_pr & (comp == 2)) | holes
if CASE != "contact":
    D = np.where(fix)[0]
    u = skfem.solve(*skfem.condense(K, f, D=D), solver=SOLVER)
    r = K @ u - f
    it = 0
if CASE == "seated":
    rb = -r[base_s & (comp == 2) & ~foot_pr]      # force of the base on the rail (+ = pushes up)
    print(f"base reactions: push up {rb[rb > 0].sum():.1f} N, would have to pull down {-rb[rb < 0].sum():.1f} N", flush=True)
    BASE_CHECK = dict(push_up=float(rb[rb > 0].sum()), pull_down=float(-rb[rb < 0].sum()))
# von Mises at the quadrature points, projected to the nodes
lam, mu = lame_parameters(E, nu)
ub = ib.interpolate(u)
def vm_of(w):
    eps = sym_grad(w["u"]); sig = 2 * mu * eps + lam * eye(trace(eps), 3)
    s = sig
    return np.sqrt(0.5 * ((s[0, 0] - s[1, 1]) ** 2 + (s[1, 1] - s[2, 2]) ** 2 + (s[2, 2] - s[0, 0]) ** 2) + 3 * (s[0, 1] ** 2 + s[1, 2] ** 2 + s[0, 2] ** 2))
sb = ib.with_element(skfem.ElementTetP1()) if False else skfem.Basis(m, skfem.ElementTetP1(), intorder=4)
@skfem.Functional
def _dummy(w): return 0 * w.x[0]
vmq = vm_of({"u": ub})
# L2 projection of the quadrature values onto P1
@skfem.BilinearForm
def mass(a, b, w): return a * b
@skfem.LinearForm
def rhs(b, w): return w["s"] * b
M1 = skfem.asm(mass, sb); b1 = skfem.asm(rhs, sb, s=sb.interpolate(np.zeros(sb.N)) * 0 + vmq)
vm = pypardiso.spsolve(M1.tocsr(), b1)
peak = int(np.argmax(vm)); P = m.p[:, peak]
uz = u[comp == 2]; lz = loc[:, comp == 2]
tip = float(uz[np.argmax(lz[0])])
# peak per x region
def peak_in(x0, x1):
    s = (m.p[0] >= x0) & (m.p[0] < x1)
    i = np.argmax(np.where(s, vm, -1)); return float(vm[i]), [round(float(c), 2) for c in m.p[:, i]]
# 15 Dec: peaks also reported away from the supports (more than 1.2 mm from any held node): a clamp edge in a linear model is a singularity
from scipy.spatial import cKDTree
_held = loc[:, fix].T
_dist = cKDTree(_held).query(m.p.T)[0] if len(_held) else np.full(m.p.shape[1], 1e9)
_away = _dist > 1.2
peak_away = int(np.argmax(np.where(_away, vm, -1)))
def peak_in_away(x0, x1, z0=-99, z1=99):
    s_ = (m.p[0] >= x0) & (m.p[0] < x1) & (m.p[2] >= z0) & (m.p[2] < z1) & _away
    i = np.argmax(np.where(s_, vm, -1)); return float(vm[i]), [round(float(c), 2) for c in m.p[:, i]]
res = dict(case=CASE, F=F, mesh_mm=H, nodes=int(m.p.shape[1]), tets=int(m.t.shape[1]), dofs=int(ndof), iterations=it + 1,
           peak_vm=float(vm[peak]), peak_at=[round(float(c), 2) for c in P], tip_lift=tip,
           regions={k: peak_in(*v) for k, v in dict(tail_behind_front_nut=(-70, -23.5), front_nut_to_frame_edge=(-23.5, -12.5),
                                                       bridge=(-12.5, 1.0), flange_start=(1.0, 12.0), flange=(12.0, 90)).items()},
           peak_away=float(vm[peak_away]), peak_away_at=[round(float(c), 2) for c in m.p[:, peak_away]],
           regions_away={k: peak_in_away(*v) for k, v in dict(tab=(-30, -4.0, -99, ST.FOOT_Z0 - 0.01), root_wall=(-30, -4.0, ST.FOOT_Z0 - 0.01, 99), bend_start=(-4.0, 1.0),
                                                              bridge_tail=(-70, 1.0, -99, 2.0), wall_on_board=(1.0, 90)).items()},
           reaction_z=float(-(r[fix & (comp == 2)]).sum()), load=float(f.sum()), base_check=globals().get('BASE_CHECK'))
print(json.dumps(res, indent=1))
tag = "_" + CASE
json.dump(res, open(os.path.join(HERE, f"foot_rail_fea{tag}.json"), "w"), indent=1)
uv = np.stack([u[ib.nodal_dofs[k]] for k in range(3)])
np.savez_compressed(os.path.join(HERE, f"foot_rail_vm{tag}.npz"), p=m.p, t=m.t, vm=vm, u=uv)
