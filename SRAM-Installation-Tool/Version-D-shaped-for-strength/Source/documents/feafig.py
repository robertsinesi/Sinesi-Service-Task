"""Stress pictures from the finite-element results: colour = von Mises stress, one scale per material."""
import sys, json, numpy as np, cv2
from matplotlib import colormaps
CM = (colormaps["YlOrRd"](np.linspace(.02, 1, 256))[:, :3] * 255).astype(np.uint8)
def look(az, el):
    a, e = np.radians(az), np.radians(el); f = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); return r, np.cross(r, f), f
def picture(case, az, el, vmax, W=1500, clip=None, up=None, marks=1, S=2, exp_hide=None):
    d = np.load(f"/home/claude/d/fea_{case}.npz"); p, t, v = d["p"].T, d["t"].T, d["vm"]; fs = np.concatenate([t[:, [1, 2, 3]], t[:, [0, 3, 2]], t[:, [0, 1, 3]], t[:, [0, 2, 1]]]); op = np.concatenate([t[:, 0], t[:, 1], t[:, 2], t[:, 3]])
    k = np.sort(fs, 1); u, i, c = np.unique(k, axis=0, return_index=True, return_counts=True); i = i[c == 1]; f = fs[i]; o = op[i]
    if clip is not None: q = clip(p[f].mean(1)); f, o = f[q], o[q]
    n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; s = np.einsum("ij,ij->i", n, p[o] - p[f[:, 0]]) > 0; n[s] *= -1
    r, h, fw = look(az, el)
    P = np.c_[p @ r, p @ h, p @ fw]; vis = n @ fw < 0.05; f, n = f[vis], n[vis]; lo, hi = P[np.unique(f)].min(0), P[np.unique(f)].max(0); m = 30; sc = (W - 2 * m) / (hi[0] - lo[0]); H = int((hi[1] - lo[1]) * sc + 2 * m)
    im = np.full((H * S, W * S, 3), 255, np.uint8); XY = np.c_[(P[:, 0] - lo[0]) * sc + m, H - m - (P[:, 1] - lo[1]) * sc] * S
    L = np.array([.3, .25, 1.0]); L = r * L[0] + h * L[1] - fw * L[2]; L /= np.linalg.norm(L); sh = .62 + .38 * np.clip(n @ L, 0, 1); od = np.argsort(-P[f].mean(1)[:, 2]); w = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5]]); sub = [(0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5)]
    for j in od:                                  # far to near, each triangle in four pieces
        q = w @ XY[f[j]]; g = w @ v[f[j]]
        for a in sub:
            col = CM[int(min(max(g[list(a)].mean() / vmax, 0), 1) * 255)] * sh[j]; tri = np.round(q[list(a)] * 8).astype(np.int32); cv2.fillConvexPoly(im, tri, tuple(int(x) for x in col[::-1]), cv2.LINE_AA, 3); 
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA); R = json.load(open(f"/home/claude/d/fea_{case}.json")); at = np.array(R["at"]); xy = (float((at @ r - lo[0]) * sc + m), float(H - m - (at @ h - lo[1]) * sc)); return im, xy, R
V = {"frontbar": (-62, -38, 123), "backbar": (-62, 34, 123), "jaw_use": (-70, -40, 12), "lever_use_greased": (-70, 42, 12), "lever_use": (-70, 42, 12), "latch": (-60, -32, 12), "body": (-75, 45, 12), "hook": (-60, -30, 12), "foot": (-60, 40, 172)}
if __name__ == "__main__":
    out = {}
    for c in (sys.argv[1:] or V):
        a, e, m = V[c]; im, xy, R = picture(c, a, e, m); cv2.imwrite(f"fig/fea_{c}.png", im); out[c] = dict(at=xy, size=im.shape[:2], peak=R["away"]); print(c, im.shape, xy)
    im, xy, R = picture("lever_use_greased", -80, 38, 12, W=1100, clip=lambda q: np.hypot(q[:, 0] + 40, q[:, 1]) < 30); cv2.imwrite("fig/fea_hub_close.png", im)
    json.dump(out, open("fig/fea_marks.json", "w"))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.colors import ListedColormap, Normalize
    plt.rcParams["font.family"] = "Inter"
    for n, m, l in (("petg", 12, "von Mises stress in the plastic (MPa); 12 = a third of PETG's strength"), ("steel", 123, "von Mises stress in the steel (MPa); 123 = a third of 1018's yield")):
        fg, ax = plt.subplots(figsize=(4.6, .28)); plt.colorbar(plt.cm.ScalarMappable(Normalize(0, m), ListedColormap(CM / 255.)), cax=ax, orientation="horizontal"); ax.set_xlabel(l, size=8.5); ax.tick_params(labelsize=8); fg.savefig(f"fig/scale_{n}.pdf", bbox_inches="tight", pad_inches=.03); fg.savefig(f"fig/scale_{n}.png", dpi=220, bbox_inches="tight", pad_inches=.03)
