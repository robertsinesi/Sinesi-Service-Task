"""Stress pictures from fea/printed_vm_<part>.npz (made by fea/printed_fea.py).

python3 fea/printed_figure.py lever|grip|frame [out.png] [elev azim] [--cap MPa] [--field vm|szz] [--nocb]
Draws the part's outer surface coloured by von Mises stress (or the stress across the layers, szz), capped at the allowable
(36 MPa / 3 = 12 MPa in the layers by default), with the peak marked."""
import sys, os, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import cm, colors

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = {sys.argv[i][2:]: sys.argv[i + 1] for i in range(len(sys.argv) - 1) if sys.argv[i].startswith("--") and sys.argv[i] != "--nocb"}
args = [a for a in args if a not in opts.values()]
PART = args[0]
OUT = args[1] if len(args) > 1 else os.path.join(HERE, f"printed_vm_{PART}.png")
ELEV, AZIM = (float(args[2]), float(args[3])) if len(args) > 3 else (20.0, 25.0)   # degrees: tilt about x, turn about y
FIELD = opts.get("field", "vm")
CAP = float(opts.get("cap", 12.0 if FIELD == "vm" else 6.7))

d = np.load(os.path.join(HERE, f"printed_vm_{PART}.npz"))
p, t = d["p"], d["t"]
val = d[FIELD] if FIELD == "vm" else np.abs(d["szz"]) * (d["szz"] > 0)      # across the layers only tension matters
# boundary faces of the tet mesh, wound so their normals point out of the part
F4 = [(0, 1, 2, 3), (0, 1, 3, 2), (0, 2, 3, 1), (1, 2, 3, 0)]
fa = np.concatenate([t[list(c[:3])].T for c in F4]); opp = np.concatenate([t[c[3]] for c in F4])
key = np.sort(fa, axis=1)
u, idx, cnt = np.unique(key, axis=0, return_index=True, return_counts=True)
keep = idx[cnt == 1]
bf, op = fa[keep], opp[keep]
P = p.T
nb = np.cross(P[bf[:, 1]] - P[bf[:, 0]], P[bf[:, 2]] - P[bf[:, 0]])
flip = np.einsum("ij,ij->i", nb, P[op] - P[bf[:, 0]]) > 0
bf[flip] = bf[flip][:, [0, 2, 1]]
tri = P[bf]
fv = val[bf].mean(axis=1)
norm = colors.Normalize(0, CAP)
cmap = plt.get_cmap("turbo")
# painter's algorithm on a 2D axes: turn the part (about y by AZIM, then about x by ELEV), look along -z' at it
a, e = np.radians(AZIM), np.radians(ELEV)
Ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
Rx = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
R = Rx @ Ry
Q = tri @ R.T                                              # (n, 3, 3) in view coordinates; the eye is at +z'
nq = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
front = nq[:, 2] > 0
order = np.argsort(Q[:, :, 2].mean(axis=1))
order = order[front[order]]
nn = nq[order] / (np.linalg.norm(nq[order], axis=1)[:, None] + 1e-12)
col = cmap(norm(np.minimum(fv[order], CAP)))
col[:, :3] *= (0.62 + 0.38 * np.clip(nn @ np.array([-0.3, 0.45, 0.84]), 0, 1))[:, None]
NOCB = "--nocb" in sys.argv
fig = plt.figure(figsize=(7, 4.2), dpi=320)
ax = fig.add_axes([0, 0, 1 if NOCB else 0.86, 1])
from matplotlib.collections import PolyCollection
ax.add_collection(PolyCollection(Q[order][:, :, :2], facecolors=col, edgecolors=col, linewidths=0.15))
lo, hi = Q[:, :, :2].reshape(-1, 2).min(0), Q[:, :, :2].reshape(-1, 2).max(0)
ax.set_xlim(lo[0] - 2, hi[0] + 2); ax.set_ylim(lo[1] - 2, hi[1] + 2); ax.set_aspect("equal"); ax.axis("off")
if not NOCB:
    sm = cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, cax=fig.add_axes([0.88, 0.15, 0.025, 0.7]))
    cb.set_label(("von Mises stress" if FIELD == "vm" else "tension across the layers") + f", MPa (capped at {CAP:g})")
fig.savefig(OUT, bbox_inches="tight", pad_inches=0.02, transparent=False, facecolor="white")
print(OUT)
