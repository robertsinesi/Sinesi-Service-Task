"""Where the lever and the body may have plastic: everything the other parts and the crate leave free, over the whole stroke.
Works on slices of the CAD model. -> domain.npz (rasters in the part's own frame) """
import sys, math, io, contextlib, pickle, numpy as np
sys.path.insert(0, "/home/claude/d")
import tool_d as T
import trimesh, shapely
from shapely.geometry import Polygon, Point, box as sbox
from shapely import affinity as af
from shapely.ops import unary_union
def slices(solid, zs, tol=.05):
    v, t = solid.tessellate(tol, .2); m = trimesh.Trimesh([(p.X, p.Y, p.Z) for p in v], t, process=True); out = []
    for z in zs:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None: continue
        p, M = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1.]])) if hasattr(s, "to_2D") else s.to_planar(np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1.]]))
        out += list(p.polygons_full)
    return unary_union(out) if out else Polygon()
hub = T.HUB
def sweep(poly, betas, base):
    """obstacle fixed in the frame, seen from the lever: turned back by the lever's angle"""
    return unary_union([af.rotate(poly, (b - base), origin=hub) for b in betas])     # lever turns by -(b-base), so the obstacle turns by +(b-base)
if __name__ == "__main__":
    P = {n: p for n, p in T.PARTS.items()}
    thin, thick = np.linspace(-5.7, 0.0, 6), np.linspace(-5.7, 13.8, 14)
    obs = {}
    for n, p in P.items():
        if n == "Lever with twist hub": continue
        if n in ("Lift spring", "Limiter springs (2)"): pass
        obs[n] = (slices(p["s"], thin), slices(p["s"], thick)); print(n, round(obs[n][0].area), round(obs[n][1].area))
    lev = (slices(P["Lever with twist hub"]["s"], thin), slices(P["Lever with twist hub"]["s"], [3.0, 8.0, 13.0]))
    bod = {z: slices(P["Body with fixed grip"]["s"], [z]) for z in (-5.5, 0.0, 3.0, 4.2, 5.0, 9.0, 13.5)}
    pickle.dump(dict(obs=obs, lev=lev, bod=bod), open("slices.pkl", "wb"))
