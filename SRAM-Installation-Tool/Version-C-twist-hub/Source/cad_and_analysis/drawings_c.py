"""Drawings of version C's metal parts at full size (print at 100 %: they serve as drilling templates)."""
import math, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from build123d import *
import tool_c as T
plt.rcParams.update({"font.family": "Inter", "font.size": 8.5, "pdf.fonttype": 42})
OUT = "/mnt/user-data/outputs/Version C - twist hub/Drawings/tool_C_metal_parts_1to1.pdf"
INK, G, B, R = "#17202a", "#5b6673", "#2f6ea5", "#c62b2b"; X0, Y0 = T.BAR_X0, T.YB0
def page(pdf, title, sub):
    f = plt.figure(figsize=(297 / 25.4, 210 / 25.4)); ax = f.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 297); ax.set_ylim(0, 210); ax.axis("off")
    ax.text(18, 196, title, size=15, weight="bold", color=INK); ax.text(18, 189.5, sub, size=9, color=G); ax.plot([18, 279], [186, 186], color=INK, lw=.8)
    ax.text(18, 9, "SRAM card installation tool, version C (twist hub), 22 Dec 2026. Dimensions in mm, measured from the rear end and the lower edge. Taken from the CAD model tool_c.py.", size=7.5, color=G)
    ax.plot([229, 279], [16, 16], color=INK, lw=1.2); [ax.plot([229 + k * 10] * 2, [15, 17], color=INK, lw=.8) for k in range(6)]; ax.text(254, 18.5, "50 mm: check after printing at 100 %", ha="center", size=7, color=G); return f, ax
def outline(ax, solid, z, ox, oy):
    s = (solid & (Pos(0, 0, z) * Box(600, 600, 0.002))).faces().sort_by(Axis.Z)[-1]
    for w in [s.outer_wire()]:
        p = np.array([(q.X, q.Y) for q in (w.position_at(i / 900) for i in range(901))]); ax.plot(p[:, 0] - X0 + ox, p[:, 1] - Y0 + oy, color=INK, lw=1.1)
def hole(ax, n, x, y, d, ox, oy, csk=0, tap=False, dash=False):
    cx, cy = x - X0 + ox, y - Y0 + oy; t = np.linspace(0, 2 * np.pi, 90)
    ax.plot(cx + d / 2 * np.cos(t), cy + d / 2 * np.sin(t), color=INK, lw=.9)
    if csk: ax.plot(cx + csk / 2 * np.cos(t), cy + csk / 2 * np.sin(t), color=INK, lw=.7, ls="--" if dash else "-")
    if tap: q = t[8:75]; ax.plot(cx + (d / 2 + .35) * np.cos(q), cy + (d / 2 + .35) * np.sin(q), color=G, lw=.5)
    r = max(d, csk) / 2 + 1.2; ax.plot([cx - r, cx + r], [cy, cy], color=B, lw=.35); ax.plot([cx, cx], [cy - r, cy + r], color=B, lw=.35); ax.text(cx + r * .75 + .4, cy + r * .75, n, size=7.5, color=R, weight="bold")
def table(ax, x, y, rows, w, head=("Hole", "from rear", "from lower edge", "make")):
    for i, row in enumerate([head] + rows):
        yy = y - 5.4 * i; xx = x
        for v, ww in zip(row, w): ax.text(xx, yy, v, size=8.5, weight="bold" if i == 0 else "normal", color=INK); xx += ww
        ax.plot([x - 1, x + sum(w)], [yy - 1.8] * 2, color=G, lw=.3 if i else .8)
def dim(ax, a, b, y, t, up=True): ax.annotate("", (a, y), (b, y), arrowprops=dict(arrowstyle="<->", color=B, lw=.7, shrinkA=0, shrinkB=0)); ax.text((a + b) / 2, y + (1 if up else -3.6), t, ha="center", size=8, color=B)
def side(ax, ox, L, y, k):
    """the bar seen on edge: flat inner face below, tapered outer face above"""
    x0 = T.TAPX - X0; t = T.BAR_T; te = T.bar_t(X0 + L); ax.plot([ox, ox + L, ox + L, ox + x0, ox, ox], [y, y, y + te, y + t, y + t, y], color=INK, lw=1.1)
    ax.plot([ox + x0] * 2, [y - 1.5, y + t + 3], color=B, lw=.5); ax.text(ox - 2 if not isinstance(ax, M_) else ox - 2, y + 2.4, f"{t:.2f}", size=8, color=B, ha="right" if not isinstance(ax, M_) else "left"); ax.text(ox + L + 2, y + .5, f"{te:.1f}", size=8, color=B, ha="left" if not isinstance(ax, M_) else "right")
    ax.text(ox + x0 / 2, y + t + 1.6, f"{x0:.0f} full thickness", size=8, color=B, ha="center"); ax.text(ox + (x0 + L) / 2, y + t + 1.6, f"straight taper, 1.95° ({L - x0:.1f} long)", size=8, color=B, ha="center")
class M_: pass
fm = lambda x, y: (f"{x - X0:.1f}", f"{y - Y0:.1f}")
with PdfPages(OUT) as pdf:
    ox, oy = 40, 120; f, ax = page(pdf, "Front bar", "One per tool. 5/16 x 1 in (7.94 x 25.4 mm) steel flat bar, 1018 cold-finished. Seen from the outside (screw-head side). Full size.")
    s = T.PARTS["Front bar"]["s"]; L = T.XTIP - X0; outline(ax, s, T.ZF0 + 1.5, ox, oy); side(ax, ox, 88.5 - X0, 168, 1); rows = []
    for i, (x, y) in enumerate(T.SCR3): hole(ax, f"A{i+1}", x, y, 2.5, ox, oy, tap=True); rows.append((f"A{i+1}", *fm(x, y), "2.5 mm through, tap M3"))
    for i, y in enumerate(T.YH): hole(ax, f"B{i+1}", T.XR, y, 4.8, ox, oy, 9.0); rows.append((f"B{i+1}", *fm(T.XR, y), "4.8 through, bore 9.0 x 3.2 deep, csk 90° at its floor"))
    hole(ax, "C", *T.HUB, 8.0, ox, oy); rows.append(("C", *fm(*T.HUB), "8.0 mm through (hex key access to the pivot screw)"))
    for i, (x, y) in enumerate(T.STUD): hole(ax, f"D{i+1}", x, y, 4.0, ox, oy, 5.6); rows.append((f"D{i+1}", *fm(x, y), "4.0 mm through, light countersink to 5.6 mm on this side"))
    a, b, c = T.U2_NOTCH; dim(ax, ox, ox + L, oy + 31, f"{L:.1f}"); dim(ax, ox, ox + a - X0, oy - 8, f"{a - X0:.1f}", False); dim(ax, ox + a - X0, ox + b - X0, oy - 8, f"notch {b - a:.1f}", False); ax.annotate("", (ox + 130, oy), (ox + 130, oy + c - Y0), arrowprops=dict(arrowstyle="<->", color=B, lw=.7, shrinkA=0, shrinkB=0)); ax.text(ox + 131.5, oy + 3.5, f"{c - Y0:.1f}", size=8, color=B); ax.text(ox - 3, oy + 10, "rear", ha="right", size=8, color=G); ax.text(ox + L + 3, oy + 10, "tip", size=8, color=G)
    table(ax, 40, 98, rows, (14, 24, 30, 90)); ax.text(206, 98, "Notes", weight="bold"); ax.text(206, 93, "Taper: one straight cut on the outer face, full\nthickness for the first 68 mm, then 1.95° down to\n3.4 mm at the tip. The inner face stays flat.\nCut the taper last, on a wedge or a tilted vise.\nNotch: inside corners R4. Outer corners R2.\nBreak all edges 0.3 mm. Finish: oil or cold black.", va="top", linespacing=1.55); pdf.savefig(f); plt.close(f)
    f, ax = page(pdf, "Back bar", "One per tool. Same stock. Seen from behind (countersunk side), rear end on the right. Full size."); s = T.PARTS["Back bar"]["s"]; L = 86.5 - X0
    # seen from behind: mirrored left-right
    class M(M_):                                   # mirrored axes helper
        def __init__(s, ax): s.ax = ax
        def plot(s, x, y, **k): s.ax.plot([2 * 40 + L - v for v in np.atleast_1d(x)], y, **k)
        def text(s, x, y, t, **k): s.ax.text(2 * 40 + L - x, y, t, **k)
    m = M(ax); outline(m, s, T.ZB1 - 1.5, ox, oy); side(m, ox, 86.5 - X0, 168, 1); rows = []
    hole(m, "E", *T.HUB, 3.8, ox, oy, 7.9); rows.append(("E", *fm(*T.HUB), "3.8 mm through, countersink 82° to 7.9 mm on this side"))
    for i, (x, y) in enumerate(T.BODY_SCR): hole(m, f"F{i+1}", x, y, 4.5, ox, oy, 8.9); rows.append((f"F{i+1}", *fm(x, y), "4.5 mm through, countersink 90° to 8.9 mm on this side"))
    for i, y in enumerate(T.YH): hole(m, f"G{i+1}", T.XR, y, 3.3, ox, oy, tap=True); rows.append((f"G{i+1}", *fm(T.XR, y), "3.3 mm through, tap M4"))
    for i, x in enumerate((-33.0, -15.0)):
        cx = 40 + L - (x - X0); ax.plot([cx - 1.25, cx - 1.25, cx + 1.25, cx + 1.25], [oy + 25.4, oy + 18.9, oy + 18.9, oy + 25.4], color=INK, lw=.7, ls="--"); ax.text(cx + 2, oy + 26.4, f"H{i+1}", size=7.5, color=R, weight="bold"); rows.append((f"H{i+1}", f"{x - X0:.1f}", "in the upper edge", "2.5 mm, 6.5 deep, 2.4 mm from the flat face, tap M3"))
    dim(ax, 40, 40 + L, oy + 31, f"{L:.1f}"); ax.text(40 + L + 3, oy + 10, "rear", size=8, color=G); ax.text(37, oy + 10, "tip", ha="right", size=8, color=G)
    table(ax, 40, 98, rows, (14, 24, 34, 90)); ax.text(205, 98, "Notes", weight="bold"); ax.text(205, 93, "Same taper as the front bar. Outer corners R2.\nBreak all edges 0.3 mm.\nThe hinge gap is set with the M4 screws in G1, G2:\n14.45 ± 0.1 mm between the bars, grips at the\nseated position; then thread locker.", va="top", linespacing=1.55); pdf.savefig(f); plt.close(f)
    f, ax = page(pdf, "Foot rail: two changes to version B's part", "One per tool. 0.063 in 4130 sheet, cut and bent as in version B's drawing. Flange seen from the card's side. Full size."); s = T.PARTS["Foot rail"]["s"]
    q = (s & T.box(40, 90, 3, 14.0, 2.6, 2.602)).faces().sort_by(Axis.Z)[-1]
    for w in q.wires(): p = np.array([(v.X, v.Y) for v in (w.position_at(i / 500) for i in range(501))]); ax.plot(p[:, 0] - 40 + 60, p[:, 1] + 120, color=INK, lw=1.1)
    bbq = q.bounding_box(); cx, cy, d = T.C2_WIN; ax.text(60 + 50, 150, "wall (bent up)", ha="right", size=8, color=G); ax.plot([60 + cx - 40 - 4, 60 + cx - 40 + 4], [120 + cy] * 2, color=B, lw=.4); ax.plot([60 + cx - 40] * 2, [120 + cy - 4, 120 + cy + 4], color=B, lw=.4)
    ax.annotate(f"1. new hole {d:.1f} mm, over capacitor C2", (60 + cx - 40 + 2, 120 + cy + 1.5), (125, 146), arrowprops=dict(arrowstyle="-", color=R, lw=.7), color=R, size=9); ax.annotate("2. flange ends 1.3 mm earlier (clear of the far hook)", (60 + bbq.max.X - 40, 120 + 6), (125, 126), arrowprops=dict(arrowstyle="-", color=R, lw=.7), color=R, size=9)
    dim(ax, 60 + cx - 40, 60 + bbq.max.X - 40, 113, f"{bbq.max.X - cx:.1f}", False); dim(ax, 60 + bbq.min.X - 40, 60 + bbq.max.X - 40, 105, f"{bbq.max.X - bbq.min.X:.1f}", False); ax.annotate("", (56, 120 + bbq.min.Y), (56, 120 + cy), arrowprops=dict(arrowstyle="<->", color=B, lw=.7, shrinkA=0, shrinkB=0)); ax.text(54.5, 120 + (cy + bbq.min.Y) / 2 - 1, f"{cy - bbq.min.Y:.1f}", ha="right", size=8, color=B)
    ax.text(40, 88, "The rest of the part, its flat pattern and its two M3 holes stay as in Version-B-force-limiter/Drawings (foot_rail_flat.dxf). The new shape is in\nCAD/STEP metal parts/Foot rail.step. Glue the 0.9 mm ESD shoe under the flange and the 0.5 mm ESD cover on top: no steel faces a board.", va="top", linespacing=1.6); pdf.savefig(f); plt.close(f)
print("ok")
