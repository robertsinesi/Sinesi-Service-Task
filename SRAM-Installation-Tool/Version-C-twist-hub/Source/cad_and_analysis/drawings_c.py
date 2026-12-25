"""Drawings of version C's metal parts at full size (print at 100 %: they serve as drilling templates)."""
import math, os, numpy as np, matplotlib; matplotlib.use("Agg")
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
    ax.text(18, 9, "SRAM card installation tool, version C (twist hub), 24 Dec 2026. Dimensions in mm, measured from the rear end and the lower edge. Taken from the CAD model tool_c.py.", size=7.5, color=G)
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
def thick(ax, L):
    q = [d for d in range(80, 200, 20)]; ax.text(40, 33.5, "Thickness to check with calipers after the taper (± 0.3 mm)", size=8.5, weight="bold", color=INK)
    for k, (a, b) in enumerate([("mm from the rear end", "mm thick")] + [(f"{d}", f"{T.bar_t(X0 + d):.1f}") for d in q] + [("tip", f"{T.bar_t(X0 + L):.1f}")]):
        xx = 40 if k == 0 else 74 + 14 * k; ax.text(xx, 27.6, a, size=8.5, color=INK); ax.text(xx, 22.2, b, size=8.5, color=INK)
    ax.plot([39, 190], [25.8, 25.8], color=G, lw=.3)
fm = lambda x, y: (f"{x - X0:.1f}", f"{y - Y0:.1f}")
with PdfPages(OUT) as pdf:
    ox, oy = 40, 120; f, ax = page(pdf, "Front bar", "One per tool. 5/16 x 1 in (7.94 x 25.4 mm) steel flat bar, 1018 cold-finished. Seen from the outside (screw-head side). Full size.")
    s = T.PARTS["Front bar"]["s"]; L = T.XTIP - X0; outline(ax, s, T.ZF0 + 1.5, ox, oy); side(ax, ox, 88.5 - X0, 168, 1); rows = []
    for i, (x, y) in enumerate(T.SCR3): hole(ax, f"A{i+1}", x, y, 2.5, ox, oy, tap=True); rows.append((f"A{i+1}", *fm(x, y), "2.5 mm through, tap M3"))
    for i, y in enumerate(T.YH): hole(ax, f"B{i+1}", T.XR, y, 4.8, ox, oy, 9.0); rows.append((f"B{i+1}", *fm(T.XR, y), "4.8 through, bore 9.0 x 3.2 deep, csk 90° at its floor"))
    hole(ax, "C", *T.HUB, 8.0, ox, oy); rows.append(("C", *fm(*T.HUB), "8.0 mm through (hex key access to the pivot screw)"))
    for i, (x, y) in enumerate(T.STUD): hole(ax, f"D{i+1}", x, y, 4.0, ox, oy, 5.6); rows.append((f"D{i+1}", *fm(x, y), "4.0 mm through, light countersink to 5.6 mm on this side"))
    a, b, c = T.U2_NOTCH; dim(ax, ox, ox + L, oy + 31, f"{L:.1f}"); dim(ax, ox, ox + a - X0, oy - 8, f"{a - X0:.1f}", False); dim(ax, ox + a - X0, ox + b - X0, oy - 8, f"notch {b - a:.1f}", False); ax.annotate("", (ox + 130, oy), (ox + 130, oy + c - Y0), arrowprops=dict(arrowstyle="<->", color=B, lw=.7, shrinkA=0, shrinkB=0)); ax.text(ox + 131.5, oy + 3.5, f"{c - Y0:.1f}", size=8, color=B); ax.text(ox - 3, oy + 10, "rear", ha="right", size=8, color=G); ax.text(ox + L + 3, oy + 10, "tip", size=8, color=G)
    table(ax, 40, 98, rows, (14, 24, 30, 90)); ax.text(206, 98, "Notes", weight="bold"); ax.text(206, 93, "Taper: one straight cut on the outer face, full\nthickness for the first 68 mm, then 1.95° down to\n3.4 mm at the tip. The inner face stays flat.\nCut the taper last, on a wedge or a tilted vise.\nNotch: inside corners R6.35 (1/2 in end mill, or two\n1/2 in holes and a saw). Outer corners R2.\nBreak all edges 0.3 mm. Finish: oil or cold black.", va="top", linespacing=1.55); thick(ax, L); pdf.savefig(f); plt.close(f)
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
    for i, x in enumerate(T.RAIL_X):
        cx = 40 + L - (x - X0); ax.plot([cx - 1.25, cx - 1.25, cx + 1.25, cx + 1.25], [oy + 25.4, oy + 18.9, oy + 18.9, oy + 25.4], color=INK, lw=.7, ls="--"); ax.text(cx + 2, oy + 26.4, f"H{i+1}", size=7.5, color=R, weight="bold"); rows.append((f"H{i+1}", f"{x - X0:.1f}", "in the upper edge", "2.5 mm, 6.5 deep, 2.4 mm from the flat face, tap M3"))
    dim(ax, 40, 40 + L, oy + 31, f"{L:.1f}"); ax.text(40 + L + 3, oy + 10, "rear", size=8, color=G); ax.text(37, oy + 10, "tip", ha="right", size=8, color=G)
    table(ax, 40, 98, rows, (14, 24, 34, 90)); ax.text(205, 98, "Notes", weight="bold"); ax.text(205, 93, "Same taper as the front bar. Outer corners R2.\nBreak all edges 0.3 mm.\nThe hinge gap is set with the M4 screws in G1, G2:\n14.45 ± 0.1 mm between the bars, grips at the\nseated position; then thread locker.", va="top", linespacing=1.55); thick(ax, L); pdf.savefig(f); plt.close(f)
    # ---- foot rail: flat pattern in the wall's plane, the flange unfolded downwards; then the bent part
    s = T.PARTS["Foot rail"]["s"]; bb = s.bounding_box(); t, ri = 1.5875, 1.5875; Y1 = bb.max.Y; zs = lambda *b: [v for v in (s & T.box(*b)).vertices()]; flz = min(v.Z for v in zs(60, 61, 4.5, 8, -5, 10)); yf = min(v.Y for v in zs(60, 61, 0, 8, -5, 10)); ossb = ri + t; zb = flz + ossb; ba = math.pi / 2 * (ri + .44 * t); fl = Y1 - ossb - yf; zlo = zb - ba - fl; bend = zb - ba / 2
    unf = lambda y: zb - ba - (Y1 - ossb - y)          # a point y of the flange in the flat
    m = T.WALL_Y0 + t / 2; sl = lambda xa, xb, za, zc: Pos((xa + xb) / 2, m, (za + zc) / 2) * Box(xb - xa, .02, zc - za); FX0, FX1 = [round(g(v.X for v in zs(40, 90, 4.5, 6, 1.5, 5)), 3) for g in (min, max)]; CX, CY, CD = T.C2_WIN
    flat = (s & sl(-400, 400, -200, 200)) - sl(FX0, 90, -5, zb) + sl(FX0, FX1, zlo, zb + .01) - Pos(CX, m, unf(CY)) * Rot(90, 0, 0) * Cylinder(CD / 2, .06); flat = Rot(-90, 0, 0) * flat; fc = flat.faces().sort_by(Axis.Z)[-1]; fc = Pos(0, 0, -fc.center().Z) * fc
    assert len(flat.solids()) == 1 and abs(flat.volume / .02 * t - s.volume) < .02 * s.volume, (len(flat.solids()), flat.volume / .02 * t, s.volume)
    ex = ExportDXF(unit=Unit.MM); ex.add_layer("outline"); ex.add_shape(fc, layer="outline"); ex.add_layer("bend", line_type=LineType.DASHED); ex.add_shape(Edge.make_line((FX0, bend), (FX1, bend)), layer="bend"); ex.write(os.path.dirname(OUT) + "/foot_rail_flat.dxf")
    f, ax = page(pdf, "Foot rail: flat pattern", "One per tool. 0.063 in (1.59 mm) 4130 sheet, normalized. Full size: cut this, then bend the flange. Also as foot_rail_flat.dxf."); b2 = fc.bounding_box(); xa, ya = b2.min.X, b2.min.Y; ox, oy = 45, 120
    for w in fc.wires(): p = np.array([(v.X, v.Y) for v in (w.position_at(i / 1200) for i in range(1201))]); ax.plot(p[:, 0] - xa + ox, p[:, 1] - ya + oy, color=INK, lw=1.1)
    ax.plot([FX0 - xa + ox, FX1 - xa + ox], [bend - ya + oy] * 2, color=R, lw=.9, ls=(0, (6, 3))); ax.annotate("bend line: flange 90° towards\nyou, inside radius 1.6", (FX0 - xa + ox + 2, bend - ya + oy), (ox + 31, oy + 5.5), arrowprops=dict(arrowstyle="-", color=R, lw=.6), size=8, color=R, va="center")
    W, Hh = b2.size.X, b2.size.Y; dim(ax, ox, ox + W, oy + Hh + 16, f"{W:.1f}"); ax.annotate("", (ox - 6, oy), (ox - 6, oy + Hh), arrowprops=dict(arrowstyle="<->", color=B, lw=.7, shrinkA=0, shrinkB=0)); ax.text(ox - 7.5, oy + Hh / 2, f"{Hh:.1f}", ha="right", va="center", size=8, color=B)
    H_ = sorted(((q.bounding_box().center().X - xa, q.bounding_box().center().Y - ya, q.bounding_box().size.X) for q in fc.inner_wires())); rows = []
    for i, (hx, hy, d) in enumerate(H_):
        r = d / 2 + 1.2; ax.plot([ox + hx - r, ox + hx + r], [oy + hy] * 2, color=B, lw=.35); ax.plot([ox + hx] * 2, [oy + hy - r, oy + hy + r], color=B, lw=.35); ax.text(ox + hx + r * .75 + .4, oy + hy + r * .75, f"K{i+1}", size=7.5, color=R, weight="bold"); rows.append((f"K{i+1}", f"{hx:.1f}", f"{hy:.1f}", f"{d:.1f} mm through" + ("" if d < 4 else ", over capacitor C2")))
    P_ = {(round(v.X - xa, 1), round(v.Y - ya, 1)) for v in fc.outer_wire().vertices()}
    for k, sg, y0 in ((lambda q: q[1] > .7 * Hh, 1, oy + Hh), (lambda q: q[1] <= .7 * Hh, -1, oy)):
        last, lev = -9, 0
        for q in sorted({q[0] for q in P_ if k(q)}):
            if q - last < .5: continue
            lev = (lev + 1) % 3 if q - last < 7 else 0; last = q; ax.plot([ox + q] * 2, [y0 + sg * 1.5, y0 + sg * (3 + 3.2 * lev)], color=B, lw=.3); ax.text(ox + q, y0 + sg * (4.8 + 3.2 * lev) - 1, f"{q:g}", ha="center", size=6.5, color=B)
    last, lev = -9, 0
    for q in sorted({q[1] for q in P_}):
        if q - last < .5: continue
        lev = (lev + 1) % 3 if q - last < 2.6 else 0; last = q; ax.plot([ox + W + 1, ox + W + 2.5], [oy + q] * 2, color=B, lw=.3); ax.text(ox + W + 3 + 7 * lev, oy + q - .8, f"{q:g}", size=6.5, color=B)
    table(ax, 40, 97, rows, (14, 24, 34, 70), ("Hole", "from left", "from lower edge", "make")); ax.text(40, 72, f"Small blue numbers: where the outline's corners and curves begin, from the left and from the lower edge.\nThe slot left of the flange is 4 mm wide with a round end (R2): drill 4 mm at its end, then saw to the hole. It keeps the bend from tearing the wall.\nBend allowance {ba:.2f} mm (K = 0.44). If your brake makes another radius, check two sizes after bending: the flange's underside {bb.max.Z - flz:.1f} mm below\nthe wall's top edge, and {Y1 - yf:.1f} mm from the wall's outer face to the flange's edge.\nMaterial: 4130 normalized (yield 517 MPa). Annealed 304 sheet is too weak here. Break all edges 0.3 mm; oil or cold black after bending.\nThis flat pattern replaces version B's: there the bend line sat 1.7 mm too low, and the note had the flange bent the wrong way.", va="top", linespacing=1.6, size=8.5, color=INK); pdf.savefig(f); plt.close(f)
    f, ax = page(pdf, "Foot rail: bent part", "The same part after bending. Full size."); ox, oy = 45 - bb.min.X, 132
    def cut(q, uv, oxy):
        for w in q.wires(): p = np.array([uv(v) for v in (w.position_at(i / 900) for i in range(901))]); ax.plot(p[:, 0] + oxy[0], p[:, 1] + oxy[1], color=INK, lw=1.1)
    cut((s & T.box(-60, 100, 15.5, 15.502, -30, 30)).faces().sort_by(Axis.Y)[-1], lambda v: (v.X, v.Z), (ox, oy)); ax.plot([ox + FX0, ox + FX1, ox + FX1], [oy + flz, oy + flz, oy + zb], color=INK, lw=1.1); ax.plot([ox + FX0] * 2, [oy + flz, oy + zb], color=INK, lw=1.1); ax.plot([ox + FX0, ox + FX1], [oy + flz + t] * 2, color=INK, lw=.7, ls=(0, (4, 3))); ax.text(45, 156, "Wall, seen from the flange's side", size=8.5, color=G)
    cut((s & T.box(40, 90, 3, 14.0, flz + .6, flz + .602)).faces().sort_by(Axis.Z)[-1], lambda v: (v.X, v.Y), (ox, 80)); ax.plot([ox + FX0, ox + 84.5, ox + 84.5, ox + FX0, ox + FX0], [80 + T.WALL_Y0, 80 + T.WALL_Y0, 80 + Y1, 80 + Y1, 80 + T.WALL_Y0], color=INK, lw=.8); ax.text(ox + FX0, 100, "Flange, seen from the card", size=8.5, color=G)
    c = [(Y1, bb.max.Z), (Y1, zb)] + [(Y1 - ossb + ossb * math.cos(a), zb - ossb * math.sin(a)) for a in np.linspace(0, math.pi / 2, 20)] + [(yf, flz), (yf, flz + t)] + [(Y1 - ossb + ri * math.sin(a), zb - ri * math.cos(a)) for a in np.linspace(0, math.pi / 2, 20)] + [(T.WALL_Y0, bb.max.Z), (Y1, bb.max.Z)]; c = np.array(c); ax.plot(c[:, 0] + 215, c[:, 1] + oy, color=INK, lw=1.1); ax.text(219, 156, "Section, seen from the tip", size=8.5, color=G)
    ax.annotate("", (215 + yf, oy - 4), (215 + Y1, oy - 4), arrowprops=dict(arrowstyle="<->", color=B, lw=.7, shrinkA=0, shrinkB=0)); ax.text(215 + (yf + Y1) / 2, oy - 8, f"{Y1 - yf:.1f}", ha="center", size=8, color=B); ax.annotate("", (215 + Y1 + 5, oy + flz), (215 + Y1 + 5, oy + bb.max.Z), arrowprops=dict(arrowstyle="<->", color=B, lw=.7, shrinkA=0, shrinkB=0)); ax.text(215 + Y1 + 6.5, oy + 9, f"{bb.max.Z - flz:.1f}", size=8, color=B)
    e, (h1, h2) = T.RAIL_END, T.RAIL_X; dim(ax, ox + e, ox + h1, 114, f"{h1 - e:.1f}", False); dim(ax, ox + h1, ox + h2, 114, f"{h2 - h1:.1f}", False); dim(ax, ox + FX0, ox + FX1, 74, f"{FX1 - FX0:.1f}", False); dim(ax, ox + FX0, ox + CX, 68, f"{CX - FX0:.1f}", False)
    ax.text(40, 54, "The rear end (left in the upper view) is filed flat: it stops the lever when the grips open.\nTwo M3 x 8 button heads with a 0.5 mm washer behind the wall hold the part to the upper edge of the back bar.\nGlue the 0.9 mm ESD shoe under the flange and the 0.5 mm ESD cover on top of it, so that no steel faces a board.", va="top", linespacing=1.6, size=8.5, color=INK); pdf.savefig(f); plt.close(f)
print("ok", dict(flat=(round(W, 2), round(Hh, 2)), bend=round(bend - ya, 2)))
