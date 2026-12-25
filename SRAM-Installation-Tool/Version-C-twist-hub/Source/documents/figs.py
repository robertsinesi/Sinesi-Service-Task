"""Figures of version C's force analysis and slides, from the model's numbers. python3 figs.py [name ...]"""
import sys, json, math, io, contextlib, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyArrowPatch, Rectangle
sys.path.insert(0, "/home/claude/cf")
with contextlib.redirect_stdout(io.StringIO()): import analysis_c as S, tool_c as T, bars_c as B
import subprocess; subprocess.run(["python3", "nums.py"], stdout=subprocess.DEVNULL, check=True)
N = json.load(open("nums.json")); BR = {k: np.load(f"/home/claude/cf/bars_{k}.npz") for k in ("flat", "curved", "tapered")}
INK, MUTE, GRID, GRN, ORG, BLU, RED, STEEL = "#1b2430", "#5b6673", "#e3e7eb", "#0b7a4b", "#d9822b", "#2f6ea5", "#c62b2b", "#c3cad2"
plt.rcParams.update({"font.family": "Inter", "font.size": 9, "axes.edgecolor": "#b9c1c9", "axes.linewidth": .7, "axes.labelcolor": MUTE, "xtick.color": MUTE, "ytick.color": MUTE, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6, "axes.axisbelow": True, "pdf.fonttype": 42, "text.color": INK})
def save(f, n): f.savefig(f"fig/{n}.pdf", bbox_inches="tight", pad_inches=.04); f.savefig(f"fig/{n}.png", dpi=220, bbox_inches="tight", pad_inches=.04); plt.close(f); print(n)
def arr(ax, p, q, col, lab="", off=(0, 0), ha="center", va="center", lw=1.8, size=9.5):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, color=col, lw=lw, shrinkA=0, shrinkB=0, zorder=6)); ax.text(p[0] + off[0], p[1] + off[1], lab, ha=ha, va=va, size=size, color=INK, zorder=7)
def bar(ax, front, y0=0, fc=STEEL, prof=None, **k):
    X = np.linspace(T.BAR_X0, T.XTIP if front else 86.5, 200); t = np.array([T.bar_t(x) for x in X]) if prof is None else prof(X); s = 1 if front else -1
    ax.add_patch(Polygon(np.r_[np.c_[X, np.full_like(X, y0)], np.c_[X[::-1], y0 + s * t[::-1]]], closed=True, fc=fc, ec=INK, lw=.9, **k))
FIG = {}
def fig(f): FIG[f.__name__] = f; return f

@fig
def fbd():
    f, (a, b) = plt.subplots(2, 1, figsize=(7.2, 4.5), gridspec_kw=dict(hspace=.12))
    for ax in (a, b): ax.set_xlim(-146, 118); ax.set_aspect("equal"); ax.axis("off")
    Fk, Fh, R = N["F"], N["Fh"], N["Rh"]; k = 26 / 207
    a.set_ylim(-38, 42); bar(a, True, 0); a.text(-138, 36, "(a) Front bar", weight="bold", color=INK)
    fA, fB = S.fA * Fk, S.fB * Fk; arr(a, (S.xA, -4 - fA * k * 1.6), (S.xA, 0), RED, f"{fA:.0f} N", (-2, -3), "right"); arr(a, (S.xB, -4 - fB * k * 1.6), (S.xB, 0), RED, f"{fB:.0f} N", (2, -3), "left")
    for x in (T.XS1, T.XS2): arr(a, (x, 8), (x, -22), BLU, "", lw=1.6)
    a.text(T.HUB[0] - 4, -27, f"the hub's thread pulls: {Fh:.0f} N", ha="center", color=INK); arr(a, (T.XR, -22), (T.XR, 0), GRN, f"hinge springs:\n{R:.0f} N", (-4, 5), "right"); a.text(66, -33, f"card pushes back: {Fk:.0f} N", ha="center", color=INK)
    y = 18
    for x0, x1, t in ((T.XR, T.HUB[0], f"c = {S.c:.0f}"), (T.HUB[0], 64, f"a = {S.a:.0f}")): a.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", color=MUTE, lw=.8, shrinkA=0, shrinkB=0)); a.text((x0 + x1) / 2, y + 4, t + " mm", ha="center", color=MUTE)
    for x in (T.XR, T.HUB[0], 64): a.plot([x, x], [9, 21], color=MUTE, lw=.6)
    b.set_ylim(-42, 38); bar(b, False, 0); b.text(-138, 34, "(b) Back bar", weight="bold", color=INK)
    arr(b, (T.HUB[0], 0), (T.HUB[0], 26), BLU, "", lw=1.8); b.text(T.HUB[0] + 4, 25, f"pivot screw: {Fh:.0f} N", ha="left"); arr(b, (T.XR, 22), (T.XR, 0), GRN, f"hinge:\n{R:.0f} N", (-4, -5), "right"); arr(b, (64, 17), (64, 0), RED, f"board on the anvil: {Fk:.0f} N", (0, 5)); save(f, "fbd")

@fig
def bending():
    f, ax = plt.subplots(3, 1, figsize=(7.2, 6.4), sharex=True, gridspec_kw=dict(height_ratios=[.8, 1, 1.35], hspace=.16)); X = BR["flat"]["X"]
    a = ax[0]; a.axis("off"); a.set_ylim(-15, 26); a.set_xlim(-116, 92)
    bar(a, True, 6); bar(a, False, 0); a.plot(X, 6 + BR["flat"]["tf"], color=MUTE, lw=1, ls=(0, (4, 3))); a.plot(X, -BR["flat"]["tb"], color=MUTE, lw=1, ls=(0, (4, 3))); a.text(-100, 20, "front bar", color=INK); a.text(-100, -13.5, "back bar", color=INK); a.text(88, 21, "dashed: the flat 3/16 in bars", ha="right", color=MUTE, size=8.5)
    a = ax[1]; a.plot(X, BR["tapered"]["Mf"] / 1000, color=GRN, lw=2); a.plot(X, BR["tapered"]["Mb"] / 1000, color=BLU, lw=2); a.set_ylabel("bending moment (N m)"); a.set_ylim(0, 9.4); i = np.argmax(BR["tapered"]["Mb"]); a.text(-36, 8.35, f"back bar, {BR['tapered']['Mb'].max()/1000:.1f} N m at the hub", color=INK); a.text(-63, 1.7, "front bar: the hub's pull\nis spread over four screws", color=INK, size=8.5)
    a = ax[2]; a.plot(X, BR["flat"]["sf"], color=MUTE, lw=1.6, ls=(0, (4, 2))); a.plot(X, BR["tapered"]["sf"], color=GRN, lw=2); a.plot(X, BR["tapered"]["sb"], color=BLU, lw=2); a.axhline(205 / 3, color=RED, lw=1, ls=(0, (2, 2))); a.text(90, 205 / 3 + 2.5, "68 MPa: a third of\nannealed 304's yield", ha="right", color=INK, size=8.5)
    a.text(-36, 107, f"flat 3/16 in front bar, {BR['flat']['sf'].max():.0f} MPa", color=INK); a.annotate(f"tapered front bar,\n{BR['tapered']['sf'].max():.0f} MPa", (22, 38.5), (74, 42), color=INK, ha="center", va="center", size=9, arrowprops=dict(arrowstyle="-", color=GRN, lw=.8)); a.annotate("tapered back bar", (-15, 31), (-22, 12), color=INK, ha="center", size=9, arrowprops=dict(arrowstyle="-", color=BLU, lw=.8)); a.set_ylabel("bending stress (MPa)"); a.set_ylim(0, 118); a.set_xlabel("x (mm): hinge at −104, hub at −40, motherboard's edge at 0, connector at 64")
    for q in ax[1:]:
        for x, l in ((-104, "hinge"), (-40, "hub"), (64, "connector")): q.axvline(x, color="#aab3bc", lw=.7, zorder=0)
    save(f, "bending")

@fig
def shapes():
    f, ax = plt.subplots(1, 1, figsize=(7.2, 2.9)); X = np.linspace(-113, 88, 600); lim = T.GAP - T.STUB - T.ZF0 - T.PHI_OPEN * (X - T.XR)
    ax.fill_between(X[X >= 0], lim[X >= 0], 12, color="#f3d9d7", lw=0); ax.plot(X[X >= 0], lim[X >= 0], color=RED, lw=1.4); ax.text(44, 8.1, "next board's solder pins,\ngrips open", color=INK, ha="center", size=8.5)
    q = lambda k: np.interp(X, BR[k]["X"], BR[k]["tf"]); ax.plot(X, q("flat"), color=MUTE, lw=1.8, ls=(0, (4, 2))); ax.plot(X, q("curved"), color=ORG, lw=2); ax.plot(X, q("tapered"), color=GRN, lw=2.4)
    ax.annotate("flat 3/16 in", (-90, 4.76), (-90, 3.2), color=INK, ha="center", arrowprops=dict(arrowstyle="-", color=MUTE, lw=.7)); ax.annotate("one straight taper (chosen)", (-22, 7.16), (-52, 9.6), color=INK, ha="center", arrowprops=dict(arrowstyle="-", color=GRN, lw=.8)); ax.annotate("curved back", (12, 6.37), (4, 4.0), color=INK, ha="center", arrowprops=dict(arrowstyle="-", color=ORG, lw=.8)); ax.set_ylim(0, 11); ax.set_xlim(-113, 90); ax.set_ylabel("front bar's thickness (mm)"); ax.set_xlabel("x (mm): hub at −40, connector at 64, tip at 88"); save(f, "shapes")

@fig
def limiter():
    f, ax = plt.subplots(1, 1, figsize=(7.2, 3.0)); d = np.linspace(-3, T.OVER, 700)
    g = lambda st: np.array([S.card_force(q, st) for q in d]); stiff = lambda st: np.array([max(0, (q * S.RAT - S.off + st)) / (S.cf + S.cb) for q in d])
    x = (T.OVER - d) * 0 + (d + 3) / (T.OVER + 3) * 100
    for st, c, l in ((0, GRN, f"card seated: {N['F']:.0f} N"), (1, BLU, f"1 mm too high: {N['F1']:.0f} N"), (4, RED, f"4 mm in the way: {N['FJ']:.0f} N")): ax.plot(x, g(st), color=c, lw=2.2); ax.text(101, g(st)[-1] + {0: -4, 1: 4, 4: 0}[st], l, va="center", size=9)
    s4 = stiff(4); ax.plot(x[s4 < 175], s4[s4 < 175], color=MUTE, lw=1.4, ls=(0, (4, 2))); ax.text(72, 158, f"4 mm in the way, without the springs:\nover {int(stiff(4)[-1] // 50 * 50)} N at the end", size=8.5, color=INK, ha="left"); ax.axhline(N["FTH"], color="#aab3bc", lw=.8, ls=(0, (2, 2))); ax.text(1, N["FTH"] + 4, f"the hinge springs give at {N['FTH']:.0f} N", size=8.5, color=INK); ax.set_ylim(0, 178); ax.set_xlim(0, 100); ax.set_ylabel("force on the card (N)"); ax.set_xlabel("last part of the squeeze (%)"); save(f, "limiter")

@fig
def hand():
    f, ax = plt.subplots(1, 1, figsize=(4.4, 2.8)); mu = np.linspace(0, .4, 60); h = [S.hand(N["F"], m)[0] for m in mu]; o = [S.hand(40, m, sign=-1)[0] for m in mu]; ax.plot(mu, h, color=GRN, lw=2.2); ax.plot(mu, o, color=BLU, lw=2.2); ax.text(.395, 22.6, "seating a card", size=9, ha="right"); ax.text(.395, 5.6, "pulling a card off", size=9, ha="right")
    for m, l in ((.15, "greased"), (.35, "dry")): ax.plot(m, S.hand(N["F"], m)[0], "o", color=GRN, ms=7, mec="white", mew=1.5); ax.annotate(f"{l}: {S.hand(N['F'], m)[0]:.0f} N", (m, S.hand(N["F"], m)[0]), (m - .008, S.hand(N["F"], m)[0] + 3), ha="right", size=9)
    ax.set_ylim(0, 38); ax.set_xlim(0, .4); ax.set_xlabel("friction in the thread"); ax.set_ylabel("force of the hand (N)"); save(f, "hand")

@fig
def factors():
    R_ = [q for q in N["rows"] if q[4] == "MPa" and "bearing" not in q[1]]; R_ = sorted(R_, key=lambda q: q[6]); f, ax = plt.subplots(1, 1, figsize=(7.4, .27 * len(R_) + .7)); y = np.arange(len(R_))[::-1]; v = np.array([q[6] for q in R_])
    ax.barh(y, v, height=.62, color=[GRN if q >= 3 else ORG for q in v]); ax.axvline(3, color=INK, lw=1)
    for i, q in zip(y, R_): ax.text(q[6] + .08, i, f"{q[6]:.1f}", va="center", size=8.5); 
    ax.set_yticks(y, [f"{q[1]}{', across the layers' if 'across' in q[0] else ''}: {q[2]}" for q in R_], size=8.2, color=INK); ax.set_ylim(-.6, len(R_) - .2); ax.set_xlim(0, max(v) + .8); ax.grid(axis="y", visible=False); ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0); ax.set_xlabel("factor of safety (rule: at least 3)"); save(f, "factors")

PCB = "#8fb79f"
def _R(ax, x0, x1, y0, y1, c, **k): ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=c, ec="none", **k))
def _gap(ax, x, y0, y1, txt, tx, ty, ha="center"): ax.plot([x, x], [y0, y1], color=RED, lw=3, solid_capstyle="butt", zorder=9); ax.annotate(txt, (x, (y0 + y1) / 2), (tx, ty), ha=ha, va="center", size=11, weight="bold", color=INK, arrowprops=dict(arrowstyle="-", color=RED, lw=.9), zorder=9)
@fig
def clear_side():
    f, a = plt.subplots(1, 1, figsize=(7.2, 2.95)); a.axis("off"); a.set_aspect("equal"); a.set_xlim(-66, 166); a.set_ylim(-34, 40)
    _R(a, 0, 125, -1.6, 0, PCB); _R(a, 0, 125, 19.7, 21.3, PCB); _R(a, 0, 125, 18.7, 19.7, "#f0c9c6"); _R(a, 0, 125, -22.9, -21.3, PCB)
    for k, s in T.CARD.items():
        for so in s.solids():
            bb = so.bounding_box()
            for dz in (0, -21.3): _R(a, bb.min.X, bb.max.X, bb.min.Z + dz, bb.max.Z + dz, "#4c8f66" if k == "PCB" else "#4a525c", zorder=4)
    X = np.linspace(-66, T.XTIP, 200); t = np.array([T.bar_t(x) for x in X]); zo = lambda x, z: z + T.PHI_OPEN * (x - T.XR)
    a.add_patch(Polygon(np.r_[np.c_[X, zo(X, T.ZF0)], np.c_[X[::-1], zo(X, T.ZF0 + t)[::-1]]], closed=True, fc=STEEL, ec=INK, lw=.9, zorder=5)); a.add_patch(Polygon(np.r_[np.c_[X, np.full_like(X, T.ZF0)], np.c_[X[::-1], T.ZF0 + t[::-1]]], closed=True, fc="none", ec=GRN, lw=1.2, ls=(0, (4, 2)), zorder=6))
    m = X < 86.5; a.add_patch(Polygon(np.r_[np.c_[X[m], np.full(m.sum(), T.ZB1)], np.c_[X[m][::-1], T.ZB1 - t[m][::-1]]], closed=True, fc=STEEL, ec=INK, lw=.9, zorder=5)); _R(a, 43, 86.3, T.ZB1, -1.6, "#2a2e35", zorder=5)
    x = 30.0; _gap(a, x, zo(x, T.ZF0 + T.bar_t(x)), 18.7, f"{N['bars']['tapered, 5/16 in']['gap']:.1f} mm", 48, 31); x = 19.5; _gap(a, x, -21.3 + 8.353, T.ZB1 - T.bar_t(x), "0.9 mm", 0, -30)
    for y, l in ((20.5, "next board"), (-.8, "this board"), (-22.1, "board behind,\nwith its card")): a.text(129, y, l, va="center", size=9.5, color=INK)
    a.text(129, 11, "red: 1 mm kept for\nits solder pins", va="center", size=8.5, color=MUTE); a.text(-64, 36, "grey: grips open, green dashes: closed", size=9.5, color=INK, va="center"); save(f, "clear_side")
@fig
def clear_front():
    f, b = plt.subplots(1, 1, figsize=(3.3, 3.5)); b.axis("off"); b.set_aspect("equal"); b.set_xlim(-26, 46); b.set_ylim(-31, 34)       # z across, y up
    for q in (-1.6, 19.7, -22.9): _R(b, q, q + 1.6, -30, 33, PCB)
    _R(b, -7, 8.5, -30, -13.95, "#7d8791", zorder=3); _R(b, .5, 12, 17.05, 33, "#7fa3cb")
    _R(b, T.ZB1 - 6.4, T.ZB1, T.YB0, T.YB1, STEEL, zorder=5); _R(b, T.ZF0, T.ZF0 + 6.4, T.YB0, T.YB1, STEEL, zorder=5); _R(b, 1.3, 8.35, -13.6, 12.65, "#c9562a", zorder=4); _R(b, -5.9, .1, -12.5, 12.5, "#f0b429", zorder=4); _R(b, -12, 17.8, 14.8, 16.39, "#5f6b78", zorder=4)
    _gap(b, 4, -13.95, -13.6, "0.35 mm", 24, -20, "left"); _gap(b, 9, 16.39, 17.05, "0.66 mm", 24, 24, "left"); b.text(.7, -23, "RHIC", ha="center", size=9.5, color="white", weight="bold", zorder=9); b.text(6.2, 27, "SCROD", ha="center", size=9, color=INK); b.text(24, 6, "next\nboard", size=9, color=INK, va="center"); save(f, "clear_front")
# ---------------------------------------------------------------- larger type for the slides
def bump(k): plt.rcParams.update({"font.size": 9 * k})
@fig
def s_bending():
    bump(1.25); f, ax = plt.subplots(2, 1, figsize=(8.6, 4.5), sharex=True, gridspec_kw=dict(height_ratios=[.62, 1.6], hspace=.05)); X = BR["flat"]["X"]; a = ax[0]; a.axis("off"); a.set_ylim(-11, 20); a.set_xlim(-116, 100)
    bar(a, True, 6); bar(a, False, 0); a.plot(X, 6 + BR["flat"]["tf"], color=MUTE, lw=1.2, ls=(0, (4, 3))); a.plot(X, -BR["flat"]["tb"], color=MUTE, lw=1.2, ls=(0, (4, 3))); a.text(-110, 16, "front bar", color=INK); a.text(-110, -14, "back bar", color=INK); a.text(98, 15, "dashed: flat bars", ha="right", color=MUTE)
    a = ax[1]; a.plot(X, BR["flat"]["sf"], color=MUTE, lw=2, ls=(0, (4, 2))); a.plot(X, BR["tapered"]["sf"], color=GRN, lw=2.8); a.axhline(205 / 3, color=RED, lw=1.3, ls=(0, (2, 2))); a.text(98, 205 / 3 + 3, "a third of annealed 304's yield", ha="right", color=INK)
    a.text(-35, 104, f"flat 3/16 in bar: {BR['flat']['sf'].max():.0f} MPa", color=INK, weight="bold"); a.annotate(f"tapered bar: {BR['tapered']['sf'].max():.0f} MPa", (16, 41), (62, 47), color=INK, weight="bold", ha="center", va="center", arrowprops=dict(arrowstyle="-", color=GRN, lw=1)); a.set_ylabel("stress in the front bar (MPa)"); a.set_ylim(0, 116); a.set_xticks([-104, -40, 0, 64], ["hinge", "hub", "board's edge", "connector"]); save(f, "s_bending"); bump(1)
@fig
def s_shapes():
    bump(1.2); f, ax = plt.subplots(1, 1, figsize=(6.0, 3.5)); X = np.linspace(-113, 88, 600); lim = T.GAP - T.STUB - T.ZF0 - T.PHI_OPEN * (X - T.XR); ax.fill_between(X[X >= 0], lim[X >= 0], 12, color="#f3d9d7", lw=0); ax.plot(X[X >= 0], lim[X >= 0], color=RED, lw=1.6); ax.text(44, 8.6, "next board's pins,\ngrips open", color=INK, ha="center")
    q = lambda k: np.interp(X, BR[k]["X"], BR[k]["tf"]); ax.plot(X, q("flat"), color=MUTE, lw=2, ls=(0, (4, 2))); ax.plot(X, q("curved"), color=ORG, lw=2.4); ax.plot(X, q("tapered"), color=GRN, lw=2.8)
    ax.text(-110, 3.7, "flat 3/16 in", color=INK); ax.annotate("one straight taper", (-22, 7.16), (-62, 9.6), color=INK, ha="center", weight="bold", arrowprops=dict(arrowstyle="-", color=GRN, lw=1)); ax.annotate("curved back", (18, 6.05), (2, 2.4), color=INK, ha="center", arrowprops=dict(arrowstyle="-", color=ORG, lw=1)); ax.set_ylim(0, 11); ax.set_xlim(-113, 90); ax.set_ylabel("front bar's thickness (mm)"); ax.set_xticks([-104, -40, 0, 64], ["hinge", "hub", "edge", "connector"]); save(f, "s_shapes"); bump(1)
@fig
def s_limiter():
    bump(1.25); f, ax = plt.subplots(1, 1, figsize=(5.6, 4.0)); d = np.linspace(-3, T.OVER, 700); x = (d + 3) / (T.OVER + 3) * 100
    for st, c, l in ((0, GRN, f"card seated\n{N['F']:.0f} N"), (4, RED, f"4 mm in\nthe way\n{N['FJ']:.0f} N")): y = np.array([S.card_force(q, st) for q in d]); ax.plot(x, y, color=c, lw=2.8); ax.text(102, y[-1], l, va="center")
    s4 = np.array([max(0, (q * S.RAT - S.off + 4)) / (S.cf + S.cb) for q in d]); ax.plot(x[s4 < 175], s4[s4 < 175], color=MUTE, lw=1.8, ls=(0, (4, 2))); ax.text(60, 150, "without the springs:\nover 600 N", color=INK); ax.set_ylim(0, 178); ax.set_xlim(0, 100); ax.set_ylabel("force on the card (N)"); ax.set_xlabel("last part of the squeeze (%)"); save(f, "s_limiter"); bump(1)
@fig
def s_hand():
    bump(1.2); f, ax = plt.subplots(1, 1, figsize=(3.6, 3.3)); v = [N["hand"]["0.15"], N["hand"]["0.35"], N["hand_off"]["0.15"]]; b = ax.bar(range(3), v, width=.6, color=[GRN, ORG, BLU]); [ax.text(i, q + .8, f"{q:.0f} N", ha="center", weight="bold") for i, q in enumerate(v)]
    ax.set_xticks(range(3), ["card on,\ngreased", "card on,\ndry", "card off,\ngreased"], color=INK); ax.set_ylabel("force of the hand (N)"); ax.set_ylim(0, 34); ax.grid(axis="x", visible=False); save(f, "s_hand"); bump(1)
@fig
def s_factors():
    bump(1.3); R_ = [q for q in N["rows"] if q[4] == "MPa"]; w = lambda *k: min(q[6] for q in R_ if all(i in q[1] + q[2] for i in k)); L_ = [("Hub's thread root, dry thread", w("Lever", "dry")), ("Hub's thread root, greased", w("Lever", "greased")), ("Jaw block", w("Jaw")), ("Far hook", w("Far hook")), ("Front bar", w("Front bar")), ("Body", w("Body and")), ("Foot rail", w("Foot rail")), ("Back bar", w("Back bar")), ("Latch", w("Latch slide"))]
    f, ax = plt.subplots(1, 1, figsize=(8.4, 4.1)); y = np.arange(len(L_))[::-1]; v = [q[1] for q in L_]; ax.barh(y, v, height=.6, color=[GRN if q >= 3 else ORG for q in v]); ax.axvline(3, color=INK, lw=1.4); [ax.text(q + .05, i, f"{q:.1f}", va="center", weight="bold") for i, q in zip(y, v)]
    ax.set_yticks(y, [q[0] for q in L_], color=INK); ax.set_xlim(0, 5); ax.grid(axis="y", visible=False); ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0); ax.set_xlabel("lowest factor of safety of each part"); save(f, "s_factors"); bump(1)
@fig
def s_scales():
    from feafig import CM; from matplotlib.colors import ListedColormap, Normalize; bump(1.3)
    for n, m, l in (("petg", 12, "MPa in the plastic (12 = a third of its strength)"), ("steel", 105, "MPa in the steel")): fg, ax = plt.subplots(figsize=(4.4, .3)); plt.colorbar(plt.cm.ScalarMappable(Normalize(0, m), ListedColormap(CM / 255.)), cax=ax, orientation="horizontal"); ax.set_xlabel(l, color=INK); save(fg, "s_scale_" + n)
    bump(1)
if __name__ == "__main__":
    for k in (sys.argv[1:] or FIG): FIG[k]()
