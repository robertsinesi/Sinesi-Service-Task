"""Line drawings from the 3D model: hidden-line projection (OpenCascade HLR through build123d), which part each
visible line belongs to, and numbered balloons. Used by the force analysis (free-body diagrams on the real outlines)
and by the build guide (exploded assembly views).

Views are orthographic.  View(origin, look_at, up): the camera sits at `origin` looking at `look_at`; p2() maps a
model point to the drawing's 2D coordinates in mm (the same frame the projected edges come out in), so arrows and
dimensions can be placed from model coordinates.  For the side view from -y, (u, v) = (x, z); for the top view, (x, y)."""
import math
import numpy as np
from build123d import Compound, GeomType

SIDE = dict(origin=(0, -600, 0), look_at=(0, 0, 0), up=(0, 0, 1))          # seen from the RHIC side: x right, z up
TOP = dict(origin=(0, 0, 600), look_at=(0, 0, 0), up=(0, 1, 0))            # seen from above: x right, y up
ISO = dict(origin=(-330, -520, 330), look_at=(0, 0, 0), up=(0, 0, 1))      # from the front left, above (grips on the left)


class View:
    def __init__(self, origin, look_at=(0, 0, 0), up=(0, 0, 1)):
        self.O = np.array(origin, float); self.L = np.array(look_at, float); self.up = np.array(up, float)
        Z = self.O - self.L; Z /= np.linalg.norm(Z)
        Y = self.up - np.dot(self.up, Z) * Z; Y /= np.linalg.norm(Y)
        self.Z, self.Y, self.X = Z, Y, np.cross(Y, Z)

    def p2(self, P):
        d = np.asarray(P, float) - self.O
        return np.array([d @ self.X, d @ self.Y]) if d.ndim == 1 else np.c_[d @ self.X, d @ self.Y]

    def depth(self, P):
        return (np.asarray(P, float) - self.O) @ self.Z

    def args(self):
        return dict(viewport_origin=tuple(self.O), viewport_up=tuple(self.up), look_at=tuple(self.L))


def _poly(e, step=0.6):
    if e.geom_type == GeomType.LINE:
        n = 2
    else:
        n = max(6, min(160, int(e.length / step) + 2))
    pts = [e.position_at(i / (n - 1)) for i in range(n)]
    return np.array([[q.X, q.Y] for q in pts])


def hlr(shapes, view):
    """(visible polylines, hidden polylines) of a list of solids/compounds, in view coordinates."""
    comp = Compound(children=list(shapes)) if not isinstance(shapes, Compound) else shapes
    vis, hid = comp.project_to_viewport(**view.args())
    return [_poly(e) for e in vis], [_poly(e) for e in hid]


def owners(items, view, vis):
    """Which item each visible scene polyline belongs to.  items: list of (key, shape).  Each item is projected on its
    own (all its edges); a scene polyline belongs to the item whose own edges pass closest to its points (majority)."""
    from scipy.spatial import cKDTree
    pts, lab = [], []
    for k, (key, sh) in enumerate(items):
        v, h = hlr([sh], view)
        for pl in v + h:
            seg = _densify(pl, 0.25)
            pts.append(seg); lab.append(np.full(len(seg), k))
    if not pts:
        return [None] * len(vis)
    P = np.vstack(pts); Lb = np.concatenate(lab); tree = cKDTree(P)
    out = []
    for pl in vis:
        s = _densify(pl, 0.5)
        d, i = tree.query(s)
        ok = d < 0.08
        if not ok.any():
            out.append(None); continue
        vals, cnt = np.unique(Lb[i[ok]], return_counts=True)
        out.append(items[int(vals[np.argmax(cnt)])][0])
    return out


def _densify(pl, step):
    out = [pl[0]]
    for a, b in zip(pl[:-1], pl[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        for t in range(1, n + 1):
            out.append(a + (b - a) * t / n)
    return np.array(out)


def draw(ax, polylines, color="#111", lw=0.6, ls="-", zorder=2):
    from matplotlib.collections import LineCollection
    if polylines:
        ax.add_collection(LineCollection(polylines, colors=color, linewidths=lw, linestyles=ls, zorder=zorder, capstyle="round", joinstyle="round"))


def extent(polylines, pad=0.0):
    P = np.vstack(polylines)
    return P[:, 0].min() - pad, P[:, 0].max() + pad, P[:, 1].min() - pad, P[:, 1].max() + pad


def anchor_of(key, vis, own, prefer=None):
    """A point on the visible outline of one item, for a balloon's leader: the visible point nearest the middle of its
    visible lines (or nearest `prefer`, a 2D point)."""
    P = [_densify(pl, 0.5) for pl, o in zip(vis, own) if o == key]
    if not P:
        return None
    P = np.vstack(P)
    c = P.mean(0) if prefer is None else np.asarray(prefer, float)
    return P[np.argmin(np.linalg.norm(P - c, axis=1))]


def place_balloons(anchors, box, r, gap=0.6, side_pref=None):
    """Balloon centres round the drawing.  anchors: {label: (x, y)}; box = (x0, x1, y0, y1) of the drawing.
    Each balloon goes to the box edge nearest its anchor, in a lane just outside it; balloons on one edge are spread so
    they do not overlap (2 r + gap apart) and keep the anchors' order, so leaders do not cross."""
    x0, x1, y0, y1 = box
    off = r * 1.9
    sides = {"top": [], "bottom": [], "left": [], "right": []}
    for lab, (ax_, ay_) in anchors.items():
        if side_pref and lab in side_pref:
            s = side_pref[lab]
        else:
            d = {"top": y1 - ay_, "bottom": ay_ - y0, "left": (ax_ - x0) * 1.6, "right": (x1 - ax_) * 1.6}
            s = min(d, key=d.get)
        sides[s].append(lab)
    pos = {}
    for s, labs in sides.items():
        if not labs:
            continue
        horiz = s in ("top", "bottom")
        labs.sort(key=lambda l: anchors[l][0] if horiz else anchors[l][1])
        want = [anchors[l][0] if horiz else anchors[l][1] for l in labs]
        lo, hi = (x0 + r, x1 - r) if horiz else (y0 + r, y1 - r)
        pitch = 2 * r + gap
        # spread: keep each as close to its anchor as possible, at least `pitch` apart, inside [lo, hi] if it fits
        q = list(want)
        for i in range(1, len(q)):
            q[i] = max(q[i], q[i - 1] + pitch)
        over = q[-1] - hi
        if over > 0:
            q[-1] -= over
            for i in range(len(q) - 2, -1, -1):
                q[i] = min(q[i], q[i + 1] - pitch)
        for i in range(len(q)):
            q[i] = max(q[i], lo + i * pitch) if q[0] < lo else q[i]
        c = {"top": y1 + off, "bottom": y0 - off, "left": x0 - off, "right": x1 + off}[s]
        for l, v in zip(labs, q):
            pos[l] = (v, c) if horiz else (c, v)
    return pos


def balloon(ax, centre, anchor, text, r, color="#111", fill="white", fs=7.0, lw=0.6, dot=True):
    from matplotlib.patches import Circle
    cx, cy = centre; axx, ayy = anchor
    d = math.hypot(axx - cx, ayy - cy)
    if d > r:
        sx, sy = cx + (axx - cx) * r / d, cy + (ayy - cy) * r / d
        ax.plot([sx, axx], [sy, ayy], color=color, lw=lw * 0.8, zorder=6, solid_capstyle="round")
    if dot:
        ax.plot([axx], [ayy], "o", color=color, ms=1.8, zorder=7)
    ax.add_patch(Circle((cx, cy), r, facecolor=fill, edgecolor=color, lw=lw, zorder=8))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, zorder=9, color=color, fontweight="bold")
