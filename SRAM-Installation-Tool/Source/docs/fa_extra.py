"""Force analysis, part 2: the parts and joints that docs/force_analysis.tex does not check (far hook, latch slide, tongue and
guide, glue joints, pads and anvil, card, deep stop and depth-stop tooth, carriage-block ears, finger and thumb loops,
return-spring cap and cross pin, limiter-spring seats, landing and stop contacts).

    SRAM_THREADS=0 python3 docs/fa_extra.py            both versions: builds the model twice (A, then B; about 10 s each with
                                                     SRAM_THREADS=0), then the checks, the figures and the LaTeX section
    python3 docs/fa_extra.py --calc                    checks, figures and LaTeX only, from the geometry already in docs/fa/extra_*.json
    SRAM_THREADS=0 python3 docs/fa_extra.py --model A|B one version's geometry only

Writes docs/fa/extra_A.json, docs/fa/extra_B.json (geometry read from the model + every check), docs/fa/fig_extra_*.pdf,
docs/fa_extra_section.tex (the section that fa_tex.py \\inputs into force_analysis.tex, before the references).  Every dimension comes from the solids of sram_tool.py
(sections cut from them, bounding boxes of their features) or from its constants; every load from the inputs below and
from docs/fa_calc.py (the existing analysis)."""
import os, sys, json, math, subprocess

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "fa")

# ------------------------------------------------------------------------------------------------ inputs (assumptions)
IN = dict(
    F_pull=40.0,          # N, pull-off force of the card (assumed, as in force_analysis; the data sheet gives only 8 N minimum)
    F_push_x=50.0,        # N, a user pushing the tool along x against the board edge
    F_knob=20.0,          # N, a hard pull on the latch knob against its stop
    F_sq=150.0,           # N, hard squeeze (as in force_analysis)
    SF=3.0,               # required factor of safety on ordinary materials
    Sy_304=205.0,         # MPa, 304 annealed, minimum yield (jaws, hook, rod)
    S_petg=36.0,          # MPa, printed PETG, in the layer plane (PolyMax PETG-ESD, X-Y)
    S_petg_z=20.0,        # MPa, printed PETG, across the layers (PolyMax PETG-ESD, Z)
    S_epoxy=3.0,          # MPa, epoxy on PETG, lap shear, low end of 3-5 MPa (assumed; used for shear and, as an upper bound, for tension)
    S_braze=100.0,        # MPa, silver braze on stainless, conservative (assumed)
    S_fr4=345.0,          # MPa, FR-4 flexural strength, low end of the usual 345-480 MPa (IPC-4101 laminates)
    E_fr4=22e3,           # MPa, FR-4 flexural modulus, typical
    E_petg=2000.0, nu_petg=0.38,
    A2_70_proof=450.0,    # MPa, A2-70 screws
    As_M2=2.07,           # mm2, M2 tensile stress area
    setscrew_dp=2.5,      # mm, ISO 4026 M4 flat point diameter (max)
)


def allow(S):
    return S / IN["SF"]


# ================================================================================================ 1. geometry from the model
def model_step(V):
    os.environ["SRAM_VARIANT"] = "limiter" if V == "B" else "plain"
    os.environ["SRAM_THREADS"] = "0"
    sys.path.insert(0, ROOT); os.chdir(ROOT)
    _a = sys.argv; sys.argv = ["x", "/tmp/fa_extra_model_" + V]; os.makedirs(sys.argv[1], exist_ok=True)
    import sram_tool as ST
    sys.argv = _a
    from build123d import Box, Pos
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    part = lambda pre: next(p for p in ST.PARTS if p["name"].startswith(pre))
    sol = lambda pre: part(pre)["solid"]

    def cut(s, region):
        x0, x1, y0, y1, z0, z1 = region
        return s & (Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0))

    def section(s, normal, pos, bend, region=None):
        """Section of solid s by the plane normal = pos, optionally only inside region (x0, x1, y0, y1, z0, z1).
        Area, centroid along `bend`, second moment about the centroidal axis normal to `bend`, section modulus, extent."""
        k = "xyz".index(normal); b = "xyz".index(bend)
        th = 0.02
        if region is not None:
            s = cut(s, region)
            if s is None or s.volume == 0:
                return None
        slab = Pos(*[pos if i == k else 0 for i in range(3)]) * Box(*[th if i == k else 2000 for i in range(3)])
        s = s & slab
        if s is None or s.volume == 0:
            return None
        faces = [f for f in s.faces() if abs(abs([f.normal_at().X, f.normal_at().Y, f.normal_at().Z][k]) - 1) < 1e-6
                 and [f.center().X, f.center().Y, f.center().Z][k] > pos]
        A = S = I0 = 0.0; lo, hi = 1e9, -1e9; ext = [[1e9, -1e9], [1e9, -1e9], [1e9, -1e9]]
        for f in faces:
            Vt, T = f.tessellate(0.002, 0.05)
            for t in T:
                P = [[Vt[i].X, Vt[i].Y, Vt[i].Z] for i in t]
                o = [i for i in range(3) if i != k]
                (u1, w1), (u2, w2), (u3, w3) = [(p[o[0]], p[o[1]]) for p in P]
                a = abs((u2 - u1) * (w3 - w1) - (u3 - u1) * (w2 - w1)) / 2
                c1, c2, c3 = [p[b] for p in P]
                A += a; S += a * (c1 + c2 + c3) / 3; I0 += a / 6 * (c1 * c1 + c2 * c2 + c3 * c3 + c1 * c2 + c2 * c3 + c3 * c1)
                for p in P:
                    lo, hi = min(lo, p[b]), max(hi, p[b])
                    for i in range(3):
                        ext[i] = [min(ext[i][0], p[i]), max(ext[i][1], p[i])]
        if A == 0:
            return None
        cg = S / A; I = I0 - A * cg * cg
        return dict(A=A, cg=cg, I=I, Z=I / max(hi - cg, cg - lo), ext=ext)

    def bb(s, region=None):
        if region is not None:
            s = cut(s, region)
        b = s.bounding_box()
        return [[b.min.X, b.max.X], [b.min.Y, b.max.Y], [b.min.Z, b.max.Z]]

    def dist(a, b):
        d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped); d.Perform()
        return d.Value()

    g = dict(version=V)
    g["const"] = dict(S=ST.S, T=ST.T, ZF0=ST.ZF0, ZF1=ST.ZF1, ZB1=ST.ZB1, HOOK_Z=ST.HOOK_Z, LEDGE_TOP=ST.LEDGE_TOP, CARD_X0=ST.CARD_X0, CARD_X1=ST.CARD_X1,
                      DEEP=ST.DEEP, LATCH_T=ST.LATCH_T, SLIDE_FACE=ST.SLIDE_FACE, SL_Y1=ST.SL_Y1, LS_X0=ST.LS_X0, LS_Y=ST.LS_Y, LS_Z=ST.LS_Z,
                      LS_RATE=ST.LS_RATE, LS_FREE=ST.LS_FREE, LS_INST=ST.LS_INST, LG_TOP=ST.LG_TOP, EAR_X0=ST.EAR_X0, EAR_X1=ST.EAR_X1,
                      EAR_OUT_X1=ST.EAR_OUT_X1, EAR_IN_Y1=ST.EAR_IN_Y1, EAR_IN_Z0=ST.EAR_IN_Z0, ROD_Y=ST.ROD_Y, ROD_Z=ST.ROD_Z, ROD_L_IN=ST.ROD_L_IN,
                      ROD_LEN=ST.ROD_LEN, KNOB_X1=ST.KNOB_X1, BX=ST.BX, YB0=ST.YB0, YB1=ST.YB1, YC=ST.YC, YH=ST.YH, YHB0=ST.YHB0, YHB1=ST.YHB1,
                      CB_EAR=ST.CB_EAR, LINK=list(ST.LINK), PIV=list(ST.PIV), FOOT_T=ST.FOOT_T, LEG_TOP=ST.LEG_TOP,
                      RS_X=ST.RS_X, RS_ZPIN=ST.RS_ZPIN, RS_ZCAP=ST.RS_ZCAP, RS_HOLE_D=ST.RS_HOLE_D, RS_STEM_D=ST.RS_STEM_D, RS_GUIDE_D=ST.RS_GUIDE_D,
                      RS_GUIDE_L=ST.RS_GUIDE_L, RS_OD=ST.RS_OD, RS_WIRE=ST.RS_WIRE, RS_ZF=ST.RS_ZF, THUMB_Z0=ST.THUMB_Z0, THUMB_IN=list(ST.THUMB_IN),
                      THUMB_X=[ST.THUMB_X0, ST.THUMB_X1], THUMB_H=ST.THUMB_H, LOOP_Z0=ST.LOOP_Z0, GD=ST.GD, RS_F_seat=ST.rs_force(0.0),
                      GSTOP=list(ST.GSTOP) if not ST.LIM else None, HOLD=[list(h) for h in ST.HOLD], STROKE=ST.L)
    # ---- card and connector
    pcb = sol("SRAM card PCB"); g["pcb"] = section(pcb, "x", 30.0, "z"); g["pcb_bb"] = bb(pcb)
    g["j1"] = bb(sol("J1 80-pin"))
    # ---- far hook: ledge (cut at the leg's inner face), leg (cut between ledge and tab), tab (cut at the jaw: the braze area)
    hook = sol("Far hook"); g["hook_bb"] = bb(hook)
    yl = (-10.5, 10.5)
    g["hook_ledge"] = section(hook, "x", ST.CARD_X1 - 0.05, "z", (80, 90, *yl, 0, ST.LEDGE_TOP + 0.01))
    g["hook_ledge_bb"] = bb(hook, (80, ST.CARD_X1 + 0.001, *yl, 0, ST.LEDGE_TOP + 0.01))
    zleg = (ST.LEDGE_TOP + 6.9) / 2
    g["hook_leg"] = section(hook, "z", zleg, "x", (80, 90, *yl, 0, 20)); g["hook_leg_z"] = zleg
    g["hook_tab"] = section(hook, "z", ST.ZF0 - 0.05, "x", (ST.CARD_X1, 95, -20, 20, 0, 20))   # the face that is brazed under the jaw (the tab)
    g["hook_tab_bb"] = bb(hook, (ST.CARD_X1 + 1.6, 95, -20, 20, 0, 20))
    # ---- latch slide: tongue, body, tooth, ear
    sl = sol("Latch slide"); g["slide_bb"] = bb(sl)
    g["tongue"] = section(sl, "x", ST.CARD_X0 + 0.05, "z", (ST.CARD_X0, 20, -20, 20, -1, ST.LEDGE_TOP + 0.001))
    g["tongue_bb"] = bb(sl, (5, 20, -20, 20, 0, ST.LEDGE_TOP - 0.001))
    g["body_x"] = {f"{x:g}": section(sl, "x", x, "z") for x in (5.0, 8.0, 10.0, 12.0)}
    g["tooth_bb"] = bb(sl, (-5, 0.5, -20, 20, -10, ST.LEDGE_TOP - 0.01))
    g["tooth_root"] = section(sl, "z", ST.LEDGE_TOP - 0.05, "x", (-5, 0.5, -20, 20, -10, ST.LEDGE_TOP))
    g["ear_bar"] = section(sl, "x", -20.0, "y")                     # the ear's inner half between the outer half and the body (rod pull)
    g["ear_bar_z"] = section(sl, "x", -20.0, "z")
    # ---- latch guide: strap, walls, spring seat, glue footprint
    gu = sol("Latch guide"); g["guide_bb"] = bb(gu)
    g["strap_bb"] = bb(gu, (0, 6, 3.0, ST.SL_Y1 + 0.3 - 0.001, -10, ST.LEDGE_TOP))
    g["strap_y"] = section(gu, "y", (3.0 + ST.SL_Y1) / 2, "z", (0, 6, -20, 20, -10, 20))
    g["guide_x"] = section(gu, "x", 2.75, "z")
    # the walls alone (below the glue flanges, which run along their outer faces at the top)
    g["walls"] = dict(rhic=bb(gu, (-39.0, 0.4, 1.0, 2.95, -10, ST.LG_TOP - 1.05)), scrod=bb(gu, (-35, 0.4, ST.SL_Y1 + 0.1, ST.SL_Y1 + 1.7, -10, ST.LEG_TOP + 0.25)))
    g["flanges"] = dict(rhic=bb(gu, (-45, 20, -5, 1.55, -10, 20)), scrod=bb(gu, (-45, 20, ST.SL_Y1 + 1.55, 25, -10, 20)))
    g["seat"] = bb(gu, (-50, ST.LS_X0, -20, 20, -10, 20))
    g["glue"] = section(gu, "z", ST.LG_TOP - 0.05, "x")
    g["glue_rhic"] = section(gu, "z", ST.LG_TOP - 0.05, "x", (-45, 20, -20, 3.0, -10, 20))
    g["glue_scrod"] = section(gu, "z", ST.LG_TOP - 0.05, "x", (-45, 20, ST.SL_Y1 + 0.1, 20, -10, 20))
    g["glue_seat"] = section(gu, "z", ST.LG_TOP - 0.05, "x", (-45, ST.LS_X0, -20, 20, -10, 20))      # seat, RHIC wall and its flange: one glued footprint
    g["seat_only"] = bb(gu, (-45, ST.LS_X0, 3.0, 20, -10, 20))
    # latch stop: how far the slide can be pulled back before it meets the guide (sweep in 0.1 mm steps)
    stop = None
    for k in range(40, 120):
        dx = k / 10
        if (Pos(-dx, 0, 0) * sl & gu).volume > 1e-4:
            stop = dx; break
    g["latch_stop"] = stop
    if stop is not None:
        hit = Pos(-stop, 0, 0) * sl & gu
        g["latch_stop_hit"] = bb(hit)
    # ---- push pads: the faces on the card, and what they touch
    pads = sol("Push pads")
    zc = ST.S + ST.T
    g["pads_contact"] = section(pads, "z", zc + 0.05, "x", (-50, 100, -20, 20, -10, zc + 0.1))
    g["pads_on_card"] = {n: section(pads, "z", zc + 0.05, "x", (x0, x1, -20, 20, -10, zc + 0.1)) for n, x0, x1 in (("A", 40, 60), ("B", 70, 86), ("C", 14, 30))}
    g["pads_dist"] = {p["name"]: dist(pads, p["chk"]) for p in ST.PARTS if p["group"] == "card"}
    # ---- anvil pad
    an = sol("Anvil pad")
    g["anvil_contact"] = section(an, "z", -ST.T - 0.05, "x")
    g["anvil_big"] = section(an, "z", -ST.T - 0.05, "x", (40, 90, -20, 20, -20, 0))
    g["anvil_glue"] = section(an, "z", ST.ZB1 + 0.15, "x")
    g["anvil_bb"] = bb(an)
    # ---- deep stop fingers
    ds = sol("Deep stop"); g["deep_bb"] = bb(ds)
    g["fingers"] = [section(ds, "x", -7.0, "z", (-20, 0, y0, y1, -20, 20)) for y0, y1 in ((0, 5), (9, 15))]
    # ---- carriage block: the link-pin ears and what holds them to the block
    cb = sol("Carriage block"); g["cb_bb"] = bb(cb)
    ears = dict(minus=(ST.YH - 10, ST.YH - ST.CB_EAR), plus=(ST.YH + ST.CB_EAR, ST.YH + 10))
    g["cb_ears"] = {}
    for n, (y0, y1) in ears.items():
        g["cb_ears"][n] = dict(y=[y0, y1], above=section(cb, "z", 49.05, "y", (-40, -15, y0 - 0.001, y1 + 0.001, 40, 70)),
                               below=section(cb, "z", 48.95, "y", (-40, -15, y0 - 0.001, y1 + 0.001, 40, 70)),
                               bb=bb(cb, (-40, -15, y0 - 0.001, y1 + 0.001, 49.0, 70)))
    g["cb_body_y"] = bb(cb, (-45, -5, -20, 25, 20, 48.9))[1]
    # the frame's pivot ears, the same check (for comparison)
    fr = sol("Frame +")
    fe = dict(minus=(ST.YHB0, ST.YHB0 + 6.2), plus=(ST.YHB1 - 6.2, ST.YHB1))
    g["frame_ears"] = {n: dict(below=section(fr, "z", 51.0, "y", (-70, -52, y0 - 0.001, y1 + 0.001, 40, 70)),
                               above=section(fr, "z", 53.0, "y", (-70, -52, y0 - 0.001, y1 + 0.001, 40, 70))) for n, (y0, y1) in fe.items()}
    # ---- return spring: the frame above the cross pin, the cap
    g["rs_top"] = bb(fr, (ST.RS_X - 3, ST.RS_X + 3, ST.YH + ST.RS_HOLE_D / 2 + 0.2, ST.YH + 9.8, ST.RS_ZPIN, 120))[2]
    g["rs_pin_hole_y"] = [ST.YH + 4.0, ST.YHB1]
    cap = sol("Return spring cap"); g["cap_bb"] = bb(cap)
    g["cap_below_hole"] = ST.RS_ZPIN - 2.15 - ST.RS_ZCAP
    # ---- finger loop (bottom wall) and thumb loop (top wall), sections at the loop's middle
    xm = (ST.THUMB_IN[0] + ST.THUMB_IN[1]) / 2
    grip = sol("Moving grip") if ST.LIM else sol("Lever + moving grip")
    g["loop_x"] = xm
    g["finger_bottom"] = section(grip, "x", xm, "z", (-200, -100, -20, 30, -10, 21 - ST.GD + 0.5))
    g["thumb_top"] = section(fr, "x", xm, "z", (-200, -100, -20, 30, ST.THUMB_Z0 + ST.THUMB_H - 0.5, 120))
    g["loop_span"] = (ST.THUMB_IN[1] - ST.THUMB_IN[0]) + 7.0
    # ---- version A: grip stop set screw on the moving grip; version B: landing corner, limiter seats
    if ST.LIM:
        g["landing"] = dict(wall_w=ST.YHB1 - (ST.YH + ST.HW_IN), radii=[r for (n, sg, r) in ST.ROUNDED if n == "moving grip B" and abs(sg[0] + 190.0) < 1e-3])
        g["lim_roof"] = dict(t=ST.KB_Z1 - ST.GS_ZTOP, d=ST.GP_KD, bar_w=2 * ST.KB_W)
        g["lim_floor"] = dict(t=ST.GS_ZBOT - ST.LOOP_Z0, d=ST.GP_HD)
        g["gl"] = dict(od=ST.GL_OD, wire=ST.GL_WIRE)
    if ST.LIM:
        g["landing"]["edges"] = [[sg[2], r] for (n, sg, r) in ST.ROUNDED if n == "moving grip B" and abs(sg[0] + 190.0) < 1e-3]
    # print orientation of the printed parts: the largest flat face goes on the bed (printed-parts sheet), so the layers are normal to it
    from build123d import GeomType
    orient = {}
    for p in ST.PARTS:
        if p["group"] == "d2" and p["kind"] == "print":
            fl = [f for f in p["solid"].faces() if f.geom_type == GeomType.PLANE]
            f = max(fl, key=lambda f: f.area); n = f.normal_at()
            orient[p["name"]] = dict(area=f.area, normal="xyz"[max(range(3), key=lambda i: abs([n.X, n.Y, n.Z][i]))])
    g["orient"] = orient
    # pocket floor of the return spring
    lev =sol("Lever (printed)") if ST.LIM else sol("Lever + moving grip")
    g["rs_floor"] = ST.RS_ZF - bb(lev, (ST.RS_X - 1, ST.RS_X + 1, ST.YH - 1, ST.YH + 1, -10, ST.RS_ZF))[2][0]
    json.dump(dict(geo=g), open(os.path.join(OUT, f"extra_{V}.json"), "w"), indent=1, default=float)
    print("geometry", V, "written")




# ================================================================================================ 2. the checks
def f(x, d=1):
    s = f"{x:,.{d}f}".replace(",", "{\\,}")
    return s.replace("-", "$-$") if x < 0 else s


def m(x, d=1):
    return f"{x:,.{d}f}".replace(",", "\\,")


def rect(b, h):
    """rectangle b wide, h deep (bending across h): A, I, Z"""
    return dict(A=b * h, I=b * h ** 3 / 12, Z=b * h * h / 6)


def ring_plate(P, a, b, t, nu):
    """simply supported circular plate, radius a, thickness t, total load P on a ring of radius b: the largest bending stress
    (at the centre region, where M_r = M_theta).  Kirchhoff plate; M = P/(4 pi) [(1+nu) ln(a/b) + (1-nu)(a^2-b^2)/(2a^2)]."""
    M = P / (4 * math.pi) * ((1 + nu) * math.log(a / b) + (1 - nu) * (a * a - b * b) / (2 * a * a))
    return 6 * M / t ** 2, M


def calc_extra():
    sys.path.insert(0, HERE)
    from fa_calc import calc
    C = calc()
    GA = json.load(open(os.path.join(OUT, "extra_A.json")))["geo"]
    GB = json.load(open(os.path.join(OUT, "extra_B.json")))["geo"]
    g, k = GA, GA["const"]
    R = dict(IN=IN)
    rows = []                                                       # every check

    def layers(gv, name):
        """allowable direction: the frame, lever and grips are printed on their side (printed-parts sheet); every other part with its largest flat face down"""
        if name.startswith(("Frame", "Lever", "Moving grip", "Deep stop")):
            return "y"
        if name.startswith("Latch guide"):
            return "z"          # printed glue face down (printed-parts sheet and prototype kit): layers parallel to the glue face
        return gv["orient"][next(n for n in gv["orient"] if n.startswith(name))]["normal"]

    def add(key, part, case, ver, sig, S, mat, sec, eq="", fix=None, note=""):
        fos = S / sig if sig > 0 else float("inf")
        r = dict(key=key, part=part, case=case, ver=ver, sig=sig, S=S, allow=S / IN["SF"], mat=mat, fos=fos, ok=fos >= IN["SF"], sec=sec, eq=eq, note=note)
        if fix:
            fix["fos"] = fix["S"] / fix["sig"] if fix["sig"] > 0 else float("inf")
            r["fix"] = fix
        rows.append(r)
        return r

    Sp, Sz, Se, Ss = IN["S_petg"], IN["S_petg_z"], IN["S_epoxy"], IN["Sy_304"]
    PL, PZ = "PETG, in the layers", "PETG, across the layers"

    def petg(gv, part, stress_dir):
        return (Sp, PL) if layers(gv, part) != stress_dir else (Sz, PZ)

    # ---------------------------------------------------------------- loads from the existing analysis
    FcA, FnA = IN_F = 72.0, C["A"]["seated"]["Fn"]
    FcB, FnB = C["B"]["Fc1"], C["pins"]["B"]["Fn"]
    r0 = C["link"][0]["r"]
    Cstop = float(C["A"]["stop"]["C"])
    Cland = max(float(r["sq"][IN["F_sq"]]["C"]) for r in C["B"]["hands"]); xland = max(C["B"]["hands"], key=lambda r: r["sq"][IN["F_sq"]]["C"])["xh"]
    R["loads"] = dict(FcA=FcA, FnA=FnA, FcB=FcB, FnB=FnB, r0=r0, Cstop=Cstop, Cland=Cland, xland=xland)
    F = IN["F_pull"]

    # ---------------------------------------------------------------- 2.1 pull-off: the card between the far hook and the latch tongue
    j0, j1 = g["j1"][0]
    xJ = (j0 + j1) / 2
    xh = (g["hook_ledge_bb"][0][0] + k["CARD_X1"]) / 2             # middle of the ledge's overlap under the card
    xt = (k["CARD_X0"] + g["tongue_bb"][0][1]) / 2                  # middle of the tongue's overlap
    span = xh - xt
    H_nom = F * (xJ - xt) / span; T_nom = F - H_nom
    H_max = F * (j1 - xt) / span; T_max = F * (xh - j0) / span
    w = F / (j1 - j0)
    xs = [xt + i * span / 400 for i in range(401)]
    def Mcard(x, T=T_nom):
        return T * (x - xt) - w * (max(0.0, min(x, j1) - j0)) * ((x - j0) - max(0.0, min(x, j1) - j0) / 2) if x > j0 else T * (x - xt)
    Ms = [Mcard(x) for x in xs]; iM = max(range(len(Ms)), key=lambda i: Ms[i])
    pcb = g["pcb"]
    sig_card = Mcard(j0) / pcb["Z"]                                # at the near end of J1: inside J1 the receptacle body stiffens the card
    R["split"] = dict(xh=xh, xt=xt, xJ=xJ, j0=j0, j1=j1, span=span, H_nom=H_nom, T_nom=T_nom, H_max=H_max, T_max=T_max, w=w,
                      M_card=Ms[iM], x_Mmax=xs[iM], M_j0=Mcard(j0), card_Z=pcb["Z"], card_I=pcb["I"], card_w=pcb["ext"][1][1] - pcb["ext"][1][0],
                      sig_card=sig_card, strain=sig_card / IN["E_fr4"] * 1e6, xs=xs, Ms=Ms, Ms_max=[Mcard(x, T_max) for x in xs])
    sp = R["split"]
    add("card_pull", "SRAM card (FR-4), bending between hook and tongue", "pull-off 40 N", "A, B", sig_card, IN["S_fr4"], "FR-4, flexural", "split",
        note=f"strain {sig_card / IN['E_fr4'] * 1e6:.0f} $\\mu\\varepsilon$")

    # ---------------------------------------------------------------- 2.2 far hook (machined 304, as modelled)
    led, leg, tab = g["hook_ledge"], g["hook_leg"], g["hook_tab"]
    a_l = k["CARD_X1"] - xh
    M_l = H_max * a_l; sig_l = M_l / led["Z"]; tau_l = 1.5 * H_max / led["A"]
    e_leg = leg["cg"] - xh; sig_leg = H_max / leg["A"] + H_max * e_leg / leg["Z"]
    e_tab = tab["cg"] - xh; sig_tab = H_max / tab["A"] + H_max * e_tab / tab["Z"]
    R["hook"] = dict(a_l=a_l, M_l=M_l, sig_l=sig_l, tau_l=tau_l, led=led, leg=leg, tab=tab, e_leg=e_leg, sig_leg=sig_leg, e_tab=e_tab, sig_tab=sig_tab,
                     t_led=led["ext"][2][1] - led["ext"][2][0], w_led=led["ext"][1][1] - led["ext"][1][0], t_leg=leg["ext"][0][1] - leg["ext"][0][0],
                     tab_x=tab["ext"][0], tab_y=tab["ext"][1], ledge_x=g["hook_ledge_bb"][0])
    add("hook_ledge", f"Far hook: ledge ({led['ext'][2][1] - led['ext'][2][0]:.2f} mm), bending at the leg", "pull-off, all on the hook", "A, B", sig_l, Ss, "304 annealed", "hook")
    add("hook_ledge_tau", "Far hook: ledge, shear", "pull-off, all on the hook", "A, B", tau_l, 0.577 * Ss, "304, shear yield", "hook")
    add("hook_leg", f"Far hook: leg ({leg['ext'][0][1] - leg['ext'][0][0]:.2f} mm), tension + bending", "pull-off, all on the hook", "A, B", sig_leg, Ss, "304 annealed", "hook")
    add("hook_braze", "Far hook: brazed tab under the jaw", "pull-off, all on the hook", "A, B", sig_tab, IN["S_braze"], "silver braze (assumed)", "hook")
    # cheaper hooks
    t_bar = 3 / 16 * 25.4
    t_l2 = t_bar - (k["ZF0"] - k["LEDGE_TOP"])
    blk_led = rect(led["ext"][1][1] - led["ext"][1][0], t_l2)
    sig_l2 = H_max * a_l / blk_led["Z"]
    x_o = tab["ext"][0][1]; x_s = (k["CARD_X1"] + x_o) / 2
    T_scr = H_max * (x_o - xh) / (x_o - x_s); T1 = T_scr / 2
    proof_M2 = IN["As_M2"] * IN["A2_70_proof"]
    Le = t_bar - 0.75
    tau_thr = T1 / (0.5 * math.pi * 2.0 * Le)
    t_s = 0.0375 * 25.4                                             # 20 gauge sheet
    Ri = t_s
    z_tab_flat = 88.5 - (k["CARD_X1"] + 2 * Ri + t_s)
    a_L = (x_o + t_s / 2) - xh
    sL = rect(led["ext"][1][1] - led["ext"][1][0], t_s)
    sig_L_led = H_max * a_L / sL["Z"]; sig_L_leg = H_max / sL["A"] + H_max * a_L / sL["Z"]
    R["hook_alt"] = dict(t_bar=t_bar, t_l2=t_l2, z_bot=k["ZF0"] - t_bar, sig_l2=sig_l2, x_o=x_o, x_s=x_s, T_scr=T_scr, T1=T1, proof_M2=proof_M2,
                         Le=Le, tau_thr=tau_thr, t_s=t_s, flat_tab=z_tab_flat, a_L=a_L, sig_L_led=sig_L_led, sig_L_leg=sig_L_leg,
                         sig_body=H_max / (3.4 * 20) + H_max * (x_s - xh) / rect(20, x_o - k["CARD_X1"])["Z"])

    # ---------------------------------------------------------------- 2.3 latch: tongue, slide, strap, walls, glue, seat, rod, ear, tooth
    o_sl = layers(g, "Latch slide"); o_gu = layers(g, "Latch guide")
    ton = g["tongue"]; c_t = ton["ext"][1][1] - ton["ext"][1][0]; t_t = ton["ext"][2][1] - ton["ext"][2][0]
    a_t = (g["tongue_bb"][0][1] - k["CARD_X0"]) / 2
    St, mt = petg(g, "Latch slide", "z")                            # tongue bending stress is along x: in the layers unless layers are normal to x
    St, mt = (Sp, PL) if o_sl != "x" else (Sz, PZ)
    for nm, T in (("design", T_nom), ("upper bound", T_max)):
        s_ = T * a_t / ton["Z"]
        add(f"tongue_{nm}", f"Latch tongue ({t_t:.2f} mm), bending at the shoulder", f"pull-off, {nm} ({T:.1f} N)", "A, B", s_, St, mt, "latch")
    L_j = k["CARD_X0"] - g["tongue_bb"][0][0]
    Sj, mj = (Sz, PZ) if o_sl == "z" else (Sp, PL)
    sig_j = T_nom * a_t / (c_t * L_j ** 2 / 6) + T_nom / (c_t * L_j)
    add("tongue_joint", "Latch tongue to slide body (layer joint)", f"pull-off, design ({T_nom:.1f} N)", "A, B", sig_j, Sj, mj, "latch")
    # slide body as a lever: the tongue load in front, the strap's front edge as fulcrum, the ear's rear top corner on the jaw
    x_f = g["strap_bb"][0][1]; x_r = k["EAR_X0"]
    body = g["body_x"]["5"]
    for nm, T in (("design", T_nom), ("upper bound", T_max)):
        add(f"body_{nm}", "Latch slide body, bending over the strap", f"pull-off, {nm} ({T:.1f} N)", "A, B", T * (xt - x_f) / body["Z"], *((Sp, PL) if o_sl != "x" else (Sz, PZ)), "latch")
    # strap between the guide walls
    L_s = g["walls"]["scrod"][1][0] - g["walls"]["rhic"][1][1]
    c_s = k["SL_Y1"] - g["tongue_bb"][1][0]
    sy = g["strap_y"]; b_s = sy["ext"][0][1] - sy["ext"][0][0]; t_s0 = sy["ext"][2][1] - sy["ext"][2][0]
    z_s = (sy["ext"][2][0] + sy["ext"][2][1]) / 2
    t_w = min(g["walls"]["rhic"][1][1] - g["walls"]["rhic"][1][0], g["walls"]["scrod"][1][1] - g["walls"]["scrod"][1][0])
    h_w = k["LG_TOP"] - z_s
    b_eff = min(g["guide_bb"][0][1], x_f + h_w) - max(g["walls"]["scrod"][0][0], g["strap_bb"][0][0] - h_w)
    L_c = L_s + t_w
    def strap(T, ts, wf, wall_t=None):
        W = T * (1 + (xt - x_f) / (x_f - x_r))
        Ib = b_s * ts ** 3 / 12; Zb = b_s * ts ** 2 / 6
        Ic = b_eff * t_w ** 3 / 12
        kc, kb = 4 * Ic / h_w, 2 * Ib / L_c
        DF = kc / (kc + kb)
        FEM = W * (3 * L_s ** 2 - c_s ** 2) / (24 * L_s)
        Mj = DF * FEM
        return dict(T=T, W=W, R_rear=W - T, Ib=Ib, Zb=Zb, Ic=Ic, kc=kc, kb=kb, DF=DF, FEM=FEM, Mj=Mj, M_ss=W * (2 * L_s - c_s) / 8,
                    sig=Mj / Zb, sig_ss=W * (2 * L_s - c_s) / 8 / Zb,
                    sig_wall=(W / 2) / (b_eff * t_w) + Mj / (b_eff * t_w ** 2 / 6),
                    sig_glue=(W / 2) / (b_eff * wf) + (Mj / 2) / (b_eff * wf ** 2 / 6), ts=ts, wf=wf,
                    flange=flange_root(W / 2, Mj / 2, wf), flange_s=flange_root(W / 2, Mj / 2, wf_s, tf_s, t_ws))
    # glue footprint of each wall: the wall plus its glue flange (outside it: the tension side of the wall's moment at the glue line)
    fl = g["flanges"]; wl = g["walls"]
    t_wr = wl["rhic"][1][1] - wl["rhic"][1][0]; t_ws = wl["scrod"][1][1] - wl["scrod"][1][0]
    wf_r = wl["rhic"][1][1] - fl["rhic"][1][0]; wf_s = fl["scrod"][1][1] - wl["scrod"][1][0]
    tf_r = fl["rhic"][2][1] - fl["rhic"][2][0]; tf_s = fl["scrod"][2][1] - fl["scrod"][2][0]
    def flange_root(N, M, wf, tf=None, tw=None):
        """the flange as a cantilever from the wall's outer face, pulled down by the glue's tension over it (linear across the footprint,
        largest at the outer edge): bending moment per mm of length at its root, and the stress there"""
        tf = tf_r if tf is None else tf; tw = t_wr if tw is None else tw
        n = 400; m = 0.0
        for i in range(n):
            y = tw + (wf - tw) * (i + 0.5) / n
            sg = N / (b_eff * wf) + M / (b_eff * wf ** 2 / 6) * (2 * y / wf - 1)
            m += max(sg, 0.0) * (y - tw) * (wf - tw) / n
        return dict(m=m, sig=6 * m / tf ** 2, tf=tf, w=wf - tw)
    wf_min = min(wf_r, wf_s)
    s0 = strap(T_nom, t_s0, wf_min); s0m = strap(T_max, t_s0, wf_min)
    R["strap"] = dict(L_s=L_s, c_s=c_s, b_s=b_s, t_s=t_s0, z_s=z_s, t_w=t_w, h_w=h_w, b_eff=b_eff, L_c=L_c, x_f=x_f, x_r=x_r,
                      nom=s0, max=s0m, wf_r=wf_r, wf_s=wf_s, tf_r=tf_r, tf_s=tf_s, t_wr=t_wr, t_ws=t_ws)
    Sg_s, mg_s = (Sz, PZ) if o_gu == "y" else (Sp, PL)              # strap bending stress is along y
    Sg_w, mg_w = (Sz, PZ) if o_gu == "z" else (Sp, PL)              # wall bending stress is along z
    Sg_f, mg_f = (Sz, PZ) if o_gu == "y" else (Sp, PL)              # flange bending stress is along y
    add("strap", f"Latch guide strap ({t_s0:.1f} mm), bending between the walls", f"pull-off, design ({T_nom:.1f} N)", "A, B", s0["sig"], Sg_s, mg_s, "latch")
    add("strap_max", "Latch guide strap, bending", f"pull-off, upper bound ({T_max:.1f} N)", "A, B", s0m["sig"], Sg_s, mg_s, "latch")
    add("walls", f"Latch guide walls ({t_w:.1f} mm), tension + bending", f"pull-off, design ({T_nom:.1f} N)", "A, B", s0["sig_wall"], Sg_w, mg_w, "latch")
    add("walls_max", "Latch guide walls, tension + bending", f"pull-off, upper bound ({T_max:.1f} N)", "A, B", s0m["sig_wall"], Sg_w, mg_w, "latch")
    add("glue_guide", f"Glue, latch guide walls and flanges ({wf_min:.1f} mm) to the jaw (peel)", f"pull-off, design ({T_nom:.1f} N)", "A, B", s0["sig_glue"], Se, "epoxy on PETG (assumed)", "latch")
    add("glue_guide_max", "Glue, latch guide walls and flanges to the jaw (peel)", f"pull-off, upper bound ({T_max:.1f} N)", "A, B", s0m["sig_glue"], Se, "epoxy on PETG (assumed)", "latch")
    for nm, sv in (("design", s0), ("upper bound", s0m)):
        sfx = "" if nm == "design" else "_max"
        add("flange_r" + sfx, f"Glue flange, RHIC side ({tf_r:.2f} mm), bending at the wall", f"pull-off, {nm} ({sv['T']:.1f} N)", "A, B", sv["flange"]["sig"], Sg_f, mg_f, "latch")
        add("flange_s" + sfx, f"Glue flange, SCROD side ({tf_s:.2f} mm), bending at the wall", f"pull-off, {nm} ({sv['T']:.1f} N)", "A, B", sv["flange_s"]["sig"], Sg_f, mg_f, "latch")
    # latch stop: the tongue's back face reaches the strap's front face
    stop = g["tongue_bb"][0][0] - x_f
    Fk = IN["F_knob"]
    z_c = (k["HOOK_Z"] + g["strap_bb"][2][1]) / 2
    sig_stop_j = Fk / (c_t * L_j) + Fk * (k["LEDGE_TOP"] - z_c) / (c_t * L_j ** 2 / 6)
    add("tongue_stop", "Latch tongue to slide body, knob pulled to the stop", f"knob {Fk:.0f} N", "A, B", sig_stop_j, Sj, mj, "latch")
    Zs_x = t_s0 * b_s ** 2 / 6
    sig_stop_s = Fk * (2 * L_s - c_s) / 8 / Zs_x
    add("strap_stop", "Latch guide strap, knob pulled to the stop", f"knob {Fk:.0f} N", "A, B", sig_stop_s, *((Sp, PL) if o_gu != "x" else (Sz, PZ)), "latch")
    # latch spring force at the stop, seat and its glue
    k_ls = k["LS_RATE"]; F_ls_stop = k_ls * (k["LS_FREE"] - (k["LS_INST"] - stop))
    seat = g["seat_only"]; t_seat = seat[0][1] - seat[0][0]; gs = g["glue_seat"]; w_seat = gs["ext"][1][1] - gs["ext"][1][0]
    arm_seat = k["LG_TOP"] - k["LS_Z"]
    Mseat = F_ls_stop * arm_seat
    sig_seat_glue = Mseat / gs["Z"] + F_ls_stop / gs["A"]
    add("glue_seat", f"Glue, latch-spring seat ({t_seat:.1f} mm, with the RHIC wall) to the jaw (peel)", f"spring at the stop ({F_ls_stop:.1f} N)", "A, B", sig_seat_glue, Se, "epoxy on PETG (assumed)", "latch")
    Sseat, mseat = (Sz, PZ) if o_gu == "z" else (Sp, PL)
    add("seat", "Latch-spring seat, bending at the glue line", f"spring at the stop ({F_ls_stop:.1f} N)", "A, B", Mseat / gs["Z"], Sseat, mseat, "latch")
    # the ear's inner half: the bar that carries the rod's pull to the slide body
    eb, ebz = g["ear_bar"], g["ear_bar_z"]
    e_y = k["ROD_Y"] - eb["cg"]; e_z = ebz["cg"] - k["ROD_Z"]
    def ear_sig(Fx, A, Zy, Zz, ey, ez):
        return Fx / A + Fx * ey / Zy + Fx * ez / Zz
    sig_ear = ear_sig(Fk, eb["A"], eb["Z"], ebz["Z"], e_y, e_z)
    sig_ear_sp = ear_sig(F_ls_stop, eb["A"], eb["Z"], ebz["Z"], e_y, e_z)
    R["ear"] = dict(e_y=e_y, e_z=e_z, A=eb["A"], Zy=eb["Z"], Zz=ebz["Z"], y=eb["ext"][1], z=eb["ext"][2])
    add("ear_bar", "Latch slide: ear bar to the body", f"knob {Fk:.0f} N, at the stop", "A, B", sig_ear, *((Sp, PL) if o_sl != "x" else (Sz, PZ)), "latch")
    add("ear_bar_spring", "Latch slide: ear bar to the body", f"latch spring only ({F_ls_stop:.1f} N)", "A, B", sig_ear_sp, Sp, PL, "latch")
    # rod
    A_rod = math.pi * 2.0 ** 2 / 4
    add("rod", "Latch rod (2 mm 304), tension", f"knob {Fk:.0f} N", "A, B", Fk / A_rod, Ss, "304 annealed", "latch")
    tau_rod = Fk / (math.pi * 2.0 * k["ROD_L_IN"])
    add("glue_rod", "Glue, latch rod in the ear and in the knob (6 mm)", f"knob {Fk:.0f} N", "A, B", tau_rod, Se, "epoxy on PETG (assumed)", "latch")
    L_b = k["EAR_X0"] - k["KNOB_X1"]
    I_rod = math.pi * 2.0 ** 4 / 64
    Pcr = math.pi ** 2 * 193e3 * I_rod / (2 * L_b) ** 2
    add("rod_buckle", "Latch rod, buckling (knob pushed in, free end)", f"knob {Fk:.0f} N", "A, B", Fk, Pcr, "Euler load (N)", "latch")
    # depth-stop tooth: the board edge pushes it back against the latch spring until the board reaches the deep stop
    tr = g["tooth_root"]; gap_tooth = 0.0 - g["tooth_bb"][0][1]
    travel = k["DEEP"] - gap_tooth
    F_tooth = k_ls * (k["LS_FREE"] - (k["LS_INST"] - travel))
    arm_tooth = k["LEDGE_TOP"] - (-k["T"] / 2)
    sig_tooth = F_tooth * arm_tooth / tr["Z"]
    Stooth, mtooth = (Sz, PZ) if o_sl == "z" else (Sp, PL)
    t_tooth = tr["ext"][0][1] - tr["ext"][0][0]; w_tooth = tr["ext"][1][1] - tr["ext"][1][0]
    R["tooth"] = dict(gap=gap_tooth, travel=travel, F=F_tooth, arm=arm_tooth, Z=tr["Z"], t=t_tooth, w=w_tooth, F_break=Stooth * tr["Z"] / arm_tooth)
    add("tooth", f"Depth-stop tooth ({t_tooth:.1f} mm), bending", f"board edge, latch spring ({F_tooth:.1f} N)", "A, B", sig_tooth, Stooth, mtooth, "latch")
    # latch shoulder on the card edge
    F_ls_closed = k_ls * (k["LS_FREE"] - k["LS_INST"])
    add("shoulder", "Latch shoulder on the card's near edge (bearing)", f"latch spring ({F_ls_closed:.1f} N)", "A, B", F_ls_closed / (c_t * k["T"]), Sp, PL, "latch")
    R["latch"] = dict(c_t=c_t, t_t=t_t, a_t=a_t, Z_t=ton["Z"], L_j=L_j, sig_j=sig_j, body_Z=body["Z"], stop=stop,
                      z_c=z_c, sig_stop_j=sig_stop_j, Zs_x=Zs_x, sig_stop_s=sig_stop_s, F_ls_stop=F_ls_stop, F_ls_closed=F_ls_closed, t_seat=t_seat,
                      w_seat=w_seat, arm_seat=arm_seat, Mseat=Mseat, sig_seat_glue=sig_seat_glue, sig_ear=sig_ear, A_seat=gs["A"], Z_seat=gs["Z"], L_b=L_b, Pcr=Pcr,
                      o_sl=o_sl, o_gu=o_gu, latch_stop_model=g["latch_stop"])

    # ---------------------------------------------------------------- 2.4 squeeze side: pads, card, anvil, carriage-block ears
    pa = g["pads_on_card"]["A"]; pb = g["pads_on_card"]["B"]; pc = g["pads_contact"]
    sig_pads = FcB / pc["A"]; sig_padB = FcB / pb["A"]
    add("pads", "Push pads (ESD PETG), compression, all on pad B", f"B, {FcB:.1f} N", "B", sig_padB, Sz, "PETG, across the layers", "squeeze")
    # card across its width over the connector: the part of pad B outside J1 is a cantilever from J1's side
    yb0 = pb["ext"][1][0]; jy0 = g["j1"][1][0]
    lpB = pb["ext"][0][1] - pb["ext"][0][0]; wpB = pb["ext"][1][1] - pb["ext"][1][0]
    q = FcB / (lpB * wpB)
    over = jy0 - yb0
    Mq = q * over ** 2 / 2
    sig_q = 6 * Mq / k["T"] ** 2
    add("card_sq", "SRAM card, bending across, beside the connector", f"B, {FcB:.1f} N all on pad B", "B", sig_q, IN["S_fr4"], "FR-4, flexural", "squeeze",
        note=f"strain {sig_q / IN['E_fr4'] * 1e6:.0f} $\\mu\\varepsilon$")
    an = g["anvil_big"]
    add("anvil", "Anvil pad (ESD PETG), compression", f"B, {FcB:.1f} N", "B", FcB / an["A"], Sz, "PETG, across the layers", "squeeze")
    # carriage-block ears
    e_p = g["cb_ears"]["plus"]; e_m = g["cb_ears"]["minus"]
    y_ov = g["cb_body_y"][1] - e_p["y"][0]
    xw = e_p["bb"][0][1] - e_p["bb"][0][0]
    A_ov = xw * y_ov; Z_ov = xw * y_ov ** 2 / 6
    e_ov = (e_p["y"][0] + e_p["y"][1]) / 2 - (e_p["y"][0] + y_ov / 2)
    ears = {}
    for v, Fn in (("A", FnA), ("B", FnB)):
        Fe = Fn / 2
        s_ov = Fe / A_ov + Fe * e_ov / Z_ov
        tE = e_m["y"][1] - e_m["y"][0]
        s_ok = Fe / e_m["below"]["A"] + Fe * (tE / 2) / e_m["below"]["Z"]
        s_pl = Fe / e_p["below"]["A"] + Fe * (tE / 2) / e_p["below"]["Z"]
        ears[v] = dict(Fe=Fe, s_ov=s_ov, s_ok=s_ok, s_pl=s_pl)
    Sb, mb = (Sp, PL) if layers(g, "Carriage block") != "z" else (Sz, PZ)
    R["ears"] = dict(y_ov=y_ov, xw=xw, A_ov=A_ov, Z_ov=Z_ov, e_ov=e_ov, A_ear=e_m["below"]["A"], Z_ear=e_m["below"]["Z"], t_ear=e_m["y"][1] - e_m["y"][0],
                     A_pl=e_p["below"]["A"], Z_pl=e_p["below"]["Z"], ext_pl=e_p["below"]["ext"],
                     body_y=g["cb_body_y"], plus_y=e_p["y"], minus_y=e_m["y"], v=ears)
    add("cb_ear_plus", "Carriage block, $+y$ link-pin ear, root", f"B, {FcB:.1f} N on the card", "A, B", ears["B"]["s_pl"], Sb, mb, "squeeze")
    add("cb_ear_minus", "Carriage block, $-y$ link-pin ear, root", f"B, {FcB:.1f} N on the card", "A, B", ears["B"]["s_ok"], Sb, mb, "squeeze")

    # ---------------------------------------------------------------- 2.5 deep stop, loops, return spring, seats, contacts
    fi = min(g["fingers"], key=lambda s: s["A"])
    e_f = (-k["T"] / 2) - fi["cg"]
    Fx = IN["F_push_x"]
    sig_f = Fx / fi["A"] + Fx * abs(e_f) / fi["Z"]
    w_f = fi["ext"][1][1] - fi["ext"][1][0]
    add("finger", "Deep-stop finger, all of the push on one", f"push along x {Fx:.0f} N", "A, B", sig_f, Sp, PL, "other")
    add("finger_bear", "Deep-stop finger on the board edge (bearing)", f"push along x {Fx:.0f} N", "A, B", Fx / (w_f * k["T"]), Sp, PL, "other")
    xl = g["loop_x"]; a_loop = C["geo"]["P"][0] - xl
    Fh = F * r0 / a_loop
    loopL = g["loop_span"]
    for v, gv in (("A", GA), ("B", GB)):
        s_ = Fh * loopL / 4 / gv["finger_bottom"]["Z"]
        add(f"loop_{v}", f"Finger loop, bottom wall ({gv['finger_bottom']['ext'][2][1] - gv['finger_bottom']['ext'][2][0]:.1f} mm)", f"pull-off, hand {Fh:.1f} N", v, s_, Sp, PL, "other")
    add("thumb", "Thumb loop, top wall (7 mm)", f"pull-off, thumb {Fh:.1f} N", "A, B", Fh * loopL / 4 / g["thumb_top"]["Z"], Sp, PL, "other")
    # return-spring cap and cross pin
    for v, gv in (("A", GA), ("B", GB)):
        kk = gv["const"]; Fs = C["springs"]["rs_" + v]["F_seat"]
        lig = gv["rs_top"][1] - kk["RS_ZPIN"] - 3.9 / 2
        Leng = 10.0 - kk["RS_HOLE_D"] / 2                          # pin 4 x 20 centred on the grip: in the frame from the 10.2 mm hole to its end
        tau = (Fs / 2) / (2 * lig * Leng)
        add(f"xpin_{v}", "Frame above the return-spring cross pin (shear-out)", f"return spring seated ({Fs:.1f} N)", v, tau, 0.577 * Sp, "PETG, shear in the layers", "other")
        add(f"cap_{v}", "Return-spring cap on the cross pin (bearing)", f"return spring seated ({Fs:.1f} N)", v, Fs / (4.0 * kk["RS_STEM_D"]), Sp, "PETG, compression", "other")
        R.setdefault("rs", {})[v] = dict(Fs=Fs, lig=lig, Leng=Leng, tau=tau, floor=gv["rs_floor"])
        s_fl, _ = ring_plate(Fs, kk["RS_OD"] / 2 + 0.3, (kk["RS_OD"] - kk["RS_WIRE"]) / 2, gv["rs_floor"], IN["nu_petg"])
        add(f"rs_floor_{v}", f"Return-spring pocket floor ({gv['rs_floor']:.1f} mm)", f"return spring seated ({Fs:.1f} N)", v, s_fl, Sz, PZ, "other")
    # limiter spring seats (B)
    S1 = C["B"]["S1"]; gl = GB["gl"]; rb = (gl["od"] - gl["wire"]) / 2
    s_roof, _ = ring_plate(S1, GB["lim_roof"]["d"] / 2, rb, GB["lim_roof"]["t"], IN["nu_petg"])
    add("lim_roof", f"Limiter spring: pocket roof in the lever bar ({GB['lim_roof']['t']:.1f} mm)", f"full give ({S1:.1f} N)", "B", s_roof, Sz, PZ, "other")
    # A: the stop screw's flat point on the moving grip
    A_dp = math.pi * IN["setscrew_dp"] ** 2 / 4
    A_w = math.pi / 4 * (7.0 ** 2 - 3.2 ** 2)
    # the let-in M3 washer (3.2 x 7 x 0.5): its hole is smaller than the M4 screw (thread 4.0, minor 3.24), so the screw's end chamfer lands on the
    # hole's edge and the washer carries the load out to its 7 mm outside; the PETG under it sees the load over the washer's ring (a 0.5 mm washer is
    # stiff against PETG, E 2 GPa vs 200 GPa, so the pressure under it is close to even)
    add("setscrew", "Stop set screw on the moving grip, through the M3 washer (PETG under the washer)", f"A, {IN['F_sq']:.0f} N squeeze on the stop", "A", Cstop / A_w, Sp, "PETG, compression", "other",
        note=f"without the washer, the flat point alone: {Cstop / A_dp:.1f} MPa")
    add("stop_insert", "Stop screw's insert, pushed in", f"A, {IN['F_sq']:.0f} N squeeze on the stop", "A", Cstop, 2700.0, "insert pull-out (N)", "other")
    # B: the grip's back corner landing on the fixed grip (line contact, Hertz)
    rad = max(r for z, r in GB["landing"]["edges"] if z > 30)
    Lc = 2 * GB["landing"]["wall_w"]
    Es = IN["E_petg"] / (2 * (1 - IN["nu_petg"] ** 2))
    Fp = Cland / Lc
    bH = math.sqrt(4 * Fp * rad / (math.pi * Es)); pH = 2 * Fp / (math.pi * bH)
    wfl = Cland / (Lc * Sp); dfl = rad - math.sqrt(rad ** 2 - (wfl / 2) ** 2)
    R["landing"] = dict(R=rad, L=Lc, Es=Es, Fp=Fp, b=bH, p=pH, wfl=wfl, dfl=dfl, C=Cland, xh=xland)
    rl = add("landing", "Grip landing on the fixed grip (line contact, peak)", f"B, {IN['F_sq']:.0f} N squeeze, hand at {xland:g}", "B", pH, Sp, "PETG, compression", "other",
             note=f"local peak; beds in by {dfl * 1000:.0f} $\\mu$m")
    rl["ok"] = True; rl["local"] = True
    # glue joints in compression only
    add("glue_pads", "Glue, push pads to the jaw", "compression only (squeeze); unloaded in pull-off", "A, B", FcB / pc["A"], Se, "epoxy (compression)", "squeeze")
    add("glue_anvil", "Glue, anvil to the back jaw", "compression only (squeeze); unloaded in pull-off", "A, B", FcB / g["anvil_glue"]["A"], Se, "epoxy (compression)", "squeeze")
    R["misc"] = dict(Fh=Fh, a_loop=a_loop, loopL=loopL, fi=fi, e_f=e_f, w_f=w_f, sig_pads=sig_pads, sig_padB=sig_padB, q=q, over=over, Mq=Mq,
                     pads_dist=g["pads_dist"], padA=pa["A"], padB=pb["A"], pads_A=pc["A"], anvil_A=an["A"], anvil_glue=g["anvil_glue"]["A"],
                     A_dp=A_dp, A_w=A_w, S1=S1, rb=rb)
    # the printed parts of force_analysis (sec. 6) under this section's rule (36 MPa in the layers, factor 3)
    b_ = C["bend"]
    R["old_petg"] = dict(lev_A=max(r["sig"] for r in b_["lev_A"]), lev_B=max(r["sig"] for r in b_["lev_B"]),
                         hinge=max(r["sig"] for r in b_["hinge"]), lev_A_stop=max(r["sig"] for r in b_["lev_A_stop"]))
    # the same checks before the changes of 14 Dec (night), kept to show what the changes did
    before = {}
    for V in ("A", "B"):
        pb = os.path.join(OUT, f"extra_{V}_before.json")
        if os.path.exists(pb):
            for c in json.load(open(pb)).get("checks", []):
                before[c["key"]] = min(before.get(c["key"], 1e9), c["fos"])
    for r in rows:
        if r["key"] in before and abs(before[r["key"]] / r["fos"] - 1) > 0.05:
            r["before"] = before[r["key"]]
    R["rows"] = rows
    return R


# ================================================================================================ 3. figures
def figures(R):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, Rectangle
    plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 7.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
                         "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "axes.labelsize": 7.5, "pdf.fonttype": 42, "axes.titlesize": 8})
    INK, GREY, LOAD, REAC, DIM, HI = "#1b2129", "#a9b1ba", "#c0392b", "#1f5fa8", "#5b6672", "#0b6e4f"
    W = 6.3
    sp = R["split"]
    # ---- figure 1: the card in the pull-off: loads to scale, bending moment along it
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(W, 3.6), sharex=True, gridspec_kw=dict(height_ratios=[1.3, 1.0], hspace=0.3))
    a1.add_patch(Rectangle((12.7, 0), 85.1 - 12.7, 1.6, fc="#d9cfe8", ec="#5b3b8c", lw=0.6))
    a1.text(30, 0.8, "SRAM card", ha="center", va="center", fontsize=6.5, color="#5b3b8c")
    a1.add_patch(Rectangle((sp["j0"], -0.9), sp["j1"] - sp["j0"], 0.9, fc="#efe9d6", ec="#9a8f6a", lw=0.5))
    a1.text(sp["j0"] - 0.8, -0.45, "J1", ha="right", va="center", fontsize=6.5, color=DIM)
    sc = 0.16                                                           # plot units of arrow per N
    for x in [sp["j0"] + i * (sp["j1"] - sp["j0"]) / 8 for i in range(9)]:
        a1.add_patch(FancyArrowPatch((x, -1.0), (x, -1.0 - IN["F_pull"] / 9 * sc * 3), arrowstyle="-|>,head_length=2.5,head_width=1.4", color=LOAD, lw=0.7))
    a1.text(sp["j0"], -1.3 - IN["F_pull"] / 9 * sc * 3, f"connector's hold: {IN['F_pull']:.0f} N spread over J1 ($w$ = {sp['w']:.2f} N/mm)", ha="left", va="top", fontsize=6.5, color=LOAD)
    for x, Fv, Fb, nm, side in ((sp["xt"], sp["T_nom"], sp["T_max"], "tongue", 1), (sp["xh"], sp["H_nom"], sp["H_max"], "far hook", -1)):
        a1.add_patch(FancyArrowPatch((x, -Fv * sc), (x, -0.02), arrowstyle="-|>,head_length=3,head_width=1.6", color=REAC, lw=1.1))
        a1.text(x, -Fv * sc - 0.3, f"{nm} {Fv:.1f} N\n(bound {Fb:.1f} N)", ha="left" if side > 0 else "right", va="top", fontsize=6.5, color=REAC)
    a1.set_ylim(-7.0, 2.0); a1.set_yticks([]); [a1.spines[s_].set_visible(False) for s_ in ("left", "right", "top")]
    a1.set_title("(a) The card in the pull-off: hook and tongue lift its ends, the connector holds its middle (loads to scale)", loc="left")
    a2.plot(sp["xs"], sp["Ms"], color=INK, lw=1.2, label="hold spread evenly over J1 (design)")
    a2.plot(sp["xs"], sp["Ms_max"], color=INK, lw=0.8, ls=(0, (3, 2)), label="hold all at J1's near end (bound)")
    a2.axvspan(sp["j0"], sp["j1"], color="#efe9d6", lw=0, zorder=0)
    a2.text(sp["j0"] + 1, 30, "J1", ha="left", va="bottom", fontsize=6.5, color=DIM)
    a2.plot([sp["j0"]], [sp["M_j0"]], "o", ms=3.5, color=LOAD)
    a2.annotate(f"{sp['M_j0']:.0f} N mm at J1's end: {R['rows_by']['card_pull']['sig']:.0f} MPa", (sp["j0"], sp["M_j0"]), (50, 120), fontsize=6.5,
                color=LOAD, arrowprops=dict(arrowstyle="-", lw=0.4, color=LOAD))
    a2.set_ylabel("bending moment (N mm)"); a2.set_xlabel("x (mm)")
    a2.legend(frameon=False, fontsize=6.5, loc="upper left"); a2.set_ylim(0, max(sp["Ms_max"]) * 1.25)
    a2.set_title("(b) Bending moment along the card", loc="left")
    a2.set_xlim(8, 90)
    fig.savefig(os.path.join(OUT, "fig_extra_card.pdf"), bbox_inches="tight"); plt.close(fig)
    # ---- figure 2: factors of safety of the new checks, as modelled and after the proposed fix
    rows = [r for r in R["rows"] if not r.get("local")]
    rows = sorted(rows, key=lambda r: r["fos"])[:22]
    fig, ax = plt.subplots(figsize=(W, 0.17 * len(rows) + 0.6))
    ys = list(range(len(rows)))[::-1]
    for y, r in zip(ys, rows):
        ax.plot([r["fos"]], [y], "o", ms=4.2, color=INK if r["ok"] else LOAD, zorder=3)
        if r.get("before"):
            ax.annotate("", (r["fos"], y), (r["before"], y), arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.2", color=HI, lw=0.7), zorder=2)
            ax.plot([r["before"]], [y], "o", ms=3.6, mfc="white", mec=DIM, mew=0.7, zorder=3)
    ax.axvline(IN["SF"], color=DIM, lw=0.6, ls=(0, (3, 2)))
    ax.text(IN["SF"] * 1.04, -0.6, "required: 3", fontsize=6.5, color=DIM, va="bottom")
    ax.set_yticks(ys); ax.set_yticklabels([f"{r['part']} ({r['case'].split(',')[0] if 'bound' not in r['case'] else 'upper bound'})".replace("$-y$", "-y") for r in rows], fontsize=6)
    ax.set_xscale("log"); ax.set_xlim(0.03, 100); ax.set_xlabel("factor of safety (strength / stress)")
    ax.plot([], [], "o", ms=4, color=LOAD, label="below 3"); ax.plot([], [], "o", ms=4, color=INK, label="3 or more")
    ax.plot([], [], "o", ms=3.6, mfc="white", mec=DIM, label="before the changes of 14 Dec (night)")
    ax.legend(frameon=False, fontsize=6.5, loc="upper right")
    [ax.spines[s].set_visible(False) for s in ("right", "top")]
    ax.grid(axis="x", color="#e3e6ea", lw=0.4); ax.set_axisbelow(True)
    fig.savefig(os.path.join(OUT, "fig_extra_factors.pdf"), bbox_inches="tight"); plt.close(fig)


# ================================================================================================ 4. LaTeX
def esc(s):
    return s.replace("%", "\\%").replace("&", "\\&").replace("#", "\\#")


def table(head, rows, spec, caption, label=None, size="\\footnotesize"):
    out = ["\\begin{table}[htbp]\\centering", size, f"\\caption{{{caption}}}" + (f"\\label{{{label}}}" if label else ""),
           f"\\begin{{tabular}}{{{spec}}}", "\\toprule", " & ".join(head) + " \\\\", "\\midrule"]
    out += [" & ".join(str(c) for c in r) + " \\\\" for r in rows]
    out += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    return "\n".join(out)


def tex(R):
    rb = R["rows_by"]; sp = R["split"]; hk = R["hook"]; ha = R["hook_alt"]; la = R["latch"]; st = R["strap"]; ea = R["ears"]; to = R["tooth"]
    mi = R["misc"]; ld = R["landing"]; L_ = R["loads"]; gA = R["geoA"]; k = gA["const"]
    fos = lambda key: rb[key]["fos"]
    def ffos(x):
        return f"{x:.2f}" if x < 100 else f"{x:.0f}"
    def mark(r):
        if r.get("local"):
            return "local"
        return "OK" if r["ok"] else "\\textcolor{red}{below 3}"
    lay = {"x": "$y$--$z$", "y": "$x$--$z$", "z": "$x$--$y$"}
    w = []
    a = w.append
    a(r"""% ---------------------------------------------------------------------------------------------------------------
% Written by docs/fa_extra.py from the model (sram_tool.py) and docs/fa_calc.py; \input by force_analysis.tex (fa_tex.py).
% ---------------------------------------------------------------------------------------------------------------
\section{Other parts and joints}\label{sec:extra}

The sections above check the lever, grips, pins, springs, guide, jaws, foot rail and their screws. This section checks every other part and joint that carries
load when a card is pushed on, pulled off or held by the latch. As above, every dimension comes from the model: sections cut from the solids (holes and fillets included),
bounding boxes of their features and the model's constants; the loads come from the sections above. Every check is against the design rule: a factor of at least 3 on the
strength of an ordinary material (Table~\ref{tab:xin}).

\paragraph{Print orientation} The frame, lever and grips lie on their side on the bed (printed-parts sheet); the latch guide lies on its glue face; every other part lies on its largest flat face, which the script finds in the model
""" + f"""(latch slide: layers in the {lay[la['o_sl']]} plane; latch guide: layers in the {lay[la['o_gu']]} plane; pads, anvil and cap: flat).
A stress in the plane of the layers is checked against {IN['S_petg']:.0f}\\,MPa, one across them against {IN['S_petg_z']:.0f}\\,MPa.

\\paragraph{{Changed on 14 December (night)}} The checks of this section found the following too weak in the model of that evening; all are now changed in the model and the tables below
show the factors \\emph{{after}} the changes (the factor before is given where it moved): carriage block filled in under the $+y$ link-pin ear; latch guide strap
{st['t_s']:.1f}\\,mm thick, spring seat {la['t_seat']:.1f}\\,mm long, glue flanges on both walls; latch tongue {la['t_t']:.1f}\\,mm thick; depth-stop tooth {to['t']:.0f}\\,mm thick;
the slide's ear bar wider and deeper beside the spring; version~A: an M3 washer (hole smaller than the screw) let into the moving grip under the grip-stop screw; version~B: a printed solid seat under the limiter spring.
The springs changed too (Acxess Spring stock springs, sec.~\\ref{{sec:springs}}), which moves the return- and latch-spring checks a little.
""")
    a(table(["input", "value", "where from"], [
        ["PETG, printed: in the layers / across them", f"{IN['S_petg']:.0f} / {IN['S_petg_z']:.0f} MPa (allowable {IN['S_petg'] / 3:.0f} / {IN['S_petg_z'] / 3:.1f})", "PolyMax PETG-ESD data sheet ($X$--$Y$, $Z$) [1]"],
        ["304 annealed (hook, rod)", f"{IN['Sy_304']:.0f} MPa yield (allowable {IN['Sy_304'] / 3:.0f}); shear $0.577\\,S_y$", "ASTM A276, minimum"],
        ["epoxy on PETG", f"{IN['S_epoxy']:.0f} MPa (allowable 1.0)", "assumed: low end of 3--5\\,MPa lap shear; also used for peel, which is optimistic"],
        ["silver braze on stainless", f"{IN['S_braze']:.0f} MPa", "assumed, conservative"],
        ["FR-4 (the card)", f"{IN['S_fr4']:.0f} MPa flexural, $E$ = {IN['E_fr4'] / 1e3:.0f} GPa", "low end of usual laminate data"],
        ["A2-70 screws", f"proof {IN['A2_70_proof']:.0f} MPa", "ISO 3506-1"],
        ["pull-off force", f"{IN['F_pull']:.0f} N", "assumed (data sheet: 8\\,N minimum); as above"],
        ["hard pull on the latch knob", f"{IN['F_knob']:.0f} N", "assumed: a firm pinch pull against the latch's stop"],
        ["push of the tool along $x$ against the board edge", f"{IN['F_push_x']:.0f} N", "assumed"],
        ["hard squeeze", f"{IN['F_sq']:.0f} N", "as above"],
    ], "p{4.6cm}p{4.0cm}p{5.4cm}", "Inputs of this section. The strengths are divided by 3 for the allowables.", "tab:xin"))
    cov = [
        ["(a) squeeze", "hand, grips, lever / limiter", "sec.~\\ref{sec:lever}, \\ref{sec:limiter}, \\ref{sec:petg}"],
        ["", "grip stop screw and washer (A); grip landing (B)", "here, \\ref{sec:xother}"],
        ["", "pivot pin, link pin, their holes; guide pin, hinge (B)", "sec.~\\ref{sec:pins}"],
        ["", "carriage block: link-pin ears and their roots", "here, \\ref{sec:xsq}"],
        ["", "carriage block, carriage screws, MGN9H rail and rail screws", "sec.~\\ref{sec:guide}"],
        ["", "front jaw and its screws; back jaw and clamp screws", "sec.~\\ref{sec:jaws}"],
        ["", "push pads, their glue; the card; anvil and its glue", "here, \\ref{sec:xsq}"],
        ["", "return spring and limiter spring, preload set screw; cap, cross pin, pockets", "sec.~\\ref{sec:springs}, \\ref{sec:preload}, \\ref{sec:pins}; here, \\ref{sec:xother}"],
        ["(b) pull-off", "finger loop and thumb loop", "here, \\ref{sec:xother}"],
        ["", "lever, link pin, carriage block, front jaw", "as in (a): the pull-off loads are lower than the squeeze loads"],
        ["", f"how the {IN['F_pull']:.0f}\\,N splits between hook and tongue; the card", "here, \\ref{sec:xsplit}"],
        ["", "far hook: ledge, leg, brazed tab", "here, \\ref{sec:xhook}"],
        ["", "latch tongue, slide body, guide strap, walls, flanges, glue", "here, \\ref{sec:xlatch}"],
        ["", "foot rail and its screws, frame base", "sec.~\\ref{sec:foot} (not yet redesigned)"],
        ["(c) latch", "latch spring, seat and its glue, rod, rod glue, ear, knob", "sec.~\\ref{sec:springs}; here, \\ref{sec:xlatch}"],
        ["", "the slide's stop (tongue on the strap)", "here, \\ref{sec:xlatch}"],
        ["(d) placing the tool", "deep-stop fingers, depth-stop tooth", "here, \\ref{sec:xother}, \\ref{sec:xlatch}"],
    ]
    a(table(["load path", "part or joint", "checked in"], cov, "lp{6.4cm}p{5.4cm}", "The load paths and where each part is checked.", "tab:xcov"))
    # ---- split
    a(f"""
\\subsection{{Pulling a card off: how the force splits}}\\label{{sec:xsplit}}

The front jaw lifts the card by its two ends: the far hook's ledge under the far end ($x$ {f(hk['ledge_x'][0], 1)} to {f(k['CARD_X1'], 1)}) and the latch tongue under the near end
($x$ {f(k['CARD_X0'], 1)} to {f(k['CARD_X0'] + 2 * la['a_t'], 1)}). The connector J1 ($x$ {f(sp['j0'], 1)} to {f(sp['j1'], 1)}) holds it down (Fig.~\\ref{{fig:xcard}}). Taking each support
at the middle of its overlap ($x_h$ = {f(sp['xh'], 2)}, $x_t$ = {f(sp['xt'], 2)}, {f(sp['span'], 2)}\\,mm apart) and the connector's hold spread evenly (resultant at $x_J$ = {f(sp['xJ'], 1)}):
\\begin{{equation}} H = F\\,\\frac{{x_J - x_t}}{{x_h - x_t}} = {m(IN['F_pull'], 0)}\\times\\frac{{{m(sp['xJ'] - sp['xt'], 2)}}}{{{m(sp['span'], 2)}}} = {m(sp['H_nom'])}\\N,\\qquad T = F - H = {m(sp['T_nom'])}\\N \\end{{equation}}
The hold's resultant can lie anywhere along J1, which bounds the shares: with it at J1's far end the hook carries $H_{{max}}$ = {m(sp['H_max'])}\\,N; at the near end the tongue carries
$T_{{max}}$ = {m(sp['T_max'])}\\,N. The hook is rigid and sits {f(k['S'] - k['LEDGE_TOP'], 1)}\\,mm under the card; the tongue's slide can drop another 0.3\\,mm onto its strap, so the hook
takes the load first and the card peels from the far end: the hook is checked with the whole $H_{{max}}$, the tongue with $T$ (design) and $T_{{max}}$ (bound).

\\paragraph{{The card}} Between the supports the card is a beam loaded by $w$ = {m(sp['w'], 3)}\\,N/mm over J1. At J1's near end, where the plain board meets the stiff connector body,
$M = T\\,(x_{{J1,0}} - x_t) = {m(sp['M_j0'])}\\Nmm$; the board there is {f(sp['card_w'], 1)} $\\times$ 1.6\\,mm ($Z$ = {m(sp['card_Z'], 2)}\\,mm$^3$, cut from the model):
$\\sigma = {m(rb['card_pull']['sig'])}\\MPa$, a factor of {ffos(fos('card_pull'))} on FR-4, but a surface strain of about {rb['card_pull']['sig'] / IN['E_fr4'] * 1e6:.0f}\\,$\\mu\\varepsilon$
beside J1's end pins. That is above the 500--1{{\\,}}000\\,$\\mu\\varepsilon$ often used as a limit for solder joints near a bend; it is the same as pulling the card by its two ends by hand,
and it scales with the real pull-off force (measure it).
""")
    a("\\begin{figure}[htbp]\\centering\\includegraphics[width=\\textwidth]{fa/fig_extra_card.pdf}\\caption{The card in the pull-off. (a) Loads, to scale: the connector's "
      f"{IN['F_pull']:.0f}\\,N spread over J1, the hook and the tongue (design values; in brackets the bounds). (b) Bending moment along the card.}}\\label{{fig:xcard}}\\end{{figure}}")
    # ---- hook
    a(f"""
\\subsection{{Far hook}}\\label{{sec:xhook}}

As modelled (not changed yet) the hook is machined 304, brazed under the jaw's tip: a ledge {f(hk['t_led'], 2)}\\,mm thick and {f(hk['w_led'], 1)}\\,mm wide reaching
{f(k['CARD_X1'] - hk['ledge_x'][0], 1)}\\,mm under the card, a leg {f(hk['t_leg'], 2)}\\,mm thick, a tab {f(hk['tab_x'][1] - hk['tab_x'][0], 1)} $\\times$ {f(hk['tab_y'][1] - hk['tab_y'][0], 2)}\\,mm under the jaw.
All with $H_{{max}}$ = {m(sp['H_max'])}\\,N at $x_h$:
\\begin{{align}}
\\text{{ledge, at the leg:}}\\quad & M = H\\,(x_{{leg}} - x_h) = {m(sp['H_max'])}\\times{m(hk['a_l'], 2)} = {m(hk['M_l'])}\\Nmm,\\quad \\sigma = M/Z = {m(hk['M_l'])}/{m(hk['led']['Z'], 2)} = {m(hk['sig_l'])}\\MPa \\\\
\\text{{ledge, shear:}}\\quad & \\tau = 1.5\\,H/A = 1.5\\times{m(sp['H_max'])}/{m(hk['led']['A'], 1)} = {m(hk['tau_l'], 2)}\\MPa \\\\
\\text{{leg:}}\\quad & \\sigma = \\frac{{H}}{{A}} + \\frac{{H\\,e}}{{Z}} = \\frac{{{m(sp['H_max'])}}}{{{m(hk['leg']['A'], 1)}}} + \\frac{{{m(sp['H_max'])}\\times{m(hk['e_leg'], 2)}}}{{{m(hk['leg']['Z'], 2)}}} = {m(hk['sig_leg'])}\\MPa \\\\
\\text{{brazed tab:}}\\quad & \\sigma = \\frac{{H}}{{A}} + \\frac{{H\\,e}}{{Z}} = \\frac{{{m(sp['H_max'])}}}{{{m(hk['tab']['A'], 1)}}} + \\frac{{{m(sp['H_max'])}\\times{m(hk['e_tab'], 2)}}}{{{m(hk['tab']['Z'], 1)}}} = {m(hk['sig_tab'], 2)}\\MPa
\\end{{align}}
Factors {ffos(fos('hook_ledge'))}, {ffos(fos('hook_ledge_tau'))}, {ffos(fos('hook_leg'))} and {ffos(fos('hook_braze'))}: the hook as drawn is far stronger than it needs to be.

\\paragraph{{A cheaper hook (recommended)}} A 20\\,mm piece of 3/16\\,in ({f(ha['t_bar'], 2)}\\,mm) 304 flat bar, {f(ha['x_o'] - hk['ledge_x'][0], 1)}\\,mm wide ($x$ {f(hk['ledge_x'][0], 1)} to {f(ha['x_o'], 1)}),
with one rabbet {f(k['CARD_X1'] - hk['ledge_x'][0], 1)} $\\times$ {f(k['ZF0'] - k['LEDGE_TOP'], 2)}\\,mm milled or filed along it (the ledge is then {f(ha['t_l2'], 2)}\\,mm thick), held up against the jaw by two M2 A2-70
screws from the top of the jaw into tapped holes in the block at $x_s$ = {f(ha['x_s'], 1)}: one saw cut, one step, two tapped holes, no thin walls and no brazing.
The block tips about its outer edge $x_o$ = {f(ha['x_o'], 1)}: ledge {m(ha['sig_l2'])}\\,MPa (factor {ffos(205 / ha['sig_l2'])}); screws $T = H(x_o - x_h)/(x_o - x_s)$ = {m(ha['T_scr'])}\\,N,
{m(ha['T1'])}\\,N each against a proof load of {m(ha['proof_M2'], 0)}\\,N (factor {ffos(ha['proof_M2'] / ha['T1'])}); thread in the block, {m(ha['Le'], 1)}\\,mm engaged, {m(ha['tau_thr'], 1)}\\,MPa
(factor {ffos(0.577 * 205 / ha['tau_thr'])}). A bent Z strip leaves too little flat tab under the jaw, a bent L loses the face that locates the card, and a printed hook would need a sharp
inside corner (a crack starter in PETG): none of these is recommended.
""")
    # ---- latch
    s0, sm_ = st["nom"], st["max"]
    a(f"""
\\subsection{{Latch: tongue, slide, guide and their glue}}\\label{{sec:xlatch}}

\\paragraph{{Load path}} In the pull-off the card pushes the tongue down. The slide rests on the guide's strap ($x$ {f(st['x_f'] - st['b_s'], 1)} to {f(st['x_f'], 1)}, {f(st['t_s'], 1)}\\,mm thick),
which spans {f(st['L_s'], 2)}\\,mm between the guide's two walls; the walls are glued under the jaw. The slide is a lever: the tongue load $T$ in front of the strap's front edge,
the rear top corner of the ear ($x$ = {f(st['x_r'], 1)}) against the jaw. So the strap carries $W = T\\,[1 + (x_t - x_f)/(x_f - x_r)] = {m(s0['W'], 2)}\\N$ for $T$ = {m(sp['T_nom'])}\\,N.

\\paragraph{{Tongue}} {f(la['c_t'], 2)}\\,mm wide, {f(la['t_t'], 2)}\\,mm thick (section cut from the model: $Z$ = {m(la['Z_t'], 2)}\\,mm$^3$), the card bearing on it {f(la['a_t'], 2)}\\,mm (half the overlap)
from the slide's shoulder: $\\sigma = T a/Z$ = {m(rb['tongue_design']['sig'], 2)}\\,MPa (design), {m(rb['tongue_upper bound']['sig'], 2)}\\,MPa (bound) in the layers.
It joins the body over {f(la['L_j'], 1)}\\,mm, through layer lines: $\\sigma = T a/(c L_j^2/6) + T/(c L_j)$ = {m(la['sig_j'], 2)}\\,MPa against {IN['S_petg_z']:.0f}.

\\paragraph{{Slide body}} At the strap's front edge $M = T(x_t - x_f)$; $Z$ = {m(la['body_Z'], 2)}\\,mm$^3$:
{m(rb['body_design']['sig'], 2)}\\,MPa (design), {m(rb['body_upper bound']['sig'], 2)}\\,MPa (bound).

\\paragraph{{Strap, walls and glue}} The strap is {f(st['b_s'], 1)} $\\times$ {f(st['t_s'], 1)}\\,mm, loaded over the slide's width $c$ = {f(st['c_s'], 2)}\\,mm of its clear span $L$ = {f(st['L_s'], 2)}\\,mm.
The walls ({f(st['t_w'], 1)}\\,mm, {f(st['h_w'], 2)}\\,mm from the strap to the glue line, acting over $b$ = {f(st['b_eff'], 1)}\\,mm of their length: the strap's width plus 45° each way)
are {s0['kc'] / s0['kb']:.0f} times stiffer than the strap ($4EI_c/h$ against $2EI_b/L$), so the strap is nearly clamped at both ends:
\\begin{{equation}} M_{{end}} = \\frac{{k_c}}{{k_c + k_b}}\\;\\frac{{W\\,(3L^2 - c^2)}}{{24\\,L}} = {m(s0['DF'], 3)}\\times{m(s0['FEM'], 2)} = {m(s0['Mj'], 2)}\\Nmm,\\qquad \\sigma = \\frac{{M_{{end}}}}{{Z}} = \\frac{{{m(s0['Mj'], 2)}}}{{{m(s0['Zb'], 3)}}} = {m(s0['sig'])}\\MPa \\end{{equation}}
({m(s0['sig_ss'])}\\,MPa if its ends were free to turn). The guide's layers are in the {lay[la['o_gu']]} plane, so this stress runs {'across' if la['o_gu'] == 'y' else 'along'} the layers: factor {ffos(fos('strap'))}
({ffos(fos('strap_max'))} at the bound $T_{{max}}$).
Each wall takes $W/2$ and the end moment down to its glue line, where it falls to about half (carry-over to a clamped end) and puts the wall's outer edge in tension.
The glue flanges run along that edge: the glued width is {f(st['wf_r'], 2)}\\,mm on the RHIC side (wall and a {f(st['tf_r'], 2)}\\,mm thick flange) and {f(st['wf_s'], 2)}\\,mm on the SCROD side
(wall and a {f(st['tf_s'], 2)}\\,mm flange over the foot rail's leg). On the narrower, glue $\\sigma = (W/2)/(b\\,w_f) + (M_{{end}}/2)/(b\\,w_f^2/6)$ = {m(s0['sig_glue'], 2)}\\,MPa of peel
(factor {ffos(fos('glue_guide'))} on 3\\,MPa; {ffos(fos('glue_guide_max'))} at the bound). Each flange is a cantilever from its wall, pulled down by the glue's tension over it (taken as varying linearly
across the glued width): $m = \\int \\sigma(y)\\,(y - y_w)\\,dy$, $\\sigma = 6m/t_f^2$: RHIC {m(rb['flange_r']['sig'], 2)}\\,MPa, SCROD {m(rb['flange_s']['sig'], 2)}\\,MPa
({m(rb['flange_s_max']['sig'], 2)}\\,MPa at the bound), {'across' if la['o_gu'] == 'y' else 'along'} the layers.

\\paragraph{{The latch's stop}} Pulled back, the tongue's back face meets the strap's front face after {f(la['stop'], 1)}\\,mm (the model's sweep finds the first contact at {f(la['latch_stop_model'], 1)}\\,mm),
so a hard pull on the knob ({IN['F_knob']:.0f}\\,N) goes rod $\\to$ ear $\\to$ ear bar $\\to$ body $\\to$ tongue $\\to$ strap. Strap, in its own plane: {m(la['sig_stop_s'], 2)}\\,MPa;
tongue joint: {m(la['sig_stop_j'], 2)}\\,MPa. The ear's inner half, the bar ($y$ {f(R['ear']['y'][0], 2)} to {f(R['ear']['y'][1], 2)}, $z$ {f(R['ear']['z'][0], 2)} to {f(R['ear']['z'][1], 2)}, cut from the model at $x = -20$)
that joins the ear round the rod to the body (beside the foot rail's leg), carries the pull {f(R['ear']['e_y'], 2)}\\,mm off its centroid in $y$ and {f(R['ear']['e_z'], 2)}\\,mm in $z$:
\\begin{{equation}} \\sigma = \\frac{{F}}{{A}} + \\frac{{F e_y}}{{Z_y}} + \\frac{{F e_z}}{{Z_z}} = \\frac{{{m(IN['F_knob'], 0)}}}{{{m(R['ear']['A'], 2)}}} + \\frac{{{m(IN['F_knob'], 0)}\\times{m(abs(R['ear']['e_y']), 2)}}}{{{m(R['ear']['Zy'], 2)}}} + \\frac{{{m(IN['F_knob'], 0)}\\times{m(abs(R['ear']['e_z']), 2)}}}{{{m(R['ear']['Zz'], 2)}}} = {m(la['sig_ear'])}\\MPa \\end{{equation}}
a factor of {ffos(fos('ear_bar'))}; with the latch spring alone ({m(la['F_ls_stop'], 2)}\\,N at the stop) {ffos(fos('ear_bar_spring'))}.

\\paragraph{{Spring seat}} The spring pushes the seat ({f(la['t_seat'], 1)}\\,mm long in $x$) with up to {m(la['F_ls_stop'], 2)}\\,N, {f(la['arm_seat'], 2)}\\,mm below the glue line.
The seat, the RHIC wall and its flange make one glued footprint {f(la['t_seat'], 1)} $\\times$ {f(la['w_seat'], 1)}\\,mm ($A$ = {m(la['A_seat'], 1)}\\,mm$^2$, $Z$ = {m(la['Z_seat'], 1)}\\,mm$^3$, cut from the model):
$\\sigma = M/Z + F/A$ = {m(la['sig_seat_glue'], 2)}\\,MPa of peel, factor {ffos(fos('glue_seat'))}.

\\paragraph{{Rod}} Tension {m(rb['rod']['sig'], 2)}\\,MPa; glue, 6\\,mm in a 2.1\\,mm hole at each end: $\\tau = F/(\\pi d L)$ = {m(rb['glue_rod']['sig'], 2)}\\,MPa; pushed in by the knob, a free-ended strut
{f(la['L_b'], 0)}\\,mm long buckles at $\\pi^2EI/(2L)^2$ = {m(la['Pcr'], 0)}\\,N.

\\paragraph{{Depth-stop tooth}} The tooth ({f(to['t'], 1)} $\\times$ {f(to['w'], 1)}\\,mm, hanging {f(to['arm'], 1)}\\,mm below the slide to the middle of the board's edge) stands {f(to['gap'], 1)}\\,mm from the board edge.
It is on the spring-loaded slide, so a push of the tool along $x$ moves the slide back until the board reaches the deep stop, {f(to['travel'], 1)}\\,mm on: the tooth's load is the latch
spring's, {m(to['F'], 2)}\\,N, not the hand's. $\\sigma = F a/Z = {m(rb['tooth']['sig'], 2)}\\MPa$, factor {ffos(fos('tooth'))};
if the slide stuck, {m(to['F_break'], 1)}\\,N would break it. The hand's push goes into the deep-stop fingers (\\ref{{sec:xother}}).

\\paragraph{{Shoulder on the card}} The closed latch pushes the card into the hook with {m(la['F_ls_closed'], 2)}\\,N: {m(rb['shoulder']['sig'], 2)}\\,MPa on the card's edge.
""")
    # ---- squeeze side
    d = mi["pads_dist"]
    ev = ea["v"]
    a(f"""
\\subsection{{Squeeze: pads, card, anvil and the carriage block's ears}}\\label{{sec:xsq}}

\\paragraph{{What the pads touch}} In the seated pose the model's distances from the push pads are: card PCB 0 (pads A and B, {m(mi['padA'], 1)} and {m(mi['padB'], 1)}\\,mm$^2$ of bare board over the connector),
U1 {d['U1 SRAM (1.2 mm tall)']:.2f}, U2 {d['U2 regulator (1.75 mm tall)']:.2f}, the small parts {d['Small parts on the card (D1, R1-R6, C1, C2, C5, U3)']:.2f}\\,mm (pad C stands 0.3\\,mm over the board). Only bare board is pressed.
With all {m(L_['FcB'])}\\,N on pad B (the jaw's sag unloads pad A): {m(mi['sig_padB'], 2)}\\,MPa on the pad and on the card; on both pads {m(mi['sig_pads'], 2)}\\,MPa.
Pad B is {f(mi['over'], 1)}\\,mm wider than J1 on one side; that strip of card is a cantilever from J1's side: $M = q\\,a^2/2 = {m(mi['Mq'], 2)}\\Nmm$ per mm,
$\\sigma = 6M/t^2 = {m(rb['card_sq']['sig'])}\\MPa$. The pads' and the anvil's glue only ever sees compression: in the pull-off nothing pulls on them.

\\paragraph{{Anvil}} {m(L_['FcB'])}\\,N on {m(mi['anvil_A'], 0)}\\,mm$^2$: {m(rb['anvil']['sig'], 2)}\\,MPa.

\\paragraph{{Carriage block: the link pin's ears}} The ears sit on the lever's centre line, 6\\,mm towards $+y$ from the block's. The block, now filled in under the $+y$ ear,
spans $y$ {f(ea['body_y'][0], 1)} to {f(ea['body_y'][1], 1)}; the ears are $y$ {f(ea['minus_y'][0], 1)} to {f(ea['minus_y'][1], 1)} and {f(ea['plus_y'][0], 1)} to {f(ea['plus_y'][1], 1)}.
Each carries half the link pin's load, {m(ev['B']['Fe'])}\\,N (B; {m(ev['A']['Fe'])}\\,N in A). At each ear's root (the section cut just under it; load at the ear's inner face, $e = t/2$, if the pin bends):
\\begin{{equation}} \\sigma = \\frac{{F}}{{A}} + \\frac{{F\\,e}}{{Z}}:\\quad +y: \\frac{{{m(ev['B']['Fe'])}}}{{{m(ea['A_pl'], 1)}}} + \\frac{{{m(ev['B']['Fe'])}\\times{m(ea['t_ear'] / 2, 2)}}}{{{m(ea['Z_pl'], 1)}}} = {m(ev['B']['s_pl'], 2)}\\MPa,\\qquad -y: {m(ev['B']['s_ok'], 2)}\\MPa \\end{{equation}}
(before the fill the $+y$ ear hung on a 3.5\\,mm strip and would have broken at the first squeeze).
""")
    # ---- other
    rs = R["rs"]
    a(f"""
\\subsection{{Deep stop, loops, springs' seats and contacts}}\\label{{sec:xother}}

\\paragraph{{Deep-stop fingers}} Two fingers of the frame, {f(mi['fi']['ext'][1][1] - mi['fi']['ext'][1][0], 1)} and 4.3\\,mm wide, {f(mi['fi']['ext'][2][1] - mi['fi']['ext'][2][0], 1)}\\,mm deep; the board edge bears on them
{f(abs(mi['e_f']), 1)}\\,mm above their centroid. All of a {IN['F_push_x']:.0f}\\,N push on the narrower one: $\\sigma = F/A + F e/Z$ = {m(rb['finger']['sig'], 2)}\\,MPa; bearing on the board edge
{m(rb['finger_bear']['sig'], 2)}\\,MPa (factor {ffos(fos('finger_bear'))}).

\\paragraph{{Finger and thumb loops}} To pull off {IN['F_pull']:.0f}\\,N the hand pulls the finger loop with $F_h = F\\,r/a = {m(IN['F_pull'], 0)}\\times{m(L_['r0'], 2)}/{m(mi['a_loop'], 0)} = {m(mi['Fh'])}\\N$ at the loop's middle,
and the thumb pushes the thumb loop as hard. Each loop wall is a beam over {f(mi['loopL'], 0)}\\,mm (between the side walls' centres), $M = F_h L/4$: finger loop A {m(rb['loop_A']['sig'], 2)}\\,MPa,
finger loop B (its bottom wall is thinner, to clear the latch knob) {m(rb['loop_B']['sig'], 2)}\\,MPa, thumb loop {m(rb['thumb']['sig'], 2)}\\,MPa.

\\paragraph{{Return spring cap and cross pin}} The seated spring ({m(rs['A']['Fs'], 2)}\\,N in A, {m(rs['B']['Fs'], 2)}\\,N in B) pushes the cap up onto the 4\\,mm cross pin and the pin up into the frame.
Above each pin hole there are {f(rs['A']['lig'], 2)}\\,mm of plastic to the grip's top, over {f(rs['A']['Leng'], 1)}\\,mm of pin: shear-out $\\tau = (F/2)/(2\\,t\\,L)$ = {m(rs['A']['tau'], 2)}\\,MPa.
The pin bears on the cap's stem at {m(rb['cap_A']['sig'], 2)}\\,MPa. The spring's pocket floor ({f(rs['A']['floor'], 1)}\\,mm in A), as a simply supported round plate under the spring's end ring:
{m(rb['rs_floor_A']['sig'], 2)}\\,MPa.

\\paragraph{{Limiter spring, upper seat (B)}} The same plate formula, $M = \\frac{{P}}{{4\\pi}}\\big[(1+\\nu)\\ln\\frac{{a}}{{b}} + (1-\\nu)\\frac{{a^2-b^2}}{{2a^2}}\\big]$, $\\sigma = 6M/t^2$, with $P$ = {m(mi['S1'], 2)}\\,N:
the 2\\,mm roof of the pocket in the lever bar, {m(rb['lim_roof']['sig'], 2)}\\,MPa across the layers. The lower seat (the printed disc on the preload set screw) is checked in sec.~\\ref{{sec:preload}}.

\\paragraph{{Grip stop (A)}} At a {IN['F_sq']:.0f}\\,N squeeze the stop screw takes {m(L_['Cstop'])}\\,N (sec.~\\ref{{sec:lever}}) on its {IN['setscrew_dp']}\\,mm flat point.
An M3 washer (3.2 $\\times$ 7 $\\times$ 0.5) let flush into the moving grip spreads it: its hole is smaller than the M4 screw, so the screw's end lands on the hole's edge and
the PETG under the washer's ring sees {m(rb['setscrew']['sig'], 2)}\\,MPa (factor {ffos(fos('setscrew'))}; the flat point alone would put {rb['setscrew']['note'].split(': ')[1]} on the plastic). The insert is pushed further into its hole with the same {m(L_['Cstop'], 0)}\\,N (about 2{{\\,}}700\\,N to push one out).

\\paragraph{{Grip landing (B)}} The grip's walls land on the fixed grip with their R{ld['R']:g} rounded corner, two walls {f(ld['L'] / 2, 1)}\\,mm wide. At the largest landing force,
{m(ld['C'])}\\,N ({IN['F_sq']:.0f}\\,N squeeze, hand at {ld['xh']:g}), the line contact's peak pressure is $p = \\sqrt{{F' E^*/(\\pi R)}}$ = {m(ld['p'])}\\,MPa ($E^*$ = {m(ld['Es'], 0)}\\,MPa).
That is above {IN['S_petg']:.0f}\\,MPa only at the line itself: the corner beds in until it is {m(ld['wfl'], 2)}\\,mm wide, {ld['dfl'] * 1000:.0f}\\,$\\mu$m deep, which changes nothing.
""")
    # ---- summary
    rows = R["rows"]
    T = []
    for r in rows:
        unit = " N" if "(N)" in r["mat"] else ""
        T.append([esc(r["part"]), esc(r["case"]), r["ver"], f"{r['sig']:.2f}" + unit, f"{r['allow']:.1f}" + unit, ffos(r["fos"]),
                  ffos(r["before"]) if r.get("before") else "", mark(r)])
    a(f"""
\\subsection{{Summary of this section}}\\label{{sec:xsum}}

Table~\\ref{{tab:xsum}} lists every check of this section, on the model as it is now; Fig.~\\ref{{fig:xfactors}} shows the lowest factors and, where tonight's changes moved them, the factor before.
The allowable is the strength divided by 3; the factor is the strength divided by the stress (for the rod's buckling and the stop insert, forces).
""")
    hd = ["part, check", "load case", "ver.", "stress (MPa)", "allowable (MPa)", "factor", "before", ""]
    h = (len(T) + 1) // 2
    a(table(hd, T[:h], "p{4.4cm}p{3.1cm}lrrrrl",
            "Checks of this section (1 of 2): stress, allowable (strength / 3), factor of safety (strength / stress); ``before'': the factor before the changes of 14 Dec (night), where it moved.", "tab:xsum", size="\\scriptsize"))
    a(table(hd, T[h:], "p{4.4cm}p{3.1cm}lrrrrl", "Checks of this section (2 of 2).", "tab:xsum2", size="\\scriptsize"))
    a("\\begin{figure}[htbp]\\centering\\includegraphics[width=\\textwidth]{fa/fig_extra_factors.pdf}\\caption{The lowest factors of safety of this section (dots); open circles: before the changes "
      "of 14 December (night). Logarithmic scale.}\\label{fig:xfactors}\\end{figure}")
    bad = [r for r in rows if not r["ok"]]
    items = "\n".join(f"\\item {esc(r['part'])} ({esc(r['case'])}): factor {ffos(r['fos'])}." for r in bad)
    if bad:
        a(f"""
\\boxnote{{warn}}{{\\textbf{{Findings of this section.}} Below a factor of 3 on the model as it is now:
\\begin{{itemize}}
{items}
\\end{{itemize}}
Measure the pull-off force: the upper bound assumes all the hold at J1's near end.}}
""")
    else:
        a(f"""
\\boxnote{{brand}}{{\\textbf{{Findings of this section.}} Every check here meets the factor of 3 on the model as it is now, the upper bound of the pull-off force included.
The latch guide's SCROD-side glue flange, the last part below 3 (2.7 on 15 Dec), is now 1.5\\,mm thick (it stays under the front jaw, inside the jaw's width; the interference checks are clean).
The card bends about {rb['card_pull']['sig'] / IN['E_fr4'] * 1e6:.0f}\\,$\\mu\\varepsilon$ beside J1 when it is pulled off by its ends; measuring the pull-off force on the prototype checks the {IN['F_pull']:.0f}\\,N assumed.}}
""")
    return "\n".join(w)


def write_all(R):
    figures(R)
    open(os.path.join(HERE, "fa_extra_section.tex"), "w").write(tex(R) + "\n")
    print("written: docs/fa_extra_section.tex, docs/fa/fig_extra_card.pdf, docs/fa/fig_extra_factors.pdf (fa_tex.py puts the section into force_analysis.pdf)")


def run_calc():
    R = calc_extra()
    R["rows_by"] = {r["key"]: r for r in R["rows"]}
    R["geoA"] = json.load(open(os.path.join(OUT, "extra_A.json")))["geo"]
    write_all(R)
    # results into the two json files (geometry kept)
    for V in ("A", "B"):
        p = os.path.join(OUT, f"extra_{V}.json")
        d = json.load(open(p))
        d["checks"] = [r for r in R["rows"] if V in r["ver"]]
        d["split"] = {k_: v for k_, v in R["split"].items() if not isinstance(v, list)}
        d["inputs"] = IN
        json.dump(d, open(p, "w"), indent=1, default=float)
    print(f"{'part':58s} {'case':42s} ver   stress  allow   factor")
    for r in R["rows"]:
        fx = r.get("fix")
        print(f"{r['part'][:58]:58s} {r['case'][:42]:42s} {r['ver']:5s} {r['sig']:7.2f} {r['allow']:6.1f} {r['fos']:7.2f} {'OK' if r['ok'] else 'NOT OK'}"
              + (f"   before: {r['before']:.2f}" if r.get("before") else ""))
    return R


if __name__ == "__main__":
    if "--model" in sys.argv:
        model_step(sys.argv[sys.argv.index("--model") + 1])
        sys.exit(0)
    if "--calc" not in sys.argv:
        for V in ("A", "B"):
            env = dict(os.environ, SRAM_THREADS="0")
            subprocess.run([sys.executable, os.path.abspath(__file__), "--model", V], check=True, env=env, cwd=ROOT)
    run_calc()
