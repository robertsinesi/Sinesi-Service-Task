"""Every number of version C's force analysis, from the model -> nums.json"""
import sys, json, math, contextlib, io, numpy as np
sys.path.insert(0, "/home/claude/cf")
with contextlib.redirect_stdout(io.StringIO()): import analysis_c as S, tool_c as T, bars_c as B
A = json.load(open("/home/claude/cf/analysis_c.json")); BARS = json.load(open("/home/claude/cf/bars_c.json")); fe = lambda n: json.load(open(f"/home/claude/cf/fea_{n}.json"))
F, F1, FJ, FTH, PRE = A["FULL"], A["high1"], A["jam4"], A["F_TH"], A["PRE"]; Fh = S.hand(F, .15)[2]; Fh1 = S.hand(F1, .15)[2]; Tg, Td = S.hand(F, .15)[1], S.hand(F, .35)[1]
rows = []                                     # (group, check, load case, computed, unit, strength, factor)
def r(g, n, c, v, u, s): rows.append((g, n, c, v, u, s, s / v))
sg = {q[0] + "|" + q[1]: q[3] for q in A["rows"]}
G1 = "Steel bars: minimum yield 205 MPa (annealed 304, the weakest stock considered)"
r(G1, "Front bar, net section", f"full squeeze, {F:.0f} N", sg["Front bar|full squeeze"], "MPa", 205); r(G1, "Back bar, net section", f"full squeeze, {F:.0f} N", sg["Back bar|full squeeze"], "MPa", 205)
r(G1, "Front bar, net section", f"jammed 4 mm high, {FJ:.0f} N", sg["Front bar|jammed 4 mm high"], "MPa", 205); r(G1, "Back bar, net section", f"jammed 4 mm high, {FJ:.0f} N", sg["Back bar|jammed 4 mm high"], "MPa", 205)
G2 = "Steel bars, local peaks: yield 370 MPa (1018 cold-finished, the stock priced)"
r(G2, "Front bar, edge of the latch screw's hole (FE)", f"card 1 mm high, {F1:.0f} N", fe("frontbar")["away"], "MPa", 370); r(G2, "Back bar, edge of a foot-rail screw hole (FE)", f"card 1 mm high, {F1:.0f} N", fe("backbar")["away"], "MPa", 370)
G3 = "Foot rail: 4130 sheet, yield 517 MPa"
if __name__ == "__main__":
    import os
    if os.path.exists("/home/claude/cf/fea_foot.json"): r(G3, "Foot rail (FE)", "pull-off, 40 N", fe("foot")["away"], "MPa", 517)
G4 = "Printed PETG: 36 MPa along the layers"
r(G4, "Jaw block, ring wall (FE)", "150 N squeeze, dry thread", fe("jaw_use")["away"], "MPa", 36); r(G4, "Lever, thread root (FE)", "150 N squeeze, greased", fe("lever_use_greased")["away"], "MPa", 36); r(G4, "Lever, thread root (FE)", "150 N squeeze, dry thread", fe("lever_use")["away"], "MPa", 36)
r(G4, "Lever, thread root (FE)", "150 N, dry, hand 12 mm nearer the hub", fe("lever_use_in")["away"], "MPa", 36); r(G4, "Lever (FE)", "4 mm jam, greased", fe("lever_use_greased_jam")["away"], "MPa", 36); r(G4, "Lever (FE)", "4 mm jam, dry thread", fe("lever_use_jam")["away"], "MPa", 36); r(G4, "Lever, open stop (FE)", "pulled open, 30 N", fe("lever_use_open")["away"], "MPa", 36); r(G4, "Lever, neck (FE)", "10 N sideways", fe("lever_use_side")["away"], "MPa", 36); r(G4, "Jaw block, ring wall (FE)", "4 mm jam, dry thread", fe("jaw_use_jam")["away"], "MPa", 36)
BD = max((fe("body" + q)["away"] for q in ("", "_in", "_out"))); BDX = max((fe("body" + q)["across"] for q in ("", "_in", "_out")))
r(G4, "Body and fixed grip (FE)", "150 N squeeze, worst hand position", BD, "MPa", 36); r(G4, "Latch slide, over its screw (FE)", "pull-off, 40 N", fe("latch")["away"], "MPa", 36); r(G4, "Far hook (FE)", "pull-off, 40 N", fe("hook")["away"], "MPa", 36)
aw = math.pi / 4 * (9.4**2 - 6.6**2); r(G4, "Hub under its washer, bearing", f"full squeeze, {F:.0f} N", Fh / aw, "MPa", 36)
# body's two screws: in-plane force and moment of the hand's two loads
a, b = math.radians(T.GF), math.radians(T.BETA_C); n1, n2 = np.array([math.sin(a), math.cos(a)]), np.array([math.sin(b), math.cos(b)]); C = (150 * S.UH - Td) / 168.0
p1, p2 = np.array(T.fix(60, -T.HG)), np.array(T.fix(99, T.on_lever(99))); c0 = np.mean(T.BODY_SCR, axis=0); f1, f2 = 150 * n1, -C * n2; cr = lambda p, f: (p - c0)[0] * f[1] - (p - c0)[1] * f[0]
Mz = cr(p1, f1) + cr(p2, f2); V = np.linalg.norm(f1 + f2); d = abs(T.BODY_SCR[1][1] - T.BODY_SCR[0][1]); Q = V / 2 + abs(Mz) / d
r(G4, "Body's plastic around an insert, bearing", "150 N squeeze", Q / (6.2 * 8.1), "MPa", 36)
G5 = "Printed PETG: 20 MPa across the layers"
r(G5, "Jaw block (FE)", "150 N squeeze, dry thread", fe("jaw_use")["across"], "MPa", 20); r(G5, "Lever, thread root (FE)", "150 N squeeze, greased", fe("lever_use_greased")["across"], "MPa", 20); r(G5, "Lever, thread root (FE)", "150 N squeeze, dry thread", fe("lever_use")["across"], "MPa", 20); r(G5, "Lever, thread root (FE)", "150 N, dry, hand 12 mm nearer the hub", fe("lever_use_in")["across"], "MPa", 20); r(G5, "Lever, thread root (FE)", "4 mm jam, greased", fe("lever_use_greased_jam")["across"], "MPa", 20); r(G5, "Lever, thread root (FE)", "4 mm jam, dry thread", fe("lever_use_jam")["across"], "MPa", 20); r(G5, "Jaw block (FE)", "4 mm jam, dry thread", fe("jaw_use_jam")["across"], "MPa", 20); r(G5, "Lever, neck (FE)", "10 N sideways", fe("lever_use_side")["across"], "MPa", 20); r(G5, "Far hook (FE)", "pull-off, 40 N", fe("hook")["across"], "MPa", 20); r(G5, "Latch slide (FE)", "pull-off, 40 N", fe("latch")["across"], "MPa", 20)
G6 = "Screws: A2-70 proof stress 450 MPa"
r(G6, "Jaw block screws M3, tension with prying", f"full squeeze, {F:.0f} N", (Fh + 75) / 4, "N", 5.03 * 450); r(G6, "Pivot screws 6-32, tension", f"full squeeze, {F:.0f} N", Fh, "N", 5.86 * 450)
r(G6, "Hinge screws M4, tension", "spring preload", PRE, "N", 8.78 * 450); P1 = 40 * (84.6 - 64) / (84.6 - 13.4); r(G6, "Latch screw M3, tension", "pull-off, 40 N", P1 * (13.4 - T.SLX) / (T.SCR3[4][0] + 3.5 - T.SLX), "N", 5.03 * 450)
def tau(k, y): s = T.SPRINGS[k]; D = s["od"] - s["wire"]; K = D / s["wire"]; Fs = s["k"] * y; return Fs, 8 * Fs * D / (math.pi * s["wire"]**3) * ((4*K-1)/(4*K-4) + .615/K)
sp = {"limiter, set": tau("limiter", T.SPRINGS["limiter"]["free"] - T.LIM_L), "limiter, jammed": tau("limiter", T.SPRINGS["limiter"]["free"] - T.LIM_L + A["sink"]), "return, closed": tau("return", T.SPRINGS["return"]["free"] - 7.0), "latch, pulled": tau("latch", T.SPRINGS["latch"]["free"] - T.LATCH_L + 5)}
# tolerance of the limit and of the full squeeze
tol = {}
for nm, kk, ov in (("nominal", 1, 0), ("springs 10 % soft", .9, 0), ("springs 10 % stiff", 1.1, 0), ("hinge gap 0.1 mm wide", None, 0)):
    k = T.SPRINGS["limiter"]["k"] * (kk or 1); L = T.LIM_L + (.1 if kk is None else 0); tol[nm] = 2 * k * (T.SPRINGS["limiter"]["free"] - L) * S.c / S.a
out = dict(F=F, F1=F1, FJ=FJ, FTH=FTH, PRE=PRE, Fh=Fh, Fh1=Fh1, Rh=Fh - F, Tg=Tg, Td=Td, hand={m: S.hand(F, m)[0] for m in (0.0, .15, .25, .35)}, hand_off={m: S.hand(40, m, sign=-1)[0] for m in (.15, .35)}, lam=A["lam"], flex=A["flex"], lead=T.LEAD, sink=A["sink"], low=S.card_force(T.OVER, -.5),
    cf=S.cf * 1e3, cb=S.cb * 1e3, KJ=S.KJ, ratio=(S.a + S.c) / S.c, a=S.a, c=S.c, C=C, body=(V, Mz, Q), springs=sp, tol=tol, hand_jam=[S.hand(FJ, .35)[0], S.hand(FJ, .15)[0]], stiff=int(max(0, T.OVER * S.RAT - S.off + 4) / (S.cf + S.cb) // 50 * 50), travel=S.UH * math.radians(T.PSI), clear={k: A[k] for k in A if k.startswith("clear_")}, bars=BARS, rows=rows, OP=T.BETA_O, SE=T.BETA_S)
json.dump(out, open("nums.json", "w"), indent=1, default=float)
if __name__ == "__main__":
    for q in rows: print(f"{q[1]:52s} {q[2]:32s} {q[3]:8.2f} {q[4]:4s} {q[5]:7.0f} {q[6]:7.2f}")
    print({k: v for k, v in out.items() if k not in ("rows", "clear", "bars")})
