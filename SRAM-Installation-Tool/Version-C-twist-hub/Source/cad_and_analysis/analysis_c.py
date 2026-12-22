"""Statics and strength of version C.  Bars as beams (finite elements in 1D, real net sections), limiter springs, hub thread with friction."""
import json, math
import numpy as np
import tool_c as T
E = 205e3
XH, XR = T.HUB[0], T.XR
xJ = 64.0                                     # connector's middle
xA, xB = sum(T.PAD_A[:2]) / 2, sum(T.PAD_B[:2]) / 2
fB = (xJ - xA) / (xB - xA); fA = 1 - fB       # how the pads share the card's push
a, c = xJ - XH, XH - XR
S_SPR = T.SPRINGS["limiter"]; L_SPR = T.LIM_L
PRE = S_SPR["k"] * (S_SPR["free"] - L_SPR)    # each limiter spring
F_TH = 2 * PRE * c / a                        # card force at which the hinge gives
Y = {"1018": 370.0, "304": 205.0}

def section(solid, x):
    """net second moment (about the centroid's y axis), section modulus and z-extent of a cut across the bar at x"""
    from build123d import Plane, Box, Pos
    sl = Pos(x, 0, 0) * Box(0.02, 200, 200) & solid
    I = Az = A = 0.0; zs = []
    from OCP.GProp import GProp_GProps; from OCP.BRepGProp import BRepGProp
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(sl.wrapped, g); A = g.Mass() / 0.02; zc = g.CentreOfMass().Z()
    m = g.MatrixOfInertia()                   # about the centre of mass
    Iyy, Ixx, Izz = m.Value(2, 2), m.Value(1, 1), m.Value(3, 3)      # Iyy = int(x2+z2), Ixx = int(y2+z2), Izz = int(x2+y2)
    I = (Iyy + Ixx - Izz) / 2 / 0.02          # int z2 dA
    bb = sl.bounding_box()
    return I, I / max(bb.max.Z - zc, zc - bb.min.Z), A

def beam(solid, sup, loads, x0, x1, n=480):
    """deflection of a bar: sup = list of [(x, weight), ...] groups whose weighted mean displacement is 0; loads = [(x, F)]"""
    xs = np.linspace(x0, x1, n + 1); h = xs[1] - xs[0]
    I = np.array([section(solid, (p + q) / 2)[0] for p, q in zip(xs[:-1], xs[1:])])
    N = 2 * (n + 1); K = np.zeros((N, N))
    for i in range(n):
        k = E * I[i] / h**3 * np.array([[12, 6*h, -12, 6*h], [6*h, 4*h*h, -6*h, 2*h*h], [-12, -6*h, 12, -6*h], [6*h, 2*h*h, -6*h, 4*h*h]])
        K[2*i:2*i+4, 2*i:2*i+4] += k
    def shape(x):
        i = min(max(int((x - x0) / h), 0), n - 1); s = (x - xs[i]) / h
        v = np.zeros(N); v[2*i:2*i+4] = [1-3*s*s+2*s**3, h*(s-2*s*s+s**3), 3*s*s-2*s**3, h*(s**3-s*s)]; return v
    f = sum(F * shape(x) for x, F in loads)
    C = np.array([sum(w * shape(x) for x, w in g) for g in sup])
    A = np.block([[K, C.T], [C, np.zeros((len(sup), len(sup)))]])
    u = np.linalg.solve(A, np.concatenate([f, np.zeros(len(sup))]))
    w = lambda x: float(shape(x) @ u[:N])
    return w, xs, I

fr, bk = T.PARTS["Front bar"]["s"], T.PARTS["Back bar"]["s"]
wf, *_ = beam(fr, [[(XR, 1.0)], [(-52.3, .5), (-27.7, .5)]], [(xA, fA), (xB, fB)], XR, 88.0)          # per newton on the card
wb, *_ = beam(bk, [[(XR, 1.0)], [(XH, 1.0)]], [(xA, -fA), (xB, -fB)], XR, 86.0)
def mean(w): return fA * w(xA) + fB * w(xB)
cf, cb = mean(wf), -mean(wb)                 # mm per N at the connector
sf, sb = (wf(xB) - wf(xA)) / (xB - xA), -(wb(xB) - wb(xA)) / (xB - xA)      # rad per N
RAT = (xJ - XR) / c                           # jaw travel at the connector per mm of hub travel
KJ = 1.0 / (cf + cb + (a / c) ** 2 / (2 * S_SPR["k"]))                       # N per mm at the connector once the hinge gives
off = T.KAPPA * (T.XK - xJ)                   # pads stand this much higher at the connector's middle
def card_force(hub_over, stop=0.0):
    """force on the card when the hub is hub_over mm past the drawn seated pose and the card stopped `stop` mm above its seat"""
    d = hub_over * RAT - off + stop
    if d <= 0: return 0.0
    F = d / (cf + cb)
    return F if F <= F_TH else F_TH + (d - F_TH * (cf + cb)) * KJ
def tilt(gap, F):
    """angle between card and board (rad, + = far end higher): rigid tilt + bending of both bars - pads' taper"""
    hub = (gap + off - F * (cf + cb)) / RAT                                   # where the hub is
    return hub / c + F * (sf + sb) - T.KAPPA
FULL = card_force(T.OVER)

# hub: torque with friction
r = (T.R_ROOT + T.R_TIP) / 2; lam = math.atan(T.LEAD / (2 * math.pi * r)); alp = math.atan((T.FR_ROOT - T.FR_TIP) / 2 * 2 * math.pi * r / T.NT / (T.R_TIP - T.R_ROOT))
UH = 128.0                                    # hand's middle on the lever, from the hub
RSk, RSf = T.SPRINGS["return"]["k"], T.SPRINGS["return"]["free"]
def rs(beta):
    p, q = T.rs_ends(beta); L = math.dist(p, q); F = RSk * max(0, RSf - L)
    u = ((q[0]-p[0])/L, (q[1]-p[1])/L); rx, ry = q[0]-T.HUB[0], q[1]-T.HUB[1]
    return F, L, abs(rx * u[1] - ry * u[0]) * F
def hand(F, mu, beta=T.BETA_C, sign=+1):
    Fh = F * (a + c) / c if F <= F_TH else F + 2 * PRE + (F - F_TH) * a / c
    m = mu / math.cos(alp); t = math.tan(lam)
    Tq = Fh * r * (t + m) / (1 - m * t) + mu * Fh * 4.1
    return (Tq + sign * rs(beta)[2]) / UH, Tq, Fh

if __name__ == "__main__":
    out = {}
    print(f"limiter: each spring {L_SPR:.2f} mm long, {PRE:.1f} N; hinge gives at {F_TH:.1f} N on the card")
    print(f"flex per N at the connector: front {cf*1e3:.2f}, back {cb*1e3:.2f} um; at {F_TH:.0f} N {F_TH*(cf+cb):.2f} mm; angle {math.degrees((sf+sb)*F_TH):.2f} deg between the jaws")
    print(f"full squeeze: {FULL:.1f} N on a card; card 1 mm high {card_force(T.OVER,1):.1f} N; jammed 4 mm high {card_force(T.OVER,4):.1f} N; stack 0.5 mm low {card_force(T.OVER,-.5):.1f} N")
    Fj = card_force(T.OVER, 4); sink = (Fj - F_TH) * a / c / (2 * S_SPR['k']); print(f"rear sinks {sink:.2f} mm when jammed (spring {L_SPR-sink:.2f} long, solid {S_SPR['n']*S_SPR['wire']+S_SPR['wire']:.2f})")
    print("card's angle to the board on the way down (72 N, force building over the last 1.5 mm):", [f"{g:.1f} mm: {math.degrees(tilt(g, 72*min(1,max(0,(1.5-g)/1.0)))):+.2f}" for g in (4, 3, 2, 1.5, 1.0, .5, 0)])
    print("same with a 36 N card:", [f"{g:.1f} mm: {math.degrees(tilt(g, 36*min(1,max(0,(1.5-g)/1.0)))):+.2f}" for g in (2, 1.5, 1.0, .5, 0)])
    print(f"hub thread: lead angle {math.degrees(lam):.1f} deg")
    for mu in (0.15, 0.35):
        h, Tq, Fh = hand(FULL, mu); hp, Tp, Fp = hand(40, mu, sign=-1)
        print(f"mu {mu}: hub pull {Fh:.0f} N, torque {Tq/1e3:.2f} N m, hand {h:.1f} N at the end of the squeeze; pulling a card off (40 N): hand {hp:.1f} N"); out[f"hand_{mu}"] = (h, hp, Tq, Fh)
    print("return spring closed / open:", [tuple(round(v, 2) for v in rs(b)) for b in (T.BETA_C, T.BETA_O)], "grip travel at the hand %.0f mm" % (UH * math.radians(T.PSI)))
    # strength of the bars
    rows = []
    for F, tag in ((FULL, "full squeeze"), (card_force(T.OVER, 1.0), "card 1 mm high"), (Fj, "jammed 4 mm high")):
        Fh = hand(F, .15)[2]
        def Mf(x): return F * (xJ - x) if x >= -27.7 else F * (xJ - x) - Fh / 2 * (-27.7 - x) - (Fh / 2 * (-52.3 - x) if x < -52.3 else 0)
        def Mb(x): return F * (xJ - x) if x >= XH else F * (xJ - x) - Fh * (XH - x)
        for nm, sol, M, xs in (("Front bar", fr, Mf, np.arange(-60, 45, 0.25)), ("Back bar", bk, Mb, np.arange(-100, 45, 0.25))):
            best = max(((M(x) / section(sol, x)[1], x) for x in xs), key=lambda q: q[0])
            print(f"{nm}, {tag} ({F:.0f} N): {best[0]:.1f} MPa at x = {best[1]:.1f}; factor on 1018 cold-finished {Y['1018']/best[0]:.2f}, on annealed 304 {Y['304']/best[0]:.2f}"); rows.append((nm, tag, F, best[0], best[1]))
    out.update(PRE=PRE, F_TH=F_TH, FULL=FULL, high1=card_force(T.OVER, 1), jam4=Fj, flex=F_TH * (cf + cb), rows=rows, lam=math.degrees(lam), sink=sink)
    # clearance to the card's parts with the bars bent
    print("\nclearance between the front jaw and the card's parts, bars bent, card seated:")
    from build123d import Pos, Box
    for F in (FULL, Fj):
        hubpos = lambda: -(off + F * (cf + cb) + max(0, (F - F_TH)) * 0) / RAT
        sinkF = max(0, F - F_TH) * a / c / (2 * S_SPR["k"])
        # rigid line: pads touch the seated card; hinge at -sink
        yj = -off - F * cf; line = lambda x: -sinkF + (yj + sinkF) * (x - XR) / (xJ - XR)
        wtot = lambda x: line(x) + F * wf(x)
        res = {}
        for k, s in T.CARD.items():
            if k in ("PCB", "J1", "C1", "C2", "C3", "C4"): continue
            for sol in s.solids():
                bb = sol.bounding_box()
                if bb.max.Z <= 6.61: continue
                col = Pos((bb.min.X+bb.max.X)/2, (bb.min.Y+bb.max.Y)/2, 20) * Box(bb.size.X, bb.size.Y, 26.8)      # everything of the jaw above the part
                lo = 99
                for n, p in T.PARTS.items():
                    if p["g"] not in ("front", "latch"): continue
                    q = p["s"] & col
                    if q is None: continue
                    for so in (q.solids() if hasattr(q, "solids") else q): lo = min(lo, so.bounding_box().min.Z)
                res[k] = round(lo + min(wtot(bb.min.X), wtot(bb.max.X)) - bb.max.Z, 2) if lo < 90 else "open"
        print(f"  {F:.0f} N:", res); out[f"clear_{F:.0f}"] = res
    print("front bar, height change at x = 0 / 20 / 38 / 64 / 88:", [round(wtot(x), 2) for x in (0, 20, 38, 64, 87.5)])
    json.dump(out, open("analysis_c.json", "w"), indent=1, default=float)
