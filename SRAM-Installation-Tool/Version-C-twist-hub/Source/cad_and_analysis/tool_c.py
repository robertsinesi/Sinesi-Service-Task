"""SRAM card installation tool, version C ("twist hub"), parametric model (build123d).

Tool frame, mm, same as versions A and B:  x = depth into the crate (0 = motherboard front edge), y = up (0 = connector J1's axis),
z = out of the motherboard's component side (0 = its surface).
Drawn in the SEATED pose: card on its connector, bars straight and parallel.  Poses are made with pose(name, state).
"""
import math, os, sys, json
import numpy as np
from build123d import *

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/claude/robertsinesi/sinesi-service-task/SRAM-Installation-Tool"

# ------------------------------------------------------------------ crate, board and card (as measured / from KiCad; same as A and B)
S, T, GAP, STUB = 5.0, 1.6, 19.7, 1.0
CARD_X0, CARD_X1 = 12.7, 85.1
YB0, YB1 = -11.1, 14.3                       # 1 in bars
BAR_T = 7.9375                               # 5/16 in at the hub ...
TAPX, TAPER = -45.0, 0.034                   # ... and one straight taper from here to the tip (1.95 degrees), the same cut on both bars
def bar_t(x): return BAR_T - TAPER * max(0.0, x - TAPX)
PAD_H = 1.75
ZF0 = S + T + PAD_H; ZF1 = ZF0 + BAR_T       # front bar 8.35 .. 16.29 at the hub, .. 11.75 at the tip
ZB1 = -T - 4.5; ZB0 = ZB1 - BAR_T            # back bar -14.04 .. -6.1 at the hub
RAIL_X, RAIL_END = (-27.4, -15.0), -31.5        # the foot rail's two screws; its rear end, which stops the opening lever
ZEDGE = ZB1 - 2.38125                        # height of the foot rail's two screws (version B's part)
XTIP = 88.5
# ------------------------------------------------------------------ the drive
HUB = (-40.0, float(os.environ.get("HY", 0.1)))                           # hub axis
XR = -104.0                                  # hinge: two M4 screws, each through a limiter spring
YH = (-5.3, 8.5)                             # their y (either side of the bars' centre line 1.6)
ZHD = ZF0 + 4.7625                           # the hinge screws' heads are sunk 3.2 mm into the front bar: keeps the bar's rocking point close to the thread
ZPIV = ZHD - 1.1                             # height the bar rocks about (the screws' conical heads)
BAR_X0 = -113.0                              # rear end of both bars
PHI_OPEN = 0.0276                            # rad, front bar's tilt with the grips open
OVER = float(os.environ.get("OVER", 0.6))                                   # mm the hub closes past the seated pose (takes up the bars' flex and the stack's tolerance)
LIFT_OPEN = PHI_OPEN * (HUB[0] - XR)         # hub lift, open
PSI = 20.0                                   # lever's turn, open to closed, degrees
LEAD = (LIFT_OPEN + OVER) / PSI * 360.0      # lead of the hub's thread, mm per turn
BETA_C, BETA_O = 30.0, 50.0                  # lever angle above the horizontal: closed stop, open
SIDE = 0.36                                   # side play of the thread, all of it behind the working flank: lets the bar tilt with the grips open
BETA_S = BETA_C + OVER / (LIFT_OPEN + OVER) * PSI   # seated pose (bars drawn straight)
import os
_v = [float(q) for q in os.environ.get('THR', '10,9.52,10.42,0.44,0.30,1.4,0.4').split(',')]
FR_ROOT, FR_TIP = _v[3], _v[4]                  # tooth width at root and tip, as a share of the pitch
NT, R_ROOT, R_TIP, CLR = int(_v[0]), _v[1], _v[2], 0.30    # thread: 10 starts, root and tip radius of the hub, radial and flank clearance
RTM = (R_ROOT + R_TIP) / 2
BETA_O = BETA_S + PHI_OPEN * (HUB[0] - XR + RTM - 1.6) / LEAD * 360    # with the bar tilted the thread touches at its front side first: about 2 degrees more
ZH0, ZH1 = -5.9, 7.5                         # hub, bottom and top
ZT0 = 1.3                                    # its thread starts here
WSH = 0.81                                   # AN960-6 washer, 3/8 in OD: two under the standoff, one on the hub
ZSEAT = ZB1 + 2 * WSH + 9.525                # top of the standoff: the washer on the hub sits here
ZLEV = 0.1                                  # top of the lever's thin part (it turns between the bars)
ZRH, ZSCR = 1.3, 4.2                         # underside of its threaded ring; seat of its screws' heads
ZRING = 2.3                                  # underside of the jaw block
ZGR = 14.0                                   # grips: z -5.9 / -6.1 .. 14
LATCH_T, DEEP = 5.0, 2.5
HOOK_Z = 3.05
LEDGE = 4.54                                 # top of the hook's ledge: 0.3 mm under the card's far end as it lies in the jaw


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
def cylz(x, y, z0, z1, d):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)
def cyly(x, z, y0, y1, d):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(d / 2, y1 - y0)
def cylx(y, z, x0, x1, d):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(d / 2, x1 - x0)
def conez(x, y, z0, z1, d0, d1):
    return Pos(x, y, (z0 + z1) / 2) * Cone(d0 / 2, d1 / 2, z1 - z0)
def prism(pts, z0, z1, r=0.0):
    f = make_face(Polyline(*[(p[0], p[1]) for p in pts], close=True))
    if r:
        f = fillet(f.vertices(), r)
    return Pos(0, 0, z0) * extrude(f, z1 - z0)


# ------------------------------------------------------------------ rounded inside corners
RND = True
RP = lambda k, d: float(os.environ.get(k, d))
def concave(sol):
    """sharp inside edges: (edge, bend in degrees)"""
    out, m = [], {}; sol.topo_parent = None
    for f in sol.faces():
        for e in f.edges(): m.setdefault(hash(e), [e, []])[1].append(f)
    for e, fs in m.values():
        if len(fs) != 2: continue
        try: p = e.position_at(.5); t = e.tangent_at(.5); n1, n2 = fs[0].normal_at(p), fs[1].normal_at(p)
        except Exception: continue
        ang = math.degrees(math.acos(max(-1, min(1, n1.dot(n2)))))
        if ang < 12: continue
        t2 = n2.cross(t)
        if fs[1].distance_to(Vertex(*(p + t2 * .05))) > fs[1].distance_to(Vertex(*(p - t2 * .05))): t2 = t2 * -1
        if t2.dot(n1) > 0: out.append((e, ang))
    return out
def rounded(sol, test, r, lab):
    es = [e for e, a in concave(sol) if test(e.center(), e)]; assert es, "nothing to round: " + lab
    q = fillet(es, r); assert q.is_valid, lab
    return q
def corner_fill(c, d1, d2, R, z0, z1):
    """fills the 2D inside corner c between the faces running along the unit vectors d1 and d2, leaving a radius R"""
    a = math.acos(d1[0] * d2[0] + d1[1] * d2[1]); L = R / math.tan(a / 2); b = (d1[0] + d2[0], d1[1] + d2[1]); n = math.hypot(*b); D = R / math.sin(a / 2)
    back = (c[0] - .5 * b[0] / n, c[1] - .5 * b[1] / n)
    return prism([(c[0] + L * d1[0], c[1] + L * d1[1]), back, (c[0] + L * d2[0], c[1] + L * d2[1])], z0, z1) - cylz(c[0] + D * b[0] / n, c[1] + D * b[1] / n, z0 - 1, z1 + 1, 2 * R)


PARTS = {}
def add(name, solid, color, grp, kind, note="", mat=""):
    """grp: how it moves: back (fixed to the back bar), front (with the front bar), lever, latch, card, env"""
    PARTS[name] = dict(s=solid, c=color, g=grp, kind=kind, note=note, mat=mat)


# ------------------------------------------------------------------ thread of the hub (10 starts, right-hand)
SKIP, PH0 = eval(os.environ.get("SKIP", "((), 0.0)"))                # option: ring teeth to leave out, phase of the thread (not used)
RINGF = [float(q) for q in os.environ.get("RINGF", "0.95,0.68").split(",")]       # rounding of the ring's own teeth: tips, roots
def star(r_root, r_tip, grow=0.0, fr_root=FR_ROOT, fr_tip=FR_TIP, skip=()):
    """cross-section with NT teeth; grow = offset outwards (for the ring's opening)"""
    pts = []
    p = 2 * math.pi / NT
    for i in range(NT):
        a = i * p + math.radians(PH0)
        prof = [(-fr_root / 2, r_root), (-fr_tip / 2, r_tip), (fr_tip / 2, r_tip), (fr_root / 2, r_root)]
        if i in skip: prof = prof[:3] + [(q, r_tip) for q in (0.32, 0.42, 0.5, 0.58)]        # no ring tooth after this groove
        if (i - 1) % NT in skip: prof = [(-0.32, r_tip)] + prof[1:]
        for f, r in prof:
            ang = a + f * p + (math.copysign(SIDE, f) / r if grow else 0.0)
            pts.append(((r + grow) * math.cos(ang), (r + grow) * math.sin(ang)))
    f = make_face(Polyline(*pts, close=True))
    rad = lambda v: math.hypot(v.X, v.Y)
    mid = (r_root + r_tip) / 2 + grow
    rf = RINGF if grow else _v[5:7]
    f = fillet([v for v in f.vertices() if rad(v) < mid], rf[0])      # round roots: the thread's root is the hub's weak spot
    cor = [v for v in f.vertices() if abs(rad(v) - r_tip - grow) < 1e-3]
    if skip:                                      # only true corners, not the points along the plain bore
        P_ = [(v.X, v.Y) for v in cor]; flank = [(q.X, q.Y) for e in f.edges() for q in (e.position_at(0), e.position_at(1)) if abs(rad(e.position_at(0)) - rad(e.position_at(1))) > .05]
        cor = [v for v in cor if any(math.hypot(v.X - a_, v.Y - b_) < 1e-3 for a_, b_ in flank)]
    return fillet(cor, rf[1])


def twisted(face, z0, z1, phase_z=0.0):
    """face extruded from z0 to z1, turning with the thread's lead; at z = phase_z it is unturned"""
    a0 = (z0 - phase_z) / LEAD * 360
    a = (z1 - z0) / LEAD * 360
    f = Pos(0, 0, z0) * Rot(0, 0, a0) * face
    return Solid.extrude_linear_with_rotation(f.faces()[0], (0, 0, z0), (0, 0, z1 - z0), a)


STEEL, ESD, FRAME, LEVER, BLOCK, LATCH = "#aeb6c0", "#2b2f36", "#d9822b", "#e8b64c", "#c4622d", "#c8322f"

# ------------------------------------------------------------------ front bar, back bar
XS1, XS2 = -40.0 - RP("XSD", 12.4), -40.0 + RP("XSD", 12.4)
YSL, YSU = -RP("YSL", 8.5), RP("YSU", 9.2)
SCR3 = [(XS1, YSL), (XS1, YSU), (XS2, YSL), (XS2, YSU), (-8.0, 3.2)]       # tapped M3: four for the jaw block, the fifth carries the latch slide
STUD = [(80.0, -4.2), (80.0, 7.0)]                                                 # pads' studs in the front bar
def tapered(x1, z0, sgn):
    """bar from BAR_X0 to x1: flat inner face at z0, outer face with the taper (sgn +1: outwards is +z)"""
    f = make_face(Polyline((BAR_X0, z0), (BAR_X0, z0 + sgn * BAR_T), (TAPX, z0 + sgn * BAR_T), (x1, z0 + sgn * bar_t(x1)), (x1, z0), close=True))
    return Pos(0, YB1, 0) * extrude(Plane.XZ * f, YB1 - YB0)
front = tapered(XTIP, ZF0, +1)
front = fillet([e for e in front.edges().filter_by(Axis.Z)], 2.0)
for x, y in SCR3:
    front -= cylz(x, y, ZF0 - 1, ZF1 + 1, 2.9)
for y in YH:
    front -= cylz(XR, y, ZF0 - 1, ZF1 + 1, 4.8) + conez(XR, y, ZHD - 2.15, ZHD, 4.5, 8.8) + cylz(XR, y, ZHD - 0.001, ZF1 + 1, 9.0)
R_NOTCH = RP("NOTCH_R", 6.35)                # both corners of the notch: a 1/2 in cutter
U2_NOTCH = (-5.0, 43.5, -2.4)                # over the card's tall parts: regulator U2, power monitor U3, J2's solder tails; also clear in the deep position
front -= box(U2_NOTCH[0], U2_NOTCH[1], YB0 - 1, U2_NOTCH[2], ZF0 - 1, ZF1 + 1)
for _x, _r in ((U2_NOTCH[0], R_NOTCH), (U2_NOTCH[1], R_NOTCH)):
    front = fillet([e for e in front.edges().filter_by(Axis.Z) if abs(e.center().Y - U2_NOTCH[2]) < 1e-3 and abs(e.center().X - _x) < 1e-3], _r)
front -= cylz(*HUB, ZF0 - 1, ZF1 + 1, 8.0)                 # access to the pivot screw
for x, y in STUD:
    zt = ZF0 + bar_t(x); front -= cylz(x, y, ZF0 - 1, ZF1 + 1, 4.0) + conez(x, y, zt - 0.8, zt + 0.1, 4.0, 5.8)
add("Front bar", front, STEEL, "front", "metal", "5/16 x 1 in steel, 201.5 mm, outer face tapered from 7.94 mm at the hub to 3.4 mm at the tip; one notch over U2, U3 and J2's tails, 5 tapped M3, 2 countersunk M4, 2 plain 4 mm holes", "1018")

BODY_SCR = [(-93.0, -4.0), (-93.0, 8.5)]                                            # M4 x 12 flat head from behind
back = tapered(86.5, ZB1, -1)
back = fillet(back.edges().filter_by(Axis.Z), 2.0)
back -= cylz(*HUB, ZB0 - 1, ZB1 + 1, 3.8) + conez(*HUB, ZB0 - 0.001, ZB0 + 2.2, 7.9, 3.8)
for x, y in BODY_SCR:
    back -= cylz(x, y, ZB0 - 1, ZB1 + 1, 4.5) + conez(x, y, ZB0 - 0.001, ZB0 + 2.2, 8.9, 4.5)
for y in YH:
    back -= cylz(XR, y, ZB0 - 1, ZB1 + 1, 3.9)
for x in RAIL_X:
    back -= cyly(x, ZEDGE, YB1 - 6.5, YB1 + 1, 2.9)
add("Back bar", back, STEEL, "back", "metal", "same bar and same taper, 199.5 mm; 1 + 2 countersunk holes, 2 tapped M4 (hinge), 2 tapped M3 in the edge (foot rail)", "1018")

# ------------------------------------------------------------------ body: rear block, fixed grip, finger loop
GF, G0 = 20.0, (-95.0, 12.0)                 # fixed grip: slope and start
HG = 7.0                                      # half thickness of the grips
def fix(s, v):                                # point on the fixed grip: s along it, v up from its axis
    a = math.radians(GF); return (G0[0] - s * math.cos(a) + v * math.sin(a), G0[1] + s * math.sin(a) + v * math.cos(a))
def lev(u, v, beta=BETA_C):                   # point on the lever: u from the hub, v up from its axis
    a = math.radians(beta); return (HUB[0] - u * math.cos(a) + v * math.sin(a), HUB[1] + u * math.sin(a) + v * math.cos(a))
ZBL = 4.5                                     # top of the rear block (the bar may sink 4 mm over it when the limiter gives)
body = box(-114.0, -87.0, YB0, YB1, ZB1, ZBL)
grip = prism([fix(-6, -HG), fix(104, -HG), fix(104, HG), fix(-6, HG)], ZB1, ZGR, 4.0)
loop_o = prism([fix(26.5, 0), fix(26.5, -35.5), fix(92, -35.5), fix(92, 0)], ZB1, ZGR, 8.0)
loop_i = prism([fix(35, -HG), fix(35, -29.5), fix(86, -29.5), fix(86, -HG)], ZB1 - 1, ZGR + 1, 8.0)
# stop post: its top is where the lever's underside lands
def on_lever(s):                              # v on the fixed grip where the lever's underside (closed) passes over s
    lo, hi = 0.0, 80.0
    for _ in range(50):
        m = (lo + hi) / 2; p = fix(s, m)
        a = math.radians(BETA_C); vv = (p[0] - HUB[0]) * math.sin(a) + (p[1] - HUB[1]) * math.cos(a)
        lo, hi = (m, hi) if vv < -HG else (lo, m)
    return lo
post = prism([fix(94, 0), fix(104, 0), fix(104, on_lever(104)), fix(94, on_lever(94))], ZB1, ZGR)
body = body + grip + (loop_o - loop_i) + post
body += prism([(-114, 5), (-87, 5), (-87, 14.3), fix(2, HG), fix(24, HG), fix(24, -HG)], ZB1, ZBL)    # web under the grip's root
if True:
    _c = box(-117.0, -77, YB0 - 25, YB1 + 1.2, ZBL, ZGR + 5); _c = fillet([e for e in _c.edges() if abs(e.center().Z - ZBL) < 1e-6 and abs(e.center().X + 117) < 1e-6], RP("BODY_R1", 3.0))
    body -= fillet([e for e in _c.edges().filter_by(Axis.X) if abs(e.center().Z - ZBL) < 1e-6 and e.center().Y > 0], 1.0)       # clear of the front bar, 4 mm behind its end
    _a = math.radians(GF); _dn = (-math.sin(_a), -math.cos(_a)); _fw = (math.cos(_a), -math.sin(_a))          # along the finger loop's front wall (down), along the grip's underside (forward)
    _p, _q = fix(24, -HG), (-114.0, 5.0); _w = (_q[0] - _p[0], _q[1] - _p[1]); _n = math.hypot(*_w); _w = (_w[0] / _n, _w[1] / _n)
    _k = fix(26.5, -HG); _t = ((_p[0] - _k[0]) * _dn[1] - (_p[1] - _k[1]) * _dn[0]) / (_dn[0] * _w[1] - _dn[1] * _w[0])                        # where the web's edge would meet the loop's front wall
    _X = (_p[0] + _t * _w[0], _p[1] + _t * _w[1])
    body += corner_fill(_X, _dn, _w, RP("BODY_R2", 5.0), ZB1, ZBL) + corner_fill(_k, _dn, _fw, RP("BODY_R3", 5.0), ZB1, ZGR)
# return spring: short and wide (free length 2.5 x its mean diameter, so it cannot buckle even on tilting ends), close to the hub between the bars
RS_U, RS_V, RS_LC = 34.0, -11.7, 7.0           # its seat on the lever; its length with the grips closed
_p0, _p1 = lev(RS_U, RS_V, BETA_C), lev(RS_U, RS_V, BETA_O); _d = math.dist(_p0, _p1); RS_A = ((_p1[0] - _p0[0]) / _d, (_p1[1] - _p0[1]) / _d); _a = math.atan2(RS_A[1], RS_A[0])
RS_B = (_p0[0] - RS_LC * RS_A[0], _p0[1] - RS_LC * RS_A[1])      # its seat on the body
RS_Z = -1.2
def rod(p, ang, l0, l1, d, z=RS_Z):            # cylinder in the x-y plane from p along ang, l0..l1
    c = (p[0] + (l0 + l1) / 2 * math.cos(ang), p[1] + (l0 + l1) / 2 * math.sin(ang))
    return Pos(c[0], c[1], z) * Rot(0, 0, math.degrees(ang)) * Rot(0, 90, 0) * Cylinder(d / 2, l1 - l0)
_q = lambda l, w: (RS_B[0] + l * RS_A[0] + w * RS_A[1], RS_B[1] + l * RS_A[1] - w * RS_A[0])
body += prism([_q(0, 5.4), _q(0, -5.4), (-87.2, 9.0), (-87.2, -3.0), _q(-3.6, 5.4)], ZB1, 3.9) + rod(RS_B, _a, -1, 2.6, 6.8)
LSP = (-68.0, -6.2)                           # lift spring between the bars: keeps the thread's working flanks together, opens the jaw
body += box(-87.1, LSP[0] + 4.7, YB0, -1.6, ZB1, ZB1 + 1.6) + cylz(*LSP, ZB1, ZB1 + 9.5, 7.0)
for y in YH:                                  # limiter springs stand in through holes, on the back bar
    body -= cylz(XR, y, ZB1 - 1, ZBL + 1, 10.2)
for x, y in BODY_SCR:                         # CNC Kitchen M4 x 8.1 inserts
    body -= cylz(x, y, ZB1 - 1, ZB1 + 9.1, 5.6)
_bk, _up = (-_fw[0], -_fw[1]), (-_dn[0], -_dn[1])
body += corner_fill(fix(94, HG), _fw, _up, 6.0, ZB1, ZGR) + corner_fill(fix(92, -HG), _bk, _dn, 5.0, ZB1, ZGR)
def soft(sol, z, sign, r, test=lambda c: True, cham=False):
    """edges for the hand: rounds along the outline at height z"""
    sol.topo_parent = None; es = [e for e in sol.edges() if abs(e.center().Z - z) < 1e-4 and abs(e.position_at(0).Z - z) < 1e-4 and abs(e.position_at(1).Z - z) < 1e-4 and test(e.center())]; q = chamfer(es, r) if cham else fillet(es, r)
    assert q.is_valid, (z, r); return q
body = body.solids()[0] if hasattr(body, "solids") else body
_sg = lambda c: (c.X - G0[0]) * -math.cos(_a) + (c.Y - G0[1]) * math.sin(_a)
if not os.environ.get("PLAIN"):
    body = soft(body, ZGR, 1, RP("SOFTB", 1.5), lambda c: not (c.X > -118 and c.Y < 16)); body = soft(body, ZB1, -1, 1.0, lambda c: _sg(c) > 30)
add("Body with fixed grip", body, FRAME, "back", "print", "PETG, flat on the bed, no supports", "PETG")

# ------------------------------------------------------------------ lever with hub, moving grip and thumb loop (drawn in the seated pose)
FOOT_R = float(os.environ.get("FOOT", 0.56))
def foot_of_hub():
    """rounded foot under the thread: fillet from the plate to the thread's outer radius, then a second round into its valleys (follows the ring's bevelled mouth)"""
    r0, f, z = R_TIP, FOOT_R, ZLEV; k = f * (1 - math.sqrt(.5)); rv, rg = R_ROOT * math.cos(math.pi / NT * (1 - FR_ROOT)) - 0.03, float(os.environ.get("GROOVE", 1.1)); cx = rv + rg; dz = math.sqrt(rg**2 - (cx - r0)**2); zc = z + f + dz      # second round, radius rg: no sharp corner where the thread's grooves run out
    a0, a1 = math.atan2(-dz, r0 - cx) % (2 * math.pi), math.pi; am = (a0 + a1) / 2
    e = [Line((5.0, z - 0.6), (r0 + f, z - 0.6)), Line((r0 + f, z - 0.6), (r0 + f, z)), ThreePointArc((r0 + f, z), (r0 + k, z + k), (r0, z + f)), ThreePointArc((r0, z + f), (cx + rg * math.cos(am), zc + rg * math.sin(am)), (rv, zc)), Line((rv, zc), (5.0, zc)), Line((5.0, zc), (5.0, z - 0.6))]
    return revolve(Plane.XZ * make_face(Curve() + e), Axis.Z)
def LP(u, v): return lev(u, v, BETA_S)
HUBSOL = None
lever = cylz(0, 0, ZH0, ZLEV, 2 * 12.7)
hub = twisted(star(R_ROOT, R_TIP), ZLEV - 0.1, ZH1)
hub &= cylz(0, 0, ZLEV - 0.1, ZH1 - 0.5, 2 * R_TIP + 1) + conez(0, 0, ZH1 - 0.5, ZH1, 2 * R_TIP + 0.1, 2 * R_TIP - 1.2)      # bevel: a lead-in, and no thin edges at the thread's end
HUBSOL = Pos(HUB[0], HUB[1], 0) * (hub + foot_of_hub()); lever = Pos(HUB[0], HUB[1], 0) * lever   # small cone: no sharp corner under the thread
lever += prism([LP(0, -12.65), LP(60, -8.5), LP(82, -HG), LP(90, -HG), LP(90, HG), LP(82, HG), LP(60, 10), LP(0, 12.65)], ZH0, ZLEV)
lever += HUBSOL
lever += prism([LP(70, -HG), LP(182, -HG), LP(182, HG), LP(70, HG)], ZH0, ZGR, 4.0)
lever += prism([LP(100, 0), LP(100, 34.5), LP(156, 34.5), LP(156, 0)], ZH0, ZGR, 6.0) - prism([LP(106, HG), LP(106, 28.5), LP(150, 28.5), LP(150, HG)], ZH0 - 1, ZGR + 1, 7.0)
# gusset: from the thin neck up into the grip's root
_g = Plane(origin=(LP(0, 0)[0], LP(0, 0)[1], 0), x_dir=(LP(1, 0)[0] - LP(0, 0)[0], LP(1, 0)[1] - LP(0, 0)[1], 0), z_dir=(LP(0, 1)[0] - LP(0, 0)[0], LP(0, 1)[1] - LP(0, 0)[1], 0))
lever -= cylz(*HUB, ZH0 - 1, ZSEAT + 1, 6.6)                      # runs on the 1/4 in standoff
lever -= cylz(*HUB, ZSEAT - 0.08, ZH1 + 1, 10.2)                     # washer in a shallow recess
lever -= cylz(*HUB, ZH0 - 1, ZSEAT - 9.525 + 0.3, 10.2) + conez(*HUB, ZSEAT - 9.525 + 0.29, ZSEAT - 9.525 + 2.1, 10.2, 6.6)   # sloped shoulder: prints without support, no sharp corner
BETA_M = (BETA_C + BETA_O) / 2
_mid = Pos(*HUB, 0) * Rot(0, 0, BETA_M - BETA_S) * Pos(-HUB[0], -HUB[1], 0); _sm = lev(RS_U, RS_V, BETA_M)      # return spring's seat, square to the spring at half stroke
_w = lambda l, w: (_sm[0] + l * RS_A[0] + w * RS_A[1], _sm[1] + l * RS_A[1] - w * RS_A[0])
_wing = fillet(make_face(Polyline(_w(0, 5.2), _w(0, -5.2), _w(4.0, -7.0), _w(9.0, -14.0), _w(9.0, 14.0), _w(4.0, 7.0), close=True)).vertices().sort_by_distance(_w(4.0, -7.0) + (0,))[:1], 6.0)
_wp = lambda z0, z1: Pos(0, 0, z0) * extrude(_wing, z1 - z0, dir=(0, 0, 1))
_th = math.radians(BETA_M - BETA_S); _tm = lambda p: (HUB[0] + (p[0] - HUB[0]) * math.cos(_th) - (p[1] - HUB[1]) * math.sin(_th), HUB[1] + (p[0] - HUB[0]) * math.sin(_th) + (p[1] - HUB[1]) * math.cos(_th)); _un = lambda a, b: ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
_f1, _f2, _n1, _n2 = _tm(_w(0, 5.2)), _tm(_w(0, -5.2)), LP(0, -12.65), LP(60, -8.5); _p, _q = _un(_f1, _f2), _un(_n2, _n1)      # the seat's face meets the neck's edge in a shallow corner; the lever bends there when the grips are pulled open: spread over 5 mm
_t = ((_n1[0] - _f1[0]) * _q[1] - (_n1[1] - _f1[1]) * _q[0]) / (_p[0] * _q[1] - _p[1] * _q[0]); _c = (_f1[0] + _t * _p[0], _f1[1] + _t * _p[1])
_sp = [(_c[0] + 2.5 * _p[0], _c[1] + 2.5 * _p[1]), (_c[0] + 2.5 * _q[0], _c[1] + 2.5 * _q[1]), (_c[0] - 2.0 * (_p[0] + _q[0]) * 2.4, _c[1] - 2.0 * (_p[1] + _q[1]) * 2.4)]
lever += prism(_sp, ZH0, ZLEV)
lever += _mid * (_wp(ZH0, ZLEV) + rod(_sm, _a, -2.4, 1, 6.8))
_op = Pos(*HUB, 0) * Rot(0, 0, BETA_O - BETA_S) * Pos(-HUB[0], -HUB[1], 0)
RD_, RC_ = float(os.environ.get("NECK", 12.7)), 0.0; XE_, YE_ = RAIL_END - 0.05, 14.45     # the rail's end face stops the lever at XE_, above YE_; below, one large round leads into the hub's rim (radius RD_)
RC_ = ((XE_ - HUB[0])**2 + YE_**2 - RD_**2) / (2 * (RD_ - (XE_ - HUB[0]))); _cx, _cy = XE_ + RC_ - HUB[0], YE_; _k = RD_ / (RD_ + RC_); _P = (_cx * _k + HUB[0], _cy * _k); _a1 = math.atan2(_P[1] - _cy, _P[0] - HUB[0] - _cx) % (2 * math.pi); _am = (math.pi + _a1) / 2; _a2 = math.atan2(_P[1], _P[0] - HUB[0])
_a3 = _a2 - math.radians(115); _on = lambda a, k=0.0: (HUB[0] + RD_ * math.cos(a) + k * math.sin(a), RD_ * math.sin(a) - k * math.cos(a))      # along the rim, then off it on a tangent
_cut = make_face(Curve() + [Line((XE_, 30), (XE_, YE_)), ThreePointArc((XE_, YE_), (_cx + HUB[0] + RC_ * math.cos(_am), _cy + RC_ * math.sin(_am)), _P), ThreePointArc(_P, _on((_a2 + _a3) / 2), _on(_a3)), Line(_on(_a3), _on(_a3, 14)), Line(_on(_a3, 14), (10, -12)), Line((10, -12), (0, 30)), Line((0, 30), (XE_, 30))])
_lo = lambda u, v: lev(u, v, BETA_O)
_nkf = fillet(make_face(Polyline((XE_, YE_), (XE_, 18.0), _lo(30, 11.2), _lo(34, 2), (-46.0, 2.0), (-28.0, 2.0), (-28.0, YE_), close=True)).vertices().sort_by_distance((XE_, 18.0, 0))[:1], 2.0)
_nk0 = Pos(0, 0, ZH0) * extrude(_nkf, 2.4); _nk = Pos(0, 0, ZH0) * extrude(_nkf, ZLEV - ZH0) - cylz(*HUB, -20, 20, 19.0)
lever = lever + _op * _nk
lever = lever - _op * (Pos(0, 0, ZH0 - 1) * extrude(_cut, ZLEV + 0.01 - ZH0 + 1, dir=(0, 0, 1)))
if RND:
    lever = lever.solids()[0] if hasattr(lever, "solids") else lever
    _u1, _v1 = (LP(1, 0)[0] - LP(0, 0)[0], LP(1, 0)[1] - LP(0, 0)[1]), (LP(0, 1)[0] - LP(0, 0)[0], LP(0, 1)[1] - LP(0, 0)[1])
    lever += corner_fill(LP(100, HG), (-_u1[0], -_u1[1]), _v1, 6.0, ZH0, ZGR) + corner_fill(LP(156, HG), _u1, _v1, 6.0, ZH0, ZGR)
    _R = RP("NECK_R", 6.0); _dir = (LP(1, 0)[0] - LP(0, 0)[0], LP(1, 0)[1] - LP(0, 0)[1])
    _dk = RP("DECK", 2.3); ZD = ZLEV + _dk; _rd = RP("DECK_R0", 27.0)          # the neck, outside the circle the jaw block sweeps, is 2.3 mm thicker: a sideways push on the grips bends it
    if _dk > 0:
        _rr = RP("DECK_R", 15.0); _xr = math.sqrt(_rr**2 - (_rr - _dk)**2); _xm = _rr * math.sin(math.asin(_xr / _rr) / 2)          # it rises on a 15 mm radius
        _well = revolve(Plane.XZ * make_face(Curve() + [Line((0, ZLEV), (_rd, ZLEV)), ThreePointArc((_rd, ZLEV), (_rd + _xm, ZLEV + _rr - math.sqrt(_rr**2 - _xm**2)), (_rd + _xr, ZD)), Line((_rd + _xr, ZD), (_rd + _xr, ZD + 9)), Line((_rd + _xr, ZD + 9), (0, ZD + 9)), Line((0, ZD + 9), (0, ZLEV))]), Axis.Z)
        _slab = prism([LP(0, -12.65), LP(60, -8.5), LP(82, -HG), LP(90, -HG), LP(90, HG), LP(82, HG), LP(60, 10), LP(0, 12.65)], ZLEV - .1, ZD) + _mid * _wp(ZLEV - .1, ZD) + prism(_sp, ZLEV - .1, ZD) + _op * (Pos(0, 0, ZLEV - .1 - ZH0) * _nk0)
        lever += _slab - Pos(HUB[0], HUB[1], 0) * _well - _op * (Pos(0, 0, ZH0 - 1) * extrude(_cut, 12.0, dir=(0, 0, 1)))
        lever = lever.solids()[0] if hasattr(lever, "solids") else lever
    else: ZD = ZLEV
    lever += prism([LP(70 - _R, -HG), LP(75, -HG), LP(75, HG), LP(70 - _R, HG)], ZLEV - .5, ZD + _R) - Pos(*LP(70 - _R, 0), ZD + _R) * Rot(0, 0, math.degrees(math.atan2(_dir[1], _dir[0]))) * Rot(90, 0, 0) * Cylinder(_R, 40)      # the grip's root runs out on the thin neck in a radius
lever = lever.solids()[0] if hasattr(lever, "solids") else lever
_ug = lambda c: (c.X - HUB[0]) * _u1[0] + (c.Y - HUB[1]) * _u1[1]
if not os.environ.get("PLAIN"):
    lever = soft(lever, ZGR, 1, RP("SOFT", 2.0)); lever = soft(lever, ZH0, -1, 1.0, lambda c: _ug(c) > 85)
add("Lever with twist hub", lever, LEVER, "lever", "print", "PETG, flat on the bed, no supports; hub thread 10 starts, lead %.1f mm" % LEAD, "PETG")

# ------------------------------------------------------------------ jaw block: threaded ring, latch channel (under the front bar)
YS0, YS1 = 12.8, 14.1                         # latch strip
blk = box(-59.0, -21, -13.6, 12.65, ZRH, ZF0)
blk += box(-59.0, -38, 12.4, 15.8, ZRH, 4.1) + box(-59.0, -38, 14.4, 15.8, ZRH, 6.8) + box(-38.1, -21, 12.0, 14.2, ZRH, 4.1)     # ledge and lip for the strip
blk += box(-21.1, -18.5, 5.1, 11.6, ZRING, ZF0)              # spring seat
MOUTH = float(os.environ.get('MOUTH', 1.0))
GAPC = SIDE + CLR * (FR_ROOT - FR_TIP) / 2 * 2 * math.pi * RTM / NT / (R_TIP - R_ROOT)      # play along the circle, each side
PLAY = -math.degrees((GAPC - 0.02) / RTM)                       # the working flanks touch in the drawn pose
ring_gap = twisted(star(R_ROOT, R_TIP, CLR, skip=SKIP), ZRING - 2, ZF0 + 1)
# phase: in the seated pose the lever is turned by BETA_S; hub and ring are both drawn unturned there
blk -= Pos(HUB[0], HUB[1], 0) * (Rot(0, 0, PLAY) * ring_gap + conez(0, 0, ZRH - 0.01, ZRH + MOUTH, 2 * (R_TIP + CLR) + 0.5, 2 * (R_ROOT + CLR) - 0.2))       # bevelled mouth: the teeth would end in thin loaded wedges there
SPR_Y, SPR_Z = 9.2, 5.75
blk += cylx(SPR_Y, SPR_Z, -18.6, -7.0, 1.7)                    # pin inside the latch spring
for x, y in SCR3[:4]:
    blk -= cylz(x, y, ZRING - 1, ZF0 + 1, 3.4) + cylz(x, y, ZRH - 1, ZSCR, 6.1)           # a radius in this corner needs a wider bore and leaves less wall to the thread: 30 instead of 17 MPa, so none
if RND: blk = rounded(blk, lambda c, e: abs(c.X + 38) < .11 and 14.1 < c.Y < 14.3 and e.length < 3.5, RP("STRIP_R", 1.5), "step in the strip's channel")
add("Jaw block", blk, BLOCK, "front", "print", "PETG; threaded ring for the hub, channel for the latch", "PETG")

# ------------------------------------------------------------------ latch: slide, strip and finger tab in one piece
SLZ, SLX = 3.4, -13.2                         # slide: underside, rear end
LSX, LSY = SCR3[4]                             # it hangs on a button-head screw and washer in the steel bar, through this slot: no plastic floor under it
sl = box(SLX, CARD_X0 - 0.1, -1.2, 13.7, SLZ, ZF0 - 0.3)
sl = fillet([e for e in sl.edges().filter_by(Axis.Z) if e.center().X < 0 and e.center().Y < 0], 1.5)
sl += box(6.0, CARD_X0 - 0.09, -0.8, 12.8, 2.4, SLZ + 0.1) + box(CARD_X0 - 0.1, 14.2, -0.8, 12.8, 2.4, 4.54)            # tongue under the near edge of the card
sl -= cyly(12.36, 4.78, -2.0, 14.0, 1.2)                      # rounded inside corner
sl -= box(LSX - 1.0, LSX + 5.4, LSY - 1.7, LSY + 1.7, 0, 10) + cylz(LSX - 1.0, LSY, 0, 10, 3.4) + cylz(LSX + 5.4, LSY, 0, 10, 3.4)
sl += box(-4.6, -0.6, 7.4, 11.0, -4.2, SLZ + 0.1)                   # tooth: meets the board's edge (working position)
sl += box(-80.5, -4.9, YS0, YS1, 4.4, ZF0 - 0.35) + box(SLX, -1.0, 13.0, YS1, 4.4, ZF0 - 0.35)            # strip
sl += prism([(-80.5, 12.8), (-80.5, 30), (-73, 30), (-73, 17.5), (-67.5, 14.1), (-67.5, 12.8)], 4.4, ZF0 - 0.35, 0)     # finger tab
sl -= cylx(SPR_Y, SPR_Z, SLX - 1, 3.4, 3.7)                      # the spring runs into the slide
if RND: sl = rounded(sl, lambda c, e: abs(c.Z - SLZ) < .02 and -4.7 < c.X < -.7 and 7.3 < c.Y < 11.1, RP("TOOTH_R", 1.0), "tooth on the slide")
add("Latch slide with finger tab", sl, LATCH, "latch", "print", "PETG, one piece: replaces A/B's slide, rod and knob", "PETG")

# ------------------------------------------------------------------ pads with the far hook (ESD plastic)
WALL_Y0 = 14.8
KAPPA, XK = 0.006, 72.0                                # pads' taper, rad: far pad lower, so the card stays parallel while the bars flex
def pad(x0, x1, y0, y1, extra=0.0):
    zz = lambda x: S + T + extra - KAPPA * (x - XK)
    f = make_face(Polyline((x0, zz(x0)), (x1, zz(x1)), (x1, ZF0), (x0, ZF0), close=True))
    return Pos(0, y1, 0) * (extrude(Plane.XZ * f, y1 - y0))
PAD_A, PAD_B, PAD_C = (46.5, 58.5, -7.0, 4.0), (75.5, 84.0, -7.5, 4.0), (17.0, 26.0, 4.2, 11.0)
pads = pad(*PAD_A) + pad(*PAD_B) + pad(*PAD_C, extra=0.3)
web = box(17.0, 84.5, YB0, 11.7, ZF0 - 0.6, ZF0) - box(60.0 - DEEP, 75.0, -11.3, 10.4, ZF0 - 1, ZF0 + 1)
web -= box(10, 45.0, -12, 3.0, ZF0 - 1, ZF0 + 1)
hook = box(84.0, XTIP - 0.3, -4.5, 12.0, ZF0 - 1.75, ZF0) + box(CARD_X1 + 0.1, XTIP - 0.8, -4.5, 12.0, HOOK_Z, ZF0) + box(CARD_X1 - 1.0, CARD_X1 + 0.2, -4.5, 12.0, HOOK_Z, LEDGE)
hook -= box(83.0, CARD_X1 + 0.1, -5, 13, LEDGE, ZF0 - 1.75 + 0.0)
pads += web + hook
pads += box(75.5, 85.0, 4.4, 11.0, ZF0 - 1.2, ZF0)            # stiffens the hook's root, clear of U1
# rail along the card's lower edge: the open jaw would let the card drop out downwards (0.2 mm off the card, 0.35 mm over the RHIC connectors)
pads += box(30.0, CARD_X1, -13.6, -13.1, 5.2, ZF0) + box(44.0, CARD_X1, -13.6, YB0 + 0.5, ZF0 - 0.9, ZF0)
for x, y in STUD:
    pads += cylz(x, y, ZF0 - 0.5, ZF0 + bar_t(x) - 0.4, 3.8)
if RND:                                       # far hook: a radius in the corner under the card's edge, partly sunk into the wall; the wall 0.8 mm thicker outside; 5.5 mm wider, there 0.45 mm higher to pass over U2
    _r, _d, _x, _y0 = RP("HOOK_R", 1.0), RP("HOOK_IN", 0.55), CARD_X1 + 0.1, RP("HOOK_Y0", -10.0); _xo = XTIP - 0.8 + RP("HOOK_OUT", 0.8)
    pads += box(XTIP - 0.9, _xo, -4.5, 12.0, HOOK_Z, ZF0)
    if _y0 < -4.6: pads += box(_x, _xo, _y0, -4.4, HOOK_Z + .45, ZF0) + box(84.1, _x + .1, _y0, -4.4, HOOK_Z + .45, LEDGE) + box(84.0, _x + .1, _y0, -4.4, ZF0 - 1.75, ZF0)
    pads += box(_x + _d - _r, _x + .05, min(_y0, -4.5), 12.0, LEDGE - .1, LEDGE + .4)
    pads -= cyly(_x + _d - _r, LEDGE + _r, -12, 12.5, 2 * _r)
add("Push pads with far hook", pads, ESD, "front", "print", "ESD-PETG, glued under the front bar, two studs through it", "ESD-PETG")

# ------------------------------------------------------------------ anvil pads (ESD plastic, on the back bar)
add("Anvil pad", box(43, 86.3, -7, 14.0, ZB1, -T), ESD, "back", "print", "ESD-PETG, glued: behind the connector", "ESD-PETG")
fa = box(4, 14, -1.0, 11, ZB1, -T) + box(-14, 4.1, -1.0, 6.5, ZB1, -T - 0.6) + box(-14, -DEEP, -1.0, 6.5, ZB1, -0.2)
add("Front anvil with deep stop", fa, ESD, "back", "print", "ESD-PETG, glued: steadies the board, stops the tool 2.5 mm deeper", "ESD-PETG")

# ------------------------------------------------------------------ foot rail and shoe: version B's part, plus a window for C2
foot = import_step(REPO + "/Version-B-force-limiter/Drawings/foot_rail.step")
foot = foot.solids()[0] if hasattr(foot, "solids") else foot
C2_WIN = (67.6, 9.95, 4.5)
_wl = foot.bounding_box(); foot = Solid(foot.wrapped) + cyly(-33.0, ZEDGE, WALL_Y0, WALL_Y0 + 1.5875, 5.0) - box(-40, RAIL_END, 0, 20, -20, 20) - cyly(RAIL_X[0], ZEDGE, _wl.max.Y - 3, _wl.max.Y + 1, 3.4)
foot = foot - cylz(C2_WIN[0], C2_WIN[1], 1.0, 4.4, C2_WIN[2]) - box(83.2, 86, 3.5, 17.0, 1, 5.4)          # flange 1.3 mm shorter, with its bend
if RND: foot -= cyly(45.25 + RP("SLOT_DX", -0.75), 5.67 - RP("SLOT_R", 2.0), 14.0, 17.0, 2 * RP("SLOT_R", 2.0)) + box(45.25 + RP("SLOT_DX", -0.75) - RP("SLOT_R", 2.0), 45.25, 14.65, 17.0, 1.0, 5.67 - RP("SLOT_R", 2.0))        # bend relief with a 2 mm radius instead of 1.25
foot -= box(40.0, 46.5, 3.5, WALL_Y0, 1.5, 5.4)          # the flange starts where the slot ends, so the part unfolds into one plain outline
add("Foot rail", foot, "#7f8d9d", "back", "metal", "as version B (4130 sheet, 0.063 in), plus one 4.5 mm hole over C2, flange 1.3 mm shorter, 5 mm shorter at the rear with that screw's hole at x -27.4, bend relief 4 mm wide with round ends", "4130")
add("Foot rail cover", box(47.0, 83.0, 4.2, 13.0, 3.69, 4.19) - box(63.5, 71.7, 7.2, 14, 3, 5), ESD, "back", "print", "ESD-PETG, 0.5 mm, glued on top of the flange: no steel faces the card", "ESD-PETG")
add("Foot rail shoe", box(46.6, 83.0, 4.3, 12.6, 1.0, 1.9) - cylz(C2_WIN[0], C2_WIN[1], 0, 3, C2_WIN[2]), ESD, "back", "print", "ESD-PETG, glued under the flange", "ESD-PETG")

# ------------------------------------------------------------------ bought hardware
HW, GOLD, SPR = "#8d98a5", "#c9a227", "#5b8fb9"
so = cylz(*HUB, ZSEAT - 9.525, ZSEAT, 6.35) - cylz(*HUB, ZB1 - 1, ZSEAT + 1, 2.9)
add("Pivot standoff 6-32 x 3/8", so, "#c3c9d0", "back", "have", "1/4 in OD aluminium, McMaster 93330A443 (on hand)", "Al")
z0 = ZSEAT
add("Washers under the standoff (2)", cylz(*HUB, ZB1, ZSEAT - 9.525, 9.4) - cylz(*HUB, ZB1 - 1, ZSEAT, 3.8), "#8d98a5", "back", "buy", "AN960-6: 3/8 in OD x 0.032 in", "steel")
add("Pivot top screw 6-32 x 3/16 and washer", cylz(*HUB, z0, z0 + WSH, 9.4) + cylz(*HUB, z0 + WSH, z0 + WSH + 1.85, 6.65) - cylz(*HUB, z0 + WSH + 0.75, z0 + 4, 2.2) + cylz(*HUB, z0 + WSH - 4.76, z0 + WSH + 0.1, 3.4), HW, "back", "have", "button head, McMaster 92949A143 (on hand)", "18-8")
add("Pivot flat-head screw 6-32 x 1/2", conez(*HUB, ZB0 + 0.1, ZB0 + 2.15, 7.0, 3.5) + cylz(*HUB, ZB0 + 0.1, ZB0 + 12.8, 3.4) - cylz(*HUB, ZB0, ZB0 + 1.4, 2.2), HW, "back", "buy", "82 deg flat head, from behind", "18-8")
def csk4(x, y, L):   # head up, hanging down
    return conez(x, y, ZHD - 2.2, ZHD - 0.05, 4.0, 8.0) + cylz(x, y, ZHD - 0.05 - L, ZHD - 2.1, 3.95) - cylz(x, y, ZHD - 1.6, ZHD + 1, 2.9)
hs = csk4(XR, YH[0], 25) + csk4(XR, YH[1], 25)
add("Hinge screws M4 x 25 flat head", hs, HW, "back", "buy", "ISO 10642, through the front bar and the springs into the back bar", "A2")
bs = None
for x, y in BODY_SCR:
    b = conez(x, y, ZB0 + 0.05, ZB0 + 2.2, 8.0, 4.0) + cylz(x, y, ZB0 + 0.05, ZB0 + 16.05, 3.95) - cylz(x, y, ZB0 - 1, ZB0 + 1.6, 2.5); bs = b if bs is None else bs + b
add("Body screws M4 x 16 flat head", bs, HW, "back", "buy", "ISO 10642, from behind", "A2")
ins = None
for x, y in BODY_SCR:
    b = cylz(x, y, ZB1 + 0.4, ZB1 + 8.5, 6.2) - cylz(x, y, ZB1, ZB1 + 9, 4.0); ins = b if ins is None else ins + b
add("Threaded inserts M4 x 8.1", ins, GOLD, "back", "buy", "CNC Kitchen, heat-set into the body", "brass")
b3 = None
for x, y in SCR3[:4]:
    zz = ZSCR
    b = cylz(x, y, zz - 1.65, zz, 5.7) + cylz(x, y, zz - 0.1, zz + 8, 2.9) - cylz(x, y, zz - 2, zz - 0.7, 2.0); b3 = b if b3 is None else b3 + b
add("Jaw block screws M3 x 8 button head", b3, HW, "front", "buy", "ISO 7380-1, from below into tapped holes in the front bar", "A2")
zz = SLZ - 0.7
add("Latch screw M3 x 10 button head and washer", cylz(LSX, LSY, zz, zz + 0.5, 7.0) + cylz(LSX, LSY, zz - 1.65, zz, 5.7) + cylz(LSX, LSY, zz - 0.1, zz + 10, 2.9) - cylz(LSX, LSY, zz - 2, zz - 0.7, 2.0), HW, "front", "buy", "ISO 7380-1 and DIN 125 washer: the latch slide hangs on it; thread locker, 0.2 mm loose", "A2")
f3 = None
for x in RAIL_X:
    zc = ZEDGE
    b = cyly(x, zc, 16.39, 18.04, 5.7) + cyly(x, zc, 8.4, 16.5, 2.9) + (cyly(x, zc, 14.3, 14.8, 7.0) - cyly(x, zc, 14.2, 14.9, 3.2)) - cyly(x, zc, 17.0, 19, 2.0); f3 = b if f3 is None else f3 + b
add("Foot rail screws M3 x 8 and washers", f3, HW, "back", "buy", "as version B", "A2")

# springs: real coil geometry (closed ends); L = length
def coil(od, wire, n, L, steps=26):
    r = (od - wire) / 2; pts = []; na = n - 2; pitch = (L - 3 * wire) / na if na > 0 else wire
    z = wire / 2; N = int(n * steps)
    for i in range(N + 1):
        t = i / steps
        if t <= 1: zz = wire / 2 + wire * t
        elif t >= n - 1: zz = L - wire / 2 - wire * (n - t)
        else: zz = 1.5 * wire + pitch * (t - 1)
        a = 2 * math.pi * t; pts.append((r * math.cos(a), r * math.sin(a), zz))
    return pts
SPRINGS = {
    # name: od, wire, total coils, free length, rate N/mm, catalogue number
    "limiter": dict(od=9.144, wire=1.295, n=7.0, free=20.345, k=9.976, ref="Acxess PC051-360-7000-SST-0801-C-N-IN (302 stainless)"),
    "return": dict(od=9.525, wire=0.711, n=7.75, free=22.35, k=0.6437, ref="Acxess PC028-375-7750-MW-0880-C-N-IN (music wire)"),
    "latch": dict(od=3.18, wire=0.381, n=18.0, free=25.4, k=0.60, ref="Acxess PC015-125-18000-MW-1000-C-N-IN (music wire)"),
}
LIM_L = ZF0 - ZB1                                       # limiter spring's length in the tool
LATCH_L = 3.4 - (-18.5)                                 # latch spring, latch at rest
def tube(od, wire, L): return Pos(0, 0, L / 2) * (Cylinder(od / 2, L) - Cylinder(od / 2 - wire, L))
sp = SPRINGS["limiter"]
add("Limiter springs (2)", Pos(XR, YH[0], ZB1) * tube(sp["od"], sp["wire"], LIM_L) + Pos(XR, YH[1], ZB1) * tube(sp["od"], sp["wire"], LIM_L), SPR, "back", "buy", sp["ref"], "302")
sp = SPRINGS["return"]
add("Lift spring", Pos(LSP[0], LSP[1], ZB1 + 1.6) * tube(sp["od"], sp["wire"], ZF0 - ZB1 - 1.6), SPR, "back", "buy", sp["ref"], "music wire")
sp = SPRINGS["latch"]
add("Latch spring", Pos(-18.5, SPR_Y, SPR_Z) * Rot(0, 90, 0) * tube(sp["od"], sp["wire"], LATCH_L), SPR, "front", "buy", sp["ref"], "music wire")

# ------------------------------------------------------------------ poses
def moving(name, pose, card_with_jaw=True, deep=0.0, latch=0.0):
    """Location of a part.  pose: phi (front bar's tilt, rad), beta (lever angle)."""
    phi, beta = pose
    g = PARTS[name]["g"] if name in PARTS else name
    tilt = Pos(XR, 0, ZPIV) * Rot(0, -math.degrees(phi), 0) * Pos(-XR, 0, -ZPIV)
    d = Pos(deep, 0, 0)
    if g == "back": return d
    if g == "front": return d * tilt
    if g == "latch": return d * tilt * Pos(-latch * LATCH_T, 0, 0)
    if g == "card":                             # in the jaw the card lies on the tapered pads
        lie = Pos(XK, 0, S + T) * Rot(0, math.degrees(KAPPA), 0) * Pos(-XK, 0, -S - T)
        if card_with_jaw == "hooks": lie = Pos(0, 0, LEDGE - S)          # or on the hook and the tongue
        return d * tilt * lie if card_with_jaw else Pos(0, 0, 0)
    if g == "lever": return d * Pos(HUB[0], HUB[1], 0) * Rot(0, 0, -(beta - BETA_S)) * Pos(-HUB[0], -HUB[1], 0)
    return Pos(0, 0, 0)
OPEN = (PHI_OPEN, BETA_O)
SEATED = (0.0, BETA_S)
SHUT = (-OVER / (HUB[0] - XR - RTM), BETA_C)                 # closed with nothing between the jaws

def rs_ends(beta):
    """return spring's two ends for a lever angle"""
    return RS_B, lev(RS_U, RS_V, beta)

# ------------------------------------------------------------------ card and surroundings, simple solids for the checks (from KiCad, card3d)
CARD = {
    "PCB": box(12.7, 85.1, -12.9, 12.184, S, S + T) + box(-5.9, 12.8, -12.9, -1.716, S, S + T),
    "U1": box(61.504, 73.696, -10.597, 9.597, 6.6, 7.796), "U2": box(16.529, 22.523, -9.732, -4.83, 6.6, 8.353),
    "U3 (INA226)": box(35.308, 40.208, -9.516, -6.516, 6.6, 7.6), "C5": box(35.31, 38.61, -6.2, -4.74, 6.6, 7.4),
    "R1": box(46.05, 49.35, 10.28, 11.74, 6.6, 7.05), "R2": box(51.45, 54.75, 10.28, 11.74, 6.6, 7.05), "R3": box(8.11, 11.81, -9.52, -7.62, 6.6, 7.05),
    "R4": box(19.41, 22.71, -0.16, 1.3, 6.6, 7.05), "R5": box(41.61, 44.91, -8.85, -7.39, 6.6, 7.05), "R6": box(41.61, 44.91, -6.84, -5.38, 6.6, 7.05),
    "D1": box(13.33, 15.55, 0.09, 1.02, 6.6, 7.1), "J1": box(45.1, 82.9, -3.0, 3.0, 1.25, 5.0),
    "J2": box(-12.83, 0.1, -12.31, -2.3, -1.35, 5.0) + box(-0.75, 0.1, -11.65, -2.95, 6.6, 7.6),
    "C1": box(65.95, 69.25, -11.53, -10.07, 4.2, 5.0), "C2": box(65.95, 69.25, 9.22, 10.68, 4.2, 5.0),
    "C3": box(22.6, 24.6, -9.8, -5.4, 3.4, 5.0), "C4": box(16.2, 20.3, -4.7, -2.8, 3.4, 5.0),
}
ENV = {"Motherboard": box(0, 125, -45, 40, -T, 0), "Motherboard plug": box(44.7, 83.3, -3.35, 3.35, 0, 4.2), "Next motherboard's solder side": box(0, 125, -45, 40, GAP - STUB, GAP + T),
       "SCROD": box(-6, 92, 17.05, 40, 0.5, 12), "RHIC edge connector and module": box(-300, 6, -45, -13.95, -7, 8.5)}

if __name__ == "__main__":
    print("lead %.2f mm, lift open %.3f, over %.2f, beta seated %.2f" % (LEAD, LIFT_OPEN, OVER, BETA_S))
    for n, p in PARTS.items():
        s = p["s"]; bb = s.bounding_box()
        print(f"{n:42s} {p['g']:6s} {p['kind']:6s} vol {s.volume/1000:7.2f} cm3 solids {len(s.solids())} valid {s.is_valid}  x[{bb.min.X:.1f},{bb.max.X:.1f}] y[{bb.min.Y:.1f},{bb.max.Y:.1f}] z[{bb.min.Z:.1f},{bb.max.Z:.1f}]")
