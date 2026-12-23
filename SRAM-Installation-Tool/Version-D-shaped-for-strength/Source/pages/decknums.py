"""numbers of the slides: decknums.py C|D -> assets/numsC.json (texts, stresses), assets/nuV.json (everything the page needs)"""
import sys, json, io, contextlib, numpy as np
V = sys.argv[1]; SRC = "/home/claude/c_before/" if V == "C" else "/home/claude/c/"; sys.path.insert(0, SRC)
with contextlib.redirect_stdout(io.StringIO()): import tool_c as T, analysis_c as A
N = json.load(open("/home/claude/docs_taper_backup/nums.json" if V == "C" else "/home/claude/docs/nums.json")); B = json.load(open(SRC + "bars_c.json")); fe = lambda n: json.load(open(SRC + f"fea_{n}.json"))
if V == "C":
    b = lambda k, n, w, s=0: dict(n=n, s=max(B[k]["front"], B[k]["back"]), x=B[k]["flex"], g=B[k]["gap"], m=B[k]["mass"], w=w, b=s)
    bars = [b("flat 3/16 in", "Flat bar, 3/16 in", "saw, drill press"), b("curved, 5/16 in", "Curved back, 5/16 in", "CNC mill"), b("tapered, 5/16 in", "One straight taper, 5/16 in", "mill with a tilted vise, one cut", 1)]
    R = [q for q in N["rows"] if q[4] == "MPa"]; w = lambda *k: min(q[6] for q in R if all(i in q[1] + q[2] for i in k)); fmin = lambda d: min(d["f_in"], d["f_across"])
    fos = sorted([["Lever, 4 mm jam, dry thread", fmin(fe("lever_usejam"))], ["Lever, 4 mm jam, greased", fmin(fe("lever_use_greasedjam"))], ["Lever, hard squeeze, dry", w("Lever", "dry")], ["Lever, hard squeeze, greased", w("Lever", "greased")], ["Jaw block, hard squeeze, dry", w("Jaw")], ["Far hook", w("Far hook")], ["Front bar", w("Front bar", "1 mm high")], ["Body", w("Body and")], ["Foot rail", w("Foot rail")], ["Latch", w("Latch")], ["Back bar", w("Back bar", "1 mm high")]], key=lambda r: r[1])
    FE = [("frontbar", "Front bar", -262, 86, -62, -52, .98, 123), ("lever_use_greased", "Lever, squeezed hard", 0, 86, 28, -48, 1.0, 12), ("body", "Body", 262, 86, 25, -48, 1.1, 12), ("jaw_use", "Jaw block", -262, -64, 20, 128, 2.5, 12), ("latch", "Latch", 0, -64, 25, 130, 1.7, 12), ("hook", "Pads and far hook", 262, -64, 20, 128, 2.0, 12)]
    fea = [dict(case=c, title=t, x=x, y=y + 8, az=az / 57.2958, el=el / 57.2958, s=s, max=m, mpa=f"{fe(c)['away']:.0f}", cx=round(40 + 760 + x * 1.834), cy=round(105 + 320 - (y - 66) * 1.834)) for c, t, x, y, az, el, s, m in FE]
    D = dict(N=dict(cost="$153", lines="28", bars=bars, fos=fos, fosnote="Below 3 only at the hub’s thread roots: grease them, and test the first lever on the bench.", fs=123), fea=fea); json.dump(D, open("assets/numsC.json", "w"), indent=1); print(json.dumps(fos), [(q["title"], q["mpa"]) for q in fea])
else: D = json.load(open("/home/claude/web/deck/deck_numbers.json"))
bf, bs = np.load(SRC + "bars_flat.npz"), np.load(SRC + ("bars_strip.npz" if V == "D" else "bars_tapered.npz")); X = np.union1d(np.linspace(-113, 88.5, 160), [-3.0, -2.9]); it = lambda b, k, n=3: np.round(np.interp(X, b["X"], b[k]), n).tolist()
F = N["F"]; w = lambda fn: [round(float(fn(min(max(x, T.XR), 86))) * F, 4) for x in X]; cl = N["clear"]; cl = cl.get(f"clear_{F:.0f}") or cl[sorted(cl)[0]]
bend = dict(X=np.round(X, 2).tolist(), sf=it(bf, "sf"), ss=it(bs, "sf"), wf=w(A.wf), wb=w(A.wb))
if V == "C": bend["tf"] = [round(float(T.bar_t(x)), 3) for x in X]; Z = {k: np.load(SRC + f"bars_{k}.npz") for k in ("flat", "curved", "tapered")}; xs = np.linspace(-104, 88, 97); bend["sh"] = dict(X=xs.round(1).tolist(), **{k: np.interp(xs, z["X"], z["tf"]).round(3).tolist() for k, z in Z.items()}, lim=[[x, round(float(T.GAP - T.STUB - T.ZF0 - T.PHI_OPEN * (x - T.XR)), 3)] for x in (0, 44, 88)])
NU = dict(D["N"], F=F, FJ=N["FJ"], lim=N["FTH"], turn=N["OP"] - T.BETA_C, hand=[N["hand"]["0.15"], N["hand"]["0.35"], N["hand_off"]["0.15"]], clr=cl, FA=A.fA * F, FB=A.fB * F, Fh=N["Fh"], Rh=N["Rh"], stiff=int(max(0, T.OVER * A.RAT - A.off + 4) / (A.cf + A.cb) // 50 * 50), bend=bend, gap19=round(T.GAP + T.T, 1), gapb=B["tapered, 5/16 in" if V == "C" else "strip, 3/16 + 1/8 in"]["gapb"])
if V == "D": NU.update(xsf=T.XSF, xsb=T.XSB)
# ---- outer sizes for the slide with dimensions, from the CAD model
from build123d import *; bb = lambda s: (lambda q: [q.min.X, q.max.X, q.min.Y, q.max.Y, q.min.Z, q.max.Z])(s.bounding_box())
P = T.PARTS; lv = P["Lever with twist hub"]["s"]; rot = lambda beta: Pos(*T.HUB, 0) * Rot(0, 0, -(beta - T.BETA_S)) * Pos(-T.HUB[0], -T.HUB[1], 0) * lv; NU["dim"] = dict(lever=bb(lv), front=bb(P["Front bar"]["s"]), back=bb(P["Back bar"]["s"]), body=bb(P["Body with fixed grip"]["s"]), lever_open=bb(rot(T.BETA_O)), lever_shut=bb(rot(T.BETA_C)), foot=bb(P["Foot rail"]["s"]), hub=list(T.HUB), xr=T.XR, travel=N["travel"], gap=T.ZF0 - T.ZB1)
json.dump(NU, open(f"assets/nu{V}.json", "w"), separators=(",", ":"), default=float, ensure_ascii=False); print({k: [round(z, 2) for z in v] if isinstance(v, list) else v for k, v in NU["dim"].items()}, NU["gap19"], NU["stiff"], cl)
