"""Close-up pictures of where the tool overlaps the crate model (red = the overlap itself, computed from the meshes).
1) Board 93 (slot 8): the RHIC modules below the tool, seen onto the component side and in a section across the grip.
2) Boards 101 and 102 (slots 19, 20): side view with the crate's side wall, front post and rack column.
Writes deck/Graphs/crate_hits_board93.png and crate_hits_boards101_102.png."""
import json, sys, numpy as np
import manifold3d as mf
import trimesh
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon as MPoly
from shapely.geometry import Polygon, box as sbox, MultiPolygon
from shapely.ops import polygonize, unary_union
sys.path.insert(0, "/home/claude/work")
import crate_fit as cf
import draw
from draw import render, setup, note, dim, INK, MUTE, GREEN, RED

D = json.load(open("/home/claude/work/out/viewer_data.json"))
TOOL = [p for p in D["parts"] if p["group"] == "d2"]
G = "/home/claude/work/deck/Graphs/"
SLOT_BOARD = {8: 93, 19: 101, 20: 102}


def mesh(p, s=0.0):
    V = draw.verts(p, s); T = np.array(p["t"], int).reshape(-1, 3)
    return V, T


def manifold_of(V, T):
    tm = trimesh.Trimesh(np.asarray(V, float), np.asarray(T, int), process=True)
    tm.merge_vertices(digits_vertex=4); tm.remove_unreferenced_vertices()
    try:
        m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))
        if m.status() != mf.Error.NoError: raise ValueError(m.status())
        return m
    except Exception as e:
        print("  not closed, skipped in the overlap:", e)
        return mf.Manifold()


def crate_boxes(slot, region):
    fr = cf.frame_of(slot); k = cf.SLOT_MB[slot]
    out = []
    skip_g = ("Ribbon & HV cables", "Network & fiber cables", "Harness (new)", "Fanout (new)", "Rack", "Floor & pit")
    for n, p in cf.CR.items():
        if (p["g"] in skip_g and not n.startswith("rack_column")) or "label" in n or n.startswith(f"SRAM_aux_{k}") or "TARGETX" in n or n == f"{k}_mezz_conn":   # the connector the tool works on is not an obstacle
            continue
        lo, hi = cf.to_tool(p["lo"], p["hi"], fr)
        rlo, rhi = np.array(region[0]), np.array(region[1])
        if np.any(hi <= rlo) or np.any(lo >= rhi):
            continue
        out.append((n, lo, hi, p["c"]))
    return out


def overlaps(boxes, s=0.0):
    """[(crate name, tool part name, volume, V, T)] for every tool part / crate box pair that really overlaps (mesh boolean)."""
    res = []
    tm = {p["name"]: manifold_of(*mesh(p, s)) for p in TOOL}
    for n, lo, hi, c in boxes:
        bx = mf.Manifold.cube(list(hi - lo)).translate(list(lo))
        for p in TOOL:
            m = tm[p["name"]]
            if m.is_empty():
                continue
            x = m ^ bx
            v = x.volume()
            if v > 0.05:
                mm = x.to_mesh()
                res.append((n, p["name"], v, np.array(mm.vert_properties)[:, :3], np.array(mm.tri_verts)))
    return res


def on_top(ax, fn):
    """Run a render call and lift what it drew above everything else (render() restarts its z-order at 1)."""
    n0, l0 = len(ax.collections), len(ax.lines)
    fn()
    for c in ax.collections[n0:]:
        c.set_zorder(c.get_zorder() + 8000)


def hits_as_parts(hl):
    return [dict(name="hit", color=RED, group="hit", kind="hit", motion=None, v=V.ravel().tolist(), t=T.ravel().tolist()) for (_, _, _, V, T) in hl]


def boxes2d(ax, boxes, i, j, fc="#B9C3CF", ec="#55606E", a=0.28, labels=None, z=0.5):
    for n, lo, hi, c in boxes:
        ax.add_patch(Rectangle((lo[i], lo[j]), hi[i] - lo[i], hi[j] - lo[j], fc=c if c else fc, ec=ec, lw=0.5, alpha=a, zorder=z))


def short(n):
    return {"Frame + fixed grip (printed)": "frame", "Lever + moving grip (printed)": "lever and grip", "Carriage block (printed)": "carriage block",
            "Back jaw: 3/16 x 1 in stainless bar": "back jaw", "Rail carriage MGN9H": "rail carriage", "Linear rail MGN9, 50 mm": "rail"}.get(n, n.split(",")[0].split(":")[0])


# ======================================================================== 1) board 93: RHIC modules
slot = 8
REG = ([-215, -40, -20], [100, 40, 115])
B = crate_boxes(slot, REG)
H0 = overlaps(B, 0.0); H1 = overlaps(B, 1.0)
rh = [h for h in H0 if h[0].startswith("RHIC")]
print("board 93, seated:", len(H0), "overlaps;", sorted({(h[0], short(h[1]), round(h[2], 1)) for h in H0}))
print("board 93, open:", sorted({(h[0], short(h[1]), round(h[2], 1)) for h in H1}))
ytop = min(lo[1] for n, lo, hi, c in B if n.startswith("RHIC") and hi[1] > -20 for _ in [0]) if False else max(hi[1] for n, lo, hi, c in B if n.startswith("RHIC"))
_allv = np.vstack([np.array(p["v"]).reshape(-1, 3) for p in TOOL])
ybot_tool = _allv[_allv[:, 0] < -12.0, 1].min()                 # lower face of the tool in front of the board, where the RHIC modules are
print(f"RHIC tops at y = {ytop:.2f}; tool bottom face y = {ybot_tool:.2f}; overlap {ytop - ybot_tool:.2f} mm")

fig = plt.figure(figsize=(11.5, 5.6))
ax1 = fig.add_axes([0.01, 0.54, 0.98, 0.45]); ax2 = fig.add_axes([0.01, 0.01, 0.55, 0.50]); ax3 = fig.add_axes([0.59, 0.01, 0.40, 0.50])
# (a) onto the component side, x right, y up
setup(ax1, (-205, 95), (-22, 24))
rb = [b for b in B if b[0].startswith("RHIC")]
for n, lo, hi, c in rb:
    ax1.add_patch(Rectangle((max(lo[0], -205), max(lo[1], -24)), min(hi[0], 95) - max(lo[0], -205), min(hi[1], 22) - max(lo[1], -24), fc="#F2C7C7", ec="#B04040", lw=0.4, alpha=0.35, zorder=0.4))
mbb = [b for b in B if b[0].startswith(("motherboard", "MB1_mezz"))]
for n, lo, hi, c in mbb:
    ax1.add_patch(Rectangle((lo[0], max(lo[1], -24)), hi[0] - lo[0], min(hi[1], 22) - max(lo[1], -24), fc="#DCEBE0", ec="#7FA08A", lw=0.4, alpha=0.6, zorder=0.3))
render(ax1, TOOL, "top", lw=0.25)
on_top(ax1, lambda: render(ax1, hits_as_parts(rh), "top", color=lambda p: RED, lw=0.0, edge=RED))
ax1.axhline(ytop, color=RED, lw=0.8, ls=(0, (4, 2)), zorder=9000)
ax1.axhline(ybot_tool, color=INK, lw=0.6, ls=(0, (2, 2)), zorder=9000)
ax1.text(-203, 23.5, "Board 93, looking onto the component side of the motherboard (tool seated)", fontsize=10.5, color=GREEN, fontweight="bold", va="top")
dim(ax1, (60, ybot_tool), (60, ytop), 66, f"{ytop - ybot_tool:.1f} mm", side="v", ext=False, color=RED, fs=9, tpos=(77, (ytop + ybot_tool) / 2))
note(ax1, (-120, -15), (-150, -19), "RHIC module tops (crate model): everything below the red dashed line", color="#B04040", fs=8)
note(ax1, (-60, ytop - 1.0), (-30, -19), "red: tool inside the RHIC modules, the whole length in front of the board", color=RED, fs=8)
note(ax1, (60, 10), (80, 16.5), "motherboard", color=MUTE, fs=8)
# (b) section across the grip at x = -120, z right, y up
X0 = -120.0
setup(ax2, (-14, 112), (-22, 24))
for n, lo, hi, c in B:
    if lo[0] <= X0 <= hi[0] and hi[1] > -24:
        isr = n.startswith("RHIC")
        ax2.add_patch(Rectangle((lo[2], max(lo[1], -24)), hi[2] - lo[2], min(hi[1], 22) - max(lo[1], -24), fc="#F2C7C7" if isr else "#C9D3DE", ec="#B04040" if isr else "#55606E", lw=0.5, alpha=0.55, zorder=1))
secs = []
for p in TOOL:
    V, T = mesh(p, 0.0)
    tri = trimesh.Trimesh(V, T, process=False)
    seg = trimesh.intersections.mesh_plane(tri, [1, 0, 0], [X0, 0, 0])
    if len(seg) == 0:
        continue
    lines = [((round(a[2], 3), round(a[1], 3)), (round(b[2], 3), round(b[1], 3))) for a, b in seg]
    polys = list(polygonize(lines))
    if not polys:
        continue
    u = unary_union(polys)
    secs.append((p, u))
    for g in (u.geoms if hasattr(u, "geoms") else [u]):
        ax2.add_patch(MPoly(np.array(g.exterior.coords), fc=p["color"], ec="#10151c", lw=0.5, zorder=3))
        for h in g.interiors:
            ax2.add_patch(MPoly(np.array(h.coords), fc="white", ec="#10151c", lw=0.4, zorder=3.1))
for n, lo, hi, c in B:
    if lo[0] <= X0 <= hi[0] and n.startswith("RHIC"):
        r = sbox(lo[2], lo[1], hi[2], hi[1])
        for p, u in secs:
            x = u.intersection(r)
            for g in (x.geoms if hasattr(x, "geoms") else [x]):
                if g.area > 0.01 and g.geom_type == "Polygon":
                    ax2.add_patch(MPoly(np.array(g.exterior.coords), fc=RED, ec=RED, lw=0.6, zorder=5))
ax2.axhline(ytop, color=RED, lw=0.7, ls=(0, (4, 2)), zorder=6)
ax2.text(-12, 23.5, f"Section across the grip at {abs(X0):.0f} mm in front of the board", fontsize=9.5, color=GREEN, fontweight="bold", va="top")
ax2.text(110, -21.5, "z: out of the component side →", fontsize=7, color=MUTE, ha="right")
ax2.text(50, -18, "RHIC modules of the boards below (thin plates)", fontsize=7.5, color="#B04040", ha="center", zorder=7, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
ax2.text(36, 2, "moving grip\nand finger loop", fontsize=7.5, color=INK, ha="center", va="center", zorder=7)
ax2.text(84, 2, "fixed grip\nand thumb loop", fontsize=7.5, color="white", ha="center", va="center", zorder=7)
# (c) the question it hangs on
ax3.axis("off")
txt = (f"What the model says\n"
       f"• The RHIC modules' tops are {-ytop:.1f} mm below the connector axis;\n   the tool reaches {-ybot_tool:.1f} mm below it: {ytop - ybot_tool:.1f} mm into them,\n   along the whole tool in front of the board.\n"
       f"• Same overlap seated and open (it is the tool's width, not its motion).\n\n"
       f"What the crate says\n"
       f"• You measured 31 mm from the RHIC connector top to the SCROD edge;\n   the model has 26.0 mm from the module top.\n"
       f"• If the 31 mm is the real gap the tool (25.4 mm) fits with room;\n   if the module tops are where the model puts them, the tool is\n   {ytop - ybot_tool:.1f} mm too wide here.\n\n"
       f"To settle it: one measurement in the crate, from the top of the\nRHIC module (not its connector) to the SCROD edge.")
ax3.text(0, 1.0, txt, fontsize=7.9, color=INK, va="top", ha="left", linespacing=1.35)
fig.savefig(G + "crate_hits_board93.png", dpi=200, facecolor="white"); plt.close(fig)

# ======================================================================== 2) boards 101 and 102: side wall and front post
fig, axs = plt.subplots(2, 1, figsize=(11.5, 10.0))
fig.subplots_adjust(left=0.02, right=0.98, top=0.97, bottom=0.02, hspace=0.08)
for ax, slot in zip(axs, (19, 20)):
    REG = ([-215, -20, -25], [100, 22, 120])
    B = crate_boxes(slot, REG)
    H0 = overlaps(B, 0.0)
    H1 = overlaps(B, 1.0)
    nonr = [h for h in H0 if not h[0].startswith("RHIC")]
    _fr = cf.frame_of(slot)
    sp = cf.to_tool(cf.CR["front_side_left_panel"]["lo"], cf.CR["front_side_left_panel"]["hi"], _fr)
    fp = cf.to_tool(cf.CR["front_post_rear_left"]["lo"], cf.CR["front_post_rear_left"]["hi"], _fr)
    print(f"board {SLOT_BOARD[slot]} seated:", sorted({(h[0], short(h[1]), round(h[2], 1)) for h in nonr}))
    print(f"board {SLOT_BOARD[slot]} open extra:", sorted({(h[0], short(h[1]), round(h[2], 1)) for h in H1 if not h[0].startswith("RHIC")} - {(h[0], short(h[1]), round(h[2], 1)) for h in nonr}))
    setup(ax, (-205, 95), (-22, 130))
    for n, lo, hi, c in B:
        if n.startswith("RHIC") or n.startswith(("SCROD", "MB", "motherboard")) and hi[1] < -20:
            continue
        if not n.startswith(("front_", "rack_", "motherboard")):
            continue
        isw = n.startswith(("front_side", "front_post", "rack_column"))
        ax.add_patch(Rectangle((max(lo[0], -205), max(lo[2], -22)), min(hi[0], 95) - max(lo[0], -205), min(hi[2], 118) - max(lo[2], -22),
                               fc="#B9C3CF" if isw else "#DCEBE0", ec="#55606E", lw=0.5, alpha=0.45 if isw else 0.5, zorder=0.4))
    render(ax, TOOL, "side", lw=0.25)
    on_top(ax, lambda: render(ax, hits_as_parts(nonr), "side", color=lambda p: RED, lw=0.0, edge=RED))
    for n in ("front_side_left_panel", "front_post_rear_left", "rack_column_left"):
        p_ = cf.CR[n]; lo, hi = cf.to_tool(p_["lo"], p_["hi"], cf.frame_of(slot))
        x0, x1, z0, z1 = max(lo[0], -205), min(hi[0], 95), max(lo[2], -22), min(hi[2], 118)
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc="none", ec="#1f2a36", lw=1.1, hatch="////", zorder=9500))
    grp = lambda n: ("frame (fixed grip)" if n == "frame" else "lever and grip" if n == "lever and grip" else "carriage block" if n == "carriage block"
                     else "rail and carriage" if n in ("rail", "rail carriage") else "return spring and its cap" if n.startswith("Return spring") else "screws, pins, inserts")
    parts_hit = sorted({grp(short(h[1])) for h in nonr if h[2] > 1.0}, key=lambda t: ["frame (fixed grip)", "lever and grip", "carriage block", "rail and carriage", "return spring and its cap", "screws, pins, inserts"].index(t))
    ax.text(-203, 129, f"Board {SLOT_BOARD[slot]} (slot {slot}), side view, tool seated: red = tool inside the crate", fontsize=10.5, color=GREEN, fontweight="bold", va="top")
    fr = cf.frame_of(slot)
    def tb(n):
        p = cf.CR[n]; return cf.to_tool(p["lo"], p["hi"], fr)
    sp = tb("front_side_left_panel"); fp = tb("front_post_rear_left"); rc = tb("rack_column_left")
    note(ax, (-150, (sp[0][2] + sp[1][2]) / 2), (-150, sp[1][2] + 22 if slot == 19 else sp[1][2] + 40), "side wall of the front section", color="#55606E", fs=8)
    note(ax, ((fp[0][0] + fp[1][0]) / 2, (fp[0][2] + fp[1][2]) / 2), (-90 if slot == 19 else -100, -12), "front post", color="#55606E", fs=8)
    note(ax, (5, min(rc[1][2], 116) - 4), (55, 104), "rack column", color="#55606E", fs=8)
    ax.text(93, -20, "in red, seated: " + ", ".join(parts_hit) + ("; open, the front post also takes the jaw screws and inserts" if slot == 20 else "; open, more of the carriage block"), fontsize=7.8, color=RED, ha="right", va="bottom")
    ax.text(-203, 121, f"hatched: crate parts. Side wall {sp[0][2]:.0f}-{sp[1][2]:.0f} mm out from the component side (the tool reaches 76, its thumb loop 105);\nfront post {abs(fp[1][0]):.0f}-{abs(fp[0][0]):.0f} mm in front of the board edge, {fp[0][2]:.0f}-{fp[1][2]:.0f} mm out: where the carriage block and lever pivot are",
            fontsize=7.8, color=INK, va="top")
fig.savefig(G + "crate_hits_boards101_102.png", dpi=200, facecolor="white"); plt.close(fig)
print("done")
