"""Stress pictures of the foot rail from the finite-element runs (fea/foot_rail_vm_<case>.npz): outside surface, isometric, von Mises in colour.
python3 fea/fea_figure.py out.pdf case[:title] [case[:title] ...] [--vmax 600] [--old path_to_npz:title]"""
import sys, os, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib import cm, colors
HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[2:] if not a.startswith("--")]
vmax = float(sys.argv[sys.argv.index("--vmax") + 1]) if "--vmax" in sys.argv else 600.0
args = [a for a in args if a != str(vmax) and a != f"{vmax:g}"]

def surface(p, t):
    f = np.sort(np.vstack([t[[0, 1, 2]].T, t[[0, 1, 3]].T, t[[0, 2, 3]].T, t[[1, 2, 3]].T]), axis=1)
    u, c = np.unique(f, axis=0, return_counts=True)
    return u[c == 1]

def view(P, az=float(os.environ.get('FEA_AZ', 205)), el=float(os.environ.get('FEA_EL', 30))):
    a, e = np.radians(az), np.radians(el)
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a) * np.sin(e), np.cos(a) * np.sin(e), np.cos(e)], [-np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)]])
    return P.T @ R.T

panels = []
for a in args:
    path, title = (a.split(":", 1) + [""])[:2]
    if not path.endswith(".npz"):
        path = os.path.join(HERE, f"foot_rail_vm_{path}.npz")
    d = np.load(path)
    panels.append((d["p"], d["t"], d["vm"], title))
fig, axs = plt.subplots(len(panels), 1, figsize=(7.2, 2.25 * len(panels)), squeeze=False)
norm = colors.Normalize(0, vmax); cmap = matplotlib.colormaps["turbo"]
for ax, (p, t, vm, title) in zip(axs[:, 0], panels):
    F = surface(p, t)
    V = view(p)
    tri = V[F][:, :, :2]; depth = V[F][:, :, 2].mean(1)
    o = np.argsort(depth)
    val = vm[F].mean(1)
    pc = PolyCollection(tri[o], facecolors=cmap(norm(np.minimum(val[o], vmax))), edgecolors="none", linewidths=0)
    ax.add_collection(pc)
    ax.set_xlim(tri[..., 0].min() - 2, tri[..., 0].max() + 2); ax.set_ylim(tri[..., 1].min() - 2, tri[..., 1].max() + 2)
    ax.set_aspect("equal"); ax.axis("off")
    i = int(np.argmax(vm))
    ax.set_title(f"{title}   peak {vm[i]:.0f} MPa", fontsize=8.5, loc="left")
fig.subplots_adjust(hspace=0.25, bottom=0.1)
cax = fig.add_axes([0.2, 0.045, 0.6, 0.015])
cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation="horizontal")
cb.set_label(f"von Mises stress, MPa (colour capped at {vmax:g})", fontsize=8)
fig.savefig(sys.argv[1], bbox_inches="tight", dpi=200)
print(sys.argv[1])
