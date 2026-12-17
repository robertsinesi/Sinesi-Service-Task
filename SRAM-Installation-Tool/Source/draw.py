"""Orthographic drawings of the tool taken from the model mesh (out/viewer_data.json; out_limiter/ with SRAM_VARIANT=limiter), with dimension lines."""
import json, math, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.colors import to_rgb

_OUT = "out_limiter" if __import__("os").environ.get("SRAM_VARIANT") == "limiter" else "out"     # version B with SRAM_VARIANT=limiter
DATA = json.load(open(__import__("os").path.dirname(__import__("os").path.abspath(__file__)) + f"/{_OUT}/viewer_data.json"))
GREEN, GOLD, INK, MUTE, RED = "#024731", "#C8B560", "#2C3E50", "#64748B", "#D62728"
KIND_COL = {"print": "#E08A3C", "esd": "#3B4048", "bar": "#AEB6C0", "sheet": "#4F86C6", "buy": "#C8B560"}


def kind_of(p):
    n = p["name"]
    if "ESD" in n: return "esd"
    if n.startswith(("Back jaw", "Front jaw")): return "bar"
    if n.startswith(("Foot rail", "Far hook")): return "sheet"
    return {"print": "print", "buy": "buy"}.get(p["kind"], None)


def verts(p, s=0.0, dx=0.0, latch=0.0):
    V = np.array(p["v"], float).reshape(-1, 3).copy()
    m = p["motion"]
    if m and s:
        if m["type"] == "translate":
            V += np.array(m["vec"]) * s
        else:
            a = math.radians(m["angle"] * s); c, si = math.cos(a), math.sin(a)
            P0 = np.array(m["point"]); W = V - P0
            V = np.c_[c * W[:, 0] + si * W[:, 2], W[:, 1], -si * W[:, 0] + c * W[:, 2]] + P0     # rotation about +Y
    if p["group"] == "d2":
        V[:, 0] += dx
        if latch and p["name"].startswith(("Latch slide", "Latch rod", "Latch pull knob")):
            V[:, 0] -= 5.0 * latch
    return V


def render(ax, parts, view="side", s=0.0, color=None, alpha=None, lw=0.45, dx=0.0, latch=0.0, card_s=None, edge="#10151c"):
    """view 'side': seen from -Y (x right, z up). view 'top': seen from +Z (x right, y up)."""
    prim = []
    for p in parts:
        ss = s if (p["group"] != "card" or card_s is None) else card_s
        V = verts(p, ss, dx, latch); T = np.array(p["t"], int).reshape(-1, 3)
        if view == "side":
            U = V[:, [0, 2]]; depth = -V[:, 1]; nview = np.array([0, -1, 0])
        else:
            U = V[:, [0, 1]]; depth = V[:, 2]; nview = np.array([0, 0, 1])
        tri = V[T]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1; n = n / ln[:, None]
        facing = n @ nview
        col = np.array(to_rgb(color(p) if color else p["color"])); a = alpha(p) if alpha else 1.0
        edges = {}
        for i, t in enumerate(T):
            for a_, b_ in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                ka = tuple(np.round(V[a_], 3)); kb = tuple(np.round(V[b_], 3))
                edges.setdefault((min(ka, kb), max(ka, kb)), []).append((i, a_, b_))
        for i, t in enumerate(T):
            if facing[i] <= 0.02: continue
            d = depth[t].mean()
            shade = 0.80 + 0.20 * facing[i]
            prim.append((d, 0, U[t], np.clip(col * shade, 0, 1), a))
        for k, lst in edges.items():
            vis = [e for e in lst if facing[e[0]] > 0.02]
            if not vis: continue
            if len(lst) >= 2:
                n0 = n[lst[0][0]]
                if all(abs(n0 @ n[e[0]]) > 0.90 for e in lst[1:]) and len(vis) == len(lst): continue
            i, a_, b_ = vis[0]
            prim.append((max(depth[a_], depth[b_]) + 0.02, 1, U[[a_, b_]], None, a))
    prim.sort(key=lambda q: (q[0], q[1]))
    # batch consecutive primitives of the same type to keep the artist count low
    z = 1; i = 0
    while i < len(prim):
        j = i
        while j < len(prim) and prim[j][1] == prim[i][1]: j += 1
        chunk = prim[i:j]
        if prim[i][1] == 0:
            ax.add_collection(PolyCollection([c[2] for c in chunk], facecolors=[(*c[3], c[4]) for c in chunk], edgecolors=[(*c[3], c[4]) for c in chunk], linewidths=0.2, zorder=z))
        else:
            ax.add_collection(LineCollection([c[2] for c in chunk], colors=[(*to_rgb(edge), min(1, c[4] * 1.0)) for c in chunk], linewidths=lw, zorder=z, capstyle="round"))
        z += 1; i = j
    return z


def dim(ax, p1, p2, off, text, side="h", color=INK, fs=8, ext=True, tpos=None, z=10 ** 7, lw=0.7, ha=None, va=None, bg=True):
    """Dimension between p1 and p2. side 'h': horizontal dimension drawn at y = off; 'v': vertical dimension drawn at x = off."""
    (x1, y1), (x2, y2) = p1, p2
    if side == "h":
        a, b = (x1, off), (x2, off)
        if ext:
            for (x, y) in (p1, p2): ax.plot([x, x], [y, off + (1.2 if off > y else -1.2)], color=color, lw=lw * 0.6, zorder=z)
        tp = tpos or ((x1 + x2) / 2, off)
    else:
        a, b = (off, y1), (off, y2)
        if ext:
            for (x, y) in (p1, p2): ax.plot([x, off + (1.2 if off > x else -1.2)], [y, y], color=color, lw=lw * 0.6, zorder=z)
        tp = tpos or (off, (y1 + y2) / 2)
    ax.annotate("", xy=a, xytext=b, arrowprops=dict(arrowstyle="<|-|>", color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=7), zorder=z)
    ax.text(tp[0], tp[1], text, ha=ha or "center", va=va or "center", fontsize=fs, color=color, zorder=z + 1, fontweight="bold",
            rotation=90 if (side == "v" and tpos is None) else 0,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.92) if bg else None)


def note(ax, xy, xytext, text, color=GREEN, fs=7.5, z=10 ** 7, ha="center", va="center"):
    ax.annotate(text, xy=xy, xytext=xytext, ha=ha, va=va, fontsize=fs, color=color, zorder=z, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=color, lw=0.7),
                arrowprops=dict(arrowstyle="-", color=color, lw=0.8, shrinkA=0, shrinkB=0))


def setup(ax, xlim, ylim):
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_aspect("equal"); ax.axis("off")


def sel(groups=("d2",), names=None, exclude=()):
    out = []
    for p in DATA["parts"]:
        if names is not None:
            if any(p["name"].startswith(n) for n in names): out.append(p)
        elif p["group"] in groups and not any(p["name"].startswith(e) for e in exclude):
            out.append(p)
    return out


def mesh_volume(p):
    V = np.array(p["v"], float).reshape(-1, 3); T = np.array(p["t"], int).reshape(-1, 3)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    return abs(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def bbox(p):
    V = np.array(p["v"], float).reshape(-1, 3)
    return V.min(0), V.max(0)
