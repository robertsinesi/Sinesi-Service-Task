"""Springs: can they buckle, how hard are they worked, do they touch anything."""
import math, tool_c as T, check_c as C
from build123d import *
E, G = 206.8, 79.3; C1 = E / (2 * (E - G)); C2 = 2 * math.pi**2 * (E - G) / (2 * G + E)
def crit(L0, D, al):
    """compression at which a spring buckles (None: never); al 1.0 both ends free to tilt, 0.707 one, 0.5 none (Shigley, eq. 10-10)"""
    q = 1 - C2 / (al * L0 / D)**2; return None if q < 0 else L0 * C1 * (1 - math.sqrt(q))
print("OLD return spring PC025-375-15000-MW-1750: free/D %.2f, buckles at %.1f mm (both ends tilting), needed 30.9 mm" % (44.45 / 8.89, crit(44.45, 8.89, 1.0)))
use = {"limiter": ("on its M4 screw", T.SPRINGS["limiter"]["free"] - T.LIM_L + 2.32), "return": ("post at each end; also the lift spring", T.SPRINGS["return"]["free"] - 7.0), "latch": ("pin inside or bore round it over its whole length", T.SPRINGS["latch"]["free"] - T.LATCH_L + 5)}
for k, (how, y) in use.items():
    s = T.SPRINGS[k]; D = s["od"] - s["wire"]; c = crit(s["free"], D, 1.0); K = D / s["wire"]; F = s["k"] * y; tau = 8 * F * D / (math.pi * s["wire"]**3) * (4*K-1)/(4*K-4) + 0.615 / K * 8 * F * D / (math.pi * s["wire"]**3)
    print(f"{k:8s} free/D {s['free']/D:.2f} (never buckles below {math.sqrt(C2):.2f}); most compression {y:.1f} mm; buckles with both ends tilting at {'never' if c is None else '%.1f mm' % c}; {how}; {F:.1f} N, wire {tau:.0f} MPa; length left {s['free']-y:.1f}, solid about {(s['n']+1)*s['wire']:.1f}")
def tube(od, wire, L): return Pos(0, 0, L / 2) * (Cylinder(od / 2, L) - Cylinder(od / 2 - wire, L))
bad = 0
for b in (30, 33, T.BETA_S, 41, 46, T.BETA_O):
    p, q = T.rs_ends(b); L = math.dist(p, q); a = math.atan2(q[1] - p[1], q[0] - p[0]); sp = Pos(p[0], p[1], T.RS_Z) * Rot(0, 0, math.degrees(a)) * Rot(0, 90, 0) * tube(9.525, .711, L)
    pose = (C.phi_of(b), b); hit = {n: round(v, 2) for n, m in T.PARTS.items() if (v := C.vol(sp, T.moving(n, pose) * m["s"])) > .05}; bad += any(v > 7.5 for n, v in hit.items()) or any(n not in ("Lever with twist hub", "Body with fixed grip") for n in hit)
    lb = C.vol(T.moving("Lever with twist hub", pose) * T.PARTS["Lever with twist hub"]["s"], T.PARTS["Body with fixed grip"]["s"]); lj = C.vol(T.moving("Lever with twist hub", pose) * T.PARTS["Lever with twist hub"]["s"], T.moving("Latch slide with finger tab", pose) * T.PARTS["Latch slide with finger tab"]["s"]); bad += lb > .05 or lj > .05
    print(f"lever {b:4.1f} deg: spring {L:5.2f} mm, ends {math.degrees(a):.1f} deg; touches {hit} (seat corners, tilt); lever/body {lb:.2f}, lever/latch {lj:.2f}")
print("bad", bad)
