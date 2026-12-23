"""Rounds of the topology optimisation, side by side, for the report -> fig/topo_rounds.png"""
import json, base64, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap as LC
D = json.load(open("/home/claude/web/deck/topo_anim.json"))
def fr(d, i):
    n = d["nx"] * d["ny"]; idx = np.frombuffer(base64.b64decode(d["idx"]), "<u2"); by = np.frombuffer(base64.b64decode(d["d"]), np.uint8); q = np.empty(len(by) * 2); q[0::2] = by & 15; q[1::2] = by >> 4
    A = np.zeros(n); A[idx] = q[i * len(idx):(i + 1) * len(idx)] / 15; return A.reshape(d["nx"], d["ny"])
f, ax = plt.subplots(2, 5, figsize=(11, 3.3), gridspec_kw=dict(height_ratios=[36, 90], hspace=.12, wspace=.06))
for r, (k, c) in enumerate((("lever", "#d99a12"), ("body", "#d9701a"))):
    d = D[k]; n = d["nf"]; cm = LC.from_list("", ["white", c])
    for j, i in enumerate((0, 2, 6, 34, n - 1)):
        A = fr(d, i); a = ax[r, j]; a.imshow(A.T, origin="lower", cmap=cm, vmin=0, vmax=1, interpolation="bicubic"); a.axis("off"); q_ = np.where(fr(d, 0).max(0) > .03)[0]; a.set_ylim(q_[0] - 2, q_[-1] + 3)
        if r == 0: a.set_title(("start", "round 16", "round 48", "round 272", "final shape")[j], fontsize=11, color="#1f2d3d")
f.savefig("fig/topo_rounds.png", dpi=200, bbox_inches="tight", pad_inches=.05)
