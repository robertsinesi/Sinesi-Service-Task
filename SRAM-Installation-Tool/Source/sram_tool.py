"""
SRAM card installation tool - concept designs (build123d 0.13 / 0.14).

Tool frame (mm):
  X = depth into the crate, 0 at the motherboard (MB) front edge
  Y = up, 0 on the centre line of the 80-pin connector
  Z = out of the MB component side, 0 at the MB component surface
All parts are modelled CLOSED (card fully mated). "motion" says how a part moves when the jaws open.

Rail clamp, simplified after the 9 Dec 2026 meeting: no force limiter, no screws (so no screwdriver),
the card is held by a fixed hook at its far end and a spring latch at its near end, and the same tool pulls cards off.
10 Dec 2026: the barrel (standoff) and its card-side screw are gone too; the 6-32 hole in the card stays empty.
12 Dec 2026: fasteners added as a PROPOSAL (screws, nuts, threaded inserts), the frame made one piece (the foot rail tail
now slides into a slot), the latch guide made one piece, the deep-stop fingers lowered so they really meet the board edge,
front-jaw bolts moved to the centre line (three countersunk M4) to clear the carriage screws.
12 Dec 2026 (later): two versions kept side by side, chosen with the environment variable SRAM_VARIANT:
  plain   = version A, no force limiter (default)
  limiter = version B: since 13 Dec the limiter is in the grip. The lower grip with the finger loop is a separate part that turns about the lever pivot,
            guided by two pins in short arcs, and pushes the lever only through a spring (Century Spring 71153SCS, 20.5 N preload at 119.5 mm = 72 N on the card).
            Beyond that it gives 2.5 mm and lands on the fixed grip (at most about 84 N on the card). Pulling a card off goes through the pins, so it is solid.
            (Until 13 Dec: a button with the Century Spring 71275SCS in the carriage block, which reached 94 N, above that spring's suggested maximum.)
12 Dec evening (spec addendum): the card is the real KiCad layout (outline, J2 corrected, small parts), the frame end has a notch around J2, version B has the Century
Spring 71275SCS limiter (3.2 mm overtravel, lower moving grip, two jaw screws). Insert holes follow the CNC Kitchen table (M3 4.0, M4 5.6) with the minimum-wall check.
Older versions: sram_tool_v4_limiter_screwdriver.py and earlier.
13 Dec accuracy pass (spec_2026-12-12.md): every screw, nut and insert is real ISO / CNC Kitchen geometry (bd_warehouse), holes are cut to the
maker's data, pins are ISO 8734, fits follow the spec table; version B has no hard stop.
13 Dec (later), both versions: a grip return spring (Century Spring 71078SCS, between the grips at x = -103) that opens the clamp by itself, a thumb loop on top of the fixed grip,
a longer latch spring (Century Spring 70126SCS, 23.2 mm installed; the slide body is shorter), the latch rod moved to y 13.45, z 5.1 so that the slide ear has 1.25 mm walls.
"""
import json, math, os, sys
from build123d import Vector, Edge, Wire, Solid, Plane, Circle, Box, Cylinder, Cone, Polygon, Pos, Rot, Compound, Location, Axis, Align, RegularPolygon, extrude, export_step, export_stl, Color, GeomType
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from bd_warehouse.fastener import CounterSunkScrew, SocketHeadCapScrew, ButtonHeadScrew, HexNut, HeatSetNut, read_drill_sizes

VARIANT = os.environ.get("SRAM_VARIANT", "plain")          # "plain" = version A (no force limiter), "limiter" = version B
LIM = VARIANT == "limiter"
THREADS = os.environ.get("SRAM_THREADS", "1") == "1"       # 1: threaded fasteners in the model; 0: plain shanks (web pages, quick checks). The STEP always has threads.
OUT = sys.argv[1] if len(sys.argv) > 1 else ("out_limiter" if LIM else "out")
os.makedirs(OUT, exist_ok=True)

# ----------------------------------------------------------------- parameters
P = dict(
    stack=5.0,          # MB surface -> SRAM card underside when mated (5H plug + 5H receptacle). CHECK (6.0 if the MB plug is a 6H part)
    stroke=5.0,         # jaw opening: the receptacle clears the plug (4.25) and the far hook clears the tallest part on a mounted card
    pcb_t=1.6,
    pad_h=2.05,         # pusher pads stand this far below the front jaw (U2 is 1.75 mm tall: 0.3 mm clearance)
    gap=19.7,           # PCB-to-PCB to the next motherboard: Robbie's calipers (14 Dec: used from now on; the 20.32 mm VME pitch alone would give 18.7)
    stub=1.0,           # allowance for solder-side stubs on the neighbour's back (15 Dec: Robbie, 1 mm; was 1.5)
    bar_t=4.7625,       # 3/16 in flat bar, both jaws (14 Dec night: was 1/8 in; factor of safety 3 on annealed 304 with the 19.7 mm gap)
    fj_gap_t=4.7625,    # thickness of the front jaw between the boards: full 3/16 in bar since 15 Dec (stub allowance 1.0 mm); was milled to 4.15 with 1.5 mm
    bar_w=25.4,         # 1 in
    f_spec=72.0,        # 80 contacts x 0.9 N (TE FH+ family figure)
    tallest=1.75,       # tallest part on the top of a mounted card (U2); was 1.85 with the card-side screw head
)
S, L, T, PH = P["stack"], P["stroke"], P["pcb_t"], P["pad_h"]
YC = 1.6                                     # centre line of the tool body in Y: middle of the 31 mm window between the RHIC top (-13.95) and the SCROD (17.05)
YB0, YB1 = YC - P["bar_w"] / 2, YC + P["bar_w"] / 2
H2 = (33.78, -0.72)                          # 6-32 mounting hole in the card (left empty)
ZF0 = S + T + PH                             # underside of the front jaw (closed) = 8.5
ZF1 = ZF0 + P["bar_t"]                       # top of the front jaw where the carriage block clamps it
ZF1G = ZF0 + P["fj_gap_t"]                   # top of the front jaw between the boards (milled)
FJ_STEP_X = -3.5                             # the jaw is milled thinner from here to its tip: 1.0 mm in front of the board edge even in the deep position (+2.5)
ZB1 = -T - 4.5                               # top of the back bar (4.5 mm anvil pad on the MB back; leaves room for the latch stop tooth)
ZB0 = ZB1 - P["bar_t"]


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cylz(x, y, z0, z1, d):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def cylx(y, z, x0, x1, d):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(d / 2, x1 - x0)



def round_grip(sol, xmax, ys, r=3.0, name="", rmax=None):
    """Rounded handles (13 Dec night, for the hand): fillet the long edges (parallel to x) that lie on the outer side faces `ys` of a grip, left
    of `xmax`, and the edges across the grip's far end (x = -190).  One edge at a time, R3 where the kernel allows it, else R2, R1.5 (where an
    edge runs into an ear or a loop).  What each edge got is kept in ROUNDED for the log; an edge that takes no radius at all stops the build."""
    def on_y(e):
        return any(abs(e.start_point().Y - y) < 1e-3 and abs(e.end_point().Y - y) < 1e-3 for y in ys)
    def targets(so):
        a = [e for e in so.edges() if e.geom_type == GeomType.LINE and abs(e.tangent_at(0.5).X) > 0.999 and on_y(e)
             and max(e.start_point().X, e.end_point().X) <= xmax + 1e-6 and e.length > 8.0]
        b = [e for e in so.edges() if e.geom_type == GeomType.LINE and abs(e.tangent_at(0.5).Y) > 0.999 and abs(e.center().X + 190.0) < 1e-3]
        return a + b
    sig = [tuple(round(c, 3) for c in (e.center().X, e.center().Y, e.center().Z)) for e in targets(sol)]
    out = sol
    for sg in sig:
        hit = [e for e in out.edges() if e.geom_type == GeomType.LINE and tuple(round(c, 3) for c in (e.center().X, e.center().Y, e.center().Z)) == sg]
        if not hit:
            continue                                           # already rounded away by a neighbour's fillet
        r0 = min(r, rmax(sg)) if rmax else r
        for rr in [v for v in (r, 2.0, 1.5, 1.0, 0.6) if v <= r0]:
            try:
                out = out.fillet(rr, hit[:1]); ROUNDED.append((name, sg, rr)); break
            except Exception:
                pass
        else:
            ROUNDED.append((name, sg, 0.0))                     # left sharp: listed in the log (FILLETS line)
    return out


ROUNDED = []

def cyly(x, z, y0, y1, d):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(d / 2, y1 - y0)


def hexz(x, y, z0, z1, af, hole=0.0, rot=0.0):
    """Hex nut standing on z: af = across flats (rot = 30 turns the flats to face +-x)."""
    h = Pos(x, y, z0) * Rot(0, 0, rot) * extrude(RegularPolygon(af / math.sqrt(3), 6), z1 - z0)
    return h - cylz(x, y, z0 - 0.1, z1 + 0.1, hole) if hole else h


def tubez(x, y, z0, z1, od, idia):
    return cylz(x, y, z0, z1, od) - cylz(x, y, z0 - 0.1, z1 + 0.1, idia)


def tubex(y, z, x0, x1, od, idia):
    return cylx(y, z, x0, x1, od) - cylx(y, z, x0 - 0.1, x1 + 0.1, idia)


def helix_spring(od, wire, n_total, grind, length, simple=False):
    """Compression spring, closed and ground ends, axis z, from z = 0 to z = length (right hand).  n_total = total coils, n_total - 2 active (one closed end coil each side);
    the end coils have pitch = wire (flat, touching the next coil), the active coils share the rest of the length evenly, with a smooth change of pitch over half a turn.
    The wire centre line starts `grind` below z = 0 and ends `grind` above `length`; the ends are cut flat at z = 0 and z = length (ground).
    solid length (all coils touching) = n_total * wire - 2 * grind.  simple = True: a plain tube of the outer and inner diameter (web pages, quick checks)."""
    if simple:
        return tubez(0, 0, 0, length, od, od - 2 * wire)
    key = ("helix", od, wire, n_total, grind, round(length, 4))
    if key in _FC:
        return _FC[key]
    n = n_total - 2
    p = (length + 2 * grind - 2 * wire) / n
    assert p >= wire - 1e-9, f"spring shorter than solid: {length} < {n_total * wire - 2 * grind}"
    R = (od - wire) / 2

    def sm(x):
        x = min(max(x, 0.0), 1.0)
        return x * x * (3 - 2 * x)
    def pitch(th):
        t = th / (2 * math.pi)
        return wire + (p - wire) * sm((t - 0.75) / 0.5) - (p - wire) * sm((t - (n_total - 1.25)) / 0.5)
    N = int(n_total * 20)
    ths = [2 * math.pi * n_total * i / N for i in range(N + 1)]
    zs = [-grind]
    for i in range(1, N + 1):
        zs.append(zs[-1] + (ths[i] - ths[i - 1]) / (2 * math.pi) * pitch((ths[i] + ths[i - 1]) / 2))
    top = length + grind                                           # trapezoid rule leaves a few microns: scale the rise to land on `top`
    zs = [-grind + (z + grind) * (top + grind) / (zs[-1] + grind) for z in zs]
    pts = [Vector(R * math.cos(t), R * math.sin(t), z) for t, z in zip(ths, zs)]
    path = Edge.make_spline(pts)
    prof = (Plane(origin=pts[0], z_dir=path.tangent_at(0)) * Circle(wire / 2)).face()
    coil = Solid.sweep(prof, Wire([path]), is_frenet=True)
    ground = coil & (Pos(0, 0, length / 2) * Box(od + 2, od + 2, length))
    _FC[key] = ground
    return ground


def spring_mesh(od, wire, n_total, grind, length, ring=12, per_turn=28):
    """Web-page mesh of the same spring as helix_spring (same centre line: closed ends, smooth pitch change, ground flat at z = 0 and z = length):
    a tube of the wire's real diameter along the helix. Returns vertices (local, axis z), triangles, and for every vertex the height of the wire's
    centre line at that point (u), which lets the pages compress the coil along its axis without squashing the wire."""
    n = n_total - 2
    p = (length + 2 * grind - 2 * wire) / n
    R = (od - wire) / 2
    def sm(x):
        x = min(max(x, 0.0), 1.0)
        return x * x * (3 - 2 * x)
    def pitch(th):
        t = th / (2 * math.pi)
        return wire + (p - wire) * sm((t - 0.75) / 0.5) - (p - wire) * sm((t - (n_total - 1.25)) / 0.5)
    N = int(n_total * per_turn)
    ths = [2 * math.pi * n_total * i / N for i in range(N + 1)]
    zs = [-grind]
    for i in range(1, N + 1):
        zs.append(zs[-1] + (ths[i] - ths[i - 1]) / (2 * math.pi) * pitch((ths[i] + ths[i - 1]) / 2))
    top = length + grind
    zs = [-grind + (z + grind) * (top + grind) / (zs[-1] + grind) for z in zs]
    V, U, T = [], [], []
    r = wire / 2
    for th, z in zip(ths, zs):
        c = (R * math.cos(th), R * math.sin(th), z)
        nrm = (math.cos(th), math.sin(th), 0.0)                     # wire cross-section: in the plane of the radius and the axis (pitch angle < 6 deg)
        for k in range(ring):
            a = 2 * math.pi * k / ring
            x, y = c[0] + r * math.cos(a) * nrm[0], c[1] + r * math.cos(a) * nrm[1]
            zz = min(max(c[2] + r * math.sin(a), 0.0), length)       # ground ends: flat at 0 and length
            V.append((x, y, zz)); U.append(min(max(z, 0.0), length))
    for i in range(N):
        for k in range(ring):
            a0, a1 = i * ring + k, i * ring + (k + 1) % ring
            b0, b1 = a0 + ring, a1 + ring
            T += [(a0, b0, a1), (a1, b0, b1)]
    for base, flip in ((0, True), (N * ring, False)):                 # close the wire's two ends
        ci = len(V); V.append(tuple(sum(V[base + k][j] for k in range(ring)) / ring for j in range(3))); U.append(U[base])
        for k in range(ring):
            t = (ci, base + (k + 1) % ring, base + k)
            T.append(t if flip else (t[0], t[2], t[1]))
    return V, T, U


def conez(x, y, z0, r0, r1, h):
    """Cone with radius r0 at z0 and r1 at z0 + h (countersinks and flat screw heads)."""
    return Pos(x, y, z0 + h / 2) * Cone(r0, r1, h)


# ----------------------------------------------------------------- real fasteners (bd_warehouse): ISO 10642 / 4762 / 7380-1 / 4032 / 4035, CNC Kitchen heat-set inserts
_PITCH = {3: 0.5, 4: 0.7}
_FC = {}
_DRILL = read_drill_sizes()


def fast(kind, d, length=None, simple=None):
    """One bd_warehouse fastener, origin at the head top / nut bottom / insert base, built along +-z (screws hang down from the head).
    kind: csk (ISO 10642), cap (ISO 4762), btn (ISO 7380-1), nut (ISO 4032), thin (ISO 4035), ins (CNC Kitchen insert, length = its length)."""
    simple = (not THREADS) if simple is None else simple
    key = (kind, d, length, simple)
    if key not in _FC:
        sz = f"M{d}-{_PITCH[d]}"
        for extra in (0.0, 1e-3, 2e-3, 3e-3):           # bd_warehouse's thread sweep fails when the thread has a whole number of turns: nudge the length by a micron
            try:
                _FC[key] = _fast(kind, sz, None if length is None else length + extra * (not simple) * (kind != "ins"), simple, length)
                return _FC[key]
            except Exception as ex:
                err = ex
        raise err
    return _FC[key]


def _fast(kind, sz, length, simple, nominal):
    if True:
        if kind == "csk":
            o = CounterSunkScrew(size=sz, length=length, fastener_type="iso10642", simple=simple)
        elif kind == "cap":
            o = SocketHeadCapScrew(size=sz, length=length, fastener_type="iso4762", simple=simple)
        elif kind == "btn":
            o = ButtonHeadScrew(size=sz, length=length, fastener_type="iso7380_1", simple=simple)
        elif kind == "nut":
            o = HexNut(size=sz, fastener_type="iso4032", simple=simple)
        elif kind == "thin":
            o = HexNut(size=sz, fastener_type="iso4035", simple=simple)
        else:
            o = HeatSetNut(size=f"{sz}-{nominal:g}", fastener_type="CNCKitchen", simple=simple)
            if simple:                                   # plain insert: a tube over the knurl's full diameter (the knurling and the thread are only in the threaded model)
                nd = o.nut_data
                o = Cylinder(nd["s"] / 2, nd["m"], align=(Align.CENTER, Align.CENTER, Align.MIN)) - Cylinder(o.thread_diameter / 2 - 0.05, nd["m"] + 1, align=(Align.CENTER, Align.CENTER, Align.CENTER)).moved(Location((0, 0, nd["m"] / 2)))
                o.nut_data = nd
        return o


_AX = {"+z": Rot(0, 0, 0), "-z": Rot(180, 0, 0), "+x": Rot(0, 90, 0), "-x": Rot(0, -90, 0), "+y": Rot(-90, 0, 0), "-y": Rot(90, 0, 0)}


def put(obj, x, y, z, axis="+z", twist=0.0):
    """Place a fastener: its local +z points along `axis`; twist turns it about its own axis first (hex nuts: 0 = corners on local x, 30 = flats on local x)."""
    return Pos(x, y, z) * _AX[axis] * Rot(0, 0, twist) * obj


def many(objs):
    return Compound(children=list(objs))


INS_HOLE_D = {3: 4.0, 4: 5.6}          # CNC Kitchen data table: receiving hole D3 for every M3 insert (4.0) and every M4 insert (5.6); insert OD D1 = 4.6 / 6.3
INS_WALL_MIN = {3: 1.6, 4: 2.1}        # CNC Kitchen minimum wall W around the hole


def ins_hole(d, length):
    """(hole diameter, hole depth) for a CNC Kitchen insert: diameter from the maker's table (M3 4.0, M4 5.6), depth = insert length + 1 mm."""
    nd = fast("ins", d, length, simple=True).nut_data
    return INS_HOLE_D[d], nd["m"] + 1.0


def csk_cut(x, y, zface, up, recess=0.1):
    """ISO 10642 countersink + ISO 273 medium clearance hole axis: cone cutter for a flat head that is 0.1 mm below the surface zface
    (head dk = 8.0 for M4, 90 degrees), plus a bit of overshoot. up = +1: the screw comes in from below the face (hole goes up from zface)."""
    r_top = 4.0 + recess + 0.1                      # cone radius at the face: the head (dk 8.0, 90 degrees) sunk `recess` has 4.0 + recess there, 0.1 mm radial clearance
    r_clr = 2.25                                    # 4.5 mm clearance hole
    hgt = r_top - r_clr                             # 45 degree cone down to the clearance diameter
    zc = zface - 0.05 * up
    cone = Pos(x, y, zc + up * (hgt + 0.05) / 2) * (Rot(0, 0, 0) if up > 0 else Rot(180, 0, 0)) * Cone(r_top + 0.05, r_clr, hgt + 0.05)
    return cone


# an fpart is a fastener part that can be rebuilt with threads for the STEP even when the model runs with plain shanks

PARTS = []   # dicts: name, solid, color, group, kind, motion, note (fasteners also: chk = plain-shank copy for the interference checks, build = function(simple) -> solid)


def add(name, solid, color, group, kind="ref", motion=None, note="", opacity=1.0):
    PARTS.append(dict(name=name, solid=solid, color=color, group=group, kind=kind, motion=motion, note=note, opacity=opacity, chk=solid, build=None))
    return solid


def addf(name, build, color, group, kind="buy", motion=None, note=""):
    """Fastener part: build(simple) returns the solid. The model uses THREADS; the checks and the web data use plain shanks; the STEP uses threads."""
    p = dict(name=name, solid=build(not THREADS), color=color, group=group, kind=kind, motion=motion, note=note, opacity=1.0, build=build, fastener=True)
    p["chk"] = build(True)
    PARTS.append(p)
    return p["solid"]


def add_spring(name, build, color, group, kind="buy", motion=None, note="", web_spec=None):
    """Helical spring part: build(simple) returns the solid. The model, the interference checks and the STEP use the helix (THREADS = 1);
    with SRAM_THREADS = 0 (quick runs, make_scene.py, bom.py, asm_check.py) and always in the web pages (viewer_data.json, key 'web') it is a plain tube."""
    p = dict(name=name, solid=build(not THREADS), color=color, group=group, kind=kind, motion=motion, note=note, opacity=1.0, build=build)
    p["chk"] = p["solid"]
    p["web"] = build(True)
    p["web_spec"] = web_spec          # (od, wire, n_total, grind, length, Location, fixed end "top"/"bot"): real coil in the web pages
    PARTS.append(p)
    return p["solid"]


def motion_of(p, design):
    m = p["motion"]
    return m


LIFT = dict(type="translate", vec=[0, 0, L])

# ----------------------------------------------------------------- crate surroundings (shared)
add("Motherboard", box(0, 125, -45, 40, -T, 0), "#2f6b45", "env")
add("MB 80-pin plug", box(46, 82, -1.8, 1.8, 0, 4.2), "#e8e2cf", "env")
add(f"Next motherboard ({P['gap']:g} mm away)", box(0, 125, -45, 40, P["gap"], P["gap"] + T), "#2f6b45", "env", opacity=0.22)
add("SCROD (envelope)", box(-6, 92, 17.05, 40, 0.5, 12), "#3a6ea5", "env", opacity=0.25)
add("RHIC connector zone (envelope)", box(-40, 6, -45, -13.95, -5, 8), "#8a8f98", "env", opacity=0.25)

# ----------------------------------------------------------------- SRAM card (moves with the front jaw)
# Outline of the real card (KiCad Edge.Cuts, tool frame): R1.0 outer corners, R2.0 fillet where the tab meets the body.
CARD_OUTLINE = [(-5.9, -2.716), (-5.9, -11.9), (-5.881, -12.095), (-5.824, -12.283), (-5.731, -12.456), (-5.607, -12.607), (-5.456, -12.731), (-5.283, -12.824), (-5.095, -12.881), (-4.9, -12.9), (84.1, -12.9), (84.295, -12.881), (84.483, -12.824), (84.656, -12.731), (84.807, -12.607), (84.931, -12.456), (85.024, -12.283), (85.081, -12.095), (85.1, -11.9), (85.1, 11.184), (85.081, 11.379), (85.024, 11.566), (84.931, 11.739), (84.807, 11.891), (84.656, 12.015), (84.483, 12.108), (84.295, 12.165), (84.1, 12.184), (13.7, 12.184), (13.505, 12.165), (13.317, 12.108), (13.144, 12.015), (12.993, 11.891), (12.869, 11.739), (12.776, 11.566), (12.719, 11.379), (12.7, 11.184), (12.7, 0.284), (12.662, -0.106), (12.548, -0.482), (12.363, -0.827), (12.114, -1.13), (11.811, -1.379), (11.465, -1.564), (11.09, -1.678), (10.7, -1.716), (-4.9, -1.716), (-5.095, -1.735), (-5.283, -1.792), (-5.456, -1.885), (-5.607, -2.009), (-5.731, -2.161), (-5.824, -2.334), (-5.881, -2.521), (-5.9, -2.716)]
pcb = Pos(0, 0, S) * extrude(Polygon(*CARD_OUTLINE, align=None), T)
add("SRAM card PCB", pcb, "#5b3b8c", "card", motion=LIFT,
    note="Real outline from the KiCad file (R1.0 outer corners, R2.0 inner fillet at the tab), 1.6 mm. CONDITION: J3 (2x6 Pmod header) and the test points TP1, TP2, TP3, TP11 "
         "(and TP9/TP10 of the resistor variant) are NOT fitted on cards installed with this tool, so they are not modelled; the tool is only valid for cards without them.")
add("U1 SRAM (1.2 mm tall)", box(61.5, 73.7, -10.6, 9.6, S + T, S + T + 1.2), "#22252b", "card", motion=LIFT)
add("U2 regulator (1.75 mm tall)", box(16.5, 22.5, -9.75, -4.8, S + T, S + T + 1.75), "#22252b", "card", motion=LIFT)
add("J1 80-pin receptacle", box(45.1, 82.9, -3.0, 3.0, S - 4.25, S), "#e8e2cf", "card", motion=LIFT)
J2_BOX = (-12.83, 0.10, -12.31, -2.30, 6.35)                     # Molex 22-05-3041 as built (card3d, from its pads + datasheet; 13 Dec): housing 6.35 under the card, overhangs the tab end (x = -5.9) by 6.9 mm
add("J2 Molex (under the tab)", box(J2_BOX[0], J2_BOX[1], J2_BOX[2], J2_BOX[3], S - J2_BOX[4], S) + box(-0.75, 0.10, -11.65, -2.95, S + T, S + T + 1.0), "#f4f1e6", "card", motion=LIFT,
    note="Molex 22-05-3041 (KK 254, right angle) on the underside: housing x -12.83..-2.3, 6.35 mm deep, overhanging the tab end; pin tails trimmed to 1.0 mm above the card top.")
add("C3/C4 (under the card)", box(16.2, 20.3, -4.7, -2.8, S - 1.6, S) + box(22.6, 24.6, -9.8, -5.4, S - 1.6, S), "#8a6a4a", "card", motion=LIFT)
# small parts of the three card variants (plain, resistor, INA226) as one union, courtyard rectangles, real heights (card_check/card_parts.json)
SMALL_TOP = (("D1", 13.33, 15.55, 0.09, 1.02, 0.5), ("R1", 46.05, 49.35, 10.28, 11.74, 0.45), ("R2", 51.45, 54.75, 10.28, 11.74, 0.45),
             ("R4", 19.41, 22.71, -0.16, 1.30, 0.45), ("R3 (INA226)", 8.11, 11.81, -9.52, -7.62, 0.45), ("R3 (resistor)", 8.61, 10.51, -8.64, -4.94, 0.45),
             ("R5", 41.61, 44.91, -8.85, -7.39, 0.45), ("R6", 41.61, 44.91, -6.84, -5.38, 0.45), ("C5", 35.31, 38.61, -6.20, -4.74, 0.8),
             ("U3", 33.98, 41.54, -9.77, -6.27, 1.0))
SMALL_BOT = (("C1", 65.95, 69.25, -11.53, -10.07, 0.8), ("C2", 65.95, 69.25, 9.22, 10.68, 0.8))
_sm = None
for _n, x0, x1, y0, y1, h in SMALL_TOP:
    _b = box(x0, x1, y0, y1, S + T, S + T + h)
    _sm = _b if _sm is None else _sm + _b
for _n, x0, x1, y0, y1, h in SMALL_BOT:
    _sm = _sm + box(x0, x1, y0, y1, S - h, S)
add("Small parts on the card (D1, R1-R6, C1, C2, C5, U3)", _sm, "#8a6a4a", "card", motion=LIFT,
    note="Union of the small parts of the plain, resistor and INA226 card variants (courtyard rectangles): top D1, R1, R2, R4, R3 (both positions), R5, R6, C5 (0.8), U3 (1.0); underside C1, C2 (0.8).")


# =================================================================== the tool (group "d2")
G = "d2"
STEEL, ESD, FRAME, LEVER, LATCH = "#b8bec7", "#30343b", "#d9822b", "#e0b04a", "#d94f4f"
DEEP = 2.5            # how much further in the tool can go once the latch is pulled (frees the far hook)
LATCH_T = 5.0         # latch travel
HOOK_Z = 3.75         # lowest point of the far hook and of the latch tongue (jaws closed)
LEDGE_TOP = S - 0.3   # hook and tongue sit 0.3 mm under the card

GD = 6.2 if LIM else 0.0                                           # version B: the moving grip's floor and the finger loop sit this much lower than in A (room for the lever bar and the limiter spring above the floor)
ARM_TOP = 66.0                                                     # top of the load arm (the channel in the frame is 0.8 higher)
LOOP_Z0 = 11.5 if LIM else 14.0                                    # underside of the finger loop: version B keeps it 0.3 mm above the latch knob (top at 11.2) so that the knob can be slid in under it
PIV = (-61.0, 58.5)                                                # lever pivot (x, z)
LEV_ANGLE = -math.degrees(L / 34.0)                                # lever turn (deg, about +y) for the jaw stroke s = 1 (the grips go down)
YB_C = YC
# 13 Dec (night), both versions: the handles (lever, pivot ears, fixed grip, moving grip, return spring) sit 6 mm towards the free (SCROD) side of
# the tool's centre line. In the crate model the RHIC modules below reach y = -8.9 along the whole handle region; the old full-width handles
# (y down to -11.1) overlapped them by 2.2 mm. Shifted, the handles stay above y = -8.4 (version B's hinge plate too: its grip hangs on the pivot pin
# with a plate outside each frame ear). The link then sits 6 mm off the jaw's centre: 0.5 N m of roll on the MGN9H at 84 N (rated 17.9 N m).
H_SHIFT = 6.0
YH = YC + H_SHIFT                                                  # centre line of the lever and grips
YHB0, YHB1 = YH - P["bar_w"] / 2, YH + P["bar_w"] / 2              # their 25.4 mm width


def rot_lever(pt, s):
    """(x, z) of a point of the lever when the lever has turned to stroke fraction s (s = 0 seated, 1 open, B overtravel s < 0)."""
    a = math.radians(LEV_ANGLE * s)
    rx, rz = pt[0] - PIV[0], pt[1] - PIV[1]
    return (PIV[0] + rx * math.cos(a) + rz * math.sin(a), PIV[1] - rx * math.sin(a) + rz * math.cos(a))


# ---- 13 Dec: grip return spring (both versions) -------------------------------------------------------------
# Century Spring 71078SCS, 302/304 stainless, closed and ground: OD 9.14, ID 7.52, wire 0.81, free 38.1, rate 0.81 N/mm, solid 8.13, max load 15.12 N, max deflection 18.8 mm.
# It stands between the two grips at x = RS_X (arm 42 mm from the pivot): lower end in a pocket of the lever's moving grip, upper end against a printed cap that is pushed
# down from the top through a hole in the fixed grip and held by a 4 mm cross dowel pin (the hole is the way the spring goes in once the lever is in place).
RS_X = -88.0 if LIM else -103.0                                    # version B (13 Dec, grip limiter): on the lever's drop behind the tower, because the lever bar and the grip limiter take the space at x = -103
# 14 Dec (night), for cost: Acxess Spring PC030-375-8500-SST (302 stainless): OD 9.53, wire 0.76, free 36.6, 6.5 active coils, 0.66 N/mm, max 16.3 N (about $2.50; was Century 71078SCS, $11.46)
RS_OD, RS_WIRE, RS_FREE, RS_RATE, RS_SOLID, RS_FMAX, RS_DMAX = 9.53, 0.76, 36.6, 0.66, 6.46, 16.3, 24.7
RS_NT = 8.5                                                        # total coils: 6.5 active + 2 closed ends
RS_ID = RS_OD - 2 * RS_WIRE
RS_ARM = abs(RS_X - PIV[0])                                        # 42 mm
RS_HAND_X = -150.0                                                 # centre of the grips
RS_F_HAND_OPEN = 1.8 if LIM else 3.0                               # force on the hand at the grip centre, fully open. B: 1.8, because B's spring sits on a 27 mm arm (more spring force for the same hand force) and must stay <= 80 % of its max load seated
RS_TOP = 59.5 if LIM else 57.0                                     # top face of the lever where the pocket opens (B: top of the lever over the tower; A: top of the moving grip)
RS_F_OPEN = RS_F_HAND_OPEN * abs(RS_HAND_X - PIV[0]) / RS_ARM      # spring force when the clamp is fully open
RS_L_OPEN = RS_FREE - RS_F_OPEN / RS_RATE                          # its length then
RS_ZCAP = 69.2                                                     # underside of the cap (spring top end), both versions
RS_ZPIN = 72.6                                                     # axis of the cross pin (y direction)
RS_HOLE_D, RS_STEM_D, RS_GUIDE_D, RS_GUIDE_L = 10.2, 9.6, 5.6, 6.0   # hole in the fixed grip, cap stem, guide pin inside the spring (ID 7.52; 13 Dec: 6.0 x 10 -> 5.6 x 6 so the leaning spring cannot bind on it), its length
RS_POCKET_W = RS_OD + 0.6                                          # pocket width across the grip (0.3 per side)


def _rs_len(zf, s):
    bx, bz = rot_lever((RS_X, zf), s)
    return math.hypot(bx - RS_X, RS_ZCAP - bz)


_lo, _hi = 30.0, 60.0                                              # floor height in the lever frame so that the open length is RS_L_OPEN
for _ in range(60):
    _m = (_lo + _hi) / 2
    if _rs_len(_m, 1.0) > RS_L_OPEN:
        _lo = _m
    else:
        _hi = _m
RS_ZF = round((_lo + _hi) / 2, 1)                                  # pocket floor z in the lever frame (seated pose)
RS_L0 = RS_ZCAP - RS_ZF                                            # spring length at the seated pose


def rs_geometry(s):
    """Spring at stroke s. Bottom end centre B on the pocket floor (turns with the lever), top end centre T on the cap (fixed). The ends are flat, so the rim of each end touches
    its plate at one edge when the axis is tilted: the modelled coil is shortened by e = R sin(tilt) at each end. Returns dict(B, T, L true length, u axis bottom->top, e_bot, e_top, tilt)."""
    bx, bz = rot_lever((RS_X, RS_ZF), s)
    ln = math.hypot(bx - RS_X, RS_ZCAP - bz)
    ux, uz = (RS_X - bx) / ln, (RS_ZCAP - bz) / ln
    a = math.radians(LEV_ANGLE * s)
    n_floor = (math.sin(a), math.cos(a))                           # normal of the pocket floor in the tool frame
    t_bot = math.acos(max(-1.0, min(1.0, ux * n_floor[0] + uz * n_floor[1])))
    t_top = math.acos(max(-1.0, min(1.0, uz)))
    R = RS_OD / 2
    return dict(B=(bx, bz), T=(RS_X, RS_ZCAP), L=ln, u=(ux, uz), e_bot=R * math.sin(t_bot), e_top=R * math.sin(t_top), tilt=math.degrees(t_top), tilt_bot=math.degrees(t_bot))


THUMB_X0, THUMB_X1 = -178.0, -114.0                                # thumb loop on the fixed grip: same x range as the finger loop
THUMB_IN = (-171.0, -121.0)                                        # opening 50 mm long (x) ...
THUMB_Z0 = 76.0                                                    # top of the fixed grip
THUMB_H = 22.0                                                     # ... 22 mm high, walls 7 mm (top wall 98..105)
THUMB_R = 3.0                                                      # inner corners

# ---- fixed side: back jaw, anvil, frame, foot rail --------------------------------------------------------
GLUE = 0.1            # glue gap of bonded parts (pads, anvil, latch guide)
HEAD_IN = 0.1         # flat heads sit this far below the surface
back_bar = box(-70, 86.5, YB0, YB1, ZB0, ZB1)
anvil = box(43, 86.3, -7, 14.0, ZB1 + GLUE, -T) + box(4, 14, 0, 11, ZB1 + GLUE, -T)
add("Anvil pad, ESD plastic", anvil, ESD, G, "print", None,
    "On the back of the board, right behind the connector: takes the push when a card goes on. Glued to the back jaw (0.1 mm glue gap).")

FOOT_T = 1.5875                                                 # 16 gauge stainless sheet = 1/16 in (0.0625 in, 1.59 mm): the stock sold in the US (was 1.5)
BX = -12.5                                                      # the frame ends here, clear of the card's power connector even at the deep stop
WEB_Y = -9.1                                                    # the frame's side web is on the RHIC side of this line; the foot rail tail on the other
LEG_TOP = ZF0 - 1.05                                            # top of the foot rail's upright leg: 1.05 mm under the front jaw
# 13 Dec (night): the upright leg now runs back over the bridge and the clamped tail to x = -24.75, past the front clamp screw (x = -23.5).
# Before, it started at x = 10.5 and the 4.3 mm wide flat bridge past the board edge carried the whole pull-off moment (section modulus 1.6 mm3:
# it yields at about 5 N of pull-off). The leg's start is 1.0 mm in front of the latch slide's ear, which now ends 1.25 mm past the rod's tip
# on the leg's side (x = -27 + 1.25); the ear's inner half still runs forward to the slide body. Checked in latch_slide below.
FOOT_LEG_X0 = -33.0 + 6.0 + 1.25 + 1.0                         # = EAR_X0 + ROD_L_IN + EAR_WALL + 1.0 (asserted after those are defined)
# M4 flat-head (ISO 10642) clamp screws: x, y, length. The screw at x = -36 (was -40) lets its nut clear the rail carriage (nut flats face +-x).
CLAMP = ((-62, -4.0, 30), (-36, -4.0, 18), (-23.5, -4.0, 18))   # 14 Dec night: 3/16 in back jaw -> 25/16 became 30/18 (nut slot clear of the rail insert, 1.15 mm of thread past the nuts)   # 13 Dec: front screw -18 -> -23.5, its nut clear of the real J2 housing in the deep position
GSTOP = (-183.0, YH)                                            # version A hard stop (13 Dec): set screw in the fixed grip near its end, the moving grip lands on its tip (was a stop screw under the jaw, which J2 now needs the room for)
RAIL_Z0, RAIL_Z1 = 2.3, 52.3                                    # the 50 mm rail stands 0.5 mm above the foot rail sheet
RAILZ = (RAIL_Z0 + 5.0, RAIL_Z1 - 5.0)                          # rail screws: the two end holes of the 50 mm rail
# 15 Dec: the upright wall moved out of the jaw's width into the free strip on the SCROD side (y 14.3 to the SCROD at 17.1: nothing of the tool
# or the crate there; Robbie: the motherboard is bare between the SRAM connector and the SCROD) and goes up to 0.9 mm under the next board's
# stubs. Before, the leg stood inside the jaw's width and had to stay 1.05 mm under the front jaw (7.45 high): factor 0.37 at the pull-off.
# A 17.5 mm wall has about 14x the moment of inertia. Still one 90 degree bend in 1/16 in sheet (Robbie, 15 Dec).
WALL_Y0 = YB1 + 0.5                                             # inner face of the wall: 0.5 mm beside the front jaw's SCROD-side edge
WALL_Y1 = WALL_Y0 + FOOT_T                                      # outer face: 0.71 mm short of the SCROD (17.1)
WALL_TOP = P["gap"] - P["stub"] - 0.9                           # 17.8: 0.9 mm under the next board's solder stubs
WALL_LOW_X = -17.5                                              # behind this the wall stays under the carriage block (block bottom 13.27 with the jaw closed, x <= -21.5 at y > 14.3); its R3 inside corner reaches x = -20.5
WALL_STEP_R = 3.0
WALL_LOW_TOP = ZF1 - 0.47                                       # 12.8
# 15 Dec (second step): with the wall held only through the flat tail (hold-down screws at y = 8), the wall's moment had to cross 7 mm of flat sheet
# sideways and the sheet bent there (finite elements: 490 MPa at the frame edge). So the wall now holds itself: in front of the frame, where there is
# no board yet (x -24.75 to -5.5), it reaches down past the board plane as a tab bolted to the SCROD-side edge of the steel back jaw (two M3
# button-head screws in tapped holes, an M3 washer as a 0.5 mm spacer). The tail and the bridge are gone (the frame's slot is filled in), and the
# flat flange is bent off the wall only where the board is pressed (x 43.5 on, the connector is at 45.1-82.9): the bend relief then sits where the
# moment is small (a relief next to the tab, at x = -4, had 214 MPa at its end).
TAB_X0, TAB_X1 = -36.5, -8.5                                    # rear end and front edge of the tab (below the board plane; the wall itself starts at x = -24.75)
TAB_R = 5.0                                                     # inside corner of its front edge with the wall's lower edge: R5 (reaches x = -3.5: 1 mm in front of the board in the deep position)
TAB_Z0 = ZB0 - 1.3                                              # tab bottom: 1.3 mm under the back jaw, room for the screw heads (dk 5.7)
TAB_SCREWS = ((-33.0, (ZB0 + ZB1) / 2), (-15.0, (ZB0 + ZB1) / 2))   # x, z: the washers (7 mm) end at the tab's ends; 24.5 mm apart (the farther apart, the smaller the screw forces)
FLANGE_X0 = 44.0                                                # the flat flange (on the board, beside the connector) and the bend run from here to the far end
FLANGE_REL = 2.5                                                # bend relief at the flange's start: 2.5 mm slot, its end round (R1.25)
_wall = (box(FOOT_LEG_X0, 84.5, WALL_Y0, WALL_Y1, 0.3, WALL_LOW_TOP) + box(WALL_LOW_X, 84.5, WALL_Y0, WALL_Y1, WALL_LOW_TOP - 0.01, WALL_TOP))
_ws = [e for e in _wall.edges() if abs(e.tangent_at(0.5).Y) > 0.999 and abs(e.center().X - WALL_LOW_X) < 1e-3]
_wall = _wall.fillet(WALL_STEP_R, [e for e in _ws if abs(e.center().Z - WALL_LOW_TOP) < 0.02])          # inside corner of the step: R3
_wt = [e for e in _wall.edges() if abs(e.tangent_at(0.5).Y) > 0.999 and abs(e.center().Z - WALL_TOP) < 1e-3 and e.center().X < 0]
_wall = _wall.fillet(2.0, _wt)                                   # outer corner at the step's top: R2
_wt = [e for e in _wall.edges() if abs(e.tangent_at(0.5).Y) > 0.999 and abs(e.center().X - 84.5) < 1e-3 and abs(e.center().Z - WALL_TOP) < 1e-3]
_wall = _wall.fillet(2.0, _wt)                                   # far top corner: R2 (nothing sharp to catch on the boards)
_wt = [e for e in _wall.edges() if abs(e.tangent_at(0.5).Y) > 0.999 and abs(e.center().X - FOOT_LEG_X0) < 1e-3 and abs(e.center().Z - WALL_LOW_TOP) < 1e-3]
_wall = _wall.fillet(1.5, _wt)
# 15 Dec (third step): square corners where the tab meets the wall's lower edges concentrated the bending (126 MPa with R5). The tab's front edge
# is now a long slope, from 2 mm in front of the board's edge (deep position: 2.0 mm clear) down to the tab's bottom (an obtuse corner), and
# the wall's rear edge meets the tab with an R3 round.
from build123d import Polyline as _PL, make_face as _MF, extrude as _EX
TAB_TOP_X = -5.5                                                # top of the front slope (on the wall's lower edge)
TAB_BOT_X = -14.0                                               # bottom of the front slope
_tpts = [(TAB_X0, TAB_Z0), (TAB_BOT_X, TAB_Z0), (TAB_TOP_X, 0.3), (FOOT_LEG_X0, 0.3), (FOOT_LEG_X0 - 3.0, 0.3), (TAB_X0, 0.3)]
_tab = _EX(Plane.XZ * _MF(_PL(*[(px, pz) for px, pz in [(TAB_X0, TAB_Z0), (TAB_BOT_X, TAB_Z0), (TAB_TOP_X, 0.3), (TAB_X0, 0.3)]], close=True)), amount=FOOT_T)
_tab = Pos(0, WALL_Y1, 0) * _tab                                # Plane.XZ extrudes toward -y: put it between WALL_Y0 and WALL_Y1
_tbb = _tab.bounding_box(); assert abs(_tbb.min.Y - WALL_Y0) < 1e-6 and abs(_tbb.max.Y - WALL_Y1) < 1e-6, (_tbb.min.Y, _tbb.max.Y)
foot = _wall + _tab
_tf = [e for e in foot.edges() if abs(e.tangent_at(0.5).Y) > 0.999 and abs(e.center().Z - TAB_Z0) < 1e-3]
foot = foot.fillet(1.5, _tf)                                    # the tab's bottom corners R1.5
_tf = [e for e in foot.edges() if abs(e.tangent_at(0.5).Y) > 0.999 and abs(e.center().X - TAB_TOP_X) < 1e-3 and abs(e.center().Z - 0.3) < 2e-3]
assert len(_tf) == 1, len(_tf)
foot = foot.fillet(3.0, _tf)                                    # top of the front slope: R3 (an obtuse corner; the round stays 1.0 mm in front of the board in the deep position)
_tf = [e for e in foot.edges() if abs(e.tangent_at(0.5).Y) > 0.999 and abs(e.center().X - FOOT_LEG_X0) < 1e-3 and abs(e.center().Z - 0.3) < 2e-3]
assert len(_tf) == 1, len(_tf)
foot = foot.fillet(3.0, _tf)                                    # where the wall's rear edge comes down onto the tab: R3 (at x = -26, where the latch slide's ear starts, the round is 0.86 mm high: 2.1 mm under the ear)
TAB_R = 3.0
# flange and bend (a brake or a vise: inside radius 1 t, outside 2 t)
BEND_RI = FOOT_T
_ro, _ri = BEND_RI + FOOT_T, BEND_RI
foot += box(FLANGE_X0, 84.5, 4.0, WALL_Y0 + 0.01, 0.3, 0.3 + FOOT_T)            # flange lying on the board, under the card, beside the connector
foot -= box(FLANGE_X0, 84.5, WALL_Y1 - _ro, WALL_Y1 + 0.1, 0.3 - 0.1, 0.3 + _ro) - cylx(WALL_Y1 - _ro, 0.3 + _ro, FLANGE_X0 - 0.1, 84.6, 2 * _ro)
foot += box(FLANGE_X0, 84.5, WALL_Y0 - _ri, WALL_Y0, 0.3 + FOOT_T - 0.01, 0.3 + FOOT_T + _ri) - cylx(WALL_Y0 - _ri, 0.3 + FOOT_T + _ri, FLANGE_X0 - 0.1, 84.6, 2 * _ri)
# bend relief at the flange's start: a 2 mm slot from the wall's lower edge to 0.5 mm past the bend zone, round end (a 2 mm drill)
FLANGE_REL_Z = 0.3 + FOOT_T + _ri + 0.5
foot -= (box(FLANGE_X0, FLANGE_X0 + FLANGE_REL, WALL_Y0 - _ri - 0.1, WALL_Y1 + 0.1, 0.0, FLANGE_REL_Z - FLANGE_REL / 2)
         + cyly(FLANGE_X0 + FLANGE_REL / 2, FLANGE_REL_Z - FLANGE_REL / 2, WALL_Y0 - 0.1, WALL_Y1 + 0.1, FLANGE_REL))
FOOT_RELIEF = (FLANGE_X0, FLANGE_X0 + FLANGE_REL, FLANGE_REL_Z)   # (kept for the drawings)
for tx, tz in TAB_SCREWS:
    foot -= cyly(tx, tz, WALL_Y0 - 0.1, WALL_Y1 + 0.1, 3.4)    # ISO 273 medium clearance for M3
frame = (box(-70, BX, YB0, YB1, ZB1, 0.3)                      # base between the back jaw and the foot rail
         + box(-70, -66, YB0, YB1, 0.3, 0.3 + FOOT_T)           # back wall: joins the base to the tower
         + box(-66, BX, YB0, YB1, 0.3, 0.3 + FOOT_T)            # 15 Dec: the old foot-rail slot filled in (the rail is bolted to the back jaw now); the clamp nuts sit on it
         + box(-70, -52, YB0, YB1, 0.3 + FOOT_T, 52)            # tower carrying the rail
         + box(-70, -52, YB1 - 0.01, YHB1, 14.0, 52)             # widened above the latch rod's notch, under the shifted SCROD-side pivot ear
         + box(-70, -52, YHB0, YHB0 + 6.2, 52, 65) + box(-70, -52, YHB1 - 6.2, YHB1, 52, 65)   # pivot ears (13.0 mm apart: lever 12.4 mm, 0.3 mm each side)
         + box(-190, -70, YHB0, YHB1, 63, 76)                   # fixed upper grip
         + box(-78, -66, YHB0, YHB0 + 6.2, 52, 76) + box(-78, -66, YHB1 - 6.2, YHB1, 52, 76)   # ears into the grip
         - box(-135, -69.9, YH - 6.6, YH + 6.6, 62.9, ARM_TOP + 0.8))    # channel under the fixed grip: the lever arm is slid in through it from behind (assembly); 15 Dec: from x -135 (was -126), the lever's raised neck passes it on the way in
# notch around the card's Molex J2 (housing 6.35 mm under the card, to x = -12.83): in the deep position the tool is DEEP further in, so J2 sits at x - DEEP in the tool frame.
J2_NOTCH = box(J2_BOX[0] - DEEP - 1.0, BX + 0.1, YB0 - 1, J2_BOX[3] + 1.0, ZB1 - 0.1, 2.0)    # >= 1.0 mm clear of J2 in the deep position; right through the base (13 Dec) so the card can be put into the jaw from below on the bench (J2 hangs 6.35 mm under it)
frame -= J2_NOTCH
foot -= J2_NOTCH
back_hole = []
for hx, hy, ln in CLAMP:
    frame -= cylz(hx, hy, ZB1 - 1, ZB0 + HEAD_IN + ln + 0.7, 4.5)   # ISO 273 medium clearance for M4
    back_bar -= cylz(hx, hy, ZB0 - 1, ZB1 + 1, 4.5) + csk_cut(hx, hy, ZB0, +1)
# 15 Dec: the rail hold-down screws (M3 at x -22.5 and -16, y 8, into the back jaw) went with the tail; the tab screws below replace them.
FOOT_CORNER_R = 0.0
HOLD = ()
HOLD_LEN = 8
for tx, tz in TAB_SCREWS:                                        # 15 Dec: the foot rail's tab bolts to the back jaw's SCROD-side edge: M3, tap drill 2.5, 6.5 deep
    back_bar -= cyly(tx, tz, YB1 - 6.5, YB1 + 0.1, 2.5)
NUT_Z = ZB0 + HEAD_IN + CLAMP[0][2] - 3.2 - 1.5                          # long clamp screw: nut 3.2 high, 1.5 mm of thread stands out above it; nut sits in a side slot of the tower
frame -= box(CLAMP[0][0] - 3.65, CLAMP[0][0] + 3.65, YB0 - 0.1, CLAMP[0][1] + 4.04 + 0.4, NUT_Z, NUT_Z + 3.2 + 0.3)   # slot: across flats 7.0 + 0.3, height 3.2 + 0.3, nut rests on its floor
GS_ZB = 63.0                                                    # underside of the fixed grip
if not LIM:
    ihd4s, ihdep4s = ins_hole(4, 8.1)                           # M4 x 8.1 insert, heat-set from the underside of the fixed grip (the stop load pushes it further in)
    frame -= cylz(GSTOP[0], GSTOP[1], GS_ZB - 0.01, GS_ZB + ihdep4s, ihd4s)
    frame -= cylz(GSTOP[0], GSTOP[1], GS_ZB + ihdep4s - 0.01, 76.1, 4.5)   # hex-key access from the top of the grip (outside the thumb loop)
ihd3, ihdep3 = ins_hole(3, 5.7)                                 # M3 x 5.7 inserts for the rail screws
for rz in RAILZ:
    frame -= cylx(YC, rz, -52.0 - ihdep3, -51.9, ihd3)
frame -= cyly(-61.0, 58.5, min(YB0, YHB0) - 1, max(YB1, YHB1) + 1, 4.9)   # lever pivot: 5 mm dowel pin pressed in (hole = d - 0.1)
# return spring: hole from the top of the fixed grip down into the lever channel (spring and cap go in from above), cross-pin holes (4 mm dowel, press fit 3.9) from both sides
frame -= cylz(RS_X, YH, ARM_TOP + 0.8 - 0.5, THUMB_Z0 + 0.1, RS_HOLE_D)
frame -= cyly(RS_X, RS_ZPIN, YH + 4.0, YHB1 + 1, 3.9) + cyly(RS_X, RS_ZPIN, YHB0 - 1, YH - 4.0, 3.9)
# thumb loop (13 Dec): mirrors the finger loop on top of the fixed grip, opening 50 x 22, walls 7, inner corners R3, printed as part of the frame
_th_in = box(THUMB_IN[0], THUMB_IN[1], YHB0 - 1, YHB1 + 1, THUMB_Z0, THUMB_Z0 + THUMB_H)
_th_in = _th_in.fillet(THUMB_R, _th_in.edges().filter_by(Axis.Y))
THUMB_Y0 = -8.4                                                    # loop stops 0.5 mm short of the RHIC modules in the crate model (they reach y = -8.9); the grip below it keeps the full 25.4 mm
frame += box(THUMB_X0, THUMB_X1, max(THUMB_Y0, YHB0), YHB1, THUMB_Z0, THUMB_Z0 + THUMB_H + 7.0) - _th_in
ROD_Y, ROD_Z = 13.45, 5.1                                       # latch rod: 1.057 mm from the corner of the rail carriage, 2.25 mm over the foot rail sheet; the ear around it has 1.25 mm walls (13 Dec: was 12.7, 4.3 with a 0.45 mm wall)
frame -= box(-71, -51, ROD_Y - 2.0, YB1 + 0.1, 0.3 + FOOT_T, ROD_Z + 1.0 + LIFT["vec"][2] + 1.0)   # notch for the latch rod (it rises 5 mm with the jaw): 1.0 mm clear all round
frame = round_grip(frame, -70.0, (YHB0, YHB1, max(THUMB_Y0, YHB0)), name="frame",
                   rmax=None if LIM else (lambda sg: 1.0 if abs(sg[0] + 190.0) < 1e-3 and sg[2] < 70 else 3.0))   # A: R1 on the end's lower edge, so the grip-stop insert keeps its 2.1 mm wall
add("Frame + fixed grip (printed)", frame, FRAME, G, "print", None, "One piece: joins the back jaw and the foot rail, carries the linear rail and the lever pivot. The thumb loop on top of the fixed grip (opening 50 x 22 mm, walls 7 mm, R3 inner corners, same x range as the finger loop) gives the thumb something to push against when the finger loop pulls a card off. A 10.2 mm hole and two 3.9 mm pin holes take the return spring and its cap.")
add("Back jaw: 3/16 x 1 in stainless bar", back_bar, STEEL, G, "metal", None, "156.5 mm long, behind the board. Three countersunk holes, nothing else.")
add("Foot rail, 1/16 in 4130 steel sheet (bent)", foot, "#6f8fb3", G, "metal", None,
    "Lies on the front of the board beside the connector, under the card. When a card is pulled off, this is what holds the board back. "
    f"0.063 in 4130 steel sheet, normalized (AMS 6345). No laser needed: an outline of straight cuts with rounded corners, one notch (round the card's J2), two 3.4 mm holes, a 2 mm relief slot and one 90 degree bend of the flange only (inside radius 1.6 mm, from x = {FLANGE_X0:g}); shop-made with saw, file, drill and a brake or vise, "
    f"or cut and bent by a sheet-metal service. The wall stands beside the front jaw, outside its width, {WALL_TOP - 0.3:.1f} mm tall, with a tab below the board plane in front of the board, bolted to the back jaw's edge (15 Dec: was a {LEG_TOP - 0.3:.1f} mm leg under the jaw).")
stop = box(BX, -DEEP, 1.0, 4.0, ZB1, 0.3) + box(BX, -DEEP, 10.0, YB1, ZB1, 0.3)   # two fingers either side of the latch tooth (1.2 mm clear), at board height
add("Deep stop (part of the frame)", stop, FRAME, G, "print", None, "Where the board edge stops when the latch is pulled: 2.5 mm deeper than the working position.")
# MGN9 rail as the maker draws it: 3.5 mm through hole, 6.0 mm counterbore 3.5 mm deep from the top face (x = -45.5)
rail = box(-52, -45.5, YC - 4.5, YC + 4.5, RAIL_Z0, RAIL_Z1)
for rz in RAILZ:
    rail -= cylx(YC, rz, -52.1, -45.4, 3.5) + cylx(YC, rz, -45.5 - 3.5, -45.4, 6.0)
add("Linear rail MGN9, 50 mm", rail, STEEL, G, "buy")
HW = "#3d6fb0"
GOLD = "#c9a227"
if not LIM:
    def _gstop(sm):
        from bd_warehouse.fastener import SetScrew
        return put(SetScrew("M4-0.7", 16, "iso4026", simple=sm), GSTOP[0], GSTOP[1], GS_ZB - 6.0 + 16.0, "+z")   # tip 6.0 below the fixed grip = on the moving grip when the card is fully on
    addf("Travel stop: grip stop set screw M4 x 16 (adjustable)", _gstop, "#5fa8d3", G, "buy", None,
         "Version A hard stop. ISO 4026 flat-point set screw in an M4 insert near the end of the fixed grip; the moving grip lands on its tip when the card is fully on, so squeezing harder cannot press the card further. "
         "At 122 mm from the pivot (the jaw is at 34 mm), one turn (0.7 mm) moves the stop 0.2 mm at the card. Set on the bench with a 2 mm hex key from the top of the grip, then a drop of thread locker.")
addf("M4 flat-head screws, frame clamp (1 x 30, 2 x 18)", lambda sm: many(put(fast("csk", 4, ln, sm), hx, hy, ZB0 + HEAD_IN, "-z") for hx, hy, ln in CLAMP), HW, G, "buy", None,
     "ISO 10642 from behind, heads 0.1 mm below the surface of the back jaw: clamp back jaw, frame and foot rail together.")
addf("M4 nuts, frame clamp (2)", lambda sm: many(put(fast("nut", 4, None, sm), hx, hy, 0.3 + FOOT_T, "+z", 30) for hx, hy, ln in CLAMP[1:]), HW, G, "buy", None,
     "ISO 4032, lying on the foot rail sheet, flats facing +-x (clear of the rail carriage).")
addf("M4 nut in the tower slot (1)", lambda sm: put(fast("nut", 4, None, sm), CLAMP[0][0], CLAMP[0][1], NUT_Z, "+z", 30), HW, G, "buy", None, "ISO 4032. Slid in from the side before the long clamp screw goes in.")
if not LIM:
    addf("M4 threaded insert, stop screw (1)", lambda sm: put(fast("ins", 4, 8.1, sm), GSTOP[0], GSTOP[1], GS_ZB, "+z"), GOLD, G, "buy", None, "CNC Kitchen M4 x 8.1, heat-set from the underside of the fixed grip (grip stop).")
addf("M3 threaded inserts, rail (2)", lambda sm: many(put(fast("ins", 3, 5.7, sm), -52.0 - 5.7, YC, rz, "+x") for rz in RAILZ), GOLD, G, "buy", None, "CNC Kitchen M3 x 5.7, heat-set into the front face of the tower.")
addf("M3 button-head screws, foot rail tab (2)", lambda sm: many(put(fast("btn", 3, 8, sm), tx, WALL_Y1, tz, "+y") for tx, tz in TAB_SCREWS), HW, G, "buy", None,
     "ISO 7380-1 M3 x 8, through the foot rail's tab into M3 threads tapped in the SCROD-side edge of the back jaw: they carry the pull-off moment from the wall into the back jaw.")
add("M3 washers, foot rail tab spacers (2)", many(cyly(tx, tz, YB1, WALL_Y0, 7.0) - cyly(tx, tz, YB1 - 0.1, WALL_Y0 + 0.1, 3.2) for tx, tz in TAB_SCREWS), "#9aa3ad", G, "buy", None,
    "ISO 7089 M3 washers (3.2 x 7 x 0.5) between the tab and the back jaw's edge: the wall stands 0.5 mm outside the jaws, the washer fills that gap.")
addf("M3 x 8 cap screws, rail (2)", lambda sm: many(put(fast("cap", 3, 8, sm), -49.0, YC, rz, "+x") for rz in RAILZ), HW, G, "buy", None, "ISO 4762 in the rail's counterbores, into the inserts.")

# ---- moving side: carriage, front jaw, pads, far hook, latch ----------------------------------------------
carr = box(-49.8, -42, YC - 10, YC + 10, 6, 46) - box(-52.1, -45.0, YC - 4.8, YC + 4.8, 5, 47)    # saddle over the rail (H 10, H1 2.2): 0.3 mm beside the rail, 0.5 mm over it, 1.0 mm over the rail screw heads
FJ_MILLED = P["fj_gap_t"] < P["bar_t"] - 1e-6                    # 15 Dec: False (plain bar, no milling)
if FJ_MILLED:
    front_bar = box(-42, FJ_STEP_X, YB0, YB1, ZF0, ZF1) + box(FJ_STEP_X - 0.01, 88.5, YB0, YB1, ZF0, ZF1G)   # 3/16 in bar, milled to fj_gap_t between the boards
    _fjs = [e for e in front_bar.edges() if abs(e.tangent_at(0.5).Y) > 0.999 and abs(e.center().X - FJ_STEP_X) < 1e-3 and abs(e.center().Z - ZF1G) < 1e-3]
    assert len(_fjs) == 1, len(_fjs)
    front_bar = front_bar.fillet(0.5, _fjs)                     # inside corner of the milled step: R0.5 (1 mm end mill corner)
else:
    front_bar = box(-42, 88.5, YB0, YB1, ZF0, ZF1)              # plain 3/16 in bar: nothing milled (the 0.6 mm relief over J2 went on 14 Dec: J2's pins clear the jaw by 1.05 mm without it)
BLK_X1 = -11.0                                                  # end of the carriage block (was -12): 2.2 mm of plastic behind the M4 insert at x = -16
CB_EAR = 6.5          # carriage block ears stand 6.5 mm either side of the centre line: 13.0 mm apart, lever 12.4 mm (0.3 mm each side)
cblock = (box(-42, BLK_X1, YB0, YB1, ZF1, 49)
          + box(-33, -21, YH - 10, YH - CB_EAR, 49, 68) + box(-33, -21, YH + CB_EAR, YH + 10, 49, 68)     # ears for the link pin (on the lever's centre line)
          + box(-33, -21, YB1 - 0.01, YH + 10, ZF1, 49.01))     # 14 Dec night: the +y ear overhangs the block since the 6 mm handle shift: the block is filled in under it (it hung on a 0.2 mm strip)
SPR_G = 69e3                                                    # shear modulus of 302 stainless wire, N/mm2
LINK = (-27.0, 60.0)                                            # link pin axis (x, z)
cblock -= cyly(LINK[0], LINK[1], min(YB0, YH - 10) - 1, max(YB1, YH + 10) + 1, 3.9)         # 4 mm dowel pin pressed in (hole = d - 0.1)
JAWX = (-36.5, -24.8, -16.8)                                    # countersunk M4 on the centre line (both versions since the 13 Dec grip limiter: the carriage block of B is the same as A's)
# 13 Dec, CNC Kitchen minimum wall 2.1 mm round an M4 insert hole: x = -16 -> -16.8 (plastic to the head stub of the carriage screws), A middle -24.5 -> -24.8 (plastic between the two
# insert holes), B first -36.5 -> -37.0 (plastic to the limiter bore). The first one was moved from -38 earlier: its head would have reached the end of the jaw bar.
NJ = len(JAWX)
HEAD_IN_JAW = 0.2     # these heads sit 0.2 below the underside of the jaw: 0.3 mm clear of the glued-on latch guide
ihd4, ihdep4 = ins_hole(4, 8.1)                                 # M4 x 8.1 inserts in the block
for hx in JAWX:
    cblock -= cylz(hx, YC, ZF1 - 0.05, ZF1 + ihdep4, ihd4)
    front_bar -= cylz(hx, YC, ZF0 - 1, ZF1 + 1, 4.5) + csk_cut(hx, YC, ZF0, +1, HEAD_IN_JAW)
CAR_HEAD = -14.7                                                # x of the carriage screw head seat: the tip then ends 2.7 mm into the carriage (its threads are 3.0 deep)
CAR_LEN = 30                                                    # both versions (A used M3 x 10 with a 23 mm long access tunnel until 13 Dec: it came within 1.7 mm of the jaw inserts)
CAR_SCREWS = []
for cy in (YC - 7.5, YC + 7.5):                                 # MGN9H: four M3 x 3 deep threads, 15 x 16 mm apart
    for cz in (18.0, 34.0):
        carr -= cylx(cy, cz, -45.0, -41.9, 2.5)                 # tapped M3: 3.0 mm deep from the mounting face (x = -42)
        cblock -= cylx(cy, cz, -42.1, CAR_HEAD, 3.4) + cylx(cy, cz, CAR_HEAD, BLK_X1 + 0.1, 6.0)   # clearance hole, then the head / hex key access hole
        CAR_SCREWS.append((cy, cz))
add("Rail carriage MGN9H", carr, "#7d8590", G, "buy", LIFT)
addf("M3 x 30 cap screws, carriage (4)", lambda sm: many(put(fast("cap", 3, CAR_LEN, sm), CAR_HEAD, cy, cz, "+x") for cy, cz in CAR_SCREWS), HW, G, "buy", LIFT,
     "ISO 4762 through the whole carriage block into the carriage, heads in the counterbores at the back face of the block.")
N_INS_JAW, N_JAW_SCR = f"M4 threaded inserts, jaw ({NJ})", f"Jaw screws, M4 x 12 flat head ({NJ})"
addf(N_INS_JAW, lambda sm: many(put(fast("ins", 4, 8.1, sm), hx, YC, ZF1 + 8.1, "-z") for hx in JAWX), GOLD, G, "buy", LIFT, "CNC Kitchen M4 x 8.1, heat-set into the underside of the carriage block.")
addf(N_JAW_SCR, lambda sm: many(put(fast("csk", 4, 12, sm), hx, YC, ZF0 + HEAD_IN_JAW, "-z") for hx in JAWX), HW, G, "buy", LIFT, "ISO 10642 from below, heads 0.2 mm below the underside of the front jaw.")
add("Front jaw: 3/16 x 1 in stainless bar", front_bar, STEEL, G, "metal", LIFT, "130.5 mm long, in front of the card. Three countersunk holes" + (f". Milled from {P['bar_t']:.2f} to {P['fj_gap_t']:.2f} mm over the part that goes between the boards (x > {FJ_STEP_X:g}), R0.5 inside corner." if FJ_MILLED else "; plain bar, nothing milled."))
add("Carriage block (printed)", cblock, "#c4622d", G, "print", LIFT, "Clamps the front jaw to the rail carriage. The lever is pinned to it, so the lever can push and pull.")

pads = (box(46.5, 58.5, -7.0, 4.3, S + T, ZF0 - GLUE)           # A: bare board over the connector, near end
        + box(75.5, 84.0, -7.5, 4.5, S + T, ZF0 - GLUE)         # B: bare board over the connector, far end
        + box(16.0, 26.0, 4.0, 11.0, S + T + 0.3, ZF0 - GLUE))  # C: steadies the card only (0.3 mm above it)
web = box(14.0, 84.8, YB0, 11.7, ZF0 - 0.6, ZF0 - GLUE)        # ends 0.3 mm before the far hook leg, 1.3 mm after the latch, and 1.1 mm inside the foot rail's upright leg
web -= box(60.8 - DEEP - 0.2, 74.4, -11.4, 10.4, ZF0 - 0.7, ZF0 + 0.1)     # over U1 (windows are long enough for the deep position too)
web -= box(15.6 - DEEP - 0.2, 23.4, -10.6, -4.0, ZF0 - 0.7, ZF0 + 0.1)     # over U2
add("Push pads, ESD plastic", pads + web, ESD, G, "print", LIFT,
    "Glued under the front jaw (0.1 mm glue gap). Pads A and B press on bare board right over the connector.")

CARD_X0, CARD_X1 = 12.7, 85.1                                   # near and far end of the card PCB
hook = (box(CARD_X1, 88.5, -13.65, 10, 6.9, ZF0)                # tab screwed under the tip of the front jaw
        + box(CARD_X1, 86.6, -10, 10, HOOK_Z, 6.9)              # leg down past the end of the card (touches it)
        + box(83.9, CARD_X1 + 0.1, -10, 10, HOOK_Z, LEDGE_TOP)  # ledge under the end of the card, 1.2 mm, 0.3 mm below it
        + box(80, CARD_X1, -13.65, -13.2, LEDGE_TOP, ZF0))      # cheek beside the lower edge (0.3 mm off it)
HOOK_R = 0.5                                                    # inside corners: 1 mm end mill
# internal (concave) edges of the hook; the corner between the ledge top and the leg's inner face (x = 85.1, z = LEDGE_TOP) stays sharp (wire EDM / small cutter): a 0.5 fillet there would stand 0.2 mm into the card
_hook_edges = []
for _e in hook.edges():
    _c = _e.center()
    if (abs(_c.X - (CARD_X1 + 1.5)) < 1e-3 and abs(_c.Z - 6.9) < 1e-3 and _e.length > 15) \
            or (abs(_c.Y + 10) < 1e-3 and abs(_c.Z - 6.9) < 1e-3 and 85.1 < _c.X < 86.6) \
            or (abs(_c.X - CARD_X1) < 1e-3 and abs(_c.Y + 13.2) < 1e-3 and _c.Z > 7.0):
        _hook_edges.append(_e)
assert len(_hook_edges) == 3, [(round(e.center().X,2),round(e.center().Y,2),round(e.center().Z,2),round(e.length,2)) for e in _hook_edges]
hook = hook.fillet(HOOK_R, _hook_edges)
add("Far hook, machined 304 stainless", hook, "#3f7fbf", G, "metal", LIFT,
    "CNC-machined (or wire-EDM) 304 stainless, one piece, silver-brazed to the tip of the front jaw: its thickness varies (tab 1.75, leg 1.5, ledge 0.95 mm), so it cannot be bent from sheet. "
    "Inside corners R0.5 (1 mm end mill) except the ledge-to-leg corner next to the card, which stays sharp (wire EDM) to keep the 0.3 mm gap under the card. Its ledge reaches 1.2 mm under the far end of the card. No moving parts.")

# ---- latch spring (13 Dec): Century Spring 70126SCS (302/304 stainless, closed and ground): OD 3.05, ID 2.24, wire 0.41, free 28.7, rate 0.54 N/mm, solid 10.41,
#      suggested max load 5.78 N, suggested max deflection 10.92 mm (replaces 70118SCS, which reached 9.0 N pulled against its 5.78 N maximum)
# 14 Dec (night), for cost: Acxess Spring PC015-125-18000-MW (music wire): OD 3.18, wire 0.38, free 25.4, 16 active coils, 0.60 N/mm, solid 7.2 (about $2.20; was Century 70126SCS, $13)
LS_OD, LS_WIRE, LS_FREE, LS_RATE, LS_SOLID = 3.18, 0.38, 25.4, 0.60, 7.2
LS_DMAX = 0.8 * (LS_FREE - LS_SOLID)                            # no maximum on the maker's page: 80 % of the travel to solid
LS_FMAX = LS_RATE * LS_DMAX
LS_DEFL_CLOSED = 3.5                                            # compression with the latch closed: 3.5 x 0.54 = 1.9 N (13 Dec, was 5.5: pulled it is now 8.5 mm = 4.6 N, 79 % of the maker's max load, 78 % of max deflection)
LS_INST = LS_FREE - LS_DEFL_CLOSED                              # installed length with the latch closed: 23.2 mm
LS_NT = 18.0                                                    # 16 active + 2 closed ends
LS_N = LS_NT - 2                                                # active coils (two closed end coils); rate formula below
LS_GRIND = max(0.0, (LS_NT * LS_WIRE - LS_SOLID) / 2)           # 0
LS_N_RATE = SPR_G * LS_WIRE ** 4 / (8 * (LS_OD - LS_WIRE) ** 3 * LS_RATE)
LS_PULLED = LS_INST - LATCH_T                                   # 20.2 mm with the latch pulled: 9.8 mm above solid, 8.5 mm compressed (maker's maximum 10.92)
SLIDE_FACE = -14.8                                              # push face of the slide (kept where it was with the old spring)
LS_X0, LS_Y, LS_Z = SLIDE_FACE - LS_INST, 7.0, 6.05            # seat face on the latch guide (moves with the spring's installed length), axis y and z
LS_PIN_D, LS_PIN_L = 1.6, 12.0                                  # printed pin on the seat, inside the spring (ID 2.24: 0.32 per side), ends 6.2 mm short of the slide face when the latch is pulled (18.2 - 12)


def latch_spring_loc():
    return Pos(LS_X0, LS_Y, LS_Z) * Rot(0, 90, 0)


def latch_spring_x(length, sm):
    return Pos(LS_X0, LS_Y, LS_Z) * Rot(0, 90, 0) * helix_spring(LS_OD, LS_WIRE, LS_NT, LS_GRIND, length, sm)


EAR_WALL = 1.25                                                 # every wall of the ear round the 2.1 mm rod hole
EAR_Y0 = 8.9                                                    # inner side of the ear: 0.3 mm from the latch spring (14 Dec night, was 9.8)
TONGUE_Z = HOOK_Z - 0.85                                        # underside of the latch tongue: 1.8 mm thick, 1.0 mm over the foot rail flange
EAR_X0, EAR_X1 = -33.0, SLIDE_FACE + 6.0                        # ear for the rod: joins the slide body over its last 6 mm; blind hole 6 mm from its back face
ROD_L_IN = 6.0                                                  # rod glued 6 mm into the ear and 6 mm into the knob
KNOB_X0, KNOB_X1 = -100.0, -92.0                                # printed pull knob
SL_Y1 = YB1 - FOOT_T - 0.5 - 1.2 - 0.3                         # SCROD-side face of the slide body and tongue: guide wall (1.2) 0.5 mm from the foot rail's leg, slide 0.3 from the wall (13 Dec night: was 11.1)
EAR_IN_Y1 = YB1 - FOOT_T - 0.5                                  # the ear's inner half (forward of the rod) stops 0.5 mm short of the foot rail leg: y = 12.3
EAR_IN_Z0 = 0.3 + FOOT_T + BEND_RI + 1.0                       # underside of the inner half: 1.0 mm above the top of the leg's bend radius (a vise bend can come out rounder than modelled)
EAR_OUT_X1 = EAR_X0 + ROD_L_IN + EAR_WALL                       # the ear's outer half (round the rod) ends 1.25 mm past the rod tip: x = -25.75
assert abs(FOOT_LEG_X0 - (EAR_OUT_X1 + 1.0)) < 1e-9, (FOOT_LEG_X0, EAR_OUT_X1)
slide = (box(SLIDE_FACE, CARD_X0, 3.2, SL_Y1, LEDGE_TOP, ZF0 - 0.3)   # body: 0.3 mm under the jaw, 0.3 mm off each guide wall; its shoulder touches the card edge (spring loaded); the spring pushes on its face at x = -16.8
         + box(10.5, 14.2, 3.2, SL_Y1, TONGUE_Z, LEDGE_TOP)      # tongue: 1.5 mm under the near edge of the card, 0.3 mm below it (1.0 mm clear of the card when the latch is pulled); 1.8 mm thick (14 Dec night)
         + box(-4.3, -0.3, 5.2, 8.8, -5.1, LEDGE_TOP)           # stop tooth: 1.0 mm over the back jaw, 0.3 mm from the board edge at the working position; 4 mm thick (14 Dec night, was 2)
         + box(EAR_X0, EAR_OUT_X1, EAR_Y0, ROD_Y + 1.05 + EAR_WALL, ROD_Z - 1.05 - EAR_WALL, ZF0 - 0.3)   # ear round the rod: 1.0 mm over the foot rail sheet, 1.25 mm of plastic round the hole (it stands 1.45 mm past the frame's side face)
         + box(EAR_X0, EAR_X1, EAR_Y0, EAR_IN_Y1, EAR_IN_Z0, ZF0 - 0.3)           # its inner half runs on to the slide body, beside the foot rail leg, 1.0 mm above the bend zone
         + box(EAR_X0, EAR_X1, EAR_Y0, 10.8, 3.75, ZF0 - 0.3))                     # 14 Dec night: deeper beside the spring (0.3 mm over the hold-down screw heads), away from the leg's bend
slide -= cylx(ROD_Y, ROD_Z, EAR_X0 - 0.1, EAR_X0 + ROD_L_IN, 2.1)  # 2.1 mm blind hole, 6 mm deep, for the 2 mm rod (epoxy)
add("Latch slide (printed)", slide, LATCH, G, "print", LIFT,
    f"Spring loaded towards the card (spring pushes on the face at x = {SLIDE_FACE:.1f}). Its tongue goes under the near edge of the card and its shoulder pushes the card into the far hook. Its tooth stops the tool at the board edge (it sets where the card lines up over the connector; it is not a stop on the squeeze). "
    f"The ear has a 2.1 mm x 6 mm blind hole for the 2 mm latch rod, glued with epoxy; every wall round the hole is {EAR_WALL} mm (3 perimeters).")
ROD_X_END = EAR_X0 + ROD_L_IN                                    # rod tip at the bottom of the ear hole
ROD_X_START = KNOB_X1 - ROD_L_IN                                # x of the rod end inside the knob (knob face at x = -92)
ROD_LEN = ROD_X_END - ROD_X_START
add("Latch rod, 2 mm 304 stainless", cylx(ROD_Y, ROD_Z, ROD_X_START, ROD_X_END, 2.0), "#8f9aa6", G, "buy", LIFT,
    f"Straight 2 mm 304 stainless rod, {ROD_LEN:.0f} mm long: 6 mm in the latch slide's ear and 6 mm in the pull knob, both ends in 2.1 mm blind holes, epoxy. Under the rail carriage with 1.0 mm clearance. "
    "Glued to the knob on the bench first, then slid in as one.")
knob = box(KNOB_X0, KNOB_X1, ROD_Y - 3.25, ROD_Y + 3.25, 2.0, 11.2)
knob = knob.fillet(1.0, knob.edges())                           # all edges rounded 1 mm
knob -= cylx(ROD_Y, ROD_Z, KNOB_X1 - ROD_L_IN, KNOB_X1 + 0.1, 2.1)   # 2.1 mm blind hole, 6 mm deep
add("Latch pull knob (printed)", knob, "#8f1a1b", G, "print", LIFT, "Pull knob, 5 mm travel frees the card. 2.1 mm x 6 mm blind hole for the latch rod (epoxy); all edges rounded 1 mm.")
add_spring("Latch spring, Acxess PC015-125-18000-MW", lambda sm: latch_spring_x(LS_INST, sm), "#5fa8d3", G, "buy", LIFT, web_spec=(LS_OD, LS_WIRE, LS_NT, LS_GRIND, LS_INST, latch_spring_loc(), "bot"), note=
          f"Acxess Spring PC015-125-18000-MW, music wire: OD {LS_OD}, wire {LS_WIRE}, free {LS_FREE}, rate {LS_RATE} N/mm, solid {LS_SOLID} (any spring of about this size works). "
          f"Installed {LS_INST:.1f} mm long with the latch closed ({LS_RATE * (LS_FREE - LS_INST):.2f} N); with the latch pulled {LS_PULLED:.1f} mm ({LS_RATE * (LS_FREE - LS_PULLED):.2f} N, {LS_PULLED - LS_SOLID:.1f} mm above solid). "
          f"Helical coil, {LS_NT} coils in all (total coils estimated from solid length / wire). Centred on the {LS_PIN_D} mm printed pin of the guide's seat.")
LG_TOP = ZF0 - GLUE
SW_X0 = EAR_X1 + 1.0                                            # the SCROD-side wall starts 1.0 mm in front of the ear (closed position)
LS_SEAT_X0 = LS_X0 - 5.2
guide = (box(LS_SEAT_X0, LS_X0, 1.6, 8.6, 3.6, LG_TOP)        # seat for the latch spring, 5.2 mm long (14 Dec night: more glue area), down to the wall's lower edge so that the whole end ring bears; y to 8.6 (0.3 mm short of the slide's ear)
         + box(LS_SEAT_X0, 9, 1.6, 2.9, 3.6, LG_TOP)              # wall on the RHIC side, full length
         + box(LS_SEAT_X0, 9, -0.2, 1.6, LG_TOP - 1.0, LG_TOP)    # 14 Dec night: 1.8 mm glue flange outside it (1.0 thick)
         + box(SW_X0, 9, SL_Y1 + 1.5 - 0.01, SL_Y1 + 3.3, LG_TOP - 1.5, LG_TOP)   # and on the SCROD side (15 Dec: 1.5 thick; the foot rail's leg that kept it at 0.65 has moved out beside the jaws)
         + box(SW_X0, 9, SL_Y1 + 0.3, SL_Y1 + 1.5, 3.6, LG_TOP))   # wall on the SCROD side (starts in front of the rod's ear), 1.2 thick, 0.5 mm from the foot rail leg
for x0, x1 in ((0.5, 5.0),):                                     # strap under the slide: joins the two walls, 0.3 mm under the slide (the one at x -24..-14 is gone: the longer ear and the tooth sweep that place)
    guide += box(x0, x1, 1.6, SL_Y1 + 1.5, LEDGE_TOP - 0.3 - 1.5, LEDGE_TOP - 0.3)   # 1.5 mm thick (14 Dec night, was 0.8)
guide += cylx(LS_Y, LS_Z, LS_X0 - 0.2, LS_X0 + LS_PIN_L, LS_PIN_D)   # printed pin for the spring (1.6 mm: 0.32 mm radial clearance in the 2.24 ID)
add("Latch guide (printed)", guide, "#7a4a2a", G, "print", LIFT, "One piece, glued under the front jaw (0.1 mm glue gap) with the latch slide and its spring already inside: two walls, one strap and a seat for the spring with a 1.6 mm x 12 mm pin that centres it.")

# ---- lever -------------------------------------------------------------------------------------------------
PIV = (-61.0, 58.5)
LEV_ANGLE = -math.degrees(L / 34.0)
LEV = dict(type="rotate", point=[PIV[0], 0, PIV[1]], axis=[0, 1, 0], angle=LEV_ANGLE)
LW = 6.2
# 13 Dec (night): the lever was only 12.4 x 5 mm (z 54.5-59.5) from x = -76 to -70, where it passes over the tower under the fixed grip:
# about 29 x the card force in bending there, 40-48 MPa in PETG. Now deeper everywhere the lever's swing allows (0.6 mm or more from the tower
# in every pose, worked out by turning the lever through its whole stroke): the drop comes forward to x = -74, a step under the strip
# reaches down to z 50.5 / 52.5, the pivot boss goes down to z 53.8, and the top of the strip rises to z 62 (1.0 mm under the fixed grip).
LEV_TOP = 65.0                                                     # 15 Dec: 62 -> 65 (factor 3 at x = -70): the strip runs in the assembly channel under the fixed grip (roof 66.8); 1.2 mm under it in the seated pose, 0.6 at B's overtravel
lever = (box(-61, -22, YH - LW, YH + LW, 55.5, ARM_TOP)             # load arm, between the ears of the carriage block
         + box(-66, -56, YH - LW, YH + LW, 53.8, LEV_TOP)          # pivot boss, between the ears of the frame (they stand to z 65)
         + box(-71.6, -61, YH - LW, YH + LW, 54.5, LEV_TOP)
         + box(-72.2, -71.6, YH - LW, YH + LW, 52.5, LEV_TOP)       # steps down beside the tower's back edge
         + box(-74, -72.2, YH - LW, YH + LW, 50.5, LEV_TOP)
         + box(-81, -74, YH - LW, YH + LW, 54.5, LEV_TOP)
         + box(-96, -81, YH - LW, YH + LW, 54.5, 59.5)              # over the return spring (B), under the fixed grip
         + box(-96, -74, YH - LW, YH + LW, 43 - GD, 59.5))          # drop behind the tower
if not LIM:
    lever += (box(-190, -84, YHB0, YHB1, 43 - GD, 57 - GD)          # moving lower grip
              + (box(-178, -114, YHB0, YHB1, LOOP_Z0, 43 - GD) - box(-171, -121, YHB0 - 1, YHB1 + 1, 21 - GD, 43.1 - GD)))   # finger loop: lets the hand open the jaws with force

# ---- version B force limiter in the grip (13 Dec) --------------------------------------------------------------
# The lower grip with the finger loop is a separate part (the "moving grip"). It turns about the lever pivot like the lever, guided on the lever's bar by two
# 4 mm pins in short arcs (circles about the pivot), so the only thing it can pass to the lever while squeezing is a torque about the pivot, through one spring:
# card force = spring force x 119.5 / 34, wherever the hand squeezes. Pulling a card off goes through the pins (the arc ends), rigid.
# Spring (until 14 Dec): Century Spring 71153SCS; now an Acxess stock spring with an adjustable preload (below).
# solid 18.54, total coils 17.4, suggested max load 32.47 N, suggested max deflection 24.13 mm.
# 14 Dec (night): the preload is now set by an M3 set screw under the spring's lower seat, so an ordinary (cheap) spring of about the right size works:
# set it on the bench so that the grip gives at 72 N on the card (7.3 kg on a kitchen scale under the jaw). The spring below is the reference spring used
# for the geometry and the force analysis (SPRING_REF); a different spring is fine if the set screw can reach 20.5 N with it (see the range printed below).
GL_OD, GL_WIRE, GL_FREE, GL_RATE, GL_SOLID, GL_NT = 9.14, 0.97, 35.05, 2.24, 9.7, 9.0
GL_FMAX = 37.9                                                  # maker's maximum load
GL_DMAX = GL_FMAX / GL_RATE
SPRING_REF = "Acxess Spring PC038-360-9000-MW (music wire): OD 9.14, wire 0.97, free 35.05, 7 active coils, 2.24 N/mm, solid 9.7, max 37.9 N"
GL_GRIND = max(0.0, (GL_NT * GL_WIRE - GL_SOLID) / 2)
GS_X = -180.5                                                   # spring axis (vertical, y = YC), in the back wall of the finger loop
GL_ARM = abs(GS_X - PIV[0])                                     # 119.5 mm: lever arm of the spring force about the pivot
F_SET = P["f_spec"]                                             # the grip gives at 72 N on the card
GL_SET = F_SET * 34.0 / GL_ARM                                  # spring preload, N
GL_INST = GL_FREE - GL_SET / GL_RATE                            # installed length
GL_TRAVEL = 1.5                                                 # how far the grip can give (vertical, at the spring) before it lands on the fixed grip (14 Dec night: 2.5 -> 1.5 with the stiffer 2.24 N/mm spring: same ~84 N at most)
PSI = GL_TRAVEL / GL_ARM                                        # the grip's turn relative to the lever then (rad)
PSI_DEG = math.degrees(PSI)
KB_W, KB_Z0, KB_Z1 = 8.0, 47.0, 58.0                            # lever bar inside the grip: 16 wide, z 47..58
GS_ZTOP = KB_Z1 - 2.0                                           # upper spring seat: pocket roof in the lever bar (2 mm of plastic over it)
GS_ZBOT = GS_ZTOP - GL_INST                                     # lower seat: top of the washer on the preload set screw
SS_WASH_T, SS_WASH_OD = 2.0, 9.2                                # printed spring seat: a solid disc (no hole: a washer's hole would let the set screw through), 2.0 thick, 9.2 in the 9.74 bore
SS_LEN = 16                                                     # ISO 4026 M3 x 16 set screw, 1.5 mm hex key from below (the spring is at most ~24 N: M3 is plenty)
SS_INS_L = 5.7                                                  # M3 x 5.7 heat-set insert, pressed in from the underside of the finger loop
SS_REC = 2.0                                                    # the insert sits 2 mm up a 6.5 mm access hole, so the set screw's end stays inside the grip
SS_TIP = GS_ZBOT - SS_WASH_T - 0.02                             # set screw tip at the nominal preload (0.02: washer just under the spring's end, so the touching faces are not counted as overlap)
SS_INS_TOP = LOOP_Z0 + SS_REC + SS_INS_L                        # top of the insert = floor of the spring bore
SS_TIP_MAX = SS_INS_TOP + SS_LEN - 3.0                          # at least 3 mm (6 threads) in the insert
SS_TIP_MIN = LOOP_Z0 + SS_LEN                                   # screw end flush with the underside of the grip
assert not LIM or SS_TIP_MIN <= SS_TIP <= SS_TIP_MAX, (SS_TIP, SS_TIP_MIN, SS_TIP_MAX)
GP_KD = 11.6                                                    # pocket in the lever bar: 1.23 mm radial room, because the lower end moves 0.9 mm sideways as the grip gives
GP_HD = GL_OD + 0.6                                             # pocket in the grip: 0.3 mm radial
HF_Z0, HF_TOP = 43 - GD, KB_Z0 - (GL_TRAVEL * 129.0 / GL_ARM + 1.0)    # grip floor: 1.0 mm under the lever bar even when the grip has given (2.7 mm at its end)
HW_IN = KB_W + 0.3                                              # grip side walls start 0.3 mm outside the lever bar


def _grip_rot(pt, psi):
    """Point of the moving grip (seated pose) after the grip has turned psi rad further closed than the lever (about the pivot)."""
    return rot_lever(pt, -psi / math.radians(-LEV_ANGLE))


_rx, _rz0 = -190.0 - PIV[0], 63.0 - PIV[1]
HW_TOP = PIV[1] + (_rz0 + _rx * math.sin(PSI)) / math.cos(PSI)  # grip walls: their back corner (x -190) reaches the fixed grip (z 63) exactly when the grip has given GL_TRAVEL
# 13 Dec (night): the grip hangs on the pivot pin (hinge plates, below). One guide pin is left, in a slot with 0.75 mm of radial play so it can
# never carry a radial load: it only holds the grip at rest against the spring's preload and pulls the lever when a card is pulled off. (With two
# pins in tight arcs nearly level with the pivot, the grip's vertical load turned into 50-400 N of radial pin load and the friction locked the limiter.)
HINGE_ZTOP = 70.5                                               # top of the hinge plates (13 Dec night: 62 -> 68; 15 Dec: 70.5 for a factor of 3 in the over-squeeze case, see the force analysis)
GPINS = ((-168.0, 52.5),)                                       # the guide pin (x, z), in the lever bar
GSLOT_R = 2.0 + 0.75                                            # its slot in the grip: 0.75 mm radial play
HINGE_T, HINGE_R = 2.9, 5.5                                     # hinge plates: thickness, boss radius round the pivot
HINGE_Y = ((YHB0 - 0.3 - HINGE_T, YHB0 - 0.3), (YHB1 + 0.3, YHB1 + 0.3 + HINGE_T))   # outside the frame ears, 0.3 mm clear
if LIM:
    lever += box(-190, -96, YH - KB_W, YH + KB_W, KB_Z0, KB_Z1)    # lever bar inside the moving grip, joined to the drop
    lever -= cylz(GS_X, YH, KB_Z0 - 0.1, GS_ZTOP, GP_KD)        # upper spring seat
    for gx, gz in GPINS:
        lever -= cyly(gx, gz, YH - KB_W - 0.1, YH + KB_W + 0.1, 3.9)   # guide pin pressed in (hole = d - 0.1)
lever -= cyly(PIV[0], PIV[1], YB0 - 1, YB1 + 1, 5.3)           # pivot pin hole: running fit (d + 0.3)
# return spring pocket in the lever: stadium (RS_POCKET_W wide across the grip, long enough in x for the spring to lean as the lever turns, 0.3 mm to the coil all round)
RS_SAMPLES = [k / 10.0 for k in range(0, 11)]
_xs = []
for _s in RS_SAMPLES:
    _g = rs_geometry(_s)
    for _k in range(0, 41):
        _t = _g["L"] * _k / 40
        _px, _pz = _g["B"][0] + _g["u"][0] * _t, _g["B"][1] + _g["u"][1] * _t
        _lx, _lz = rot_lever((_px, _pz), -_s)                         # back into the lever frame
        if RS_ZF - 0.01 <= _lz <= RS_TOP + 0.01:
            _xs.append(_lx)
RS_PK_X0 = min(_xs) - RS_OD / 2 - 0.4
RS_PK_X1 = max(_xs) + RS_OD / 2 + 0.4
_r = RS_POCKET_W / 2
_xa, _xb = RS_PK_X0 + _r, RS_PK_X1 - _r
RS_POCKET = cylz(_xa, YH, RS_ZF, RS_TOP + 0.1, RS_POCKET_W) + cylz(_xb, YH, RS_ZF, RS_TOP + 0.1, RS_POCKET_W) + box(_xa, _xb, YH - _r, YH + _r, RS_ZF, RS_TOP + 0.1)
lever -= RS_POCKET


def link_in_lever(s):
    """Where the link pin (fixed in the carriage block, rising straight with it) is in the lever's own frame at stroke fraction s."""
    th = math.radians(LEV_ANGLE * s)
    px, pz = LINK[0] - PIV[0], LINK[1] + L * s - PIV[1]
    return PIV[0] + px * math.cos(-th) + pz * math.sin(-th), PIV[1] - px * math.sin(-th) + pz * math.cos(-th)


# 13 Dec: the pin's distance from the pivot changes by 0.58 mm over the stroke (34.03 -> 34.62 mm), so the hole is a short slot along the lever.
# It is made for strokes from -20 % to 130 % so that the pin never bears on the slot's ends (print tolerance, wear): 1.17 mm long, 4.3 wide.
_lp = [link_in_lever(-0.2 + 1.5 * k / 15.0) for k in range(16)]
SLOT_X = (min(p[0] for p in _lp), max(p[0] for p in _lp))
SLOT_Z = (min(p[1] for p in _lp), max(p[1] for p in _lp))
SLOT_R = 2.15                                                   # pin 4.0 in a 4.3 slot: running fit
_sl = None
for zc in (SLOT_Z[0], SLOT_Z[1]):
    for xc in SLOT_X:
        c_ = cyly(xc, zc, YB0 - 1, YB1 + 1, 2 * SLOT_R)
        _sl = c_ if _sl is None else _sl + c_
_sl = _sl + box(SLOT_X[0], SLOT_X[1], YB0 - 1, YB1 + 1, SLOT_Z[0] - SLOT_R, SLOT_Z[1] + SLOT_R) + box(SLOT_X[0] - SLOT_R, SLOT_X[1] + SLOT_R, YB0 - 1, YB1 + 1, SLOT_Z[0], SLOT_Z[1])
lever -= _sl
LEVER_NAME = "Lever (printed)" if LIM else "Lever + moving grip (printed)"
GRIP_NAME = "Moving grip with finger loop (printed)"
if not LIM:
    lever = round_grip(lever, -84.0, (YHB0, YHB1), name="lever A")
    lever -= cylz(GSTOP[0], GSTOP[1], RS_TOP - 0.5, RS_TOP + 0.1, 7.4)      # 14 Dec night: pocket for an M3 washer where the grip-stop screw lands (its 3.2 hole is smaller than the M4 thread, so the screw bears on steel)
    add(LEVER_NAME, lever, LEVER, G, "print", LEV,
        "Pinned to the carriage block, 2.6 : 1. Squeeze the grips: the front jaw pushes. When the hand lets go the return spring between the grips opens them by itself. To pull a card off, pull the finger loop down while the thumb pushes up against the thumb loop on the fixed grip: the link pin pulls the jaw up. Pocket for the return spring in the top of the moving grip.")
    add("Stop washer, M3 (let into the moving grip)", cylz(GSTOP[0], GSTOP[1], RS_TOP - 0.5, RS_TOP, 7.0) - cylz(GSTOP[0], GSTOP[1], RS_TOP - 1, RS_TOP + 1, 3.2), "#9aa3ad", G, "buy", LEV,
        "Version A. ISO 7089 M3 washer (3.2 x 7 x 0.5) let flush into the top of the moving grip where the grip-stop screw lands: the M4 screw's thread bears on its steel ring and spreads the load (glue it in).")
else:
    add(LEVER_NAME, lever, LEVER, G, "print", LEV,
        f"Pinned to the carriage block. Behind the tower it carries the return spring, and a bar ({2 * KB_W:g} x {KB_Z1 - KB_Z0:g} mm) runs back inside the moving grip: "
        f"the two guide pins are pressed into it and the limiter spring pushes up into a pocket in its underside, {GL_ARM:.1f} mm from the pivot.")
    grip = (box(-190, -97, YHB0, YHB1, HF_Z0, HF_TOP)                                 # floor under the lever bar (the old lower grip)
            + box(-190, -97, YHB0, YH - HW_IN, HF_TOP - 0.01, HW_TOP) + box(-190, -97, YH + HW_IN, YHB1, HF_TOP - 0.01, HW_TOP)   # side walls either side of the lever bar
            + box(-190, -171, YHB0, YHB1, LOOP_Z0, HF_Z0 + 0.01)                      # back wall of the finger loop, down to its bottom: holds the limiter spring
            + (box(-178, -114, YHB0, YHB1, LOOP_Z0, HF_Z0 + 0.01) - box(-171, -121, YHB0 - 1, YHB1 + 1, 21 - GD, HF_Z0 + 0.1)))   # finger loop
    # hinge plates (13 Dec night): from the side walls forward along the outside of the frame ears to a boss round the pivot pin. The grip now turns
    # on the 5 mm pivot pin itself, so its radial load costs only pin friction (about 0.2 % of the spring's torque).
    for (hy0, hy1), wy in zip(HINGE_Y, ((YHB0, YH - HW_IN), (YH + HW_IN, YHB1))):
        grip += box(-112, -97, min(hy0, wy[0]), max(hy1, wy[1]), HW_TOP - 6.0, HW_TOP)   # joins the plate to the side wall
        grip += box(-112, PIV[0], hy0, hy1, 54.0, HINGE_ZTOP) + cyly(PIV[0], PIV[1], hy0, hy1, 2 * HINGE_R)
        grip -= cyly(PIV[0], PIV[1], hy0 - 0.1, hy1 + 0.1, 5.3)  # running fit on the pivot pin
    grip -= cylz(GS_X, YH, SS_INS_TOP, HF_TOP + 0.1, GP_HD)     # spring bore down to the insert; the washer on the set screw is the lower seat
    _ihd, _ihdep = ins_hole(3, SS_INS_L)
    grip -= cylz(GS_X, YH, LOOP_Z0 - 0.01, LOOP_Z0 + SS_REC, 6.5)    # access hole (6.5: room for the soldering iron tip): the insert passes through it, the hex key reaches the screw
    grip -= cylz(GS_X, YH, LOOP_Z0 + SS_REC - 0.01, SS_INS_TOP + 0.01, _ihd)  # M3 insert, heat-set from below; the hole opens into the spring bore (melt overflow goes there)
    GSLOTS = []
    for gx, gz in GPINS:                                        # arcs about the pivot: from where the pin bears (the grip cannot open further than the lever) to 0.6 mm past the full give
        rp = math.hypot(gx - PIV[0], gz - PIV[1])
        a0, a1 = -(GSLOT_R - 2.0) / rp, PSI + (0.6 + GSLOT_R - 2.15) / rp   # the pin touches the rest end (end circle round it); 0.6 mm spare past the full give
        pts = [_grip_rot((gx, gz), -a) for a in (a0, (a0 + a1) / 2, a1)]   # pin centre seen from the grip: it turns the other way
        cut = None
        for (px_, pz_) in (pts[0], pts[2]):
            c_ = cyly(px_, pz_, YHB0 - 1, YHB1 + 1, 2 * GSLOT_R)
            cut = c_ if cut is None else cut + c_
        dx_, dz_ = pts[2][0] - pts[0][0], pts[2][1] - pts[0][1]
        cut += Pos((pts[0][0] + pts[2][0]) / 2, YH, (pts[0][1] + pts[2][1]) / 2) * Rot(0, math.degrees(math.atan2(-dz_, dx_)), 0) * Box(math.hypot(dx_, dz_), P["bar_w"] + 2, 2 * GSLOT_R)
        grip -= cut
        GSLOTS.append((gx, gz, rp, pts[0], pts[2]))
    GRIP_LIM = dict(type="rotate", point=[PIV[0], 0, PIV[1]], axis=[0, 1, 0], angle=LEV_ANGLE, lim=PSI_DEG)
    grip = round_grip(grip, -112.0, (YHB0, YHB1), name="moving grip B", rmax=lambda sg: 1.5 if sg[2] < 21 - GD + 0.5 else 3.0)   # the loop's bottom wall is 3.3 mm (it clears the latch knob)
    add(GRIP_NAME, grip, "#e8c35a", G, "print", GRIP_LIM,
        f"Version B. The part the fingers squeeze: lower grip, side walls either side of the lever bar, finger loop, and a hinge plate on each side outside the frame ears: it turns on the lever's pivot pin, "
        f"and pushes the lever only through the limiter spring in its back wall ({GL_SET:.1f} N preload = {F_SET:.0f} N on the card). Beyond that it gives up to {GL_TRAVEL} mm at the spring and then lands on the fixed grip. "
        f"A guide pin in a loose slot holds it at rest against the spring and pulls the lever when a card is pulled off.")
PIN = "#9aa3ad"
PIV_LEN = 32 if LIM else 24                                     # B: the pin also carries the grip's hinge plates outside the ears
add("Lever pivot pin (5 mm)", cyly(PIV[0], PIV[1], YH - PIV_LEN / 2, YH + PIV_LEN / 2, 5.0), PIN, G, "buy", None,
    f"ISO 8734 dowel pin 5 x {PIV_LEN}, pressed into the two frame ears (hole 4.9), turning in the lever (hole 5.3)" + (" and in the moving grip's two hinge plates (5.3)." if LIM else "."))
add("Link pin (4 mm)", cyly(LINK[0], LINK[1], YH - 10, YH + 10, 4.0), PIN, G, "buy", LIFT,
    "ISO 8734 dowel pin 4 x 20, pressed into the two ears of the carriage block (hole 3.9); the lever hole is a slot (4.3 wide) so the lever can swing on its arc.")
if LIM:
    add("Grip guide pin (4 mm, 1)", Compound(children=[cyly(gx, gz, YH - 12, YH + 12, 4.0) for gx, gz in GPINS]), PIN, G, "buy", LEV,
        "ISO 8734 dowel pin 4 x 24, pressed into the lever bar (hole 3.9), in a 5.5 mm arc slot in the moving grip's side walls: holds the grip at rest against the limiter spring and pulls the lever when a card is pulled off; it never carries a radial load.")


def lim_spring(s, give, sm):
    """Limiter spring at stroke s with the grip given `give` (0..1 of GL_TRAVEL): upper end on the lever (turns with it), lower end on the grip (turns PSI * give further).
    Rebuilt at its real length between the two seats, leaning with the sideways shift of the lower seat."""
    tx, tz = rot_lever((GS_X, GS_ZTOP), s)
    bx, bz = rot_lever(_grip_rot((GS_X, GS_ZBOT), PSI * give), s)
    ln = math.hypot(tx - bx, tz - bz)
    ux, uz = (tx - bx) / ln, (tz - bz) / ln
    a_t = math.radians(LEV_ANGLE * s)                            # the seats' normals: the lever's and the grip's
    a_b = a_t + PSI * give
    tilt = lambda a: math.acos(max(-1.0, min(1.0, ux * math.sin(a) + uz * math.cos(a))))
    e_t, e_b = GL_OD / 2 * math.sin(tilt(a_t)), GL_OD / 2 * math.sin(tilt(a_b))   # a tilted flat end touches its seat with one edge: the coil is that much shorter at each end
    loc = Plane(origin=(bx + ux * e_b, YH, bz + uz * e_b), x_dir=(uz, 0, -ux), z_dir=(ux, 0, uz)).location
    if sm == "spec":
        return (GL_OD, GL_WIRE, GL_NT, GL_GRIND, ln - e_t - e_b, loc, "top")
    return loc * helix_spring(GL_OD, GL_WIRE, GL_NT, GL_GRIND, ln - e_t - e_b, sm)


def gl_len(give):
    tx, tz = GS_X, GS_ZTOP
    bx, bz = _grip_rot((GS_X, GS_ZBOT), PSI * give)
    return math.hypot(tx - bx, tz - bz)


if LIM:
    add_spring("Limiter spring, Acxess PC038-360-9000-MW", lambda sm: lim_spring(0.0, 0.0, sm), "#5fa8d3", G, "buy", web_spec=lim_spring(0.0, 0.0, "spec"), motion=
               dict(type="spring", bot=[GS_X, GS_ZBOT], top=[GS_X, GS_ZTOP], point=[PIV[0], 0, PIV[1]], axis=[0, 1, 0], angle=LEV_ANGLE, trot=1, blim=PSI_DEG, r=GL_OD / 2),
               note=f"Any compression spring of about OD 9 (fits a {GP_HD:.2f} mm bore), wire about 1 mm, free length about 33-40 mm, rate about 2 N/mm. Reference: {SPRING_REF}. "
               f"Its preload is set with the M3 set screw under it: with the reference spring {GL_SET:.1f} N at {GL_INST:.1f} mm long ({F_SET:.0f} N on the card); "
               f"the set screw can move its lower end from {SS_TIP_MIN - SS_TIP:+.1f} to {SS_TIP_MAX - SS_TIP:+.1f} mm, i.e. {GL_RATE * (GL_FREE - (GS_ZTOP - SS_TIP_MIN - SS_WASH_T)) * GL_ARM / 34:.0f} to {GL_RATE * (GL_FREE - (GS_ZTOP - SS_TIP_MAX - SS_WASH_T)) * GL_ARM / 34:.0f} N on the card. Stands in the back wall of the finger loop, upper end in a pocket under the lever bar.")
    def _ss(sm):
        from bd_warehouse.fastener import SetScrew
        return put(SetScrew("M3-0.5", SS_LEN, "iso4026", simple=sm), GS_X, YH, SS_TIP - SS_LEN, "-z")
    addf(f"Limiter preload set screw M3 x {SS_LEN}", _ss, "#3d6fb0", G, "buy", GRIP_LIM,
         f"ISO 4026 flat point, in an M3 insert in the bottom of the finger loop's back wall; 1.5 mm hex key from below. Turning it in raises the spring's lower seat: one turn (0.5 mm) "
         f"changes the give-way force by about {GL_RATE * 0.5 * GL_ARM / 34:.1f} N at the card (reference spring). Set on the bench, then a drop of thread locker.")
    add("Spring seat, limiter (printed)", cylz(GS_X, YH, SS_TIP, SS_TIP + SS_WASH_T, SS_WASH_OD), "#c4622d", G, "print", GRIP_LIM,
        f"Printed solid disc, {SS_WASH_OD} x {SS_WASH_T} mm, loose in the spring bore on top of the set screw: the spring's lower end sits on it (the screw's flat point presses on PETG in compression, about 8 MPa).")
    addf("M3 threaded insert, limiter set screw (1)", lambda sm: put(fast("ins", 3, SS_INS_L, sm), GS_X, YH, LOOP_Z0 + SS_REC, "+z"), GOLD, G, "buy", GRIP_LIM,
         "CNC Kitchen M3 x 5.7, heat-set from the underside of the finger loop's back wall, 2 mm up its access hole.")

# ---- grip return spring parts ----------------------------------------------------------------------------------
RS_GRIND = max(0.0, (RS_NT * RS_WIRE - RS_SOLID) / 2)


def ret_spring(s, sm):
    """The return spring at stroke fraction s, rebuilt at its real length between the pocket floor (turns with the lever) and the cap; it leans as the lever turns."""
    g = rs_geometry(s)
    ln = g["L"] - g["e_bot"] - g["e_top"]
    ux, uz = g["u"]
    o = (g["B"][0] + ux * g["e_bot"], YH, g["B"][1] + uz * g["e_bot"])
    loc = Plane(origin=o, x_dir=(uz, 0, -ux), z_dir=(ux, 0, uz)).location
    if sm == "spec":
        return (RS_OD, RS_WIRE, RS_NT, RS_GRIND, ln, loc, "top")
    return loc * helix_spring(RS_OD, RS_WIRE, RS_NT, RS_GRIND, ln, sm)


def rs_force(s):
    return RS_RATE * (RS_FREE - rs_geometry(s)["L"])


add_spring("Return spring, Acxess PC030-375-8500-SST", lambda sm: ret_spring(0.0, sm), "#5fa8d3", G, "buy", web_spec=ret_spring(0.0, "spec"), motion=dict(type="spring", bot=[RS_X, RS_ZF], top=[RS_X, RS_ZCAP], point=[PIV[0], 0, PIV[1]], axis=[0, 1, 0], angle=LEV_ANGLE),
           note=f"Acxess Spring PC030-375-8500-SST, 302 stainless: OD {RS_OD}, wire {RS_WIRE}, free {RS_FREE}, rate {RS_RATE} N/mm, max {RS_FMAX} N (any spring of about this size works). "
           f"Opens the clamp by itself: between the grips at x = {RS_X:g} ({RS_ARM:.0f} mm from the pivot), lower end in a pocket of the {'lever (behind the tower)' if LIM else 'moving grip'}, upper end against the cap, guide pin inside. "
           f"Seated {rs_geometry(0)['L']:.1f} mm ({rs_force(0):.1f} N), open {rs_geometry(1)['L']:.1f} mm ({rs_force(1):.1f} N)"
           + ". Modelled as a coil rebuilt at its real length in every pose (it leans a little as the lever turns).")
_cap = cylz(RS_X, YH, RS_ZCAP, THUMB_Z0, RS_STEM_D) + cylz(RS_X, YH, RS_ZCAP - RS_GUIDE_L, RS_ZCAP + 0.01, RS_GUIDE_D)
_cap -= cyly(RS_X, RS_ZPIN, YH - 6, YH + 6, 4.3)               # running fit for the 4 mm cross pin
add("Return spring cap (printed)", _cap, "#c4622d", G, "print", None,
    f"Plug in the {RS_HOLE_D} mm hole of the fixed grip (stem {RS_STEM_D}, flush with the grip top): its underside is the upper seat of the return spring, its {RS_GUIDE_D} mm x {RS_GUIDE_L:g} mm guide pin stands inside the spring (ID {RS_ID:.2f}). "
    "Held against the spring by the 4 mm cross pin through the 4.3 mm cross hole. Dropped in from the top after the spring.")
add("Return spring cross pin (4 mm)", cyly(RS_X, RS_ZPIN, YH - 10, YH + 10, 4.0), PIN, G, "buy", None,
    "ISO 8734 dowel pin 4 x 20, pressed into the 3.9 mm holes of the fixed grip on both sides, through the cap's 4.3 mm cross hole: keeps the cap down against the spring.")

# ----------------------------------------------------------------- checks
def moved(p, s, design="d2", key="solid"):
    if p["name"].startswith("Return spring,"):
        return ret_spring(s, not THREADS)                          # rebuilt at the real length of this pose, leaning with the lever
    if p["name"].startswith("Limiter spring"):
        return lim_spring(s, 0.0, not THREADS)
    m = motion_of(p, design)
    so = p[key]
    if not m or s == 0:
        return so
    if m["type"] == "translate":
        v = m["vec"]
        return Pos(v[0] * s, v[1] * s, v[2] * s) * so
    ax = Axis(tuple(m["point"]), tuple(m["axis"]))
    return so.rotate(ax, m["angle"] * s)


def vol(a, b):
    try:
        A, B = a.bounding_box(optimal=False), b.bounding_box(optimal=False)
        if (A.min.X > B.max.X - 1e-6 or B.min.X > A.max.X - 1e-6 or A.min.Y > B.max.Y - 1e-6 or B.min.Y > A.max.Y - 1e-6
                or A.min.Z > B.max.Z - 1e-6 or B.min.Z > A.max.Z - 1e-6):
            return 0.0
        op = BRepAlgoAPI_Common(a.wrapped, b.wrapped)            # fuzzy 1 um: plain boolean gives wrong volumes when faces coincide (screw head seats, nut faces)
        op.SetFuzzyValue(1e-3)
        op.Build()
        if not op.IsDone():
            return 0.0
        g = GProp_GProps()
        BRepGProp.VolumeProperties_s(op.Shape(), g)
        return abs(g.Mass())
    except Exception:
        return 0.0


# Designed contacts: the only pairs that may overlap (a press fit, a thread in its insert / nut / tapped hole, a knurled insert melted into its hole,
# a rod glued into its ear). Everything else must overlap 0. (Pairs that are not present in a version are simply never met.)
DESIGNED = {frozenset(p) for p in (
    ("M3 threaded inserts, rail (2)", "Frame + fixed grip (printed)"),            # knurled insert melted into its hole
    ("M3 threaded inserts, rail (2)", "M3 x 8 cap screws, rail (2)"),             # screw thread in the insert
    ("M3 button-head screws, foot rail tab (2)", "Back jaw: 3/16 x 1 in stainless bar"),     # screw thread in the tapped edge of the back jaw
    (N_INS_JAW, "Carriage block (printed)"),
    (N_INS_JAW, N_JAW_SCR),
    ("M4 threaded insert, stop screw (1)", "Frame + fixed grip (printed)"),
    ("M4 threaded insert, stop screw (1)", "Travel stop: grip stop set screw M4 x 16 (adjustable)"),
    ("Travel stop: grip stop set screw M4 x 16 (adjustable)", "Lever + moving grip (printed)"),                   # tip on the moving grip when the card is fully on (the stop)
    ("Travel stop: grip stop set screw M4 x 16 (adjustable)", "Stop washer, M3 (let into the moving grip)"),       # tip on the washer
    ("Grip guide pin (4 mm, 1)", "Lever (printed)"),                            # press fit, hole = d - 0.1
    ("M4 flat-head screws, frame clamp (1 x 30, 2 x 18)", "M4 nuts, frame clamp (2)"),
    ("M4 flat-head screws, frame clamp (1 x 30, 2 x 18)", "M4 nut in the tower slot (1)"),
    ("M3 x 10 cap screws, carriage (4)", "Rail carriage MGN9H"),                  # screw in the carriage's tapped holes
    ("M3 x 30 cap screws, carriage (4)", "Rail carriage MGN9H"),
    ("Lever pivot pin (5 mm)", "Frame + fixed grip (printed)"),                   # press fit, hole = d - 0.1
    ("Link pin (4 mm)", "Carriage block (printed)"),                              # press fit, hole = d - 0.1
    ("Return spring cross pin (4 mm)", "Frame + fixed grip (printed)"),           # press fit, hole = d - 0.1
    ("Latch slide (printed)", "Latch rod, 2 mm 304 stainless"),                   # rod end glued into the slide's ear
    ("Latch pull knob (printed)", "Latch rod, 2 mm 304 stainless"),               # rod end glued into the knob
    ("M3 threaded insert, limiter set screw (1)", "Moving grip with finger loop (printed)"),   # knurled insert melted into its hole
    ("M3 threaded insert, limiter set screw (1)", f"Limiter preload set screw M3 x {SS_LEN}"),
    ("Limiter spring, Acxess PC038-360-9000-MW", "Spring seat, limiter (printed)"),        # the spring's lower end sits on the washer
)}


def deep_solid(p, s):
    """Solid of a tool part in the deep position (tool pushed DEEP further in, latch pulled): the latch parts are LATCH_T back, the spring is compressed."""
    so = moved(p, s, key="chk")
    if p["name"].startswith("Latch spring"):
        so = Pos(0, 0, L * s) * latch_spring_x(LS_PULLED, not THREADS)         # rebuilt at its real pulled length (7.7 mm), not moved rigidly
    elif p["name"].startswith("Latch") and "guide" not in p["name"]:
        so = Pos(-LATCH_T, 0, 0) * so
    return Pos(DEEP, 0, 0) * so


def check(design):
    tool = [p for p in PARTS if p["group"] == design]
    others = [p for p in PARTS if p["group"] in ("env", "card", "screw")]
    res = []
    for s in (0.0, 1.0):
        for i, a in enumerate(tool):
            sa = moved(a, s, design, "chk")
            for b in others + tool[i + 1:]:
                if frozenset((a["name"], b["name"])) in DESIGNED:
                    continue
                v = vol(sa, moved(b, s, design, "chk"))
                if v > 0.02:
                    res.append((design, "open" if s else "closed", a["name"], b["name"], round(v, 2)))
    # the solids inside one part (two screws of a pair, the anvil's two pads ...) must not overlap each other either (13 Dec night)
    for a in tool + [p for p in PARTS if p["group"] == "card"]:
        ss = moved(a, 0.0, design, "chk").solids()
        for i in range(len(ss)):
            for j in range(i + 1, len(ss)):
                v = vol(ss[i], ss[j])
                if v > 0.02:
                    res.append((design, "inside one part", f"{a['name']} [{i}]", f"[{j}]", round(v, 2)))
    return res


def check_deep():
    """Tool pushed to the deep stop with the latch pulled, card already on the board: the position the tool is in when it comes to take a card off
    (and when it lets go of one). Checked with the jaws open and closed. Tool parts against the board and the card, and against each other."""
    res = []
    others = [p for p in PARTS if p["group"] in ("env", "card")]
    tool = [p for p in PARTS if p["group"] == "d2"]
    for s in (0.0, 1.0):
        sol = [deep_solid(a, s) for a in tool]
        for i, (a, sa) in enumerate(zip(tool, sol)):
            for b in others:
                v = vol(sa, b["chk"])              # card and board stay where they are (card seated)
                if v > 0.02:
                    res.append(("deep", "open" if s else "closed", a["name"], b["name"], round(v, 2)))
            for b, sb in zip(tool[i + 1:], sol[i + 1:]):
                if frozenset((a["name"], b["name"])) in DESIGNED:
                    continue
                v = vol(sa, sb)
                if v > 0.02:
                    res.append(("deep", "open" if s else "closed", a["name"], b["name"], round(v, 2)))
    return res


def check_limiter():
    """Version B only. Card seated, lever at the seated position, the moving grip turned PSI further (it has given GL_TRAVEL at the spring), the limiter spring rebuilt
    at its squeezed length. Everything is checked against everything else; the grip may only touch the fixed grip (an overlap of more than 0.02 mm3 is reported)."""
    res = []
    others = [p for p in PARTS if p["group"] in ("env", "card")]
    tool = [p for p in PARTS if p["group"] == "d2"]
    sol = []
    for p in tool:
        if p["name"] == GRIP_NAME or p["name"].startswith(("Spring seat, limiter", "Limiter preload set screw", "M3 threaded insert, limiter")):
            so = p["chk"].rotate(Axis((PIV[0], 0, PIV[1]), (0, 1, 0)), PSI_DEG)   # these ride in the moving grip and turn with it
        elif p["name"].startswith("Limiter spring"):
            so = lim_spring(0.0, 1.0, not THREADS)
        else:
            so = moved(p, 0.0, key="chk")
        sol.append(so)
    for i, (a, sa) in enumerate(zip(tool, sol)):
        for b in others:
            v = vol(sa, b["chk"])
            if v > 0.02:
                res.append(("limiter given", a["name"], b["name"], round(v, 2)))
        for b, sb in zip(tool[i + 1:], sol[i + 1:]):
            if frozenset((a["name"], b["name"])) in DESIGNED:
                continue
            v = vol(sa, sb)
            if v > 0.02:
                res.append(("limiter given", a["name"], b["name"], round(v, 2)))
    gr = next(sa for a, sa in zip(tool, sol) if a["name"] == GRIP_NAME)
    fr = next(p["chk"] for p in tool if p["name"].startswith("Frame"))
    dd = BRepExtrema_DistShapeShape(gr.wrapped, fr.wrapped); dd.Perform()
    return res, dd.Value()


def insert_walls():
    """Smallest plastic wall around every heat-set insert hole: from the hole surface (sides and bottom) to any other cavity or outer face of the printed part
    (the mouth is excluded). Method: exact minimum distance from the hole to every other face of the part (faces touching the hole, i.e. its own walls and the mouth face, are skipped). Returns rows."""
    FR, BL = "Frame + fixed grip (printed)", "Carriage block (printed)"
    reg = []                                                                     # (part, label, M, x, y, z mouth, axis, hole d, hole depth)
    for rz in RAILZ:
        reg.append((FR, f"rail insert z={rz:g}", 3, -52.0, YC, rz, "-x", ihd3, ihdep3))
    if not LIM:
        reg.append((FR, "grip-stop insert", 4, GSTOP[0], GSTOP[1], GS_ZB, "+z", ihd4s, ihdep4s))
    for hx in JAWX:
        reg.append((BL, f"jaw insert x={hx:g}", 4, hx, YC, ZF1, "+z", ihd4, ihdep4))
    if LIM:
        _h, _d = ins_hole(3, SS_INS_L)
        reg.append((GRIP_NAME, "limiter set-screw insert", 3, GS_X, YH, LOOP_Z0 + SS_REC, "+z", _h, SS_INS_L + 0.01))
    rows = []
    for pn, lab, d, x, y, z, ax, hd, dep in reg:
        part = next(p for p in PARTS if p["name"] == pn)["solid"]

        def cyl(dia, extra):
            if ax == "-x":
                return cylx(y, z, x - dep - extra, x, dia)
            if ax == "-z":
                return cylz(x, y, z - dep - extra, z, dia)
            return cylz(x, y, z, z + dep + extra, dia)
        hole = cyl(hd, 0.0)

        wall = 3.0
        for f in part.faces():                                                   # exact distance from the hole to every other face of the part
            dd = BRepExtrema_DistShapeShape(hole.wrapped, f.wrapped)
            dd.Perform()
            if dd.IsDone() and dd.Value() > 1e-4:
                fb = f.bounding_box()                                            # faces wholly on the mouth side (an access hole leading to the mouth) are not walls
                if (ax == "+z" and fb.max.Z <= z + 1e-3) or (ax == "-z" and fb.min.Z >= z - 1e-3) or (ax == "-x" and fb.min.X >= x - 1e-3):
                    continue
                wall = min(wall, dd.Value())
        lo = wall
        rows.append((pn.split(" (")[0], lab, f"M{d}", hd, dep, lo, INS_WALL_MIN[d]))
    return rows


def print_fastener_table():
    """Screw table. grip = what the head and the nut / insert mouth clamp; engagement = thread length in the nut / insert / tapped hole;
    margin = from the screw tip to the bottom of the insert hole (or to the 3.0 mm thread depth of the MGN9H carriage)."""
    rows = []
    zt = lambda ln, head_top: head_top + ln                                           # tip z of a screw that hangs up from a flat head
    # clamp screws: head top at ZB0 + 0.1, nut on the foot rail sheet (or in the tower slot)
    for hx, hy, ln in CLAMP:
        tip = ZB0 + HEAD_IN + ln
        nz = NUT_Z if hx == CLAMP[0][0] else 0.3 + FOOT_T
        rows.append((f"clamp x={hx:g}", f"M4x{ln} ISO 10642", f"back jaw + frame + foot sheet{' + tower' if hx == CLAMP[0][0] else ''} = {nz - ZB0:.1f} (to the nut face)",
                     f"nut 3.2 full, {tip - (nz + 3.2):.2f} mm of thread out of the nut (need >= 1.05)", "-"))
    if not LIM:
        top, tip = GS_ZB - 6.0 + 16.0, GS_ZB - 6.0
        eng = min(top, GS_ZB + 8.1) - GS_ZB
        rows.append(("grip stop", "M4x16 ISO 4026", "set screw, tip 6.0 below the fixed grip (on the moving grip when the card is fully on)", f"{eng:.2f} in the M4x8.1 insert (1.5 d = 6.0)", f"top {76.0 - top:.2f} below the grip's top face (hex key from above)"))
    tip = ZF0 + HEAD_IN_JAW + 12
    rows.append((f"jaw screws ({NJ})", "M4x12 ISO 10642", f"front jaw {P['bar_t']:.3f}", f"{tip - ZF1:.2f} in the M4x8.1 insert (8.1 long)", f"{ZF1 + ihdep4 - tip:.2f} to hole bottom"))
    rows.append(("rail screws (2)", "M3x8 ISO 4762", "rail floor 3.0 (head in 3.5 counterbore)", f"{-49.0 - 8 - (-52.0 - 5.7) + 5.7 - 0:.2f} in the M3x5.7 insert".replace(f"{-49.0 - 8 - (-52.0 - 5.7) + 5.7:.2f}", f"{-52.0 - (-49.0 - 8):.2f}"), f"{(-49.0 - 8) - (-52.0 - ihdep3):.2f} to hole bottom"))
    rows.append(("foot rail tab (2)", "M3x8 ISO 7380-1", f"tab {FOOT_T:.2f} + washer 0.5 = {FOOT_T + 0.5:.2f}", f"{8 - FOOT_T - 0.5:.2f} in the tapped edge of the back jaw (hole 6.5 deep)", f"{6.5 - (8 - FOOT_T - 0.5):.2f} to the hole bottom"))
    tip = CAR_HEAD - CAR_LEN
    rows.append(("carriage screws (4)", f"M3x{CAR_LEN} ISO 4762", f"carriage block {CAR_HEAD + 42:.1f}", f"{-42 - tip:.2f} in the MGN9H thread (3.0 deep)", f"{tip - (-45.0):.2f} to the 3.0 mm limit"))
    w = [max(len(r[i]) for r in rows) for i in range(5)]
    print("FASTENERS (version %s)" % ("B" if LIM else "A"))
    for r in rows:
        print("  " + " | ".join(r[i].ljust(w[i]) for i in range(5)))


def card3d_parts():
    """The real SRAM card (card3d/sram_card_tool_frame.step, built from the KiCad file) as display parts, grouped like the pages show them."""
    CARD3D = []
    _c3 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "card3d", "sram_card_tool_frame.step")
    if os.path.exists(_c3):
        from build123d import import_step
        _kids = {k.label: k for k in import_step(_c3).children}
        _grp = [("SRAM card PCB (from KiCad)", ["PCB"], "#5b3b8c"), ("U1 SRAM", ["U1"], "#22252b"), ("U2 regulator", ["U2"], "#22252b"),
                ("J1 80-pin receptacle", ["J1"], "#e8e2cf"), ("J2 Molex", ["J2"], "#f4f1e6"),
                ("SRAM card: resistors and LED", ["R1", "R2", "R3", "R4", "R5", "R6", "D1"], "#d8d2bd"),
                ("SRAM card: capacitors and U3", ["C1", "C2", "C3", "C4", "C5", "U3"], "#6b4f3a")]
        for nm, labs, col in _grp:
            sol = [_kids[l] for l in labs if l in _kids]
            if sol:
                CARD3D.append(dict(name=nm, solid=Compound(children=sol), color=col, group="card", kind="ref", motion=LIFT,
                                   note="From the KiCad layout (INA226 variant). J3 and TP1/TP2/TP3/TP11 are not fitted on cards installed with this tool.", opacity=1.0))
    return CARD3D

if __name__ == "__main__":
    hits = check("d2")
    print("INTERFERENCES (working position, card in the tool):", len(hits))
    for h in hits:
        print("  ", h)
    hd = check_deep()
    print("INTERFERENCES (deep position, latch pulled, card on the board):", len(hd))
    for h in hd:
        print("  ", h)
    if LIM:
        ho, gap = check_limiter()
        print(f"INTERFERENCES (limiter given {GL_TRAVEL} mm, grip on the fixed grip):", len(ho))
        for h in ho:
            print("  ", h)
        print(f"limiter given: moving grip to the fixed grip {gap:.3f} mm (0 = it has landed)")

    lim = P["gap"] - P["stub"]
    top_open = ZF1G + L
    print(f"front jaw top, open: {top_open:.2f}  limit {lim:.2f}  clearance {lim - top_open:.2f}")
    print(f"far hook over a mounted card, jaws open: hook bottom {HOOK_Z + L:.2f}, tallest part {S + T + P['tallest']:.2f}")
    print(f"behind the board: back jaw reaches {-T - ZB0:.2f} mm from the board back")
    if LIM:
        _g0, _g1 = gl_len(0.0), gl_len(1.0)
        _f0, _f1 = GL_RATE * (GL_FREE - _g0), GL_RATE * (GL_FREE - _g1)
        _hand = lambda F: F * GL_ARM / abs(RS_HAND_X - PIV[0])
        print(f"limiter (grip): reference spring at x = {GS_X:g} ({GL_ARM:.1f} mm from the pivot); installed {_g0:.2f} mm = {_f0:.2f} N -> gives at {_f0 * GL_ARM / 34:.1f} N on the card "
              f"(hand at the grip centre {_hand(_f0):.1f} N); given {GL_TRAVEL} mm: {_g1:.2f} mm = {_f1:.2f} N -> at most {_f1 * GL_ARM / 34:.1f} N on the card; "
              f"maker's suggested max {GL_FMAX} N / {GL_DMAX} mm: load {_f1 / GL_FMAX * 100:.0f} %, deflection {GL_FREE - _g1:.2f} mm = {(GL_FREE - _g1) / GL_DMAX * 100:.0f} %; "
              f"{_g1 - GL_SOLID:.1f} mm above solid; grip turn {PSI_DEG:.3f} deg; grip walls top {HW_TOP:.2f} (fixed grip 63.0), floor top {HF_TOP:.2f} (lever bar {KB_Z0}); "
              f"lower seat z {GS_ZBOT:.2f} ({GS_ZBOT - LOOP_Z0:.2f} mm of floor), sideways shift of the lower seat {abs(_grip_rot((GS_X, GS_ZBOT), PSI)[0] - GS_X):.2f} mm (upper pocket {GP_KD} for {GL_OD})")
        for gx, gz, rp, p0, p1 in GSLOTS:
            print(f"  guide pin x {gx:g} z {gz:g}: radius {rp:.1f} about the pivot, arc {math.hypot(p1[0] - p0[0], p1[1] - p0[1]):.2f} mm between end centres (pin bears at the rest end)")
        print(f"  grip side walls {YB1 - YC - HW_IN:.1f} mm thick (lever bar {2 * KB_W:g} wide); lever bar bending at the drop with the full spring force: "
              f"{_f1 * (abs(GS_X) - 96) * ((KB_Z1 - KB_Z0) / 2) / (2 * KB_W * (KB_Z1 - KB_Z0) ** 3 / 12):.1f} MPa")
    # ---- springs (helical coils)
    ls_b = next(p for p in PARTS if p["name"].startswith("Latch spring"))["solid"].bounding_box()
    print(f"latch spring: Acxess PC015-125-18000-MW, {LS_NT} coils (estimated), rate {LS_RATE} N/mm (formula with {LS_N:.1f} active coils: {SPR_G * LS_WIRE ** 4 / (8 * (LS_OD - LS_WIRE) ** 3 * LS_N):.2f}), "
          f"solid {LS_SOLID} mm; closed {LS_INST:.1f} mm = {LS_RATE * (LS_FREE - LS_INST):.2f} N ({LS_INST - LS_SOLID:.1f} mm before solid); pulled {LS_PULLED:.1f} mm = {LS_RATE * (LS_FREE - LS_PULLED):.2f} N "
          f"({LS_PULLED - LS_SOLID:.2f} mm above solid); maker's suggested max {LS_FMAX} N / {LS_DMAX} mm: pulled load {LS_RATE * (LS_FREE - LS_PULLED) / LS_FMAX * 100:.0f} %, "
          f"pulled deflection {LS_FREE - LS_PULLED:.2f} mm = {(LS_FREE - LS_PULLED) / LS_DMAX * 100:.0f} %; pin {LS_PIN_D} mm in ID {LS_OD - 2 * LS_WIRE:.2f}: {(LS_OD - 2 * LS_WIRE - LS_PIN_D) / 2:.2f} mm per side; model length {ls_b.size.X:.2f} mm")
    _fj = next(p for p in PARTS if p["name"].startswith("Front jaw"))["solid"]
    _ls = next(p for p in PARTS if p["name"].startswith("Latch spring"))["solid"]
    _dd = BRepExtrema_DistShapeShape(_ls.wrapped, _fj.wrapped); _dd.Perform()
    _lsd = next(p for p in PARTS if p["name"].startswith("Latch spring"))
    _dd2 = BRepExtrema_DistShapeShape(deep_solid(_lsd, 0.0).wrapped, (Pos(DEEP, 0, 0) * _fj).wrapped); _dd2.Perform()
    print(f"latch spring: clearance to the front jaw {_dd.Value():.3f} mm (latch closed), {_dd2.Value():.3f} mm (latch pulled, spring {LS_PULLED:.1f} mm long)")
    # ear walls: plastic round the 2.1 mm rod hole
    _ear = next(p for p in PARTS if p["name"].startswith("Latch slide"))["solid"]
    _ez0, _ey1, _ey0 = ROD_Z - 1.05 - EAR_WALL, ROD_Y + 1.05 + EAR_WALL, 9.8
    print(f"latch slide ear: box y {_ey0}..{_ey1:.2f}, z {_ez0:.2f}..{ZF0 - 0.3:.2f}, x {EAR_X0:g}..{EAR_X1:.1f}; rod hole 2.1 at y {ROD_Y}, z {ROD_Z}, 6 mm deep from x = {EAR_X0:g}; walls: below {ROD_Z - 1.05 - _ez0:.2f}, "
          f"outer side {_ey1 - (ROD_Y + 1.05):.2f}, inner side {ROD_Y - 1.05 - _ey0:.2f}, above {ZF0 - 0.3 - (ROD_Z + 1.05):.2f}, end {EAR_OUT_X1 - (EAR_X0 + ROD_L_IN):.2f} mm (inner half on to x = {EAR_X1:.1f}, y <= {EAR_IN_Y1:.1f}); foot rail leg starts x = {FOOT_LEG_X0:g}; rod to the rail carriage corner "
          f"{math.hypot(ROD_Y - (YC + 10), ROD_Z - 6.0) - 1.0:.3f} mm clear, to the foot rail sheet {ROD_Z - 1.0 - (0.3 + FOOT_T):.2f} mm clear, ear to the foot rail sheet {_ez0 - (0.3 + FOOT_T):.2f} mm")
    # ---- return spring
    _fh = abs(RS_HAND_X - PIV[0])
    print(f"return spring: Acxess PC030-375-8500-SST at x = {RS_X:g} (arm {RS_ARM:.0f} mm from the pivot), pocket floor z = {RS_ZF} (depth {RS_TOP - RS_ZF:.1f} mm in the {'lever' if LIM else 'moving grip'}), cap underside z = {RS_ZCAP}; free {RS_FREE}, solid {RS_SOLID}, "
          f"rate {RS_RATE} N/mm, maker's max {RS_FMAX} N / {RS_DMAX} mm; pocket {RS_PK_X1 - RS_PK_X0:.1f} x {RS_POCKET_W:.1f} mm")
    for _s, _nm in [(0.0, "seated (closed)"), (1.0, "open")]:
        _g = rs_geometry(_s)
        _F = rs_force(_s)
        print(f"  {_nm:16s} length {_g['L']:.2f} mm (solid + {_g['L'] - RS_SOLID:.1f}, free - {RS_FREE - _g['L']:.1f}), force {_F:.2f} N = {_F / RS_FMAX * 100:.0f} % of the maker's max load, "
              f"deflection {RS_FREE - _g['L']:.1f} mm = {(RS_FREE - _g['L']) / RS_DMAX * 100:.0f} % of max; hand at x = {RS_HAND_X:g}: {_F * RS_ARM / _fh:.2f} N; at the jaw: {_F * RS_ARM / 34.0:.1f} N (card pull-off 40 N); tilt {_g['tilt']:.1f} deg")
    # ---- thumb loop strength: 18 N through the loop, PETG
    _F, _w = 18.0, 25.4
    _L = (THUMB_IN[1] - THUMB_IN[0]) + 7.0                       # span between the centre lines of the two side walls (50 + 7)
    _M = _F * _L / 4                                             # top wall as a simply supported beam, force in the middle (worst case)
    _sig_top = 6 * _M / (_w * 7.0 ** 2)
    # grip beam next to the loop: moment of the force at the loop centre about the section where the channel starts (x = -126) and about the tower (x = -70)
    _xc = (THUMB_X0 + THUMB_X1) / 2
    def _sec(x):
        ceil_ = ARM_TOP + 0.8
        hb = 76 - 63.0
        ch = (ceil_ - 63.0) if -126 <= x <= -70 else 0.0
        wch = 13.2 if ch else 0.0
        A1 = _w * hb; y1 = hb / 2; I1 = _w * hb ** 3 / 12
        A2 = wch * ch; y2 = ch / 2; I2 = wch * ch ** 3 / 12
        yc = (A1 * y1 - A2 * y2) / (A1 - A2)
        I = I1 + A1 * (y1 - yc) ** 2 - (I2 + A2 * (y2 - yc) ** 2)
        return I, max(hb - yc, yc)
    _sig_grip = max(_F * abs(xx - _xc) * _sec(xx)[1] / _sec(xx)[0] for xx in (-125.0, -75.0))
    print(f"thumb loop: opening {THUMB_IN[1] - THUMB_IN[0]:g} x {THUMB_H:g} mm, walls 7 mm, R{THUMB_R:g} inner corners, x {THUMB_X0:g}..{THUMB_X1:g} (finger loop: same), top z = {THUMB_Z0 + THUMB_H + 7:g}; "
          f"18 N on the top wall (PETG): top wall bending {_sig_top:.1f} MPa, side walls tension {_F / 2 / (7.0 * _w):.2f} MPa; grip beam (worst of x = -125 and x = -75, channel section) bending {_sig_grip:.1f} MPa "
          f"(PETG tensile about 40 MPa, layers across the load about half that)")
    # ---- stiffness: pushing a card on (front and back jaw bars), pulling one off (front jaw bar and foot rail)
    I = P["bar_w"] * P["bar_t"] ** 3 / 12
    E = 193e3
    for F, what in ((72.0, "push 72 N (connector maximum)"), (40.0, "pull 40 N (assumed, to be measured)")):
        Lc = 77.0
        print(f"jaw bar, {what}: tip sag {F * Lc ** 3 / (3 * E * I):.2f} mm, stress {F * Lc * (P['bar_t'] / 2) / I:.0f} MPa")
    # (the foot rail's strength: finite elements, fea/foot_rail_fea.py, and the force analysis)

    print("INSERT WALLS (version %s): part | insert | size | hole d | hole depth | smallest wall | CNC Kitchen minimum" % ("B" if LIM else "A"))
    for r in insert_walls():
        print(f"  {r[0]} | {r[1]} | {r[2]} | {r[3]:.1f} | {r[4]:.1f} | {r[5]:.2f}{' (>= 3.0)' if r[5] >= 3.0 else ''} | {r[6]}{'   BELOW MINIMUM' if r[5] < r[6] - 0.005 else ''}")
    # ---- fastener table: every screw with what it clamps, thread engagement and the margin to the end of its hole
    print_fastener_table()

    # ---- the real SRAM card, built from the KiCad board file (card3d/make_card3d.py): used in the web pages and the STEP in place of the
    #      card's boxes. The interference checks keep the boxes (each is the part's footprint at its full height, so they are on the safe side);
    #      card3d/check_card3d.py runs the same checks with the real card (12 Dec: 0 hits in every pose, both versions).
    CARD3D = card3d_parts()
    SHOWN = ([p for p in PARTS if not (CARD3D and p["group"] == "card")]) + CARD3D

    # ---- exports. The web pages use plain shanks (viewer_data.json); the STEP always has the threaded fasteners.
    # 13 Dec (evening): the pages show the real parts. Screws, nuts, set screws and inserts are the threaded bd_warehouse solids (the same as the STEP);
    # springs are real coils (spring_mesh: the wire on the same centre line as the STEP's helix) with, per vertex, the height of the wire's centre line (u),
    # so that a page can compress or stretch a coil along its axis without squashing the wire.
    from OCP.gp import gp_Pnt, gp_Vec
    data = dict(params=P, parts=[])
    for p in SHOWN:
        extra = {}
        if p.get("web_spec") is not None:
            od, wire, nt, grind, ln, loc, fix = p["web_spec"]
            Vl, tris, U = spring_mesh(od, wire, nt, grind, ln)
            tr = loc.wrapped.Transformation()
            flat = []
            for (x, y, z) in Vl:
                q = gp_Pnt(x, y, z).Transformed(tr); flat += [round(q.X(), 3), round(q.Y(), 3), round(q.Z(), 3)]
            o = gp_Pnt(0, 0, 0).Transformed(tr); ax = gp_Vec(0, 0, 1).Transformed(tr)
            extra = dict(sp=dict(o=[round(o.X(), 4), round(o.Y(), 4), round(o.Z(), 4)], a=[round(ax.X(), 6), round(ax.Y(), 6), round(ax.Z(), 6)], len0=round(ln, 4), fix=fix),
                         u=[round(u, 3) for u in U])
            v_, t_ = flat, [i for t3 in tris for i in t3]
        else:
            if p.get("fastener"):
                sol = p["build"](False)                                   # threaded
                verts, tris = sol.tessellate(0.05, 0.4)
            else:
                verts, tris = p.get("web", p.get("chk", p["solid"])).tessellate(0.08 if p not in CARD3D else 0.06, 0.3 if p not in CARD3D else 0.6)
            v_, t_ = [round(c, 3) for vv in verts for c in (vv.X, vv.Y, vv.Z)], [i for tr in tris for i in tr]
        if p.get("fastener"): extra["fast"] = 1
        data["parts"].append(dict(name=p["name"], color=p["color"], group=p["group"], kind=p["kind"], motion=p["motion"], note=p["note"],
                                  opacity=p["opacity"], v=v_, t=t_, **extra))
    json.dump(data, open(os.path.join(OUT, "viewer_data.json"), "w"), separators=(",", ":"))
    kids = []
    for p in SHOWN:
        s_ = p["build"](False) if p.get("build") is not None and not THREADS else p["solid"]
        c = Compound(children=[s_]) if not isinstance(s_, Compound) else s_
        c.label = p["name"]
        c.color = Color(p["color"])
        kids.append(c)
    export_step(Compound(label="sram_tool", children=kids), os.path.join(OUT, "sram_tool.step"))
    os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)
    import shutil
    shutil.rmtree(os.path.join(OUT, "stl")); os.makedirs(os.path.join(OUT, "stl"))
    deep = next(p["solid"] for p in PARTS if p["name"].startswith("Deep stop"))
    for p in PARTS:
        if p["group"] == "d2" and p["kind"] == "print" and not p["name"].startswith("Deep stop"):   # the deep stop is printed as part of the frame
            sol = (p["solid"] + deep).clean() if p["name"].startswith("Frame") else p["solid"]
            safe = "".join(ch if ch.isalnum() else "_" for ch in p["name"].split("(")[0].split(":")[0].strip()).strip("_")
            export_stl(sol, os.path.join(OUT, "stl", safe + ".stl"), tolerance=0.02)
    print("exported to", OUT)
