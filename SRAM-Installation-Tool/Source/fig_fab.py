import sys, copy; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from draw import *
from matplotlib.patches import Rectangle, FancyBboxPatch
G = __import__("os").path.dirname(__import__("os").path.abspath(__file__)) + "/deck/Graphs/"
P = {p["name"].split(",")[0].split(":")[0].split("(")[0].strip(): p for p in DATA["parts"] if p["group"] == "d2"}
print(list(P))


def sh(name, dx=0, dy=0, dz=0, col=None):
    p = copy.deepcopy(P[name]); V = np.array(p["v"], float).reshape(-1, 3) + [dx, dy, dz]; p["v"] = V.ravel().tolist(); p["motion"] = None
    if col: p["color"] = col
    return p


C = KIND_COL
XL = (-6, 512); YL = (-4, 232)
W = 6.6; H = W * (YL[1] - YL[0]) / (XL[1] - XL[0])
fig = plt.figure(figsize=(W, H)); ax = fig.add_axes([0, 0, 1, 1]); setup(ax, XL, YL)
lab = dict(fontsize=6.3, color=INK, zorder=9000, va="center")
wlab = dict(fontsize=6.3, color="white", zorder=9000, va="center", fontweight="bold")
hd = dict(fontsize=7.2, fontweight="bold", va="center", zorder=9000)
# ---- print bed
ax.add_patch(Rectangle((0, 0), 220, 220, fc="#F6F8F7", ec=GREEN, lw=0.8, zorder=0))
ax.text(1, 226.5, "PRINTED: one 220 mm plate per tool", color=GREEN, **hd)
side = [sh("Frame + fixed grip", dx=200, dz=12.1, col=C["print"]), sh("Deep stop", dx=200, dz=12.1, col=C["print"]),
        sh("Lever + moving grip", dx=200, dz=80, col=C["print"]), sh("Carriage block", dx=227, dz=82.3, col=C["print"]),
        sh("Latch slide", dx=40, dz=164, col=C["print"])]
render(ax, side, "side", lw=0.35)
top = [sh("Latch guide", dx=122, dy=156.4, col=C["print"]), sh("Push pads", dx=-3, dy=192.1, col=C["esd"]), sh("Anvil pad", dx=96, dy=188, col=C["esd"])]
render(ax, top, "top", edge="#8a9099", lw=0.35)
ax.text(14, 81.5, "Frame + fixed grip, 188 long", **wlab)
ax.text(14, 130, "Lever + grip, 168 long", **wlab)
ax.text(12, 40, "Both lie on their side:\nlayers run along the load", fontsize=6.3, color=GREEN, zorder=9000, va="center")
ax.text(216, 157, "Carriage block", ha="right", **lab)
ax.text(10, 152, "Latch slide", **lab)
ax.text(80, 152, "Latch guide", **lab)
ax.text(10, 176.6, "Push pads", **lab)
ax.text(100, 176.6, "Anvil pads", **lab)
ax.text(184, 193, "ESD-safe", fontsize=6.3, color=C["esd"], fontweight="bold", zorder=9000, va="center", ha="left")
# ---- stainless
x0 = 236
ax.text(x0, 226.5, "CUT FROM STAINLESS", color="#5B6672", **hd)
met = [sh("Back jaw", dx=x0 + 70, dy=186, col=C["bar"]), sh("Front jaw", dx=x0 + 42, dy=146, col=C["bar"]),
       sh("Foot rail", dx=x0 + 70, dy=104, col=C["sheet"]), sh("Far hook", dx=x0 - 78, dy=66, col=C["sheet"])]
render(ax, met, "top", lw=0.35)
ax.text(x0, 206, "Back jaw: 3/16 × 1 in bar, 156.5 long", **lab)
ax.text(x0, 166, "Front jaw: 3/16 × 1 in bar, 130.5 long", **lab)
ax.text(x0, 124, "Foot rail: 1.5 mm sheet, cut and bent", **lab)
ax.text(x0 + 14, 64, "Far hook: machined (CNC / EDM)", **lab)
# ---- bought
x1 = 416
ax.text(x1, 226.5, "BOUGHT", color="#8A7A2E", **hd)
buy = [sh("Linear rail MGN9", dx=x1 + 60, dz=152, col=C["buy"]), sh("Rail carriage MGN9H", dx=x1 + 76, dz=152, col="#B8A44E")]
render(ax, buy, "side", lw=0.35)
ax.text(x1 + 40, 184, "Rail MGN9,\n50 mm,\nwith carriage", **lab)
buy2 = [sh("Latch rod", dx=x1 + 102, dy=118, col=C["buy"]), sh("Latch pull knob", dx=x1 + 102, dy=118, col=C["print"]), sh("Latch spring", dx=x1 + 42, dy=101, col=C["buy"])]
render(ax, buy2, "top", lw=0.35)
ax.text(x1, 140, "Latch rod with knob", **lab)
ax.text(x1 + 16, 108, "Latch spring", **lab)
buy3 = [sh("Lever pivot pin", dx=x1 + 64, dy=76, col=C["buy"]), sh("Link pin", dx=x1 + 28, dy=47, col=C["buy"]), sh("Travel stop", dx=x1 + 34, dy=27, col=C["buy"])]
render(ax, buy3, "top", lw=0.35)
ax.text(x1 + 10, 77.5, "Pivot pin, 5 mm", **lab)
ax.text(x1 + 10, 48.5, "Link pin, 4 mm", **lab)
ax.text(x1 + 12, 22, "Grip stop set screw", **lab)
ax.text(x1, 7, "+ 13 screws, 3 nuts, 6 inserts", **lab)
# scale bar
ax.plot([x0, x0 + 50], [14, 14], color=INK, lw=1.2, zorder=9000); ax.text(x0 + 56, 14, "50 mm, all parts at the same scale", fontsize=6.0, color=INK, ha="left", va="center", zorder=9000)
for xx in (x0, x0 + 50): ax.plot([xx, xx], [11.5, 16.5], color=INK, lw=0.8, zorder=9000)
fig.savefig(G + "tool_parts_flat.png", dpi=420, facecolor="white"); plt.close(fig)

# ---- numbers for the slides
vol = {k: mesh_volume(p) / 1000 for k, p in P.items()}
pr = sum(vol[k] for k in ("Frame + fixed grip", "Deep stop", "Lever + moving grip", "Carriage block", "Latch slide", "Latch guide"))
esd = vol["Push pads"] + vol["Anvil pad"]
st = vol["Back jaw"] + vol["Front jaw"] + vol["Foot rail"] + vol["Far hook"]
print(f"printed {pr:.1f} cm3 -> {pr*1.27:.0f} g solid PETG (1.27 g/cm3), {pr*1.24:.0f} g PLA; ESD {esd:.1f} cm3 -> {esd*1.27:.0f} g; stainless {st:.1f} cm3 -> {st*8.0:.0f} g")
# printed lever at the pivot: section between x = -61 planes, z 54.5..66, width 12.2, 5.2 mm hole centred at z 58.5
b = 12.2; lig = [(54.5, 58.5 - 2.6), (58.5 + 2.6, 66.0)]
A = [(z1 - z0) * b for z0, z1 in lig]; zc = sum(a * (z0 + z1) / 2 for a, (z0, z1) in zip(A, lig)) / sum(A)
I = sum(b * (z1 - z0) ** 3 / 12 + a * ((z0 + z1) / 2 - zc) ** 2 for a, (z0, z1) in zip(A, lig))
for F in (72.0, 150.0):
    M = F * 34.0
    print(f"lever at the pivot: {F:.0f} N on the jaw -> hand {F/2.2:.0f} N, moment {M:.0f} N mm, I {I:.0f} mm4, stress {M * max(zc - 54.5, 66 - zc) / I:.0f} MPa")
