import sys, math, io, contextlib, pickle, numpy as np
sys.path.insert(0, "/home/claude/c")
import tool_c as T
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely import affinity as af
from shapely.ops import unary_union
D = pickle.load(open("slices.pkl", "rb")); obs, levs, bod = D["obs"], D["lev"], D["bod"]
hub = T.HUB
obs['Foot rail'] = {k: v.difference(sbox(-60, 0, T.RAIL_END, 30)) for k, v in (obs['Foot rail'].items() if isinstance(obs['Foot rail'], dict) else enumerate(obs['Foot rail']))}
HWZ = {"Washers under the standoff (2)", "Pivot standoff 6-32 x 3/8", "Pivot top screw 6-32 x 3/16 and washer", "Pivot flat-head screw 6-32 x 1/2"}
def local(poly, base):    # world -> (u, v) of the lever drawn at angle base: u away from the hub along the lever, v up from its axis
    a = math.radians(base); c, s = math.cos(a), math.sin(a)
    # u = -(x-hx)cos + (y-hy) sin ; v = (x-hx) sin + (y-hy) cos
    return af.affine_transform(poly, [-c, s, s, c, hub[0] * c - hub[1] * s, -hub[0] * s - hub[1] * c])
def world(poly, base):
    a = math.radians(base); c, s = math.cos(a), math.sin(a)
    return af.affine_transform(poly, [-c, s, s, c, hub[0], hub[1]])
betas = np.linspace(T.BETA_C, T.BETA_O, 24)
def lever_forbidden(k, gap):
    """k = 0 thin slab, 1 thick; all other parts and the crate, seen from the lever over its whole swing"""
    O = [q[k] for n, q in obs.items() if n not in HWZ and not q[k].is_empty]
    if k == 0:   # return spring, over its length in each position
        rs = lambda b: LineString(T.rs_ends(b)).buffer(T.SPRINGS["return"]["od"] / 2, cap_style=2)
    env = [sbox(0, -45, 130, 60), sbox(-6, 17.05, 100, 60), sbox(-300, -60, 6, -13.95)]      # the board (and its deep position), SCROD, RHIC modules
    back = unary_union(O + env)
    moved = [local(af.translate(back, 0, 0), b) for b in betas]
    if k == 0: moved += [local(rs(b), b) for b in betas]
    return unary_union(moved).buffer(gap)
def body_forbidden(k, gap):
    lv = levs[0] if k == 0 else levs[1].union(levs[0])
    L = local(lv, T.BETA_S); return unary_union([world(L, b) for b in betas]).buffer(gap)
if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 1, figsize=(15, 20))
    def dr(a, g, **k):
        for p in getattr(g, "geoms", [g]):
            if p.is_empty or p.geom_type != "Polygon": continue
            from matplotlib.path import Path; from matplotlib.patches import PathPatch
            vs, cs = [], []
            for r in [p.exterior, *p.interiors]: c = np.array(r.coords); vs.append(c); cs += [1] + [2] * (len(c) - 2) + [79]
            a.add_patch(PathPatch(Path(np.concatenate(vs), cs), **k))
    for i, k in ((0, 0), (1, 1)):
        dr(ax[i], lever_forbidden(k, 0.0).intersection(sbox(-60, -80, 220, 80)), fc="#f4b6b6", ec="r", lw=.6); dr(ax[i], local(levs[0], T.BETA_S), fc="#ffd97a", ec="k", lw=.6, alpha=.6); dr(ax[i], local(levs[1], T.BETA_S), fc="none", ec="b", lw=1); ax[i].set_xlim(-20, 190); ax[i].set_ylim(-40, 45)
    dr(ax[2], body_forbidden(1, 0), fc="#f4b6b6", ec="r", lw=.6); dr(ax[2], bod[0.0], fc="#ffd97a", ec="k", alpha=.6); dr(ax[2], bod[9.0], fc="none", ec="b"); dr(ax[2], bod[4.2], fc="none", ec="g", ls=":"); ax[2].set_xlim(-200, -20); ax[2].set_ylim(-20, 120)
    for a in ax: a.set_aspect("equal"); a.grid(alpha=.3)
    plt.tight_layout(); plt.savefig("dom.png", dpi=60)
