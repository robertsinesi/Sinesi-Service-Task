import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from draw import *
from matplotlib.patches import Rectangle, Circle
from PIL import Image
G = __import__("os").path.dirname(__import__("os").path.abspath(__file__)) + "/deck/Graphs/"
fig = plt.figure(figsize=(6.8, 3.283))
axp = fig.add_axes([0.0, 0.0, 0.40, 1.0]); axm = fig.add_axes([0.42, 0.0, 0.58, 1.0])
im = Image.open(__import__("os").path.dirname(__import__("os").path.abspath(__file__)) + "/photos/clearance_31mm.jpg").crop((330, 430, 1512, 1750))
axp.imshow(im); axp.axis("off")
def mark(ax, xy, txt, to):
    ax.add_patch(Circle(xy, 40, fc="none", ec="#FFD400", lw=2.2, zorder=5))
    ax.annotate(txt, xy=xy, xytext=to, fontsize=8.5, color="black", fontweight="bold", ha="center", va="center", zorder=6,
                bbox=dict(boxstyle="round,pad=0.3", fc="#FFD400", ec="none"), arrowprops=dict(arrowstyle="-", color="#FFD400", lw=1.6, shrinkB=10))
mark(axp, (345, 520), "jaw A: metal corner\nof the RHIC module?", (300, 120))
mark(axp, (745, 830), "jaw B: on the SCROD?", (830, 1130))
axp.text(20, 1290, "Reading on the scale: 31 mm", fontsize=9, color="white", fontweight="bold", va="bottom", bbox=dict(boxstyle="round,pad=0.3", fc="black", ec="none", alpha=0.6))
# ---- model, tool frame, seen from the component side: x = depth (0 at the board front edge), y = up (0 at the connector axis)
setup(axm, (-88, 62), (-36, 44))
R = lambda x0, x1, y0, y1, c, **k: axm.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=c, ec="#10151c", lw=0.6, **k))
R(0, 62, -36, 36, "#DCEBE0", zorder=1)                        # motherboard
R(-6, 62, 17.05, 36, "#3a6ea5", zorder=2)                     # SCROD board
R(-20, 10, 18.45, 33.55, "#e0d6c2", zorder=3)                 # SFP cage on the SCROD
R(-88, -12, -36, -8.95, "#1f3566", zorder=2)                  # RHIC module board
R(-88, -42, -17.95, -8.95, "#bfc4ca", zorder=3)               # RHIC module top frame
R(-12, 4, -36, -13.95, "#9aa0a6", zorder=3)                   # RHIC edge connector on the motherboard
R(12.7, 62, -12.9, 12.18, "#5b3b8c", zorder=2, alpha=0.55)    # SRAM card
R(-70, 0, -11.1, 14.3, "#E08A3C", zorder=4, alpha=0.45)       # tool body in front of the board
R(-70, -12, -11.1, -8.95, "#D62728", zorder=5, alpha=0.9)     # overlap as modelled
T = dict(fontsize=7.5, zorder=10, ha="center", va="center", fontweight="bold")
axm.text(30, 27, "SCROD", color="white", **T); axm.text(-5, 26, "fibre\nsocket", color=INK, **{**T, "fontsize": 6.5})
axm.text(-70, -22, "RHIC module", color="white", **T); axm.text(-65, -13.4, "its metal top", color=INK, **{**T, "fontsize": 6.5})
axm.text(-4, -27, "RHIC\nconn.", color=INK, **{**T, "fontsize": 6.5}); axm.text(44, -17.5, "motherboard", color=MUTE, **T)
axm.text(40, 0, "SRAM card", color="white", **T); axm.text(-52, 8, "tool body,\n25.4 tall", color="#8a4a12", **T)
dim(axm, (-28, -8.95), (-28, 17.05), -28, "26.0", side="v", ext=False, color=RED, fs=9, tpos=(-28, 9.5))
dim(axm, (-3, -13.95), (-3, 17.05), -3, "31.0", side="v", ext=False, color=GREEN, fs=9, tpos=(-3, -3))
note(axm, (-28, -4), (-56, 26), "model: RHIC module top\nto SCROD edge", color=RED, fs=7.5)
note(axm, (-3, 6), (36, -30), "model: RHIC connector top\nto SCROD edge", color=GREEN, fs=7.5)
note(axm, (-40, -10), (-44, -31), "2.2 overlap if 26 is right", color=RED, fs=7)
axm.text(-86, 43, "The same place in the crate model (to scale, mm)", fontsize=9.5, color=GREEN, fontweight="bold", va="top")
fig.savefig(G + "clearance_31_question.png", dpi=400, facecolor="white"); plt.close(fig)
