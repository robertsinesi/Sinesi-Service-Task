"""Front view into the crate (looking along +x, into the board edges), crate model in the frame of board 93:
where the tool's grips go at board 93 and at board 102 (15 Dec night: vertical handles, inside the slot's width), and which crate parts are there. Writes deck/Graphs/crate_front_boards_93_102.png/.pdf."""
import json, os, math, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
from scipy.spatial import ConvexHull
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("SRAM_THREADS", "0")
import sys; sys.argv = sys.argv[:1]
import crate_fit as cf                       # crate boxes (tool frame helpers); imports sram_tool too
GREEN, GOLD, INK, MUTE, RED = "#024731", "#C8B560", "#2C3E50", "#64748B", "#D62728"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 9})
D = json.load(open(os.path.join(HERE, "out", "viewer_data.json")))
tool = [p for p in D["parts"] if p["group"] == "d2"]
F8 = cf.frame_of(8)
SL = {8: 93, 9: 94, 12: 95, 13: 97, 16: 98, 17: 99, 19: 101, 20: 102}

def tool_hulls():
    out = []
    for p in tool:
        V = np.array(p["v"], float).reshape(-1, 3)
        V = V[V[:, 0] < 0] if (V[:, 0] < 0).sum() > 3 else V      # the part as seen from the front of the crate
        P = V[:, [2, 1]]
        if len(P) < 3: continue
        try: h = ConvexHull(P); out.append((P[h.vertices], p["color"]))
        except Exception: pass
    return out
H = tool_hulls()

def offset(slot):                       # where slot's board frame sits in board 93's frame (z, y)
    xs, yf, za = cf.frame_of(slot)
    return F8[0] - xs, za - F8[2]

fig, ax = plt.subplots(figsize=(13.3, 6.2))
Z0, Z1, Y0, Y1 = -40, 335, -60, 138
# crate parts in front of the boards (x between -200 and 0) and the boards' front edges
for n, p in cf.CR.items():
    if p["g"] in ("Ribbon & HV cables", "Network & fiber cables", "Harness (new)", "Fanout (new)") or "label" in n or "hole" in n:
        continue
    lo, hi = cf.to_tool(p["lo"], p["hi"], F8)
    if hi[0] < -200 or lo[0] > 0.5: continue
    if hi[2] < Z0 or lo[2] > Z1 or hi[1] < Y0 or lo[1] > Y1: continue
    big = (hi[1] - lo[1]) > 200 and (hi[2] - lo[2]) > 200
    if big: continue
    col = "#9aa3ad"
    if n.startswith("motherboard"): col = "#2f6b45"
    elif n.startswith("RHIC"): col = "#3a4f7a"
    elif n.startswith("SCROD"): col = "#3b6db3"
    elif n.startswith("SRAM"): col = "#5b3b8c"
    elif n.startswith(("front_side", "front_post", "rack_column")): col = "#7f8790"
    ax.add_patch(Rectangle((lo[2], lo[1]), hi[2] - lo[2], hi[1] - lo[1], fc=col, ec="none", alpha=0.55 if col == "#7f8790" else 0.8, zorder=2))
# the tool at board 93 and at board 102
for slot, tag in ((8, "93"), (20, "102")):
    dz, dy = offset(slot)
    for P, c in H:
        ax.add_patch(Polygon(P + [dz, dy], closed=True, fc=c, ec="#5a3a10", lw=0.3, alpha=0.75, zorder=4))
# labels
for s, b in SL.items():
    dz, dy = offset(s)
    ax.text(dz - 0.8, 104, str(b), ha="center", va="top", fontsize=9, color=GREEN, fontweight="bold")
dz20, dy20 = offset(20)
ax.annotate("crate model: side wall of the front section\nand a post in front of the board edges", xy=(dz20 + 48, 10), xytext=(Z1 - 2, -50),
            fontsize=10, color=MUTE, ha="right", bbox=dict(fc="white", ec="none", alpha=0.85), va="center", arrowprops=dict(arrowstyle="-", color=MUTE, lw=0.8), zorder=6)
ax.annotate("tool at board 93: grips one above the other; in front of the board edges\nit reaches over the next two slots, where the crate model is empty", xy=(12, 50), xytext=(60, -40), fontsize=10, color=INK, va="center",
            arrowprops=dict(arrowstyle="-", color=INK, lw=0.8), zorder=6, bbox=dict(fc="white", ec="none", alpha=0.85))
ax.annotate("tool at board 102: clear of the wall and the post", xy=(dz20 + 12, 50), xytext=(150, 128), fontsize=10, color=INK, va="center",
            arrowprops=dict(arrowstyle="-", color=INK, lw=0.8), zorder=6)
ax.text(Z0 + 2, Y0 + 3, "RHIC modules (below)", fontsize=8.5, color="#3a4f7a")
ax.set_xlim(Z0, Z1); ax.set_ylim(Y0, Y1); ax.set_aspect("equal")
ax.set_xlabel("across the crate, mm (seen from the front, components face right)"); ax.set_ylabel("up, mm")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_title("Looking into the crate at the board edges (crate model)", loc="left", fontsize=12, color=GREEN, fontweight="bold")
fig.tight_layout()
G = os.path.join(HERE, "deck", "Graphs")
fig.savefig(os.path.join(G, "crate_front_boards_93_102.png"), dpi=300); fig.savefig(os.path.join(G, "crate_front_boards_93_102.pdf"))
print("ok")
