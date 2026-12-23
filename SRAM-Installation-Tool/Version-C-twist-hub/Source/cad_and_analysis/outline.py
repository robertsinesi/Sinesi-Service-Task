"""From the optimiser's density map to smooth outlines, and from outlines to solid faces."""
import numpy as np, math
from scipy.ndimage import gaussian_filter, zoom
from skimage.measure import find_contours
from shapely.geometry import Polygon
from shapely.ops import unary_union
def density_polygon(A, x0, y0, h, k=5, sig=.55):
    """A: densities on the grid (0..1). polygons where the smoothed density is over one half"""
    Z = np.pad(A.astype(float), 2); Z = gaussian_filter(Z, sig); Z = zoom(Z, k, order=1, grid_mode=True, mode="grid-constant"); Z = gaussian_filter(Z, k * .35); rings = []
    for c in find_contours(Z, .5):
        if len(c) < 12: continue
        p = Polygon(np.stack([x0 + ((c[:, 0] + .5) / k - 2) * h, y0 + ((c[:, 1] + .5) / k - 2) * h], 1)); rings.append(p.buffer(0))
    rings.sort(key=lambda p: -p.area); S = Polygon()
    for p in rings: S = S.symmetric_difference(p)          # holes inside solids
    return S
def smooth(S, sig=3.0):
    """takes the steps of the grid out of the edges, without shrinking the shape"""
    from scipy.ndimage import gaussian_filter1d
    def ring(r):
        n = max(24, int(r.length / .3)); P = np.array([r.interpolate(i / n, normalized=True).coords[0] for i in range(n)]); g = min(sig, r.length / 14) / (r.length / n); a = gaussian_filter1d(P, g, axis=0, mode="wrap"); return Polygon(2 * a - gaussian_filter1d(a, g, axis=0, mode="wrap")).buffer(0)
    out = []
    for p in getattr(S, "geoms", [S]):
        if p.area < 4: continue
        q = ring(p.exterior)
        for h in p.interiors:
            if Polygon(h).area > 8: q = q.difference(ring(h))
        out.append(q)
    return unary_union(out)
def rounded(S, r_in=1.6, r_out=1.6):
    """no wall and no gap thinner than twice these radii; inner corners get the radius r_in"""
    S = S.buffer(r_in, 32).buffer(-r_in, 32); O = S.buffer(-r_out, 32).buffer(r_out, 32)
    thin = [p for p in getattr(S.difference(O.buffer(.05)), "geoms", []) if p.length > 5 and p.area > 2]      # links thinner than the rule: thickened, not dropped
    return unary_union([O] + [p.buffer(.9) for p in thin]).buffer(r_in, 32).buffer(-r_in, 32) if thin else O
def ring_points(ring, step=2.2):
    """points along a ring, closer where it bends"""
    from shapely.geometry import LineString
    L = ring.length; n = max(400, int(L / .25)); P = np.array([ring.interpolate(i / n, normalized=True).coords[0] for i in range(n)]); ds = L / n; w = max(2, int(1.0 / ds)); d = np.roll(P, -w, 0) - P; a = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); cur = np.abs((np.roll(a, -w) - np.roll(a, w))); cur = np.minimum(cur, 2 * np.pi - cur) / (2 * w * ds)
    dens = 1 / step + np.minimum(cur, 1.2) * 1.1; dens = np.convolve(np.r_[dens[-w:], dens, dens[:w]], np.ones(2 * w + 1) / (2 * w + 1), "valid"); cum = np.concatenate([[0], np.cumsum(dens * ds)]); m = max(8, int(round(cum[-1]))); t = np.interp(np.arange(m) * cum[-1] / m, cum, np.arange(n + 1)); q = np.floor(t).astype(int) % n; f = (t - np.floor(t))[:, None]; return P[q] * (1 - f) + P[(q + 1) % n] * f
def face(poly, step=2.2):
    from build123d import Spline, Wire, make_face, Face
    W = lambda ring: Wire([Spline(*[tuple(p) for p in ring_points(ring, step)], periodic=True)]); return Face(W(poly.exterior), [W(r) for r in poly.interiors])
