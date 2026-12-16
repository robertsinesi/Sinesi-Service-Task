"""Figures of the force analysis (15 Dec night: vertical handles): free-body diagrams drawn on the real outlines (hidden-line views of the
model, from fa_numbers.py) with the forces of fa_calc.py, stress along the parts, the guide's loads, the jaws and the foot rail.
python3 docs/fa_figs.py  -> docs/fa/fig_*.pdf"""
import os, sys, json, pickle, math
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Circle
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lineart as LA
from fa_calc import calc

plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 7.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
                     "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "axes.labelsize": 7.5, "pdf.fonttype": 42, "axes.titlesize": 8})
OUT = os.path.join(HERE, "fa")
INK, GREY, LOAD, REAC, DIM, HI = "#1b2129", "#a9b1ba", "#c0392b", "#1f5fa8", "#5b6672", "#0b6e4f"
LA_ = pickle.load(open(os.path.join(OUT, "lines_A.pkl"), "rb")); LB_ = pickle.load(open(os.path.join(OUT, "lines_B.pkl"), "rb"))
C = calc(); G = C["geo"]; P = np.array(G["P"]); IN = C["IN"]
D = np.array(G["D"]); S0 = np.array(G["spin"][:2]); RS = G["rs"]
W = 6.3   # inches, text width


def arrow(ax, x, y, dx, dy, txt=None, col=LOAD, off=(0, 0), ha="center", va="center", lw=1.1, fs=7.0, tail=False, lab=None):
    """arrow with its head at (x, y) coming from (x - dx, y - dy); tail=True: it starts at the point. Label at the free end + off, or at lab."""
    a, b = ((x, y), (x + dx, y + dy)) if tail else ((x - dx, y - dy), (x, y))
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>,head_length=4,head_width=2.2", color=col, lw=lw, zorder=10, shrinkA=0, shrinkB=0))
    if txt:
        tx, ty = (b if tail else a) if lab is None else lab
        ax.text(tx + (off[0] if lab is None else 0), ty + (off[1] if lab is None else 0), txt, color=col, ha=ha, va=va, fontsize=fs, zorder=11,
                bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.85))


def dim(ax, a, b, txt, col=DIM, fs=6.5, off=(0, 1.2)):
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->,head_length=0.35,head_width=0.18", color=col, lw=0.6, shrinkA=0, shrinkB=0), zorder=9)
    ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], txt, ha="center", va="bottom", fontsize=fs, color=col, zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.85))


def pt(ax, x, y, name, dx=1.5, dy=1.5, col=INK, ha="left", fs=7.5):
    ax.plot([x], [y], "o", ms=2.6, color=col, zorder=12)
    ax.text(x + dx, y + dy, name, color=col, fontsize=fs, ha=ha, zorder=12, fontweight="bold")


def frame(ax, lines, pad=4):
    x0, x1, y0, y1 = LA.extent(lines, pad)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")


def save(fig, name):
    p = os.path.join(OUT, name); fig.savefig(p, bbox_inches="tight", pad_inches=0.02); plt.close(fig); return p


def out_of_page(ax, x, y, r=2.2, col=REAC, into=False):
    ax.add_patch(Circle((x, y), r, fill=False, ec=col, lw=0.8, zorder=11))
    if into:
        ax.plot([x - r * 0.6, x + r * 0.6], [y - r * 0.6, y + r * 0.6], color=col, lw=0.8, zorder=11)
        ax.plot([x - r * 0.6, x + r * 0.6], [y + r * 0.6, y - r * 0.6], color=col, lw=0.8, zorder=11)
    else:
        ax.plot([x], [y], "o", ms=1.6, color=col, zorder=11)


# ------------------------------------------------------------------------------------------------ 1. overview: the tool from the component side
def fig_overview():
    fig, ax = plt.subplots(figsize=(W, 3.0))
    LA.draw(ax, LA_["frame_z"] + LA_["fixed_z"], GREY, 0.35)
    LA.draw(ax, LA_["moving_z"] + LA_["card_z"], "#8c96a1", 0.4)
    LA.draw(ax, LA_["slider_z"], HI, 0.6); LA.draw(ax, LA_["springs_z"], "#3a7ca5", 0.5)
    LA.draw(ax, LA_["lever_z"], INK, 0.9)
    frame(ax, LA_["frame_z"] + LA_["lever_z"] + LA_["moving_z"], 4)
    pt(ax, *P, "P", dx=2, dy=2); pt(ax, *S0, "S", dx=2, dy=-5); pt(ax, D[0], D[1], "D", dx=2, dy=2)
    pt(ax, G["xH"], G["hand_y"], "H", dx=-2, dy=2.5, ha="right"); pt(ax, G["x_card"], G["yc"], "J", dx=2, dy=2)
    pt(ax, RS["x"], RS["yb"], "B", dx=-2, dy=-5, ha="right"); pt(ax, RS["x"], RS["yt"], "T", dx=-2, dy=1.5, ha="right")
    dim(ax, (G["xH"], P[1] + 18), (P[0], P[1] + 18), f"$a_H$ = {G['aH']:.0f}")
    ax.plot([P[0], S0[0]], [P[1], S0[1]], color=LOAD, lw=0.6, ls=(0, (3, 2)))
    ax.text(P[0] + 3.5, (P[1] + S0[1]) / 2, f"r = {C['kin']['r'][0]:.2f}", fontsize=6.5, color=LOAD)
    ax.text(ax.get_xlim()[0] + 2, ax.get_ylim()[1] - 3, "seen from the component side (+z): x along the tool, y up", fontsize=6.5, color=DIM, va="top")
    return save(fig, "fig_overview.pdf")


# ------------------------------------------------------------------------------------------------ 2. version A: the lever, the slider, the carriage
def fig_fbd_A():
    c = C["case"]["A"]
    fig = plt.figure(figsize=(W, 5.6))
    ax = fig.add_axes([0.0, 0.47, 1.0, 0.53])
    LA.draw(ax, LA_["lever_z"], INK, 0.8); LA.draw(ax, LA_["frame_z"], "#d5dade", 0.3)
    frame(ax, LA_["lever_z"], 10); ax.set_ylim(28, 112)
    s = 0.22                                                    # mm of arrow per N
    arrow(ax, G["xH"], G["hand_y"], 0, -c["Fh"] * s, f"hand $F_H$ = {c['Fh']:.1f} N", LOAD, off=(0, 2.5))
    arrow(ax, RS["x"], RS["yt"], 0, c["Frs"] * s * 2, f"return spring {c['Frs']:.1f} N ($\\times$2)", REAC, off=(0, -2.5), va="top")
    arrow(ax, S0[0], S0[1], -c["Ftx"] * s, -c["Fty"] * s, f"slider pin: {c['Ftx']:.1f} N back, {abs(c['Fty']):.1f} N {'down' if c['Fty'] > 0 else 'up'}", REAC, tail=True, off=(0, -2.5), va="top")
    R = np.array(c["Rvec"])
    arrow(ax, P[0], P[1], R[0] * s, R[1] * s, f"pivot $R$ = {c['R']:.1f} N", REAC, tail=True, off=(3, 2), ha="left")
    pt(ax, *P, "P", dx=-3, dy=2, ha="right")
    ax.set_title(f"(a) Lever A, card seated at {c['Fc']:.0f} N, dry friction ($\\mu$ = {c['mu']:g}): forces on the lever (to scale)", loc="left", fontsize=7.5)
    # (b) the slider and the carriage from the RHIC side: x right, z up
    ax = fig.add_axes([0.0, 0.0, 1.0, 0.44])
    LA.draw(ax, LA_["slider_x"], HI, 0.7); LA.draw(ax, LA_["moving_x"], INK, 0.55); LA.draw(ax, LA_["card_x"] + LA_["board_x"], GREY, 0.35)
    ax.set_xlim(-95, 92); ax.set_ylim(-18, 44); ax.set_aspect("equal"); ax.axis("off")
    s2 = 0.18
    zc = G["zf0"]
    arrow(ax, G["x_card"], zc, 0, c["Fc"] * s2, f"card on the jaw, $F_c$ = {c['Fc']:.0f} N", REAC, lab=(G["x_card"] + 2, zc - 6), ha="left")
    arrow(ax, D[0], D[2], c["F_slot"] * s2, -c["Fc"] * s2, f"slot on the drive pin: {c['F_slot']:.1f} N along x, {c['Fc']:.0f} N along z", LOAD, tail=True, lab=(D[0] + 8, D[2] - 15), ha="left")
    arrow(ax, S0[0], G["spin"][2], c["Fs"] * s2, 0, f"lever on the slider, $F_s$ = {c['Fs']:.1f} N", LOAD, tail=False, lab=(S0[0] - 2, G["spin"][2] + 6), ha="left")
    zw = G["z_wall"]
    arrow(ax, D[0], zw, 0, -c["Fc"] * s2, f"guide channel on the slider: {c['Fc']:.0f} N (friction {c['Fs'] - c['F_slot']:.1f} N)", REAC, lab=(D[0] + 3, zw + 13), ha="left")
    ax.plot([D[0]], [D[2]], "o", color=INK, ms=2.5); ax.text(D[0] - 2, D[2] + 2.5, "D", fontsize=7.5, fontweight="bold", ha="right")
    ax.set_title("(b) Slider (green) and the carriage block with the jaw, seen from the RHIC side: the slot turns the slider's push into the jaw's", loc="left", fontsize=7.5)
    return save(fig, "fig_fbd_A.pdf")


# ------------------------------------------------------------------------------------------------ 3. version B: the grip and the lever
def fig_fbd_B():
    c = C["case"]["B_lever"]; h = [r for r in C["B"]["hands"] if abs(r["xh"] - G["xH"]) < 1e-6][0]
    gl = json.load(open(os.path.join(OUT, "numbers_B.json")))["gl"]
    fig, axs = plt.subplots(2, 1, figsize=(W, 5.2), gridspec_kw=dict(hspace=0.08))
    s = 0.25
    ax = axs[0]
    LA.draw(ax, LB_["grip_z"], INK, 0.8); LA.draw(ax, LB_["lever_z"], "#c9cfd6", 0.4)
    frame(ax, LB_["grip_z"], 10)
    F = C["IN"]["F_sq"]; q = h["sq"][F]
    arrow(ax, G["xH"], gl["ytop"] + 22, 0, -F * s * 0.4, f"hand {F:.0f} N ($\\times$0.4)", LOAD, off=(0, 2.5))
    arrow(ax, gl["x"], gl["ytop"], 0, C["B"]["S1"] * s, f"limiter spring {C['B']['S1']:.1f} N", REAC, off=(0, -2.5), va="top", tail=True)
    arrow(ax, C["B"]["xC"], gl["stop_y"], 0, q["C"] * s * 0.4, f"landing $C$ = {q['C']:.1f} N ($\\times$0.4)", REAC, off=(0, -2.5), va="top", tail=True)
    arrow(ax, P[0], P[1], 0, q["RG"] * s * 0.4, f"hinge $R_G$ = {q['RG']:.1f} N ($\\times$0.4)", REAC, off=(2, 2), ha="left", tail=True)
    ax.set_title(f"(a) Moving grip B, landed, a {F:.0f} N squeeze at the grip's centre: the extra squeeze goes into the fixed grip, not the lever", loc="left", fontsize=7.5)
    ax = axs[1]
    LA.draw(ax, LB_["lever_z"], INK, 0.8)
    frame(ax, LB_["lever_z"], 10)
    arrow(ax, gl["x"], gl["ybot"], 0, -c["S"] * s, f"limiter spring {c['S']:.1f} N", LOAD, off=(0, 2.5))
    arrow(ax, RS["x"], RS["yt"], 0, RS["F_seat"] * s * 2, f"return spring {RS['F_seat']:.1f} N ($\\times$2)", REAC, off=(0, -2.5), va="top")
    arrow(ax, S0[0], S0[1], -c["Ftx"] * s, -c["Fty"] * s, f"slider pin {c['Ftx']:.1f} N", REAC, tail=True, off=(0, -2.5), va="top")
    R = np.array(c["Rvec"])
    arrow(ax, P[0], P[1], R[0] * s, R[1] * s, f"pivot {c['R']:.1f} N", REAC, tail=True, off=(3, 2), ha="left")
    ax.set_title(f"(b) Lever B at the highest preload the set screw allows, full give, dry: {c['Fc']:.0f} N on the card", loc="left", fontsize=7.5)
    return save(fig, "fig_fbd_B.pdf")


# ------------------------------------------------------------------------------------------------ 4. stress along the printed parts
def fig_bending():
    T = C["T"]
    fig, ax = plt.subplots(figsize=(W, 2.6))
    for key, col, lab in ((T["lever_A"], INK, "lever A, 72 N, dry"), (T["lever_B"], LOAD, "lever B, highest preload, full give"),
                          (T["fixed"]["A_close"], HI, "fixed grip, closing (A)"), (T["fixed"]["B_land"], "#8e44ad", "fixed grip, grip landed, 150 N (B)"),
                          ([r for r in T["grip_B"] if abs(r["xh"] - G["xH"]) < 1e-6][0]["rows"], REAC, "moving grip B, 150 N squeeze")):
        ax.plot([r["pos"] for r in key], [r["sig"] for r in key], "o-", color=col, lw=0.9, ms=2.5, label=lab)
    al = IN["S_petg"] / IN["SF"]
    ax.axhline(al, color=DIM, lw=0.6, ls=(0, (4, 2))); ax.text(-79, al + 0.3, f"allowable {al:.0f} MPa (36 MPa in the layers / 3)", fontsize=6.3, color=DIM, ha="right")
    ax.set_xlabel("x (mm): section cut from the part"); ax.set_ylabel("largest normal stress (MPa)")
    ax.grid(lw=0.25, color="#dde1e5"); ax.legend(fontsize=6.3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3); ax.set_ylim(0, 14.5)
    return save(fig, "fig_lever_bending.pdf")


# ------------------------------------------------------------------------------------------------ 5. the guide's loads: the card and the drive pin, seen from the component side
def fig_guide():
    g = C["guide"]["rows"]["B"]
    fig, ax = plt.subplots(figsize=(W, 2.6))
    LA.draw(ax, LB_["moving_z"], INK, 0.6); LA.draw(ax, LB_["frame_z"], "#d5dade", 0.3); LA.draw(ax, LB_["slider_z"], HI, 0.4)
    ax.set_xlim(-75, 95); ax.set_ylim(-18, 55); ax.set_aspect("equal"); ax.axis("off")
    Jx, Jy = G["x_card"], G["yc"]
    out_of_page(ax, Jx, Jy, col=REAC); ax.text(Jx + 3, Jy - 4.5, f"card on the jaw: {g['Fc']:.1f} N out of the page", fontsize=6.5, color=REAC)
    out_of_page(ax, D[0], D[1], col=LOAD, into=True); ax.text(D[0] + 3, D[1] + 3, f"drive pin: {g['Fc']:.1f} N into the page", fontsize=6.5, color=LOAD)
    dim(ax, (D[0], -12), (Jx, -12), f"{g['arm_x']:.0f} mm: pitch $M_P$ = {g['MP']:.2f} N m")
    ax.plot([D[0], D[0]], [D[1], -12], color=DIM, lw=0.4, ls=(0, (2, 2))); ax.plot([Jx, Jx], [Jy, -12], color=DIM, lw=0.4, ls=(0, (2, 2)))
    ax.annotate("", (Jx + 18, Jy), (Jx + 18, D[1]), arrowprops=dict(arrowstyle="<->", lw=0.6, color=DIM))
    ax.plot([D[0], Jx + 20], [D[1], D[1]], color=DIM, lw=0.4, ls=(0, (2, 2)))
    ax.text(Jx + 20, (Jy + D[1]) / 2, f"{g['arm_y']:.1f} mm:\nyaw $M_Y$ = {g['MY']:.2f} N m", fontsize=6.5, color=DIM, va="center")
    ax.text(-74, 52, "seen from the component side: the two forces along z make the moments the MGN9H carriage must hold", fontsize=6.5, color=DIM, va="top")
    return save(fig, "fig_guide.pdf")


# ------------------------------------------------------------------------------------------------ 6. jaws: stress along x
def fig_jaws():
    J = C["jaws"]
    fig, axs = plt.subplots(2, 1, figsize=(W, 3.6), sharex=True, gridspec_kw=dict(hspace=0.12, height_ratios=[1, 1.25]))
    ax = axs[0]
    LA.draw(ax, LB_["moving_x"], INK, 0.55); LA.draw(ax, LB_["fixed_x"], INK, 0.45); LA.draw(ax, LB_["card_x"] + LB_["board_x"], GREY, 0.4)
    ax.set_xlim(-45, 92); ax.set_ylim(-15, 20); ax.set_aspect("equal"); ax.axis("off")
    arrow(ax, G["x_card"], G["zf0"], 0, 7, "card pushes the front jaw up", REAC, lab=(G["x_card"] - 3, 14.5), ha="right", fs=6.5)
    arrow(ax, G["x_anvil"], -7.6, 0, -7, "board pushes the back jaw down", REAC, lab=(G["x_anvil"] - 3, -12), ha="right", fs=6.5)
    ax.axvline(G["blk_x1"], color=HI, lw=0.5, ls=(0, (3, 2))); ax.text(G["blk_x1"] + 0.8, 19.5, "front face of the carriage block", fontsize=6, color=HI, va="top", bbox=dict(fc="white", ec="none", pad=0.5))
    ax.axvline(G["bx"], color="#8e44ad", lw=0.5, ls=(0, (3, 2))); ax.text(G["bx"] - 0.8, -14.5, "front edge of the frame base", fontsize=6, color="#8e44ad", ha="right", bbox=dict(fc="white", ec="none", pad=0.5))
    ax = axs[1]
    FB = C["B"]["Fc1"]
    for key, col, lab in (("front_push", INK, f"front jaw, push {FB:.1f} N (B)"), ("back_push", LOAD, f"back jaw, push {FB:.1f} N (B)"), ("front_pull", REAC, f"front jaw, pull-off {IN['F_pull']:.0f} N")):
        r = J[key]["rows"]
        ax.plot([q["x"] for q in r], [q["sig"] for q in r], color=col, lw=0.9, label=lab)
        w_ = J[key]["worst"]; ax.plot([w_["x"]], [w_["sig"]], "o", color=col, ms=3)
        o = {"front_push": (10, 6), "back_push": (-6, -14), "front_pull": (10, -12)}[key]
        ax.annotate(f"{w_['sig']:.0f} MPa at x = {w_['x']:g}", (w_["x"], w_["sig"]), o, textcoords="offset points", fontsize=6.3, color=col, ha="left" if o[0] > 0 else "right")
    ax.axhline(IN["Sy_304"], color="#8e44ad", lw=0.6, ls=(0, (4, 2))); ax.text(30, IN["Sy_304"] + 3, "304 annealed, minimum yield 205 MPa", fontsize=6.3, color="#8e44ad")
    al = IN["Sy_304"] / IN["SF"]
    ax.axhline(al, color="#8e44ad", lw=0.6, ls=(0, (1, 1.5))); ax.text(30, al + 3, f"allowable {al:.0f} MPa (factor 3)", fontsize=6.3, color="#8e44ad")
    ax.set_ylabel("bending stress (MPa)"); ax.set_xlabel("x (mm)"); ax.grid(lw=0.25, color="#dde1e5"); ax.legend(fontsize=6.3, frameon=False, loc="upper right", bbox_to_anchor=(1, 0.85))
    ax.set_ylim(0, 230)
    return save(fig, "fig_jaws.pdf")


# ------------------------------------------------------------------------------------------------ 7. foot rail: pull-off load path
def fig_foot():
    fig, ax = plt.subplots(figsize=(W, 2.6))
    LA.draw(ax, LB_["fixed_x"], INK, 0.6); LA.draw(ax, LB_["board_x"], "#9a7b4f", 0.45); LA.draw(ax, LB_["frame_x"], GREY, 0.35)
    ax.set_xlim(-75, 92); ax.set_ylim(-16, 24); ax.set_aspect("equal"); ax.axis("off")
    for x in np.linspace(G["j1"][0], G["j1"][1], 7):
        arrow(ax, x, G["foot_z0"] - G["shoe_t"], 0, 4, None, REAC, lw=0.7, tail=False)
    ax.text(np.mean(G["j1"]), 21, f"pull-off: the board pushes up on the shoe under the flange, {IN['F_pull']:.0f} N over the connector", ha="center", fontsize=6.5, color=REAC)
    for x, z in G["tab_screws"]:
        ax.plot([x], [z], "o", color=HI, ms=3.4)
    ax.text(-74, -14.5, "the tab is bolted to the back jaw's edge by two M3 screws (green): they take the moment", fontsize=6.3, color=INK)
    ax.axvline(0.0, color="#8e44ad", lw=0.5, ls=(0, (3, 2))); ax.text(0.8, 22.5, "board edge", fontsize=5.8, color="#8e44ad")
    return save(fig, "fig_foot.pdf")


if __name__ == "__main__":
    for f in (fig_overview, fig_fbd_A, fig_fbd_B, fig_bending, fig_guide, fig_jaws, fig_foot):
        print(f())
