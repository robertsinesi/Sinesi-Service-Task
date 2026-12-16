"""Figures of the force analysis: free-body diagrams drawn on the real outlines (hidden-line side views of the model, from
fa_numbers.py) with the forces of fa_calc.py, moment and stress diagrams along the parts, the guide's loads.
python3 docs/fa_figs.py  -> docs/fa/fig_*.pdf"""
import os, sys, json, pickle, math
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Arc, Circle, Rectangle
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lineart as LA
from fa_calc import calc

plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 7.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
                     "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "axes.labelsize": 7.5, "pdf.fonttype": 42, "axes.titlesize": 8})
OUT = os.path.join(HERE, "fa")
INK, GREY, LOAD, REAC, DIM, HI = "#1b2129", "#a9b1ba", "#c0392b", "#1f5fa8", "#5b6672", "#0b6e4f"
LA_ = pickle.load(open(os.path.join(OUT, "lines_A.pkl"), "rb")); LB_ = pickle.load(open(os.path.join(OUT, "lines_B.pkl"), "rb"))
C = calc(); G = C["geo"]; P = np.array(G["P"]); L = np.array(G["L"])
W = 6.3   # inches, text width


def arrow(ax, x, y, dx, dy, txt=None, col=LOAD, off=(0, 0), ha="center", va="center", lw=1.1, fs=7.5, tail=False, lab=None):
    """arrow ending at (x, y) (head at the point of application) coming from (x - dx, y - dy); tail=True: starts at the point.
    The label goes at the arrow's free end + off, or at the absolute point lab."""
    if tail:
        a, b = (x, y), (x + dx, y + dy)
    else:
        a, b = (x - dx, y - dy), (x, y)
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>,head_length=4,head_width=2.2", color=col, lw=lw, zorder=10, shrinkA=0, shrinkB=0))
    if txt:
        tx, ty = (a if not tail else b) if lab is None else lab
        ax.text(tx + (off[0] if lab is None else 0), ty + (off[1] if lab is None else 0), txt, color=col, ha=ha, va=va, fontsize=fs, zorder=11,
                bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.85))


def dim(ax, x0, x1, y, txt, col=DIM, fs=7, above=True, ext=None):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->,head_length=0.35,head_width=0.18", color=col, lw=0.6, shrinkA=0, shrinkB=0), zorder=9)
    ax.text((x0 + x1) / 2, y + (1.2 if above else -1.2), txt, ha="center", va="bottom" if above else "top", fontsize=fs, color=col, zorder=9)
    if ext:
        for xx, (ya, yb) in zip((x0, x1), ext):
            ax.plot([xx, xx], [ya, yb], color=col, lw=0.4, ls=(0, (2, 2)), zorder=8)


def pt(ax, x, y, name, dx=1.5, dy=1.5, col=INK, ha="left", fs=7.5):
    ax.plot([x], [y], "o", ms=2.6, color=col, zorder=12)
    ax.text(x + dx, y + dy, name, color=col, fontsize=fs, ha=ha, zorder=12, fontweight="bold")


def frame(ax, lines, pad=4):
    x0, x1, y0, y1 = LA.extent(lines, pad)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")


def save(fig, name):
    p = os.path.join(OUT, name); fig.savefig(p, bbox_inches="tight", pad_inches=0.02); plt.close(fig); return p


# ------------------------------------------------------------------------------------------------ 1. overview
def fig_overview():
    fig, ax = plt.subplots(figsize=(W, 3.1))
    LA.draw(ax, LA_["fixed_side"] + LA_["frame_side"], GREY, 0.45)
    LA.draw(ax, LA_["moving_side"], "#7f8c99", 0.5)
    LA.draw(ax, LA_["board_side"] + LA_["card_side"], "#9a7b4f", 0.45)
    LA.draw(ax, LA_["lever_side"], INK, 0.8)
    LA.draw(ax, LA_["pins_side"] + LA_["springs_side"], INK, 0.5)
    frame(ax, LA_["all_side"], 6); ax.set_ylim(-24, 118)
    pt(ax, *P, "P", -2.5, 3, ha="right"); pt(ax, *L, "L", 2, 3)
    ax.plot([G["xH"]], [14], "o", ms=2.6, color=INK, zorder=12); ax.text(G["xH"], 9, "H", ha="center", va="top", fontsize=7.5, fontweight="bold")
    ax.plot([G["xH"], G["xH"]], [14, 98], color=DIM, lw=0.4, ls=(0, (2, 2)))
    xc = G["x_card"]
    ax.plot([xc], [6.0], "o", ms=2.6, color=INK, zorder=12); ax.text(xc + 1, 15, "J (card on its connector)", fontsize=6.8, ha="center", fontweight="bold")
    ax.plot([xc, xc], [6, 13], color=INK, lw=0.4)
    ax.plot([G["x_anvil"]], [-7.6], "o", ms=2.6, color=INK, zorder=12); ax.text(G["x_anvil"], -12, "K (anvil, under the board)", fontsize=6.8, ha="center", va="top", fontweight="bold")
    for xx, z0 in ((P[0], 62), (L[0], 64)):
        ax.plot([xx, xx], [z0, 98], color=DIM, lw=0.4, ls=(0, (2, 2)))
    ax.plot([xc, xc], [16.5, 98], color=DIM, lw=0.4, ls=(0, (2, 2)))
    dim(ax, G["xH"], P[0], 100, f"$a_H$ = {G['aH']:.0f}")
    dim(ax, P[0], L[0], 100, f"$a_L$ = {L[0] - P[0]:.0f}")
    dim(ax, L[0], xc, 100, f"{xc - L[0]:.0f}")
    return save(fig, "fig_overview.pdf")


# ------------------------------------------------------------------------------------------------ 2. lever A free body
def fig_fbd_A():
    a = C["A"]["seated"]
    fig, ax = plt.subplots(figsize=(W, 2.45))
    LA.draw(ax, LA_["lever_side"], INK, 0.75)
    frame(ax, LA_["lever_side"], 8)
    ax.set_ylim(-4, 92); ax.set_xlim(-200, -5)
    pt(ax, *P, "P", -2.5, 2.5, ha="right"); pt(ax, *L, "L", 2.0, 2.5)
    s = 0.42   # mm per N for the arrows
    arrow(ax, G["xH"], 14, 0, a["Fh"] * s, f"$F_H$ = {a['Fh']:.1f} N", LOAD, (2.5, 2), ha="left", va="bottom", lab=(G["xH"] + 2.5, 2.5))
    arrow(ax, L[0], L[1], -a["Fx"] * s, a["Fc"] * s, f"$F_n$ = {a['Fn']:.1f} N, normal to the slot", REAC, lab=(L[0] + 3, 30), ha="left")
    arrow(ax, P[0], P[1], 0, -(a["Fc"] + a["Fh"]) * s * 0.6, f"$R$ = {a['R']:.1f} N", REAC, lab=(P[0] + 2.5, 82), ha="left")
    xe = L[0] + 9
    ax.plot([P[0], xe], [P[1], P[1] + (L[1] - P[1]) * (xe - P[0]) / (L[0] - P[0])], color=DIM, lw=0.4, ls=(0, (3, 2)))
    ax.text(xe + 1, L[1] + 0.5, f"slot, $\\theta$ = {a['th']:.1f}°", fontsize=6.5, color=DIM, va="center")
    for xx, z0 in ((G["xH"], 16), (P[0], 62), (L[0], 63)):
        ax.plot([xx, xx], [z0, 74], color=DIM, lw=0.4, ls=(0, (2, 2)))
    dim(ax, G["xH"], P[0], 72, f"$a_H$ = {G['aH']:.0f} mm")
    dim(ax, P[0], L[0], 72, f"$r$ = {a['r']:.2f} mm")
    return save(fig, "fig_fbd_A.pdf")


# ------------------------------------------------------------------------------------------------ 3. version B: grip and lever, separately
def fig_fbd_B():
    B = C["B"]; h = B["hands"][1]
    fig, axs = plt.subplots(2, 1, figsize=(W, 4.7), gridspec_kw=dict(hspace=0.05))
    s = 0.42
    ax = axs[0]
    LA.draw(ax, LB_["grip_side"], INK, 0.75); LA.draw(ax, LB_["lever_side"], GREY, 0.35)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-205, -5); ax.set_ylim(-2, 90)
    ax.text(-130, 86, "(a) moving grip", fontsize=7.5, fontweight="bold")
    pt(ax, *P, "P", 2, 5)
    arrow(ax, -150, 12, 0, h["Fh1"] * s, f"$F_H$ = {h['Fh1']:.1f} N", LOAD, lab=(-153, 2.0), ha="right")
    arrow(ax, -180.5, 32, 0, -B["S1"] * s, f"$S_1$ = {B['S1']:.2f} N", REAC, lab=(-184, 26), ha="right")
    arrow(ax, P[0], P[1], 0, -h["RG1"] * s * 2.5, f"$R_G$ = {h['RG1']:.1f} N", REAC, lab=(P[0] + 3, 82), ha="left")
    arrow(ax, B["xC"], 60.3, 0, -10, "$C$: only once it lands", "#8e44ad", lab=(B["xC"] - 1, 86), ha="left")
    ax.plot([-168], [52.5], "o", mfc="white", mec=INK, ms=4, zorder=12)
    ax.annotate("guide pin: no load\nduring the give", (-168, 52.5), (-140, 40), fontsize=6.3, color=DIM, arrowprops=dict(arrowstyle="-", lw=0.4, color=DIM),
                bbox=dict(fc="white", ec="none", pad=0.6))
    for xx, z0 in ((-180.5, 62), (P[0], 63)):
        ax.plot([xx, xx], [z0, 79], color=DIM, lw=0.4, ls=(0, (2, 2)))
    dim(ax, -180.5, P[0], 77, f"$a_S$ = {B['aS']:.1f}")
    ax.plot([-150, -150], [10, 4], color=DIM, lw=0.4, ls=(0, (2, 2))); ax.plot([P[0], P[0]], [53, 4], color=DIM, lw=0.4, ls=(0, (2, 2)))
    dim(ax, -150, P[0], 6, f"$a_H$ = {P[0] + 150:.0f}", above=True)
    ax = axs[1]
    LA.draw(ax, LB_["lever_side"], INK, 0.75); LA.draw(ax, LB_["grip_side"], GREY, 0.3)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-205, -5); ax.set_ylim(-2, 90)
    ax.text(-204, 86, "(b) lever", fontsize=7.5, fontweight="bold")
    pt(ax, *P, "P", -2.5, 2.5, ha="right"); pt(ax, *L, "L", 2.0, 2.5)
    arrow(ax, -180.5, 47, 0, B["S1"] * s, f"$S_1$ = {B['S1']:.2f} N", LOAD, lab=(-177.5, 34), ha="left")
    arrow(ax, L[0], L[1], -C["guide"]["rows"]["B"]["Fx0"] * s, B["Fc1"] * s, f"$F_n$ = {C['pins']['B']['Fn']:.1f} N", REAC, lab=(L[0] + 3, 30), ha="left")
    arrow(ax, P[0], P[1], 0, -(B["Fc1"] + B["S1"]) * s * 0.55, f"$R$ = {C['pins']['B']['R']:.1f} N", REAC, lab=(P[0] - 2.5, 86), ha="right")
    for xx, z0 in ((-180.5, 60), (P[0], 62), (L[0], 63)):
        ax.plot([xx, xx], [z0, 79], color=DIM, lw=0.4, ls=(0, (2, 2)))
    dim(ax, -180.5, P[0], 77, f"$a_S$ = {B['aS']:.1f}")
    dim(ax, P[0], L[0], 77, f"$r$ = {C['link'][0]['r']:.2f}")
    return save(fig, "fig_fbd_B.pdf")


# ------------------------------------------------------------------------------------------------ 4. the 12 Dec guide-pin design
def fig_old():
    fig, ax = plt.subplots(figsize=(W, 2.2))
    LA.draw(ax, LB_["grip_side"], GREY, 0.4); LA.draw(ax, LB_["lever_side"], GREY, 0.4)
    frame(ax, LB_["grip_side"] + LB_["lever_side"], 6); ax.set_ylim(30, 75); ax.set_xlim(-200, -45)
    pt(ax, *P, "P", 1.5, 2.5)
    for (x, z), ang, rho in zip(C["old"]["pins"], C["old"]["ang"], C["old"]["rho"]):
        ax.plot([x], [z], "o", mfc="white", mec=LOAD, ms=5, zorder=12)
        ax.plot([x, P[0]], [z, P[1]], color=LOAD, lw=0.6, ls=(0, (3, 2)))
        th = np.radians(np.linspace(-12, 12, 30))
        ax.plot(P[0] - rho * np.cos(th), P[1] - rho * np.sin(th), color=DIM, lw=0.4)
        ax.text(x, z - 5.5, f"pin at x = {x:g}, z = {z:g}\nradial line {ang:.1f}° below horizontal", fontsize=6.2, ha="center", va="top", color=LOAD,
                bbox=dict(fc="white", ec="none", pad=0.8))
    return save(fig, "fig_old.pdf")


# ------------------------------------------------------------------------------------------------ 5. bending along the levers
def fig_lever_bending():
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.3), sharey=True, gridspec_kw=dict(wspace=0.08))
    for ax, key, title in ((axs[0], "lev_A", "lever A, 72 N on the card"), (axs[1], "lev_B", f"lever B, full give ({C['B']['Fc1']:.1f} N)")):
        rows = C["bend"][key]
        xs = [r["x"] for r in rows]; sg = [r["sig"] for r in rows]
        ax.plot(xs, sg, "o-", color=INK, ms=3, lw=0.8)
        for r in rows:
            if r["sig"] > 9:
                ax.annotate(f"{r['sig']:.1f}", (r["x"], r["sig"]), (4, 2), textcoords="offset points", fontsize=6.3)
        ax.axhline(C["IN"]["S_petg"] / C["IN"]["SF"], color=LOAD, lw=0.6, ls=(0, (4, 2)))
        ax.text(-148, C["IN"]["S_petg"] / C["IN"]["SF"] + 0.6, f"allowable {C['IN']['S_petg'] / C['IN']['SF']:.0f} MPa ({C['IN']['S_petg']:.0f} / {C['IN']['SF']:.0f})", color=LOAD, fontsize=6.3)
        ax.set_title(title, loc="left"); ax.set_xlabel("x (mm)"); ax.grid(lw=0.25, color="#dde1e5")
        ax.set_xlim(-155, -62)
    axs[0].set_ylabel("bending stress $|M|/Z$ (MPa)"); axs[0].set_ylim(0, 27)
    return save(fig, "fig_lever_bending.pdf")


# ------------------------------------------------------------------------------------------------ 6. hinge plates (B), over-squeeze
def fig_hinge():
    B = C["B"]; h = B["hands"][0]; F = C["IN"]["F_sq"]; q = h["sq"][F]
    fig, ax = plt.subplots(figsize=(W, 2.6))
    LA.draw(ax, LB_["grip_side"], INK, 0.75)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_ylim(-4, 88); ax.set_xlim(-210, -40)
    s = 0.25
    pt(ax, *P, "P", 2, 6)
    arrow(ax, h["xh"], 12, 0, F * s * 0.5, f"$F$ = {F:.0f} N (hand)", LOAD, lab=(h["xh"] + 3, 4), ha="left")
    arrow(ax, -180.5, 30, 0, -B["S1"] * s * 1.5, f"$S_1$ = {B['S1']:.1f} N", REAC, (-2, 2), ha="right", va="bottom")
    arrow(ax, B["xC"], 60.3, 0, -q["C"] * s, f"$C$ = {q['C']:.1f} N", REAC, (0, 2), va="bottom")
    arrow(ax, P[0], P[1], 0, -q["RG"] * s, f"$R_G$ = {q['RG']:.1f} N", REAC, (2, 3), ha="left", va="bottom")
    ax.add_patch(Rectangle((-96, 54), 35, 14, fill=False, ec=HI, lw=0.9, ls=(0, (3, 1.5)), zorder=9))
    ax.text(-78, 70, "hinge plates, 2 × 2.9 × 14 mm", color=HI, fontsize=6.5, ha="center")
    return save(fig, "fig_hinge.pdf")


# ------------------------------------------------------------------------------------------------ 7. guide: carriage block loads
def fig_guide():
    g = C["guide"]["rows"]["B"]
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.4), gridspec_kw=dict(width_ratios=[1.6, 1], wspace=0.05))
    ax = axs[0]
    LA.draw(ax, LB_["moving_side"], INK, 0.7); LA.draw(ax, LB_["frame_side"], GREY, 0.35)
    frame(ax, LB_["moving_side"], 6); ax.set_ylim(-26, 80)
    s = 0.35
    arrow(ax, G["x_card"], 8.2, 0, g["Fc"] * s * 0.6, f"card on the jaw, {g['Fc']:.1f} N", REAC, lab=(G["x_card"] - 3, -4), ha="right")
    arrow(ax, L[0], L[1], 0, -g["Fc"] * s * 0.6, f"link pin, {g['Fc']:.1f} N", LOAD, lab=(L[0] + 3, 44), ha="left", tail=True)
    dim(ax, L[0], G["x_card"], 66, f"{g['arm']:.0f} mm  →  $M_P$ = {g['MP']:.2f} N·m", ext=[(62, 64), (14, 64)])
    ax.text(-62, 76, "side view (x, z): pitch moment on the carriage", fontsize=7)
    ax = axs[1]
    yh, yc = G["yh"], G["yc"]
    ax.add_patch(Rectangle((-10, -12.7 + yc), 20, 25.4, fill=False, ec=GREY, lw=0.5))
    ax.plot([-14, 14], [0, 0], color=DIM, lw=0.5, ls=(0, (4, 2))); ax.text(14.5, -1.2, f"card, connector axis: y = 0", fontsize=6, va="center", color=DIM)
    ax.plot([-14, 14], [yh, yh], color=LOAD, lw=0.5, ls=(0, (4, 2))); ax.text(14.5, yh + 0.8, f"link pin: y = {yh:g}", fontsize=6, va="center", color=LOAD)
    ax.plot([-14, 14], [yc, yc], color=GREY, lw=0.5, ls=(0, (1, 1.5))); ax.text(-14.5, yc, f"rail: y = {yc:g}", fontsize=6, va="center", ha="right", color=DIM)
    ax.annotate("", (-6, 0), (-6, yh), arrowprops=dict(arrowstyle="<->", lw=0.6, color=DIM))
    ax.text(0, -9, f"{yh:g} mm apart: $M_Y$ = {g['MY']:.2f} N·m", fontsize=6.3, ha="center")
    ax.set_xlim(-34, 50); ax.set_ylim(-16, 18); ax.set_aspect("equal"); ax.axis("off")
    ax.text(-28, 16, "end view (y up): yaw", fontsize=7)
    return save(fig, "fig_guide.pdf")


# ------------------------------------------------------------------------------------------------ 8. jaws: moment, stress along x
def fig_jaws():
    J = C["jaws"]
    fig, axs = plt.subplots(2, 1, figsize=(W, 3.6), sharex=True, gridspec_kw=dict(hspace=0.12, height_ratios=[1, 1.25]))
    ax = axs[0]
    LA.draw(ax, LB_["moving_side"], INK, 0.55); LA.draw(ax, LB_["backjaw_side"], INK, 0.55); LA.draw(ax, LB_["card_side"] + LB_["board_side"], GREY, 0.4)
    ax.set_xlim(-45, 92); ax.set_ylim(-15, 17); ax.set_aspect("equal"); ax.axis("off")
    arrow(ax, G["x_card"], 8.2, 0, 7, "card pushes the front jaw up", REAC, lab=(G["x_card"] - 3, 13.5), ha="right", fs=6.5)
    arrow(ax, G["x_anvil"], -7.6, 0, -7, "board pushes the back jaw down", REAC, lab=(G["x_anvil"] - 3, -12), ha="right", fs=6.5)
    ax.axvline(G["blk_x1"], color=HI, lw=0.5, ls=(0, (3, 2))); ax.text(G["blk_x1"] + 0.8, 16.5, "front face of the carriage block", fontsize=6, color=HI, va="top", bbox=dict(fc="white", ec="none", pad=0.5))
    ax.axvline(G["bx"], color="#8e44ad", lw=0.5, ls=(0, (3, 2))); ax.text(G["bx"] - 0.8, -14.5, "front edge of the frame base", fontsize=6, color="#8e44ad", ha="right", bbox=dict(fc="white", ec="none", pad=0.5))
    ax = axs[1]
    FB = C["B"]["Fc1"]
    for key, col, lab in (("front_push", INK, f"front jaw, push {FB:.1f} N"), ("back_push", LOAD, f"back jaw, push {FB:.1f} N"), ("front_pull", REAC, f"front jaw, pull-off {C['IN']['F_pull']:.0f} N")):
        r = J[key]["rows"]
        ax.plot([q["x"] for q in r], [q["sig"] for q in r], color=col, lw=0.9, label=lab)
        w = J[key]["worst"]; ax.plot([w["x"]], [w["sig"]], "o", color=col, ms=3)
        o = {"front_push": (10, 6), "back_push": (-6, -14), "front_pull": (10, -12)}[key]
        ax.annotate(f"{w['sig']:.0f} MPa at x = {w['x']:g}", (w["x"], w["sig"]), o, textcoords="offset points", fontsize=6.3, color=col, ha="left" if o[0] > 0 else "right")
    ax.axhline(C["IN"]["Sy_304"], color="#8e44ad", lw=0.6, ls=(0, (4, 2))); ax.text(30, C["IN"]["Sy_304"] + 3, "304 annealed, minimum yield 205 MPa", fontsize=6.3, color="#8e44ad")
    al = C["IN"]["Sy_304"] / C["IN"]["SF"]
    ax.axhline(al, color="#8e44ad", lw=0.6, ls=(0, (1, 1.5))); ax.text(30, al + 3, f"allowable {al:.0f} MPa (factor 3)", fontsize=6.3, color="#8e44ad")
    st = J["crit_B"]["step"]
    ax.plot([st["x"]], [st["sig"]], "s", color=INK, ms=3, mfc="white")
    ax.annotate(f"step, with $K_t$ = {st['Kt']:.2f}: {st['sig']:.0f} MPa", (st["x"], st["sig"]), (-50, 18), textcoords="offset points", fontsize=6.3, color=INK,
                arrowprops=dict(arrowstyle="-", lw=0.4, color=INK))
    ax.set_ylabel("bending stress (MPa)"); ax.set_xlabel("x (mm)"); ax.grid(lw=0.25, color="#dde1e5"); ax.legend(fontsize=6.3, frameon=False, loc="upper right", bbox_to_anchor=(1, 0.85))
    ax.set_ylim(0, 230)
    return save(fig, "fig_jaws.pdf")


# ------------------------------------------------------------------------------------------------ 9. foot rail: pull-off load path
def fig_foot():
    fig, ax = plt.subplots(figsize=(W, 2.6))
    LA.draw(ax, LB_["foot_side"], INK, 0.7); LA.draw(ax, LB_["board_side"], "#9a7b4f", 0.45); LA.draw(ax, LB_["backjaw_side"] + LB_["frame_side"], GREY, 0.35)
    ax.set_xlim(-75, 92); ax.set_ylim(-16, 24); ax.set_aspect("equal"); ax.axis("off")
    for x in np.linspace(G["j1"][0], G["j1"][1], 7):
        arrow(ax, x, 0.3, 0, 4, None, REAC, lw=0.7, tail=True)
    ax.text(np.mean(G["j1"]), 21, f"pull-off: the board pushes up on the flange, {C['IN']['F_pull']:.0f} N over the connector", ha="center", fontsize=6.5, color=REAC)
    for x, z in G["tab_screws"]:
        ax.plot([x], [z], "o", color=HI, ms=3.4)
    ax.text(-74, -14.5, "the tab is bolted to the back jaw's edge by two M3 screws (green): they take the moment", fontsize=6.3, color=INK)
    ax.axvline(0.0, color="#8e44ad", lw=0.5, ls=(0, (3, 2)))
    ax.text(0.8, 22.5, "board edge", fontsize=5.8, color="#8e44ad")
    return save(fig, "fig_foot.pdf")


if __name__ == "__main__":
    for f in (fig_overview, fig_fbd_A, fig_fbd_B, fig_old, fig_lever_bending, fig_hinge, fig_guide, fig_jaws, fig_foot):
        print(f())
