"""Fabrication drawings of the metal parts, straight from the model (13 Dec).

python3 drawings.py                 version A -> drawings/A/
SRAM_VARIANT=limiter python3 drawings.py   version B -> drawings/B/

For every part that is made (not bought): a PDF page with three views projected from the solid (visible edges solid, hidden edges dashed),
overall sizes, every hole in a table measured from the datum corner (the part's lowest x, y, z), notes on material and finish.
The foot rail also gets its flat pattern (DXF for a shop or a laser service, and a dimensioned page). Printed parts get one summary page:
size, print orientation, the heat-set insert holes. All numbers come from the solids, so they are what the STEP and the checks use."""
import os, sys, io, math, contextlib, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = [sys.argv[0], "/tmp/xout_drawings"]
with contextlib.redirect_stdout(io.StringIO()):
    import sram_tool as T
from build123d import *
from OCP.BRepAdaptor import BRepAdaptor_Surface
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

VER = "B" if T.LIM else "A"
OUT = os.path.join(HERE, "drawings", VER)
os.makedirs(OUT, exist_ok=True)
INK, GREY, GREEN, RED = "#1b2129", "#8a9099", "#024731", "#c62828"
A4L = (11.69, 8.27)


def part(prefix):
    return next(p for p in T.PARTS if p["name"].startswith(prefix))


# ---------------------------------------------------------------- geometry helpers
def holes(sol):
    """Round holes and countersinks: (axis letter, centre (x, y, z), diameter, length along the axis, kind)"""
    out = []
    for f in sol.faces():
        ad = BRepAdaptor_Surface(f.wrapped)
        if f.geom_type == GeomType.CYLINDER:
            c = ad.Cylinder(); ax = c.Axis(); d = ax.Direction(); o = ax.Location()
            k = int(np.argmax(np.abs([d.X(), d.Y(), d.Z()])))
            bb = f.bounding_box(); lo, hi = [bb.min.X, bb.min.Y, bb.min.Z], [bb.max.X, bb.max.Y, bb.max.Z]
            cen = [o.X(), o.Y(), o.Z()]; cen[k] = (lo[k] + hi[k]) / 2
            # an inside face (a hole) has its normal pointing at the axis
            p = f.center(); n = f.normal_at(p)
            r = np.array([p.X, p.Y, p.Z]) - np.array([o.X(), o.Y(), o.Z()]); r[k] = 0
            inside = float(np.dot(r, [n.X, n.Y, n.Z])) < 0
            if inside and f.area > 0.5 * 2 * math.pi * c.Radius() * (hi[k] - lo[k]) * 0.95:   # full circle (not a rounded corner)
                out.append(("xyz"[k], cen, 2 * c.Radius(), hi[k] - lo[k], "hole"))
        elif f.geom_type == GeomType.CONE:
            c = ad.Cone(); ax = c.Axis(); d = ax.Direction(); o = ax.Location()
            k = int(np.argmax(np.abs([d.X(), d.Y(), d.Z()])))
            bb = f.bounding_box(); lo, hi = [bb.min.X, bb.min.Y, bb.min.Z], [bb.max.X, bb.max.Y, bb.max.Z]
            dmax = max(hi[(k + 1) % 3] - lo[(k + 1) % 3], hi[(k + 2) % 3] - lo[(k + 2) % 3])
            cen = [o.X(), o.Y(), o.Z()]; cen[k] = (lo[k] + hi[k]) / 2
            out.append(("xyz"[k], cen, dmax, hi[k] - lo[k], f"csk {2 * math.degrees(c.SemiAngle()):.0f} deg"))
    # one entry per hole: merge pieces with the same axis and centre
    res = []
    for h in sorted(out, key=lambda h: (h[0], round(h[1][0], 2), round(h[1][1], 2), round(h[1][2], 2))):
        res.append(h)
    return res


VIEWS = {   # name: (camera position direction, up, (world axis shown right, sign), (world axis shown up, sign))
    "top (from +z)": ((0, 0, 1), (0, 1, 0), (0, 1), (1, 1)),
    "front (from -y)": ((0, -1, 0), (0, 0, 1), (0, 1), (2, 1)),
    "end (from +x)": ((1, 0, 0), (0, 0, 1), (1, 1), (2, 1)),
}


def project(sol, view):
    cam, up, _, _ = VIEWS[view]
    bb = sol.bounding_box(); c = bb.center()
    vis, hid = sol.project_to_viewport((c.X + 1000 * cam[0], c.Y + 1000 * cam[1], c.Z + 1000 * cam[2]), up, (c.X, c.Y, c.Z))
    def pl(edges):
        L = []
        for e in edges:
            n = 2 if e.geom_type == GeomType.LINE else 24
            L.append(np.array([[v.X, v.Y] for v in e.positions(np.linspace(0, 1, n))]))
        return L
    V, H = pl(vis), pl(hid)
    allp = np.vstack(V + H) if (V or H) else np.zeros((1, 2))
    lo = allp.min(0)
    return [v - lo for v in V], [h - lo for h in H], allp.max(0) - lo


def dim_h(ax, x0, x1, y, txt, off=0):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", lw=0.6, color=INK, shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, y + 0.8 + off, txt, ha="center", va="bottom", fontsize=6.5, color=INK)


def dim_v(ax, x, y0, y1, txt):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", lw=0.6, color=INK, shrinkA=0, shrinkB=0))
    ax.text(x - 0.8, (y0 + y1) / 2, txt, ha="right", va="center", fontsize=6.5, color=INK, rotation=90)


def page(pdf, title, sol, notes, extra_rows=None, flat=None):
    bb = sol.bounding_box(optimal=True); lo = np.array([bb.min.X, bb.min.Y, bb.min.Z]); size = np.array([bb.size.X, bb.size.Y, bb.size.Z])
    fig = plt.figure(figsize=A4L)
    fig.text(0.03, 0.955, title, fontsize=13, fontweight="bold", color=GREEN)
    fig.text(0.03, 0.925, f"SRAM installation tool, version {VER}. All sizes in mm, from the 3D model (sram_tool.py). Overall {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f}.",
             fontsize=8, color=INK)
    # views, all at the same scale, laid out third-angle: top above front, end to the right of front
    S = [project(sol, v) for v in VIEWS]
    wmax = S[0][2][0] + S[2][2][0] + 40; hmax = S[0][2][1] + S[1][2][1] + 40
    ax = fig.add_axes([0.03, 0.30, 0.62, 0.60]); ax.set_aspect("equal"); ax.axis("off")
    pos = {0: (0, S[1][2][1] + 22), 1: (0, 0), 2: (S[1][2][0] + 22, 0)}
    for i, (vn, (V, H, ext)) in enumerate(zip(VIEWS, S)):
        ox, oy = pos[i]
        for h in H: ax.plot(h[:, 0] + ox, h[:, 1] + oy, color=GREY, lw=0.4, ls=(0, (3, 2)))
        for v in V: ax.plot(v[:, 0] + ox, v[:, 1] + oy, color=INK, lw=0.7)
        ax.text(ox, oy + ext[1] + 5.5 if i else oy + ext[1] + 9, vn, fontsize=7, color=GREEN, fontweight="bold")
        dim_h(ax, ox, ox + ext[0], oy - 4.5 if i != 0 else oy + ext[1] + 2.5, f"{ext[0]:.2f}")
        dim_v(ax, ox - 3, oy, oy + ext[1], f"{ext[1]:.2f}")
        if i == 0: ax.plot([ox], [oy], marker="o", ms=3, color=RED); ax.text(ox + 1, oy - 3.5, "datum (lowest x, y, z)", fontsize=5.5, color=RED)
    # holes, numbered on the top view (z holes) or the front view (y holes); a countersink is listed with its hole
    HL = holes(sol); rows = []; grp = {}
    for h in HL:
        k = "xyz".index(h[0]); inpl = [c for c in range(3) if c != k]
        key = (h[0],) + tuple(round(h[1][c] - lo[c], 1) for c in inpl)
        grp.setdefault(key, []).append(h)
    for key, hs in sorted(grp.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
        k = "xyz".index(key[0]); inpl = [c for c in range(3) if c != k]
        cyl = [h for h in hs if h[4] == "hole"]; cs = [h for h in hs if h[4] != "hole"]
        if not cyl: continue
        d = min(h[2] for h in cyl); depth = max(h[1][k] + h[3] / 2 for h in hs) - min(h[1][k] - h[3] / 2 for h in hs)
        # through if there is no material just past either end of the hole on its axis
        c0 = list(cyl[0][1]); e0 = min(h[1][k] - h[3] / 2 for h in hs); e1 = max(h[1][k] + h[3] / 2 for h in hs)
        pa, pb = list(c0), list(c0); pa[k] = e0 - 0.05; pb[k] = e1 + 0.05
        thru = not sol.is_inside(Vector(*pa)) and not sol.is_inside(Vector(*pb))
        what = f"{d:.2f} " + ("through" if thru else f"deep {depth:.2f}")
        if cs:
            c0 = cs[0]; side = "low" if c0[1][k] - lo[k] < size[k] / 2 else "high"
            what += f", {c0[4]} to {c0[2]:.2f} on the {side}-{key[0]} face"
        if len(set(round(h[2], 2) for h in cyl)) > 1:
            what += " (stepped: " + ", ".join(f"{h[2]:.2f}" for h in sorted(cyl, key=lambda h: h[2])) + ")"
        rows.append([f"H{len(rows) + 1}", key[0], f"{'xyz'[inpl[0]]} {key[1]:.2f}", f"{'xyz'[inpl[1]]} {key[2]:.2f}", what])
        rel = np.array(cyl[0][1]) - lo
        if key[0] == "z": ax.text(pos[0][0] + rel[0] + 2.5, pos[0][1] + rel[1] + 2.5, rows[-1][0], fontsize=6, color=RED, fontweight="bold")
        if key[0] == "y": ax.text(pos[1][0] + rel[0] + 2.5, pos[1][1] + rel[2] + 2.5, rows[-1][0], fontsize=6, color=RED, fontweight="bold")
    ax.set_xlim(-14, wmax); ax.set_ylim(-12, hmax)
    # steps and pockets: flat faces that are not on the outside of the bounding box
    steps = []
    for f in sol.faces():
        if f.geom_type != GeomType.PLANE: continue
        n = f.normal_at(f.center()); nv = np.array([n.X, n.Y, n.Z]); k = int(np.argmax(np.abs(nv)))
        if abs(nv[k]) < 0.999: continue
        fb = f.bounding_box(optimal=True); flo = np.array([fb.min.X, fb.min.Y, fb.min.Z]) - lo; fhi = np.array([fb.max.X, fb.max.Y, fb.max.Z]) - lo
        lev = flo[k]
        if lev < 0.02 or lev > size[k] - 0.02: continue
        inpl = [c for c in range(3) if c != k]
        steps.append(["xyz"[k] + ("+" if nv[k] > 0 else "-"), f"{lev:.2f}", f"{'xyz'[inpl[0]]} {flo[inpl[0]]:.2f}..{fhi[inpl[0]]:.2f}", f"{'xyz'[inpl[1]]} {flo[inpl[1]]:.2f}..{fhi[inpl[1]]:.2f}"])
    steps = [list(r) for r in sorted({tuple(r) for r in steps}, key=lambda r: (r[0][0], float(r[1])))]
    # table and notes
    tx = fig.add_axes([0.67, 0.30, 0.31, 0.60]); tx.axis("off")
    if rows:
        tb = tx.table(cellText=rows, colLabels=["", "axis", "centre", "", "diameter and depth"], loc="upper left", cellLoc="left", colLoc="left",
                      colWidths=[0.07, 0.07, 0.13, 0.13, 0.60])
        tb.auto_set_font_size(False); tb.set_fontsize(5.6); tb.scale(1, 1.15)
        tx.text(0, 1.02, "Holes (centre measured from the datum corner)", fontsize=7.5, fontweight="bold", color=GREEN, transform=tx.transAxes)
    else:
        tx.text(0, 1.0, "No holes.", fontsize=7.5, color=INK, transform=tx.transAxes)
    if steps:
        y0 = 0.98 - 0.045 * (len(rows) + 2) - 0.05
        tx.text(0, y0 + 0.02, "Steps and pockets (flat faces inside the outline)", fontsize=7.0, fontweight="bold", color=GREEN, transform=tx.transAxes)
        tb3 = tx.table(cellText=steps[:22], colLabels=["faces", "level", "extent", ""], cellLoc="left", colLoc="left", colWidths=[0.12, 0.14, 0.37, 0.37],
                       bbox=[0, max(0.0, y0 - 0.04 * (min(len(steps), 22) + 1)), 1, 0.04 * (min(len(steps), 22) + 1)])
        tb3.auto_set_font_size(False); tb3.set_fontsize(5.6)
    nt = fig.add_axes([0.03, 0.03, 0.95, 0.24]); nt.axis("off")
    gen = ["General: tolerances +-0.2 mm unless noted; holes +-0.1 mm; break all sharp edges 0.2 mm; deburr holes.",
           "Hole 4.5 mm = clearance for M4 (ISO 273 medium); countersinks 90 deg for ISO 10642 flat heads, the head sits 0.1 mm below the surface."]
    y = 0.95
    for ln in notes + (extra_rows or []) + gen:
        nt.text(0, y, "- " + ln, fontsize=7.3, color=INK, va="top", wrap=True, transform=nt.transAxes); y -= 0.13
    pdf.savefig(fig); plt.close(fig)
    return rows


def foot_flat():
    """Flat pattern of the foot rail (15 Dec design), drawn in the wall's plane: x along the rail, up = z. The wall and its tab are flat already;
    the flange is unfolded downwards past the bend (K = 0.44, inside radius BEND_RI) over its length only (x from FLANGE_X0 + relief)."""
    sol = part("Foot rail")["chk"]
    t, ri = T.FOOT_T, T.BEND_RI
    ossb = ri + t
    ba = math.pi / 2 * (ri + 0.44 * t)
    ymid = T.WALL_Y0 + t / 2
    z_b = 0.3 + ossb                                  # the wall is flat from here up
    fl_flat = (T.WALL_Y1 - ossb) - 4.0                # flat width of the flange (y 4.0 to the start of the bend)
    z_lo = z_b - ba - fl_flat                         # lower edge of the unfolded flange
    x0f = T.FLANGE_X0 + T.FLANGE_REL
    slab = lambda xa, xb, za, zb: Pos((xa + xb) / 2, ymid, (za + zb) / 2) * Box(xb - xa, 0.02, zb - za)
    sec = sol & slab(-400, 400, -200, 200)
    flat = sec - slab(T.FLANGE_X0, 84.6, -5, z_b) + slab(x0f, 84.5, z_lo, z_b + 0.01)
    flat = flat - slab(T.FLANGE_X0 - 0.01, x0f, z_lo - 1, T.FLANGE_REL_Z - T.FLANGE_REL / 2) - Pos(T.FLANGE_X0 + T.FLANGE_REL / 2, ymid, T.FLANGE_REL_Z - T.FLANGE_REL / 2) * Rot(90, 0, 0) * Cylinder(T.FLANGE_REL / 2, 0.04)
    flat = Rot(-90, 0, 0) * flat                      # (x, y, z) -> (x, z, -y): the wall's plane onto the drawing plane
    face = flat.faces().sort_by(Axis.Z)[-1]
    face = Pos(0, 0, -face.center().Z) * face
    bend_y = z_b - ba / 2
    H = T.WALL_TOP - 0.3
    return face, dict(t=t, ri=ri, H=H, ba=ba, bd=2 * ossb - ba, ext=fl_flat, bend_y=bend_y, y_cut=z_b, flange_w=T.WALL_Y1 - 4.0)


def flat_page(pdf):
    face, k = foot_flat()
    exp = ExportDXF(unit=Unit.MM)
    exp.add_layer("outline"); exp.add_shape(face, layer="outline")
    exp.add_layer("bend", line_type=LineType.DASHED)
    x0f = T.FLANGE_X0 + T.FLANGE_REL
    exp.add_shape(Edge.make_line((x0f, k["bend_y"]), (84.5, k["bend_y"])), layer="bend")
    exp.write(os.path.join(OUT, "foot_rail_flat.dxf"))
    fig = plt.figure(figsize=A4L)
    fig.text(0.03, 0.955, "Foot rail: flat pattern (cut this, then bend the flange 90 deg)", fontsize=13, fontweight="bold", color=GREEN)
    fig.text(0.03, 0.925, f"{T.FOOT_T:.3f} mm (0.063 in) 4130 steel sheet, normalized (AMS 6345). DXF: foot_rail_flat.dxf (outline layer + dashed bend line). Bend allowance for inside radius {k['ri']:.1f} mm, K = 0.44.",
             fontsize=8, color=INK)
    ax = fig.add_axes([0.03, 0.27, 0.94, 0.63]); ax.set_aspect("equal"); ax.axis("off")
    bb = face.bounding_box(); x0, y0 = bb.min.X, bb.min.Y
    for e in face.edges():
        n = 2 if e.geom_type == GeomType.LINE else 32
        P = np.array([[v.X - x0, v.Y - y0] for v in e.positions(np.linspace(0, 1, n))]); ax.plot(P[:, 0], P[:, 1], color=INK, lw=0.8)
    ax.plot([x0f - x0, 84.5 - x0], [k["bend_y"] - y0] * 2, color=RED, lw=0.7, ls=(0, (5, 3)))
    ax.text((x0f + 84.5) / 2 - x0, k["bend_y"] - y0 - 2.2, "bend line (centre of the bend): flange 90 deg away from the viewer", fontsize=6.0, color=RED, va="top", ha="center")
    W, Hh = bb.size.X, bb.size.Y
    dim_h(ax, 0, W, -6, f"{W:.2f}"); dim_v(ax, -4, 0, Hh, f"{Hh:.2f}")
    xs = sorted({round(v.X - x0, 2) for v in face.outer_wire().vertices()}); ys = sorted({round(v.Y - y0, 2) for v in face.outer_wire().vertices()})
    for i, xv in enumerate(xs):
        ax.plot([xv, xv], [Hh + 2, Hh + 4], color=GREY, lw=0.4); ax.text(xv, Hh + 4.5 + (i % 3) * 3.2, f"{xv:g}", fontsize=5.5, ha="center", color=INK)
    for i, yv in enumerate(ys):
        ax.plot([W + 2, W + 4], [yv, yv], color=GREY, lw=0.4); ax.text(W + 4.5 + (i % 2) * 7, yv, f"{yv:g}", fontsize=5.5, va="center", color=INK)
    hl = []
    for w in face.inner_wires():
        b2 = w.bounding_box(); hl.append((b2.center().X - x0, b2.center().Y - y0, b2.size.X))
    for i, (hx, hy, d) in enumerate(sorted(hl)):
        ax.text(hx, hy - 3.6 - 2.6 * (i % 2), f"H{i + 1}: {d:.1f} through at ({hx:.2f}, {hy:.2f})", fontsize=5.6, color=RED, ha="center")
    ax.text(0, Hh + 15, "x ordinates (from the left edge)", fontsize=6.5, color=GREEN); ax.text(W + 4, Hh + 1, "y ordinates", fontsize=6.5, color=GREEN)
    ax.set_xlim(-15, W + 70); ax.set_ylim(-14, Hh + 20)
    nt = fig.add_axes([0.03, 0.03, 0.94, 0.22]); nt.axis("off")
    L = [f"No laser needed: straight cuts, inside corners filed round (R{T.TAB_R:g} where the tab's front edge meets the wall's lower edge, R2 at its rear, R3 at the wall's step). Drill the two 3.4 mm holes in the tab and a {T.FLANGE_REL:g} mm hole at the end of the relief, then saw the relief slot to the hole.",
         f"Bend only the flange (the strip below the dashed line, right of the relief) 90 deg, in a small brake or in a vise with a hardwood block: inside radius about {k['ri']:.1f} mm. The wall and the tab stay flat. Flange outside width after bending: {k['flange_w']:.2f} mm.",
         f"Bend allowance {k['ba']:.2f} mm, bend deduction {k['bd']:.2f} mm (K = 0.44). If your shop's brake gives a different radius, keep the flat pattern and check the flange width after bending; the wall's height ({k['H']:.2f} mm above its lower edge) must not change.",
         "Material: 4130 steel, normalized (AMS 6345, yield 517 MPa minimum; Aircraft Spruce 03-23400, 6 x 12 in, makes four): the force analysis needs its strength (annealed 304 sheet would give a factor of about 1.8). It rusts: cold-blue (black oxide) or oil it after bending; no paint on the flange's underside.",
         "Ordering from a sheet-metal service instead: upload foot_rail_flat.dxf (or the bent part's STEP) with 0.063 in 4130 normalized, one 90 deg bend; their price shows only after the upload."]
    import textwrap
    y = 0.99
    for ln in L:
        txt = "\n  ".join(textwrap.wrap("- " + ln, 175))
        nt.text(0, y, txt, fontsize=7.0, color=INK, va="top", transform=nt.transAxes); y -= 0.105 * (txt.count("\n") + 1) + 0.03
    pdf.savefig(fig); plt.close(fig)
    return k


def printed_page(pdf):
    PR = [p for p in T.PARTS if p["kind"] == "print" and p["group"] == "d2" and not p["name"].startswith("Deep stop")]
    fig = plt.figure(figsize=A4L)
    fig.text(0.03, 0.955, "Printed parts: sizes, print orientation, heat-set insert holes", fontsize=13, fontweight="bold", color=GREEN)
    fig.text(0.03, 0.925, "Print from the STL files (stl/). PETG; the push and anvil pads in ESD-safe PETG. Suggested: 0.2 mm layers, 4 perimeters, 40 % gyroid infill, supports only where the slicer insists. "
             "The frame, lever, grips, slider and carriage block print flat (the -z face on the bed: the plane of the tool's bending), so the layers run along the load.", fontsize=7.5, color=INK, wrap=True)
    rows = []
    for p in PR:
        b = p["solid"].bounding_box()
        side = p["name"].split(",")[0].split(" (")[0]
        orient = "flat, -z face down (layers along the load)" if any(k in p["name"] for k in ("Frame", "Lever", "Moving grip", "Slider", "Carriage block")) else "largest flat face down"
        rows.append([side, f"{b.size.X:.1f} x {b.size.Y:.1f} x {b.size.Z:.1f}", orient])
    a1 = fig.add_axes([0.03, 0.47, 0.94, 0.42]); a1.axis("off")
    tb = a1.table(cellText=rows, colLabels=["part", "size x, y, z (mm)", "print orientation"], loc="upper left", colWidths=[0.40, 0.22, 0.38], cellLoc="left")
    tb.auto_set_font_size(False); tb.set_fontsize(7.5); tb.scale(1, 1.3)
    IW = T.insert_walls()
    a2 = fig.add_axes([0.03, 0.05, 0.94, 0.38]); a2.axis("off")
    a2.text(0, 1.03, "Heat-set insert holes (as modelled: hole diameter and depth for the insert maker's recommended size; wall = smallest plastic around the hole)", fontsize=7.5, fontweight="bold", color=GREEN, transform=a2.transAxes)
    r2 = [[r[0], r[1], r[2], f"{r[3]:.1f}", f"{r[4]:.1f}", f"{r[5]:.2f}", f"{r[6]}"] for r in IW]
    tb2 = a2.table(cellText=r2, colLabels=["part", "where", "insert", "hole d", "hole depth", "smallest wall", "minimum"], loc="upper left", cellLoc="left",
                   colWidths=[0.2, 0.28, 0.08, 0.09, 0.11, 0.12, 0.12])
    tb2.auto_set_font_size(False); tb2.set_fontsize(7.2); tb2.scale(1, 1.25)
    pdf.savefig(fig); plt.close(fig)
    return rows, r2


METAL = [
    ("Back jaw", "Back jaw", ["304 stainless flat bar 3/16 x 1 in (4.76 x 25.4), annealed. Cut to length, square the ends, drill and countersink from the side shown.",
                              "The two 2.5 mm holes in the SCROD-side edge are 6.5 mm deep, tapped M3 (the foot rail's tab screws).",
                              "The anvil pads (printed, ESD-safe) are glued on afterwards: their position is in the assembly page."]),
    ("Front jaw", "Front jaw", [(f"304 stainless flat bar 3/16 x 1 in (4.76 x 25.4). Cut to length, drill and countersink the {len(T.JAWX)} jaw-screw holes; mill the top face down to {T.P['fj_gap_t']:.2f} mm from {T.FJ_STEP_X:g} mm (0.5 mm corner radius) to the tip: that part goes between the boards." if T.FJ_MILLED else f"304 stainless flat bar 3/16 x 1 in (4.76 x 25.4). Cut to length, drill and countersink the {len(T.JAWX)} jaw-screw holes. Nothing milled."),
                                "The far hook is silver-brazed (or spot-welded) to the tip afterwards: a shop job."]),
    ("Far hook", "Far hook", ["Machined 304 stainless (CNC mill or wire EDM). Small part: check the thin sections (tab 1.75, leg 1.5, ledge 0.95 mm) with the machinist before cutting.",
                              "Brazed to the front jaw tip; the push pads go under its lip."]),
    ("Foot rail", "Foot rail (bent, as finished)", [f"{T.FOOT_T:.3f} mm (0.063 in) 4130 steel sheet, normalized, one 90 deg bend (the flange only); cold-blue or oil it. Make it from the flat pattern on the next page.",
                                                     "The tab is bolted to the back jaw's SCROD-side edge by two M3 x 8 button-head screws (3.4 mm holes) with an M3 washer between tab and jaw.",
                                                     f"File the inside corners round (R{T.TAB_R:g}, R2, R3, as drawn): they carry the pull-off load.",
                                                     f"The wall and flange stand {T.FOOT_Z0:g} mm off the board: a {T.SHOE_T:g} mm ESD-PETG shoe (printed) is glued under the flange and is the only part of the foot rail that touches the board."]),
]


def main():
    with PdfPages(os.path.join(OUT, f"tool_{VER}_drawings.pdf")) as pdf:
        summary = {}
        for pre, title, notes in METAL:
            sol = part(pre)["chk"]
            rows = page(pdf, f"{title}" + ("" if VER == "A" else ""), sol, notes)
            summary[pre] = dict(size=[round(v, 2) for v in (sol.bounding_box().size.X, sol.bounding_box().size.Y, sol.bounding_box().size.Z)], holes=rows)
            if pre == "Foot rail":
                summary["foot_flat"] = {k_: round(v_, 3) for k_, v_ in flat_page(pdf).items()}
        rod = part("Latch rod")["chk"].bounding_box()
        summary["Latch rod"] = dict(size=[round(rod.size.X, 2), round(rod.size.Y, 2), round(rod.size.Z, 2)])
        summary["printed"], summary["inserts"] = printed_page(pdf)
    for pre in ("Back jaw", "Front jaw", "Far hook", "Foot rail"):
        export_step(part(pre)["chk"], os.path.join(OUT, pre.lower().replace(" ", "_") + ".step"))
    json.dump(summary, open(os.path.join(OUT, "drawing_numbers.json"), "w"), indent=1)
    print("drawings ->", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
