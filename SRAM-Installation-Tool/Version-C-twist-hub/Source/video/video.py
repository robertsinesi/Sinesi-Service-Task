"""Explainer film of version D, or C with VER=C.  python3 video.py still 03:4.5 07:12 ...  -> stills;  python3 video.py render [scene ...] -> clips/NN.mp4"""
import sys, os, math, json, subprocess, numpy as np, cv2, time
import scene as S, tool_c as T, crate as C
from draw2d import *
W, H, FPS = 1920, 1080, 30
if os.environ.get("HALF"): W, H = 960, 540
if os.environ.get("RES"): W, H = map(int, os.environ["RES"].split("x"))
import soundfile as sf
V = S.VER; TTS = "/home/claude/tts/" if V == "D" else "/home/claude/film/tts_C/"; LINES = json.load(open(TTS + "lines.json")); DUR = {k: sf.info(TTS + k + ".wav").duration for k in LINES}       # measured, never typed in
class Fr(S.Frame):                      # a picture whose 3D part has not changed is not drawn again
    key, img = None, None
    def draw(s):
        k = hash((s.O.tobytes(), s.c.tobytes(), s.bA.tobytes(), s.bB.tobytes(), json.dumps(s.spr).encode(), s.ex if hasattr(s, "ex") else 0))
        if k != Fr.key: Fr.img = S.Frame.draw(s); Fr.key = k
        return Fr.img
SPR = [n for n in S.IDX if n.startswith("spring ")]
def ez(t, a, b): x = min(max((t - a) / (b - a), 0), 1); return x * x * x * (x * (6 * x - 15) + 10)
def pulse(t, a, b, f=.35): return min(ez(t, a, a + f), 1 - ez(t, b - f, b))
def mix(p, q, k): return tuple(np.asarray(p, float) * (1 - k) + np.asarray(q, float) * k)
def path(t, keys):                        # smooth moves between timed values
    for (t0, v0), (t1, v1) in zip(keys[:-1], keys[1:]):
        if t < t1: return v0 if t <= t0 else (np.asarray(v0, float) * (1 - ez(t, t0, t1)) + np.asarray(v1, float) * ez(t, t0, t1))
    return keys[-1][1]
SUBS = {}                                 # spoken text shown as captions, split in readable pieces
def subs(key, t0):
    import re
    t = LINES[key].replace("E S D", "ESD"); parts = [p.strip() for p in re.split(r"(?<=[.:])\s", t)]; out = []
    for p in parts:
        while len(p) > 150: k = p.rfind(", ", 0, 150); k = k if k > 40 else 150; out.append(p[:k + 1]); p = p[k + 1:].strip()
        out.append(p)
    tot = sum(len(p) + 6 for p in out); a = t0; L = []
    for p in out: d = DUR[key] * (len(p) + 6) / tot; L.append((a, a + d, p)); a += d
    return L
class Scene:
    def __init__(s, name, voice, tail=1.0, lead=.5, gap=.55, chip="", at={}, D=None):
        s.name, s.chip = name, chip; s.v = {}; t = lead; s.sub = []
        for k in voice: t = at.get(k, t); s.v[k] = t; s.sub += subs(k, t); t += DUR[k] + gap
        s.D = D or t - gap + tail
    def frame(s, t):
        F = Fr(W, H); pen = s.draw(F, t); p = pen
        p.chip(s.chip, ez(t, 0.1, .6) if s.chip else 0)
        cap = [x for a, b, x in s.sub if a - .05 <= t < b + .02]
        if cap: p.caption(cap[-1])                    # never two at once
        return p.out().copy()
def show_only(F, names): F.show([n for n in S.IDX if n not in names and not n.startswith("floor")], False)
def P(F, p, world=True): x, y = F.project(p, world); return x * 1080 / H, y * 1080 / H
SCN = {}
def scene(name, *a, **k):
    def w(fn): s = Scene(name, *a, **k); s.draw = lambda F, t, s=s: fn(F, t, s); SCN[name] = s; return fn
    return w
JS, LS = [next(n for n in S.TOOL if n.startswith(x)) for x in ("Jaw block screws", "Latch screw")]
OP, SE, CL = T.BETA_O, T.BETA_S, T.BETA_C
F76, F101 = S.A["FULL"], S.A["jam4"]
CLR_ = S.A[f"clear_{F76:.0f}"]
BARS = json.load(open(S.CAD + "/bars_c.json")); BF, BT = [np.load(f"{S.CAD}/bars_{k}.npz") for k in ("flat", "strip" if V == "D" else "tapered")]
def force_of(beta, stop=0.0): return S.S.card_force((SE - beta) / 360 * T.LEAD, stop)
def sink_of(F): return max(0, F - S.S.F_TH) * S.S.a / S.S.c / (2 * S.S.S_SPR["k"])
def squeeze(F, beta, stop=0.0, **k):
    """pose with the card on the board: bars bend by the force, rear springs give"""
    f = force_of(beta, stop) if beta < SE + .01 or stop else 0.0; f = max(f, 0); F.pose(beta=beta, force=f, sink=sink_of(f), **k); return f
def plain(F): F.show(S.CRATE, False); F.board(False)

@scene("01", ["01"], tail=2.2, lead=1.0)
def s01(F, t, s):
    plain(F); b = path(t, [(2.6, OP), (4.2, CL + 1), (4.7, CL + 1), (6.0, OP)]); F.pose(beta=b, card=None); F.floor(-14.2)
    a = math.radians(-46 + 26 * ez(t, -2, s.D + 2)); F.cam((-52 + 500 * math.sin(a), 200, 500 * math.cos(a)), (-62, 34, 0), fov=31, lr=210, shift=(410 * W / 1920, 130 * W / 1920)); p = Pen(F.draw())
    k = ez(t, .3, 1.1); p.text("SRAM card installation tool", 110, 232, 74, INK, k, True); nm = ["Version D: the twist hub,", "shaped for strength"] if V == "D" else ["Version C: the twist hub"]; [p.text(x, 110, 304 + 60 * i, 50, GREEN, ez(t, .7, 1.5), True) for i, x in enumerate(nm)]; p.text("Belle II KLM  ·  design proposal, 23 December 2026" if V == "D" else "Belle II KLM  ·  final design, 24 December 2026", 110, 302 + 60 * len(nm), 32, GREY, ez(t, 1.0, 1.8)); return p

@scene("02", ["02a", "02b"], tail=1.0, lead=.4, chip="The job")
def s02(F, t, s):
    tb = s.v["02b"]; F.board(False); F.show(S.TOOL + SPR, False); F.c[0]["ao_r"] = 26; F.c[0]["softmax"] = 16
    if t < tb - .1:
        C.place(F, 13); fade = 1 - ez(t, 3.2, 5.0); HL = .8 * (1 - ez(t, 4.4, 6.4))
        for n in S.CRATE:
            g = S.META[S.IDX[n]]["cg"]
            if g in ("Ribbon & HV cables", "Network & fiber cables", "Harness (new)", "Fanout (new)", "Fiber tray & patch panel"): F.O[S.IDX[n]]["alpha"] = fade; F.O[S.IDX[n]]["visible"] = fade > .005
            if g == "SRAM card (new)" and n != "SRAM card 97": F.show(n, True, col="#ff8a1f", emis=.35 * HL, tex=1 - HL)
        F.pose(beta=OP, card="board", tool=False); F.show(SPR, False); F.show("card PCB", True, col="#ff8a1f", emis=.35 * HL, tex=1 - HL)
        eye = path(t, [(0, (-1250, 2100, 900)), (6.6, (-150, 560, 210)), (s.D, (-120, 520, 205))]); at = path(t, [(0, (30, -80, -40)), (6.6, (0, -10, 0))]); F.cam(eye, at, fov=32, lr=path(t, [(0, 1100.0), (6.6, 330.0)]), world=False); F.c[0]["ao_r"] = path(t, [(0, 30.0), (6.6, 14.0)])
        p = Pen(F.draw()); p.label("SRAM cards, one per motherboard", P(F, (10, 8, 6)), (1330, 300), pulse(t, 6.4, 20), ORANGE); p.rrect(1008, 52, 880, 58, 12, (1, 1, 1), .92 * pulse(t, 4.0, 9.6)); p.text("Cables hidden from here on: they are moved aside for the work", 1864, 92, 28, GREY, pulse(t, 4.0, 9.6), False, "r"); return p
    u = t - tb; F.show(S.CRATE, False); F.board(True, nxt=True, scrod=False, rhic=False); F.show("next board", True, alpha=.30); z = path(u, [(0, 6.0), (2.0, 6.0), (4.4, 0.0)])
    F.pose(beta=OP, card="jaw", tool=False, cardloc=S.M4(t=(0, 0, z))); F.show(SPR, False); F.cam(path(t, [(tb, (-175, 215, 85)), (s.D, (-150, 225, 80))]), (48, -4, 8), fov=25, lr=130, shift=(-120 * W / 1920, -60 * W / 1920))
    F.arrow(0, (30, 0, 34 + z * .5), (30, 0, 15 + z * .5), "#c62b2b", pulse(u, 1.4, 20), .8); p = Pen(F.draw()); a, b = P(F, (0, 34, 0)), P(F, (0, 34, T.GAP)); k = ez(u, .5, 1.1)
    p.line([a, b], INK, k, 3); p.dot(*a, 6, INK, k); p.dot(*b, 6, INK, k); p.label("19.7 mm to the next board", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (1330, 190), k); p.label("up to 72 N", P(F, (30, 0, 30 + z * .5)), (1500, 420), pulse(u, 1.6, 20), RED); p.label("80-pin connector", P(F, (47, 3.3, 3)), (420, 560), pulse(u, .9, 20)); return p

@scene("03", ["03"], tail=3.0, lead=.4, chip="The parts")
def s03(F, t, s):
    plain(F); k = 1 - ez(t, 8.6, 11.0); up = 92 * k; mid = 38 * k; ex = {}
    for n in S.TOOL:
        g = T.PARTS[n]["g"]
        if g in ("front", "latch"): ex[n] = (0, 0, up)
        elif g == "lever": ex[n] = (0, 0, mid)
        elif n.startswith("Hinge"): ex[n] = (0, 0, up + 22 * k)
        elif n.startswith("Pivot top"): ex[n] = (0, 0, mid + 14 * k)
        elif n.startswith(("Foot rail",)): ex[n] = (0, 30 * k, 0)
        elif n.startswith(("Body screws", "Pivot flat")): ex[n] = (0, 0, -16 * k)
    ex.update({"spring latch": (0, 0, up), "spring limiter 1": (0, 0, 14 * k), "spring limiter 2": (0, 0, 14 * k), "spring lift": (0, 0, 10 * k)})
    F.pose(beta=OP, phi=0.0 if k > .02 else None, card=None, expl=ex); F.floor(-15); F.show("spring return", k < .25)
    F.cam(path(t, [(0, (-430, 300, 430)), (8.6, (-400, 285, 460)), (11.0, (-330, 190, 420))]), path(t, [(8.6, (-50, 26, 34)), (11.0, (-50, 30, 0))]), fov=27, lr=230); p = Pen(F.draw())
    e = 9.0; p.label("Back bar", P(F, F.on("Back bar", (50, 1, T.ZB1)), False), (1560, 800), pulse(t, 2.2, e), sub="rests behind the motherboard"); p.label("Front bar", P(F, F.on("Front bar", (55, 14, T.ZF1 - 2)), False), (1500, 250), pulse(t, 4.6, e), sub="carries the card"); p.label("Lever with a screw-thread hub", P(F, F.on("Lever with twist hub", (-40, 6, 6.5)), False), (560, 880), pulse(t, 7.0, e), ORANGE)
    p.label("Finger loop", P(F, F.on("Body with fixed grip", (-150, 5, 14)), False), (420, 800), pulse(t, 11.4, 40), size=28); p.label("Thumb loop", P(F, F.on("Lever with twist hub", T.lev(128, 31, SE) + (10,)), False), (980, 190), pulse(t, 11.4, 40), size=28); p.label("Latch tab", P(F, F.on("Latch slide with finger tab", (-77, 28, 7)), False), (300, 300), pulse(t, 11.4, 40), RED, 28); return p

@scene("04", ["04"], tail=1.8, lead=.4, chip="How the squeeze becomes push")
def s04(F, t, s):
    plain(F); b = path(t, [(1.0, OP), (3.4, CL + 5.5), (4.0, CL + 5.5), (5.6, OP), (6.2, OP), (8.8, CL + 5.5), (10.2, CL + 5.5), (11.8, OP)]); F.pose(beta=b, card=None); F.floor(-14.2)
    cut = ["Front bar", "Jaw block", JS, "Latch slide with finger tab", "spring latch"]; F.section((0, -1, 0), 0.4, cut, mix=.35); F.c[0]["capcol"] = S.lin("#e9a08c")
    F.show([n for n in S.TOOL if n.startswith("Foot rail")], False)
    F.cam((-190, 235, 215), (-42, 14, 2), fov=27, lr=150, shift=(110 * W / 1920, 120 * W / 1920)); q = (OP - b) / (OP - CL - 5.5); p0 = F.on("Front bar", (4, 14, T.ZF1)); z = (F.front @ np.array([30, -6, T.ZF1, 1]))[2]
    F.arrow(0, (25, -6, z + 24), (25, -6, z + 3), "#0b7a4b", min(1, max(0, 1 - abs(2 * ((t * .0) + .5) - 1))) if (1.0 < t < 4.0 or 6.2 < t < 10.2) else 0, .8); p = Pen(F.draw())
    p.label(f"Hub: 10-start thread, {S.A['lam']:.0f}° steep", P(F, F.on("Lever with twist hub", (-40, 9.8, 5)), False), (1180, 170), pulse(t, .8, 40), ORANGE); p.label("Threaded block under the front bar", P(F, F.on("Jaw block", (-28, 0.4, 5)), False), (1540, 330), pulse(t, 1.8, 40), sub="cut open here"); p.label(f"Lever turns {OP - CL:.0f}°", P(F, F.on("Lever with twist hub", T.lev(60, 0, SE) + (0,)), False), (250, 600), pulse(t, 2.6, 40)); m = np.add(*T.rs_ends(b)) / 2; p.label("Return spring", P(F, (m[0], m[1], T.RS_Z + 4)), (400, 880), pulse(t, 6.4, 40), sub="short and wide, so it cannot buckle"); return p

COST_C, LINES_C = open(S.CAD + "/cost.txt").read().split()
BN = "strip, 3/16 + 1/8 in" if V == "D" else "tapered, 5/16 in"
@scene("12", ["12", "12b"], tail=1.8, lead=.4, gap=.7, chip="A second strip where it bends" if V == "D" else "Thick where it bends")
def s12(F, t, s):
    b2 = s.v["12b"]; k2 = ez(t, b2 - .3, b2 + .9); plain(F); F.board(True, nxt=True, rhic=False, scrod=False); F.show("next board", True, alpha=.92)
    beta = path(t, [(.6, OP), (2.2, CL), (b2 - .2, CL), (b2 + 1.0, OP)]); f = squeeze(F, beta, 0, card="board"); F.show([n for n in S.TOOL if n.startswith("Foot rail")], False)
    F.c[0]["sky"] = (-.75, 0, -.66); F.c[0]["light"] = (-.80, .45, -1.0); F.c[0]["fill"] = .30; F.cam((-8, -600, 6), (-8, 0, 6), fov=19.5, lr=190, up=tuple(S.R_W @ np.array([0, 0, 1.0])), shift=(0, -250 * W / 1920)); p = Pen(F.draw())
    fx = lambda x: P(F, (x, -11, 8))[0]; y0, h = 850, 290; fy = lambda v: y0 - v / 120 * h; X = BF["X"]; XL, XR_ = fx(-104), fx(88); a = ez(t, 2.0, 2.8)
    p.rrect(XL - 120, y0 - h - 74, XR_ - XL + 330, h + 132, 16, (1, 1, 1), .93 * a)
    for v in (0, 50, 100): p.line([(XL, fy(v)), (XR_, fy(v))], LINE, .5 * a, 1.5); p.text(f"{v}", XL - 14, fy(v) + 9, 25, GREY, a, False, "r")
    p.text("bending stress in the front bar, MPa", XL - 96, y0 - h - 34, 27, GREY, a)
    for x, lab in ((T.HUB[0], "hub"), (64, "connector")): p.line([(fx(x), 372), (fx(x), y0)], GREY, .55 * a, 2, (8, 8)); p.text(lab, fx(x), y0 + 38, 28, INK, a, True, "c")
    g = ez(t, 2.6, 5.4); n = max(2, int(g * len(X))); q = [(fx(u), fy(v)) for u, v in zip(X[:n:12], BF["sf"][:n:12])]; p.line(q, GREY, a, 5)
    g = ez(t, 7.0, 9.6); n = max(2, int(g * len(X))); q = [(fx(u), fy(v)) for u, v in zip(X[:n:12], BT["sf"][:n:12])]; p.line(q, GREEN, 1 if t > 7 else 0, 6)
    i, j = int(np.argmax(BF["sf"])), int(np.argmax(BT["sf"])); p.text(f"flat bar: {BF['sf'][i]:.0f}", fx(X[i]) + 26, fy(BF["sf"][i]) + 4, 32, GREY, ez(t, 4.6, 5.2), True); p.text(f"with the strip: {BT['sf'][j]:.0f}", fx(X[j]) + 40, fy(BT["sf"][j]) - 6, 32, GREEN, ez(t, 9.0, 9.6), True) if V == "D" else p.text(f"tapered: {BT['sf'][j]:.0f}", fx(X[j]) + 24, fy(BT["sf"][j]) + 62, 32, GREEN, ez(t, 9.0, 9.6), True)
    e = pulse(t, 6.6, b2 - .4); L1, L2 = ("glued strip, 1/8 in", "flat bar, 3/16 in") if V == "D" else ("8 mm thick", "3.4 mm at the tip"); p.label(L1, P(F, (-60, -11, T.ZF1 - 1)) if V == "D" else P(F, (-44, -11, T.ZF1)), (fx(-12), 112), e, ORANGE); p.label(L2, P(F, (70 if V == "D" else 86, -11, T.ZF0 + 3)), (fx(98), 432), e, ORANGE)
    e = pulse(t, 11.2, b2 - .4); p.text(f"flex at 72 N: {BARS['flat 3/16 in']['flex']:.1f} mm flat, {BARS[BN]['flex']:.1f} mm {'with the strip' if V == 'D' else 'tapered'}", XR_ + 196, y0 - h - 34, 27, INK, e, True, "r")
    if k2 > 0: p.label("next board", P(F, (118, -45, T.GAP + .8)), (fx(118) + 10, 60), k2); p.label(f"{BARS[BN]['gap']:.1f} mm left, solder pins allowed for", P(F, (60, -11, 18.6)), (fx(20), 60), k2, GREEN)
    return p
GR = None
@scene("05", ["05"], tail=1.6, lead=.4, chip="The force has a limit")
def s05(F, t, s):
    plain(F); F.matte = 2.5; F.board(True, rhic=False, scrod=False); jam = t > 8.7; stop = 4.0 if jam else 0.0
    b = path(t, [(2.6, OP), (6.4, CL), (7.5, CL), (8.6, OP), (9.3, OP), (12.6, CL), (40, CL)]); f = squeeze(F, b, stop, card="board") if (b < SE + .5 or jam) else squeeze(F, b, 0, card="jaw")
    if jam:                                 # the card stands on something 4 mm high
        d = max(0, f / 1e9); F.pose(beta=b, force=f, sink=sink_of(f), card="board", cardloc=S.M4(t=(0, 0, 4.0))); F.show("mb plug", True, col="#c62b2b"); F.O[S.IDX["mb plug"]]["m"] = 0; F.mat("mb plug", np.diag([1, 1, 5.5 / 4.2, 1]))
    F.show([n for n in S.TOOL if n.startswith("Foot rail")], False); F.show(["Latch slide with finger tab", "spring latch"], True)
    F.c[0]["sky"] = (-.75, 0, -.66); F.c[0]["light"] = (-.80, .45, -1.0); F.c[0]["fill"] = .30; F.cam((-14, -560, 60), (-14, 0, 6), fov=21, lr=190, up=(-1, 0, 0) if False else tuple(S.R_W @ np.array([0, 0, 1.0])), shift=(0, -190 * W / 1920)); p = Pen(F.draw())
    p.label("Hinge springs", P(F, (T.XR, T.YH[0] - 4, 2)), (250, 555), pulse(t, 1.6, 40), BLUE, sub=f"{14.45 - sink_of(f):.1f} mm long"); p.label("Card", P(F, (30, -12, 6 + stop)), (1130, 190), pulse(t, .8, 8.5)); p.label("Something in the way, 4 mm high", P(F, (64, -3, 3.5)), (1560, 180), pulse(t, 9.0, 40), RED)
    # chart
    x0, y0, w, h = 560, 860, 1000, 240; p.rrect(x0 - 150, y0 - h - 52, w + 260, h + 104, 16, (1, 1, 1), .9); fx = lambda u: x0 + u * w; fy = lambda v: y0 - v / 260 * h
    for v in (0, 100, 200): p.line([(x0, fy(v)), (x0 + w, fy(v))], LINE, .45, 1.5); p.text(f"{v} N", x0 - 14, fy(v) + 9, 25, GREY, 1, False, "r")
    U = np.linspace(0, 1, 160); bet = OP + (CL - OP) * U
    stiff = [max(0, ((SE - q) / 360 * T.LEAD * S.S.RAT - S.S.off + 4) / (S.S.cf + S.S.cb)) for q in bet]; nor = [force_of(q, 0) if q < SE + 8 else 0 for q in bet]; jm = [force_of(q, 4) for q in bet]
    if not jam: nor_n = [(fx(u), fy(v)) for u, v, q in zip(U, nor, bet) if q >= b - .01]; p.line(nor_n, GREEN, 1, 5); p.dot(*nor_n[-1], 9, GREEN) if nor_n else 0
    else:
        p.line([(fx(u), fy(v)) for u, v in zip(U, nor)], GREEN, .5, 4); q_ = [(fx(u), fy(v)) for u, v, q in zip(U, jm, bet) if q >= b - .01]; p.line(q_, RED, 1, 5); p.dot(*q_[-1], 9, RED) if q_ else 0
        st = [(fx(u), fy(v)) for u, v, q in zip(U, stiff, bet) if q >= b - .01 and v < 262]; p.line(st, GREY, pulse(t, 9.6, 40), 3, (10, 9)); 
        if b < CL + 6: p.text("without the springs", fx(.80) - 200 if False else st[-1][0] - 250, max(st[-1][1], y0 - h) + 22, 25, GREY, 1, False, "r")
    p.text("force on the card", x0 - 130, y0 - h - 20, 26, GREY); p.text("squeeze", x0 + w, y0 + 36, 26, GREY, 1, False, "r"); p.text(f"{f:.0f} N", x0 + w + 98, fy(f) - 16 if f > 1 else y0 - 16, 36, RED if jam else GREEN, 1, True, "r") if f >= 0 else 0; return p

@scene("06", ["06"], tail=1.6, lead=.4, chip="Nothing presses on a soldered part")
def s06(F, t, s):
    plain(F); k = ez(t, 8.0, 10.6); F.pose(beta=SE, card="board"); keep = S.CARD + ["Push pads with far hook", "Front bar"]; F.show([n for n in S.TOOL + SPR if n not in keep], False)
    lift = 60 * (1 - ez(t, 2.6, 4.8)) if t < 7.6 else 0; vis = min(ez(t, 2.4, 3.0), 1); F.show("Push pads with far hook", vis > .01, alpha=vis if vis < .99 else path(t, [(4.9, 1.0), (6.0, .42)])); F.show("Front bar", vis > .01, alpha=path(t, [(2.4, 0.0), (3.2, .22), (4.9, .22), (6.0, .10)]))
    for n in ("Push pads with far hook", "Front bar"): F.mat(n, S.M4(t=(0, 0, lift)))
    for n in S.CARD:
        if n not in ("card PCB", "card J1", "card J2") and "leads" not in n: F.show(n, True, col="#f08a1c", emis=.18 * ez(t, 6.4, 7.2)) if t > 6.4 else None
    F.cam(path(t, [(0, (5, -30, 330)), (s.D, (55, -50, 325))]), (38, 3, 6), fov=18, lr=95); p = Pen(F.draw()); a = ez(t, 4.6, 5.4)
    for x0, x1, y0, y1 in (T.PAD_A, T.PAD_B): p.poly([P(F, (x, y, 6.62)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], (.10, .72, .42), .55 * a, GREEN, 3)
    p.label("Pads press here", P(F, (52, 0, 6.6)), (900, 250), a, GREEN); p.line([P(F, (80, 0, 6.6)), (1036, 262)], GREEN, a * .9, 2.5); p.label("Memory chip", P(F, (67.6, 6, 7.8)), (1420, 200), pulse(t, 5.6, 40), sub=f"{CLR_['U1']:.2f} mm clear", col=ORANGE); p.label("New power monitor", P(F, (37.8, -8, 7.6)), (820, 850), pulse(t, 8.4, 40), sub="nothing above it", col=ORANGE); p.label("Regulator", P(F, (19.5, -7, 8.3)), (430, 850), pulse(t, 8.8, 40), sub="nothing above it", col=ORANGE); p.label("Resistors", P(F, (47.7, 11, 7)), (560, 190), pulse(t, 7.0, 40), sub=f"{CLR_['R1']:.2f} mm clear", col=ORANGE); return p

CAMI = ((-165, 225, 330), (-22, 12, 4))
def inst(F, beta, dx, latch, card, force=0.0, cardloc=None, eye=None, at=None, fov=25, deepv=None):
    plain(F); F.board(True, nxt=False); F.pose(beta=beta, dx=dx, latch=latch, card=card, force=force, sink=sink_of(force), cardloc=cardloc); F.cam(eye or CAMI[0], at or CAMI[1], fov=fov, lr=210)
def jawframe(F, dx, d): return S.M4(t=(dx, 0, 0)) @ F.front @ S.M4(t=d)
@scene("07", ["07a", "07b", "07c", "07d"], tail=1.4, lead=.4, gap=.8, chip="Putting a card on")
def s07(F, t, s):
    a, b, c, d = [s.v[k] for k in ("07a", "07b", "07c", "07d")]; out = -128.0
    latch = path(t, [(a + 1.4, 0.0), (a + 2.4, 1.0), (a + 6.7, 1.0), (a + 7.3, 0.0), (c + 1.0, 0.0), (c + 1.9, 1.0), (40, 1.0)])
    dx = path(t, [(b - .1, out), (b + 3.0, 0.0), (c + 2.6, 0.0), (c + 4.2, T.DEEP), (d + 1.2, T.DEEP), (d + 4.4, out - 10)])
    beta = path(t, [(b + 3.6, OP), (b + 5.6, CL), (c + .1, CL), (c + 1.0, SE - .4), (d + .1, SE - .4), (d + 1.1, OP)]); f = force_of(beta) if beta < SE else 0.0; f = max(0, f)
    onb = t > c - .3
    F.pose(beta=beta, dx=dx, latch=latch); k = [a + 2.4, a + 4.0, a + 4.8, a + 5.6, a + 6.4]
    off = path(t, [(k[0], (-1.3, -62, -2.75)), (k[1], (-1.3, 0, -2.75)), (k[2], (-1.3, 0, -.46)), (k[3], (0, 0, -.46))]); cl = jawframe(F, dx, off) if t < b + 3.6 else None
    if cl is None and not onb: q = ez(t, b + 3.6, b + 4.4); F.pose(beta=beta, dx=dx, latch=latch, card="jaw"); m1 = jawframe(F, dx, (0, 0, -.46 * (1 - q))); zb = m1[2, 3]; cl = m1 if beta > SE else S.M4()
    eye = path(t, [(0, (-230, -170, 380)), (b - 1.0, (-230, -170, 380)), (b + 1.6, CAMI[0]), (60, CAMI[0])]); at = path(t, [(0, (-100, -4, 8)), (b - 1.0, (-100, -4, 8)), (b + 1.6, CAMI[1])]); eye, at = tuple(eye), tuple(at)
    inst(F, beta, dx, latch, "board" if onb else "jaw", f, None if onb else cl, eye, at, path(t, [(b - 1.0, 26.0), (b + 1.6, 25.0)]))
    tab = (F.front @ np.array([-77, 27, 6, 1]))[:3] + np.array([dx - latch * 5, 0, 0])
    F.arrow(0, tab + np.array([-6, 0, 0]), tab + np.array([-30, 0, 0]), "#c62b2b", pulse(t, a + 1.3, a + 2.7) + pulse(t, c + .9, c + 2.2), .8); F.arrow(1, (-104, -34, 14), (-56, -34, 14), "#0b7a4b", pulse(t, b, b + 2.6) + pulse(t, c + 2.6, c + 4.3), 1.3); F.arrow(2, (-56, -34, 14), (-104, -34, 14), "#0b7a4b", pulse(t, d + 1.3, d + 4.0), 1.3)
    p = Pen(F.draw()); sp = lambda q: P(F, q); st = [(a, "1  Pull the tab, set the card in, let go"), (b, "2  Slide in until it stops at the board's edge"), (b + 3.5, "3  Squeeze until the grips stop"), (c, "4  Ease off, pull the tab, push 2.5 mm deeper"), (d, "5  Open the grips, slide out")]
    for i, (t0, x) in enumerate(st): p.text(x, 1864, 100, 34, INK, pulse(t, t0, st[i + 1][0] if i + 1 < len(st) else 99, .25), True, "r")
    p.label("lower rail", sp((dx + 60, -13, 9)), (1490, 830), pulse(t, a + 3.0, b - .6), size=26); p.label("far hook", sp((dx + 86, 5, 9)), (1640, 560), pulse(t, a + 4.0, b - .6), size=26); 
    if f > 0 and not onb: p.label(f"{f:.0f} N on the card", sp((60, 14, 13)), (1450, 330), pulse(t, b + 4.6, c - .1), GREEN)
    p.label("The card stays", sp((70, 10, 7)), (1480, 330), pulse(t, d + 3.2, 99), GREEN); return p

@scene("08", ["08a", "08b", "08c"], tail=1.8, lead=.4, gap=.8, chip="Taking a card off")
def s08(F, t, s):
    a, b, c = [s.v[k] for k in ("08a", "08b", "08c")]; out = -128.0
    latch = path(t, [(a + .8, 0.0), (a + 1.5, 1.0), (b + 3.0, 1.0), (b + 4.0, 0.0)]); dx = path(t, [(a + 1.6, out), (a + 5.0, T.DEEP), (b + 4.6, T.DEEP), (b + 6.2, 0.0), (c + 3.0, 0.0), (c + 5.0, out - 10)])
    beta = path(t, [(b + .2, OP), (b + 2.2, SE - .4), (c + .3, SE - .4), (c + 2.2, OP)]); on = beta < SE + 2.0 if t > c else True
    F.pose(beta=beta, dx=dx, latch=latch); hk = jawframe(F, dx, (0, 0, -.46)); lift = max(0, (F.front @ np.array([64, 0, 5, 1]))[2] - 5 - .46); cl = hk if (t > c and lift > 0) else None
    inst(F, beta, dx, latch, "jaw" if cl is not None else "board", 0, cl)
    tab = (F.front @ np.array([-77, 27, 6, 1]))[:3] + np.array([dx - latch * 5, 0, 0]); F.arrow(0, tab + np.array([-6, 0, 0]), tab + np.array([-30, 0, 0]), "#c62b2b", pulse(t, a + .6, b + 3.0) if t < b + 3 else 0, .8); F.arrow(1, (-104, -34, 14), (-56, -34, 14), "#0b7a4b", pulse(t, a + 1.7, a + 4.8), 1.3); F.arrow(2, (-56, -34, 14), (-104, -34, 14), "#0b7a4b", pulse(t, b + 4.5, b + 6.3) + pulse(t, c + 3.0, c + 5.0), 1.3)
    F.arrow(3, (30, 18, 22), (30, 18, 44), "#0b7a4b", pulse(t, c + .4, c + 2.6), .9)
    p = Pen(F.draw()); st = [(a, "1  Tab pulled, grips open: slide all the way in"), (b, "2  Close the grips until the pads touch"), (b + 2.9, "3  Let go of the tab, draw back until it stops"), (c, "4  Open the grips: the card comes off")]
    for i, (t0, x) in enumerate(st): p.text(x, 1864, 100, 34, INK, pulse(t, t0, st[i + 1][0] if i + 1 < len(st) else 99, .25), True, "r")
    p.label("hook under the far end", P(F, (dx + 85, 3, 4)), (1520, 640), pulse(t, b + 6.0, c + 2.0), size=28); p.label("latch under the near end", P(F, (dx + 13.4, 8, 3.7)), (1130, 760), pulse(t, b + 6.0, c + 2.0), RED, 28); return p

REST = -14.14                      # the back bar's underside, both versions
@scene("09", ["09a", "09b"], tail=3.6, lead=.4, chip="Assembly", at={"09b": 8.6}, D=16.9)
def s09(F, t, s):
    plain(F); F.world = np.eye(4); e = lambda a, b: 1 - ez(t, a, b); B = "Body with fixed grip"; ex = {}; vis = set(["Back bar"]); H0 = 70
    T0 = [0.6, 3.0, 6.0, 9.0, 11.6, 13.9]                   # start of each step
    def put(names, a, b, d, first=None):
        for n in names:
            if t > a - .01: vis.add(n)
            ex[n] = tuple(np.array(d) * e(a, b))
    put([B, "Threaded inserts M4 x 8.1"], T0[0], T0[0] + 1.0, (-10, 0, 70)); put(["Body screws M4 x 16 flat head"], T0[0] + .9, T0[0] + 1.7, (0, 0, -40))
    put(["Pivot standoff 6-32 x 3/8", "Washers under the standoff (2)"], T0[1], T0[1] + .7, (0, 0, 60)); put(["Pivot flat-head screw 6-32 x 1/2"], T0[1] + .3, T0[1] + 1.0, (0, 0, -40)); put(["Lever with twist hub"], T0[1] + .7, T0[1] + 1.7, (0, 0, 80)); put(["Pivot top screw 6-32 x 3/16 and washer"], T0[1] + 1.6, T0[1] + 2.3, (0, 0, 60)); put(["spring limiter 1", "spring limiter 2", "spring lift"], T0[1] + 1.9, T0[1] + 2.7, (0, 0, 60)); put(["spring return"], T0[1] + 2.0, T0[1] + 2.7, (0, 0, 60))
    fr = 78 * (1 - ez(t, T0[3], T0[3] + 2.0) ** .8) if t < T0[3] + 2.0 else 0.0; FRN = [n for n in S.TOOL if n != "Lift spring" and T.PARTS[n]["g"] in ("front", "latch")] + ["spring latch"]
    for n in FRN:
        if t > T0[2]: vis.add(n)
        d = {"Front bar": 0, "Jaw block": -32, "Latch slide with finger tab": -18, "spring latch": -18, "Push pads with far hook": -30, JS: -62, LS: -62}[n]; w = {"Push pads with far hook": (1.6, 2.4), JS: (1.1, 1.9), LS: (1.3, 2.1)}.get(n, (.3, 1.3)); ex[n] = (0, 0, fr + d * e(T0[2] + w[0], T0[2] + w[1]))
    put(["Hinge screws M4 x 25 flat head"], T0[4], T0[4] + 1.0, (0, 0, 60))
    FT = [n for n in S.TOOL if n.startswith("Foot rail")]; put(FT, T0[5], T0[5] + 1.0, (0, 60, 0)); put(["Anvil pad", "Front anvil with deep stop"], T0[5] + .3, T0[5] + 1.2, (40, 0, 50)); 
    ex["Foot rail screws M3 x 8 and washers"] = (0, 90 * e(T0[5] + .8, T0[5] + 1.7), 0)
    be = SE + min(fr, 5.6) / T.LEAD * 360 if fr > 0 else path(t, [(T0[3] + 2.0, SE), (T0[4] + 1.2, SE), (T0[4] + 1.9, OP)]); be = SE + 5.6 / T.LEAD * 360 if t < T0[3] else be
    F.pose(beta=be, phi=0.0 if t < T0[4] + 1.2 else None, card=None, expl=ex); F.floor(path(t, [(4.3, -46.0), (5.8, REST)])); F.show([n for n in S.TOOL + SPR if n not in vis], False)      # the screws come from below first, then the tool is set down
    F.cam(path(t, [(0, (-230, -330, 330)), (s.D, (-150, -370, 320))]), (-55, 30, 10), fov=30, lr=230, world=False); p = Pen(F.draw())
    st = ["Body onto the back bar: two screws from behind", "Lever on its standoff, one screw on top; springs go in", "On the bench: jaw block, latch and pads on the front bar", "Grease the thread, lower the front bar: the lever turns itself in", "Two hinge screws through the springs; set the gap to 14.45 mm", "Foot rail: two screws; glue on the ESD faces"]
    for i, x in enumerate(st):
        k = pulse(t, T0[i] - .1, T0[i + 1] - .1 if i < 5 else 99, .22)
        if k > 0 and (t > 5.8 or True): p.rrect(380, 150, p.width(f"{i + 1}   {x}", 36, True) + 60, 66, 14, (1, 1, 1), .92 * k); p.text(f"{i + 1}", 408, 196, 36, GREEN, k, True); p.text(x, 452, 196, 36, INK, k, True)
    return p

@scene("10", ["10", "11"], tail=2.6, lead=.5, gap=.8, chip="Cost, and what to check first")
def s10(F, t, s):
    plain(F); F.pose(beta=path(t, [(0, OP), (3, OP), (4.4, CL + 6), (5, CL + 6), (6.4, OP)]), card=None); F.floor(-14.2); a = math.radians(-30 + 18 * t / s.D); F.cam((-52 + 520 * math.sin(a), 210, 520 * math.cos(a)), (-62, 34, 0), fov=35, lr=210, shift=(-440 * W / 1920, 20 * W / 1920)); p = Pen(F.draw()); k = ez(t, .3, 1.0)
    X = 1010; p.rrect(X, 160, 850, 330, 18, (1, 1, 1), .94 * k); c1, c2 = X + 560, X + 800; p.text("Version B", c1, 218, 32, GREY, k, True, "r"); p.text("Version " + V, c2, 218, 32, GREEN, k, True, "r")
    for i, (n, x, y) in enumerate((("Parts for four tools", "$294", COST_C), ("Lines on the parts list", "43", LINES_C), ("Brazed joints", "1", "0"), ("Linear rails and bearings", "2", "0"))):
        q = ez(t, .7 + .25 * i, 1.3 + .25 * i); yy = 276 + 56 * i; p.line([(X + 30, yy - 38), (X + 820, yy - 38)], LINE, .4 * q, 1.5); p.text(n, X + 34, yy, 31, INK, q); p.text(x, c1, yy, 33, GREY, q, True, "r"); p.text(y, c2, yy, 33, GREEN, q, True, "r")
    b = s.v["11"]; k = ez(t, b - .2, b + .5); p.rrect(X, 520, 850, 320, 18, (1, 1, 1), .94 * k); p.text("Before cutting steel", X + 34, 578, 34, INK, k, True)
    for i, (n, d, t0) in enumerate((("Real push and pull force", "72 N and 40 N are assumed", 2.6), ("Board edge to connector", "known to about 2 mm; the tooth can be trimmed", 4.2), ("Printed fit test in the crate", "all plastic, no steel yet", 6.4))):
        q = ez(t, b + t0, b + t0 + .5); yy = 640 + 76 * i; p.dot(X + 48, yy - 10, 8, GREEN, q); p.text(n, X + 74, yy, 32, INK, q, True); p.text(d, X + 74, yy + 32, 26, GREY, q)
    return p
@scene("13" if V == "D" else "13D", ["13", "13b"], tail=2.0, lead=.4, gap=.7, chip="Plastic shaped for strength")
def s13(F, t, s):
    """left: the search, round by round; right after it: old and new parts"""
    from topo_film import draw as topo; b = s.v["13b"]; plain(F); F.pose(beta=SE, card=None); F.show(S.TOOL + SPR, False); k2 = ez(t, b - .5, b + .5)
    F.floor(-14.2); a = math.radians(-24 + 10 * max(0, t - b + .5) / 10); F.cam((-120 + 430 * math.sin(a), 330, 430 * math.cos(a) * .9), (-118, 46, 0), fov=33, lr=230, shift=(0, 0)); im = F.draw() if k2 < 1 else None
    if k2 > 0: F.show(["Lever with twist hub", "Body with fixed grip"], True); im2 = F.draw(); im = im2 if k2 >= 1 else cv2.addWeighted(im2, k2, im, 1 - k2, 0)
    p = Pen(im)
    if k2 < 1: topo(p, min(1, max(0, (t - 1.2) / (b - 2.4))), 1 - k2)
    if k2 > 0:
        e = pulse(t, b + 1.0, 99); p.rrect(1200, 150, 650, 306, 18, (1, 1, 1), .94 * e); p.text("factor of safety", 1222, 206, 30, INK, e, True); p.text("version C", 1660, 206, 30, GREY, e, True, "r"); p.text("version D", 1820, 206, 30, GREEN, e, True, "r")
        for i, (n, x, y) in enumerate(TOPO_ROWS): yy = 262 + 56 * i; p.line([(1220, yy - 38), (1830, yy - 38)], LINE, .4 * e, 1.5); p.text(n, 1222, yy, 29, INK, e); p.text(x, 1660, yy, 30, GREY, e, True, "r"); p.text(y, 1820, yy, 30, GREEN, e, True, "r")
    return p
TOPO_ROWS = json.load(open("/home/claude/docs/words.json"))["film_rows"] if os.path.exists("/home/claude/docs/words.json") else []
FC = lambda n: json.load(open(S.CAD + f"/fea_{n}.json"))
if V == "C":
    @scene("13", ["13", "13b"], tail=1.8, lead=.4, gap=.7, chip="No sharp corners")
    def s13c(F, t, s):
        """one part after the other, close up: the corners that carry load"""
        plain(F); F.pose(beta=SE, phi=0.0, card=None); PG = ["Body with fixed grip", "Push pads with far hook", "Lever with twist hub", "Foot rail"]; n0 = s.D / 4; i = min(3, int(t / n0)); u = t - i * n0; show = PG[i]
        F.show([n for n in S.TOOL + SPR if n != show], False); sw = 8 * (u / n0 - .5)
        at, o = [((-131, 20, 3), (-62, 70, 222)), ((80, -2, 5), (-52, -42, -88)), ((-76, 18, 0), (52, 66, 196)), ((41, 11, 5), (-40, -88, 66))][i]; a_ = math.radians(sw); o = (o[0] * math.cos(a_) + o[2] * math.sin(a_), o[1], -o[0] * math.sin(a_) + o[2] * math.cos(a_))
        F.cam(tuple(np.add(at, o)), at, fov=27, lr=120, shift=(-190 * W / 1920, 20 * W / 1920)); p = Pen(F.draw()); e = pulse(t, i * n0 + .5, (i + 1) * n0 - .05, .3)
        L = [[("5 mm radius", (-119.3, 10.6, 4.4), (1010, 230))], [("1 mm radius, sunk into the wall", (84.9, 0, 4.9), (520, 240))], [("no step here", (-73.5, 12.0, 2.4), (330, 820)), ("neck 2.3 mm thicker", (-82, 30, 2.4), (1010, 200))], [("slot with a round end", (44.5, 14.8, 4.8), (1240, 210))]][i]
        for x, q, a in L: p.label(x, P(F, q), a, e, ORANGE)
        R = [("Fixed grip, 150 N squeeze", 16.3, FC("body")["away"]), ("Far hook, 40 N pull", 11.6, FC("hook")["across"]), ("Lever's neck, 10 N sideways", 14.9, FC("lever_use_side")["across"]), ("Foot rail, 40 N pull", 272, FC("foot")["away"])][i]; f = lambda v: f"{v:.0f}" if v > 99 else f"{v:.1f}"
        X, Y = (1330, 420) if i % 2 == 0 else (90, 640); p.rrect(X, Y, 520, 230, 18, (1, 1, 1), .94 * e); p.text(R[0], X + 32, Y + 54, 30, INK, e, True); p.text("sharp corner", X + 32, Y + 118, 30, GREY, e); p.text(f(R[1]) + " MPa", X + 488, Y + 118, 34, GREY, e, True, "r"); p.text("rounded", X + 32, Y + 180, 30, GREEN, e, True); p.text(f(R[2]) + " MPa", X + 488, Y + 180, 40, GREEN, e, True, "r"); return p
ORDER = ["01", "02", "03", "04", "05", "12"] + ["13"] + ["06", "07", "08", "09", "10"]
def fades(im, t, D, first, last):
    k = min(1, t / (.5 if not first else .6), (D - t) / (.35 if not last else 1.0)); k = max(k, 0); 
    return im if k >= .999 else cv2.addWeighted(im, k, np.full_like(im, 246), 1 - k, 0)
if __name__ == "__main__":
    CL_, ST = f"clips_{V}", "st"; os.makedirs(CL_, exist_ok=True); os.makedirs(ST, exist_ok=True); cmd = sys.argv[1]
    if cmd == "times": print({k: round(SCN[k].D, 2) for k in ORDER}, sum(SCN[k].D for k in ORDER)); print({k: SCN[k].v for k in ORDER})
    if cmd == "still":
        for q in sys.argv[2:]: k, t = q.split(":"); cv2.imwrite(f"{ST}/{V}_{k}_{t}.jpg", SCN[k].frame(float(t)), [1, 92])
    if cmd == "render":
        for k in (sys.argv[2:] or ORDER):
            if os.path.exists(f"{CL_}/{k}.mp4"): continue
            s = SCN[k]; n = round(s.D * FPS); t0 = time.time(); tmp = f"{CL_}/{k}.tmp.mp4"
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-video_track_timescale", "15360", tmp], stdin=subprocess.PIPE)
            for i in range(n): ff.stdin.write(fades(s.frame(i / FPS), i / FPS, s.D, k == ORDER[0], k == ORDER[-1]).tobytes())
            ff.stdin.close(); assert ff.wait() == 0; os.rename(tmp, f"{CL_}/{k}.mp4"); print(k, n, "frames", round(time.time() - t0), "s", flush=True)
    if S.ENG.pg: S.ENG.br.close(); S.ENG.pw.stop()
