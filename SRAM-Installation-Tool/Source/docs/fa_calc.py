"""Every number of the force analysis, computed from the model's numbers (docs/fa/numbers_A.json, numbers_B.json, written by
fa_numbers.py), the model logs, the finite-element results (fea/*.json) and the stated inputs below.  fa_tex.py prints them
into the document with the equations they come from; nothing in the document is typed by hand.

python3 docs/fa_calc.py   -> prints a summary (the document builder imports calc())."""
import os, json, math, re, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

# ------------------------------------------------------------------------------------------------ inputs (assumptions, with sources in the document)
IN = dict(
    F_mate=72.0,        # N, largest force to seat an SRAM card (assumed; measure)
    F_pull=40.0,        # N, force to pull a card off (assumed; measure)
    F_sq=150.0,         # N, a hard squeeze of the grips (over-squeeze case)
    mu=(0.15, 0.35),    # dry friction, steel pin in a printed hole: low and high bound
    E_st=193e3,         # MPa, 300-series stainless
    Sy_304=205.0,       # MPa, 304 annealed bar, minimum yield (ASTM A276 / A479)
    Sy_301q=517.0,      # MPa, foot rail sheet: 4130 normalized, minimum yield (AMS 6345, 0.062-0.125 in: 75 ksi) (key name kept from the 301 1/4-hard sheet, same 517 MPa)
    Sy_4130a=360.0,     # MPa, 4130 annealed, typical yield (if a supplier substitutes annealed sheet)
    Sy_301q_typ=586.0,  # MPa, 301 1/4 hard, typical yield on the supplier's page (85 ksi)
    S_petg=36.0,        # MPa, PETG printed, in the plane of the layers (PolyMax PETG-ESD, X-Y: the lowest of the data sheets checked)
    S_petg_z=20.0,      # MPa, PETG printed, across the layers (PolyMax PETG-ESD, Z)
    SF=3.0,             # design rule (14 Dec): factor of safety of at least 3 on the strength of ordinary materials, every part
    Kt_step=1.15,       # front jaw: stress concentration of the milled step (one-sided, 0.61 mm deep, R0.5 inside corner; estimate)
    pin_Su=1500.0,      # MPa, hardened dowel pin (HRC 52-62), ultimate tensile, conservative
    M3_proof=0.45 * 5.03 * 1e3 / 1e3 * 1000 / 1000,   # placeholder, set below
    insert_M3=1300.0,   # N, average pull-out of an M3 heat-set insert (3D People white paper, average over PA12/Onyx/PLA/PETG)
    insert_M4=2700.0,   # N, same for M4
    MR=17.91, MP=18.62, MY=18.62, C0=3930.0,   # MGN9H static ratings, N m and N: the lower of the two data sources
)
IN["A2_70_proof"] = 450.0            # MPa, A2-70 stainless screws, proof stress (ISO 3506-1)
IN["As_M3"], IN["As_M4"] = 5.03, 8.78  # mm2, tensile stress areas
del IN["M3_proof"]


def J(v):
    return json.load(open(os.path.join(HERE, "fa", f"numbers_{v}.json")))


def log(v):
    return open(os.path.join(ROOT, "log.txt" if v == "A" else "log_limiter.txt")).read()


def sec_at(table, x):
    """section dict at the slice key nearest x"""
    k = min(table, key=lambda s: abs(float(s) - x))
    return table[k], float(k)


def calc():
    NA, NB = J("A"), J("B")
    C = dict(IN=IN)
    P = np.array(NA["piv"]); L0 = np.array(NA["link"])
    stroke = NA["stroke"]
    xH = NA["hand_x"]; aH = P[0] - xH
    C["geo"] = dict(P=list(P), L=list(L0), xH=xH, aH=aH, stroke=stroke, x_card=NA["x_card"], j1=NA["j1"], x_anvil=NA["x_anvil"],
                    anvil=NA["anvil"], yc=NA["yc"], yh=NA["yh"], h_shift=NA["h_shift"], blk_x1=NA["blk_x1"], bx=NA["bx"],
                    jawx=NA["jawx"], clamp=NA["clamp"], hold=NA["hold"], car_screws=NA["car_screws"], railz=NA["railz"],
                    lev_angle=NA["lev_angle"], piv_len_A=NA["piv_len"], piv_len_B=NB["piv_len"], lw=NA["lw_half"],
                    bar_w=NA["bar_w"], bar_t=NA["bar_t"], foot_t=NA["foot_t"], foot_leg_x0=NA["foot_leg_x0"], wall_top=NA["wall_top"], wall_y=NA["wall_y"], tab_x=NA["tab_x"], tab_screws=NA["tab_screws"], flange_x0=NA["flange_x0"], hinge_ztop=NB["hinge_ztop"], lev_top=NA["lev_top"], gap=NA["gap"], stub=NA["stub"],
                    fj_gap_t=NA["fj_gap_t"], fj_step_x=NA["fj_step_x"], spring_names=NB["spring_names"], rs_id=NA["rs"]["id"], rs_guide_d=NA["rs"]["guide_d"])
    # ---------------------------------------------------------------- 1. lever kinematics: link pin in the slot
    def link_at(s):
        Ls = L0 + np.array([0.0, s * stroke])        # the link pin rises with the carriage when the jaws open (s = 1)
        d = Ls - P
        return dict(s=s, r=float(np.hypot(*d)), th=float(math.degrees(math.atan2(d[1], d[0]))))
    lk = [link_at(s) for s in (0.0, 0.5, 1.0)]
    C["link"] = lk
    t0 = math.radians(lk[0]["th"]); r0 = lk[0]["r"]
    t1 = math.radians(lk[-1]["th"]); r1 = lk[-1]["r"]
    C["ratio"] = dict(seated=aH * math.cos(t0) / r0, open=aH * math.cos(t1) / r1 * math.cos(t1 - t0))
    # ---------------------------------------------------------------- 2. version A lever statics
    def lever_A(Fc, s=0.0, mu=0.0):
        th = math.radians(link_at(s)["th"]); r = link_at(s)["r"]
        Fn = Fc / math.cos(th)                            # normal force of the slot on the pin, perpendicular to the slot
        Fx = Fc * math.tan(th)                            # its component along x (pushes the carriage sideways)
        Fh = Fn * r / aH                                  # no friction
        for _ in range(30):                               # friction: pivot (r 2.5) and link pin (r 2.0) oppose the turn
            R = math.hypot(Fx, Fc + Fh)
            Fh = (Fn * r + mu * R * 2.5 + mu * Fn * 2.0) / aH
        R = math.hypot(Fx, Fc + Fh)
        return dict(Fc=Fc, Fn=Fn, Fx=Fx, Fh=Fh, R=R, th=math.degrees(th), r=r)
    A0 = lever_A(IN["F_mate"])
    A0f = lever_A(IN["F_mate"], mu=IN["mu"][1])
    A1 = lever_A(IN["F_mate"], s=1.0)
    C["A"] = dict(seated=A0, seated_fric=A0f, open=A1)
    # card force if the card is blocked and the hand squeezes F_sq (no stop reached)
    C["A"]["blocked"] = IN["F_sq"] * aH * math.cos(t0) / r0
    # grip on the stop screw (A), card seated with F_mate, the hand squeezing F_sq at the grip centre
    xS = NA["gstop"][0]; aS_stop = P[0] - xS
    Cstop = (IN["F_sq"] * aH - A0["Fn"] * r0) / aS_stop
    C["A"]["stop"] = dict(x=xS, a=aS_stop, C=Cstop)
    # ---------------------------------------------------------------- 3. version B limiter
    gl = NB["gl"]
    aSp = P[0] - gl["x"]                                  # 119.5
    S0 = gl["rate"] * (gl["free"] - gl["L0"]); S1 = gl["rate"] * (gl["free"] - gl["L1"])
    def card_B(S, mu=0.0, s=0.0):
        th = math.radians(link_at(s)["th"]); r = link_at(s)["r"]
        Fc = S * aSp * math.cos(th) / r
        for _ in range(30):                               # lever's own friction (pivot and link pin) lowers the card force
            Fn = Fc / math.cos(th); R = math.hypot(Fc * math.tan(th), S + Fc)
            Fn = (S * aSp - mu * R * 2.5) / (r + mu * 2.0)
            Fc = Fn * math.cos(th)
        return Fc
    C["B"] = dict(aS=aSp, S0=S0, S1=S1, L0=gl["L0"], L1=gl["L1"], k=gl["rate"], free=gl["free"], fmax=gl["fmax"], dmax=gl["dmax"],
                  Fc0=card_B(S0), Fc1=card_B(S1), Fc0_mu=card_B(S0, IN["mu"][1]), Fc1_mu=card_B(S1, IN["mu"][1]),
                  Fc0_model=S0 * aSp / 34.0, Fc1_model=S1 * aSp / 34.0, travel=gl["travel"], psi_deg=gl["psi_deg"],
                  pct_load=S1 / gl["fmax"] * 100, pct_defl=(gl["free"] - gl["L1"]) / gl["dmax"] * 100)
    # preload set screw (B): the screw's tip sets the spring's lower seat; spring length L = z_top - tip - seat
    ss = NB["ss"]
    def card_at_tip(tip, give=0.0):
        Ls = ss["gs_ztop"] - tip - ss["wash_t"] - give
        return Ls, gl["rate"] * (gl["free"] - Ls), card_B(gl["rate"] * (gl["free"] - Ls))
    tips = dict(min=ss["tip_min"], nom=ss["tip"], max=ss["tip_max"])
    rng = {k: dict(tip=t, L=card_at_tip(t)[0], S=card_at_tip(t)[1], Fc=card_at_tip(t)[2], L1=card_at_tip(t, gl["travel"])[0],
                   S1=card_at_tip(t, gl["travel"])[1], Fc1=card_at_tip(t, gl["travel"])[2]) for k, t in tips.items()}
    per_turn_S = gl["rate"] * ss["pitch"]
    per_turn_F = card_B(per_turn_S)
    Smax = rng["max"]["S1"]                               # largest spring force the screw can ever see: highest setting, full give
    # the screw: M3 thread in the brass insert, buckling of the free length above the insert, the insert pushed out of its hole
    d3 = 3.0 - 1.22687 * 0.5                              # M3 x 0.5 minor diameter
    L_free = ss["tip_max"] - ss["ins_top"]
    I3 = math.pi * d3 ** 4 / 64
    Pcr = math.pi ** 2 * IN["E_st"] * I3 / (4 * L_free ** 2)      # fixed in the insert, free at the tip
    tau_thr = Smax / (0.5 * math.pi * 3.0 * 3.0)          # thread shear in the insert, at least 3 mm (6 threads) engaged: about half the cylinder at the major diameter
    # the seat: a disc on the flat point (radius r0) loaded by the spring's end ring (radius b): plate formula, the same as the spring seats elsewhere
    b_ring = (gl["od"] - gl["wire"]) / 2; r0 = 1.0       # ISO 4026 M3 flat point: 2.0 mm max
    nu = 0.3; tw = ss["wash_t"]
    sig_disc = 3 * Smax / (2 * math.pi * tw ** 2) * ((1 + nu) * math.log(b_ring / r0) + 1 - (1 - nu) * r0 ** 2 / (4 * b_ring ** 2))
    sig_point = Smax / (math.pi * r0 ** 2)               # the screw's flat point pressing on the printed seat (compression)
    C["ss"] = dict(ss, rng=rng, per_turn_S=per_turn_S, per_turn_F=per_turn_F, Smax=Smax, d3=d3, L_free=L_free, Pcr=Pcr, tau_thr=tau_thr,
                   b_ring=b_ring, r0=r0, sig_disc=sig_disc, sig_point=sig_point, insert=IN["insert_M3"], screw_d=3.0, screw_dp=2.0,
                   kg_give=card_B(S0) / 9.81, give_mm_turn=ss["pitch"],
                   loose=(ss["gs_ztop"] - ss["ins_top"] - ss["wash_t"]) - gl["free"])     # (kept for reference: a seat with a hole would fall to the bore floor)
    # landing point of the grip on the fixed grip (closest points from the model's check_limiter: back corner of the walls)
    xC = -187.1; aC = P[0] - xC
    C["B"]["xC"], C["B"]["aC"] = xC, aC
    hands = (-121.0, -150.0, -171.0)                      # finger loop opening x -171..-121, middle -146; -150 = the grip centre used throughout
    rows = []
    for xh in hands:
        ah = P[0] - xh
        Fh0 = S0 * aSp / ah; RG0 = Fh0 - S0
        Fh1 = S1 * aSp / ah; RG1 = Fh1 - S1
        sq = {}
        for F in (100.0, IN["F_sq"]):
            Cl = (F * ah - S1 * aSp) / aC; RG = F - S1 - Cl
            sq[F] = dict(C=Cl, RG=RG)
        rows.append(dict(xh=xh, ah=ah, Fh0=Fh0, RG0=RG0, Fh1=Fh1, RG1=RG1,
                         hinge_fric=[m * abs(RG1) * 2.5 / ah for m in IN["mu"]], sq=sq))
    C["B"]["hands"] = rows
    # the 12 Dec design: grip carried by two guide pins in arcs, no hinge (old geometry, kept here to show why it was replaced)
    old_pins = [np.array([-168.0, 52.5]), np.array([-112.0, 52.5])]
    def old_design(S, xh, mu):
        r = [p - P for p in old_pins]; rho = [float(np.hypot(*x)) for x in r]
        u = [x / np.hypot(*x) for x in r]; t = [np.array([x[1], -x[0]]) / np.hypot(*x) for x in r]
        ah = P[0] - xh
        for s1, s2 in itertools.product((1, -1), repeat=2):
            A = np.zeros((3, 3)); b = np.zeros(3); sg = (s1, s2)
            for i in range(2):
                A[0:2, i] = u[i] - mu * sg[i] * t[i]; A[2, i] = mu * sg[i] * rho[i]
            A[0:2, 2] = [0, 1]; b[0:2] = [0, S]; A[2, 2] = -ah; b[2] = -aSp * S
            x = np.linalg.solve(A, b)
            if all(np.sign(x[i]) == sg[i] for i in range(2)) and x[2] > 0:
                N = x[:2]
                Fc = (aSp * S + mu * sum(abs(N[i]) * rho[i] for i in range(2))) / r0 * math.cos(t0)
                return dict(N=[float(n) for n in N], Fh=float(x[2]), Fc=float(Fc), lock=False)
        return dict(lock=True)
    C["old"] = dict(pins=[list(p) for p in old_pins],
                    ang=[float(math.degrees(math.atan2(-(p - P)[1], -(p - P)[0]))) for p in old_pins],
                    rho=[float(np.hypot(*(p - P))) for p in old_pins],
                    rows=[dict(xh=xh, mu=mu, **old_design(S1, xh, mu)) for xh in (-150.0, -120.0, -178.0) for mu in (0.0,) + IN["mu"]])
    # ---------------------------------------------------------------- 4. springs
    LA_, LB_ = log("A"), log("B")
    sp = {}
    for v, Nv in (("A", NA), ("B", NB)):
        rs = Nv["rs"]
        sp["rs_" + v] = dict(k=rs["rate"], free=rs["free"], solid=rs["solid"], fmax=rs["fmax"], dmax=rs["dmax"], arm=rs["arm"],
                             L_seat=rs["L_seat"], L_open=rs["L_open"], F_seat=rs["rate"] * (rs["free"] - rs["L_seat"]),
                             F_open=rs["rate"] * (rs["free"] - rs["L_open"]), tilt=rs["tilt_open"], x=rs["x"])
        q = sp["rs_" + v]
        q["hand_seat"], q["hand_open"] = q["F_seat"] * q["arm"] / aH, q["F_open"] * q["arm"] / aH
    ls = NA["ls"]
    sp["ls"] = dict(k=ls["rate"], free=ls["free"], solid=ls["solid"], fmax=ls["fmax"], dmax=ls["dmax"], L_closed=ls["L_closed"],
                    L_pulled=ls["L_pulled"], F_closed=ls["rate"] * (ls["free"] - ls["L_closed"]), F_pulled=ls["rate"] * (ls["free"] - ls["L_pulled"]))
    sp["gl"] = dict(k=gl["rate"], free=gl["free"], solid=gl["solid"], fmax=gl["fmax"], dmax=gl["dmax"], L0=gl["L0"], L1=gl["L1"], F0=S0, F1=S1)
    for k, q in sp.items():
        Ls = [q[a] for a in ("L_seat", "L_open", "L_closed", "L_pulled", "L0", "L1") if a in q]
        Lmin = min(Ls)
        q["Fmax_used"] = q["k"] * (q["free"] - Lmin); q["pct"] = q["Fmax_used"] / q["fmax"] * 100
        q["defl_pct"] = (q["free"] - Lmin) / q["dmax"] * 100
    C["springs"] = sp
    # ---------------------------------------------------------------- 5. pins and bearings
    t_ear = NA["bar_w"] / 2 - NA["lw_half"] - 0.3
    w_lev = 2 * NA["lw_half"]
    cb_t = 10.0 - NA["cb_ear"]
    pins = {}
    FhB1 = S1 * aSp / aH
    RB = math.hypot(C["B"]["Fc1"] * math.tan(t0), S1 + C["B"]["Fc1"])
    for v, R, Fn in (("A", A0["R"], A0["Fn"]), ("B", RB, C["B"]["Fc1"] / math.cos(t0))):
        span = w_lev + 0.6 + t_ear                        # simply supported between the ears' mid-planes, load in the middle
        M = R * span / 4
        pins[v] = dict(R=R, Fn=Fn, piv_tau=R / (2 * math.pi * 2.5 ** 2), piv_bear_lev=R / (5.0 * w_lev), piv_bear_ear=R / (5.0 * 2 * t_ear),
                       piv_span=span, piv_M=M, piv_sig=M / (math.pi * 5.0 ** 3 / 32),
                       link_tau=Fn / (2 * math.pi * 2.0 ** 2), link_bear_lev=Fn / (4.0 * w_lev), link_bear_cb=Fn / (4.0 * 2 * cb_t))
    # B: hinge plates on the pivot pin, worst over-squeeze case
    RGmax = max(r["sq"][IN["F_sq"]]["RG"] for r in rows)
    ht = NB["gl"]["hinge_t"]
    pins["hinge"] = dict(RG=RGmax, per_plate=RGmax / 2, bear=RGmax / 2 / (5.0 * ht), arm=0.3 + ht / 2,
                         M=RGmax / 2 * (0.3 + ht / 2), sig=RGmax / 2 * (0.3 + ht / 2) / (math.pi * 5.0 ** 3 / 32))
    # guide pin (B): pull-off, the grip drives the lever through the pin at the rest end
    rho_g = NB["gl"]["gslots"][0][2]
    G = IN["F_pull"] * r0 / rho_g
    pins["guide"] = dict(rho=rho_g, G=G, tau=G / (2 * math.pi * 2.0 ** 2), bear=G / (4.0 * 2 * 4.4))
    pins["cross"] = dict(F=sp["rs_A"]["F_seat"], tau=sp["rs_A"]["F_seat"] / (2 * math.pi * 2.0 ** 2))
    pins.update(t_ear=t_ear, w_lev=w_lev, cb_t=cb_t)
    C["pins"] = pins
    # ---------------------------------------------------------------- 6. printed parts in bending (sliced sections of the real parts)
    def Mx(forces, x):
        """bending moment at section x from the forces to its left: forces = [(x_i, F_i up)]"""
        return sum(F * (x - xi) for xi, F in forces if xi < x)
    bend = {}
    # lever A, normal: hand F_h up at x_H; the section moment between hand and pivot
    def lever_rows(secs, forces, xs):
        out = []
        for x in xs:
            s, xk = sec_at(secs, x)
            if s is None:
                continue
            M = Mx(forces, xk)
            out.append(dict(x=xk, A=s["A"], I=s["I"], Z=s["Z"], M=M, sig=abs(M) / s["Z"], z=s["ext"][2]))
        return out
    xs_lev = [-110, -96, -90, -80, -76, -74, -72, -70, -66]
    bend["lev_A"] = lever_rows(NA["sec"]["lever"], [(xH, A0["Fh"])], xs_lev)
    bend["lev_A_stop"] = lever_rows(NA["sec"]["lever"], [(xS, -Cstop), (xH, IN["F_sq"])], [-150, -130] + xs_lev)
    bend["lev_B"] = lever_rows(NB["sec"]["lever"], [(gl["x"], S1)], [-150, -130] + xs_lev)
    # moving grip (B), over-squeeze, hand at each end of the loop: landing C down at xC, spring S1 down, hand F up; hinge at P
    gr = []
    for r in rows:
        F = IN["F_sq"]; Cl = r["sq"][F]["C"]
        gr.append(dict(xh=r["xh"], rows=lever_rows(NB["sec"]["grip"], [(xC, -Cl), (gl["x"], -S1), (r["xh"], F)], [-175, -160, -145, -130, -115, -100, -96, -90, -80, -70])))
    bend["grip_B"] = gr
    # fixed grip: thumb force down at the hand's x on top of the fixed grip; landing (B) or stop (A) pushes it up
    fg = {}
    for v, Nv in (("A", NA), ("B", NB)):
        cases = []
        if v == "A":
            cases.append(("normal", [(xH, -A0["Fh"])]))
            cases.append(("squeeze", [(xS, Cstop), (xH, -IN["F_sq"])]))
        else:
            cases.append(("normal", [(xH, -FhB1)]))
            for r in rows:
                cases.append((f"squeeze {r['xh']:g}", [(xC, r["sq"][IN["F_sq"]]["C"]), (r["xh"], -IN["F_sq"])]))
        fg[v] = [dict(case=c, rows=lever_rows(Nv["sec"]["fixed_grip"], f, [-120, -114, -105, -95, -85, -75])) for c, f in cases]
    bend["fixed"] = fg
    # hinge plates: both plates together (the slice holds both), load R_G at the pin
    hp = NB["sec"]["grip"]["-96"]
    bend["hinge"] = [dict(xh=r["xh"], RG=r["sq"][IN["F_sq"]]["RG"], M=r["sq"][IN["F_sq"]]["RG"] * (P[0] - (-96.0)), Z=hp["Z"],
                          sig=r["sq"][IN["F_sq"]]["RG"] * (P[0] - (-96.0)) / hp["Z"]) for r in rows]
    bend["hinge_normal"] = dict(RG=rows[0]["RG1"], sig=rows[0]["RG1"] * (P[0] + 96.0) / hp["Z"])
    bend["hinge_sec"] = dict(A=hp["A"], I=hp["I"], Z=hp["Z"], t=ht, h=NB["gl"]["hinge_z"][1] - NB["gl"]["hinge_z"][0])
    # tower: column x -70..-52; loads above a cut at height z: pivot (up), thumb (down) and, in B, the landing
    tw = {}
    for v, Nv in (("A", NA), ("B", NB)):
        out = []
        if v == "A":
            loads = {"normal": [(P[0], A0["Fc"] + A0["Fh"]), (xH, -A0["Fh"])],
                     "squeeze": [(P[0], A0["Fc"] + IN["F_sq"] - Cstop), (xS, Cstop), (xH, -IN["F_sq"])]}
        else:
            Fc1 = C["B"]["Fc1"]
            loads = {"normal": [(P[0], Fc1 + FhB1), (xH, -FhB1)]}
            for r in rows:
                F = IN["F_sq"]; q = r["sq"][F]
                loads[f"squeeze {r['xh']:g}"] = [(P[0], S1 + Fc1 + q["RG"]), (xC, q["C"]), (r["xh"], -F)]
        for case, ld in loads.items():
            best = None
            for zk, s in Nv["sec"]["tower"].items():
                cg = s["cg"]
                Fz = sum(F for _, F in ld); M = sum(F * (x - cg) for x, F in ld)
                sig = abs(Fz) / s["A"] + abs(M) / s["Z"]
                if best is None or sig > best["sig"]:
                    best = dict(case=case, z=float(zk), A=s["A"], Z=s["Z"], cg=cg, Fz=Fz, M=M, sig=sig)
            out.append(best)
        tw[v] = out
    bend["tower"] = tw
    C["bend"] = bend
    # ---------------------------------------------------------------- 7. linear guide (MGN9H) and its screws
    xc = NA["x_card"]; xl = L0[0]
    gd = {}
    for v, Fc in (("A", IN["F_mate"]), ("B", C["B"]["Fc1"])):
        Fx0 = Fc * math.tan(t0); Fx1 = Fc * math.tan(t1)
        MP_ = Fc * (xc - xl) / 1000                       # pitch: card force and link force, along z, 91 mm apart in x
        MY_ = Fc * (NA["yh"] - 0.0) / 1000                # yaw: the same pair, YH apart in y (card on the connector axis y = 0)
        MY_old = Fc * (NA["yc"] - 0.0) / 1000
        MR_ = Fx1 * (NA["yh"] - NA["yc"]) / 1000          # roll: the sideways force at the link pin, off the rail centre in y
        use = MP_ / IN["MP"] + MY_ / IN["MY"] + MR_ / IN["MR"] + Fx1 / IN["C0"]
        gd[v] = dict(Fc=Fc, Fx0=Fx0, Fx1=Fx1, MP=MP_, MY=MY_, MY_old=MY_old, MR=MR_, use=use, arm=xc - xl)
    # carriage screws: pitch moment as tension, 2 rows 16 mm apart (z 18 and 34), 2 screws per row
    zs = sorted(set(c[1] for c in NA["car_screws"])); dz = zs[1] - zs[0]
    T_car = gd["B"]["MP"] * 1000 / (2 * dz)
    # rail screws into the frame inserts: same moment, 2 screws 40 mm apart
    dzr = NA["railz"][1] - NA["railz"][0]
    T_rail = gd["B"]["MP"] * 1000 / dzr
    C["guide"] = dict(rows=gd, dz=dz, T_car=T_car, T_car_proof=IN["A2_70_proof"] * IN["As_M3"], T_rail=T_rail, dzr=dzr)
    # ---------------------------------------------------------------- 8. jaws: bending along the real sections, sag; jaw screws; back jaw screws
    def jaw(secs, F, xF, x_fix, x_end):
        xs = sorted(float(k) for k, s in secs.items() if s is not None and x_fix <= float(k) <= x_end)
        rows_ = []
        for x in xs:
            s = secs[f"{x:g}"]
            M = F * max(0.0, xF - x)
            rows_.append(dict(x=x, M=M, I=s["I"], Z=s["Z"], sig=M / s["Z"]))
        # sag at xF: integrate M/EI twice from the fixed end (unit-load method: delta = int M m / EI dx, m = xF - x)
        xa = np.array([r["x"] for r in rows_]); Ia = np.array([r["I"] for r in rows_]); Ma = np.array([r["M"] for r in rows_])
        m = np.maximum(0.0, xF - xa)
        sag = float(np.trapezoid(Ma * m / (IN["E_st"] * Ia), xa))
        worst = max(rows_, key=lambda r: r["sig"])
        return dict(rows=rows_, sag=sag, worst=worst, x_fix=x_fix, F=F, xF=xF)
    FcB = C["B"]["Fc1"]
    fj = NA["sec"]["front_jaw"]; bj = NA["sec"]["back_jaw"]
    xfix_f = NA["blk_x1"]                                   # front jaw: free from the carriage block's front face
    xfix_b = NA["bx"]                                       # back jaw: free from the frame base's front edge
    # the front jaw's two critical sections: the end of the carriage block (full bar) and the milled step (thinner, with a stress concentration)
    def crit(F):
        s_blk, x_blk = sec_at(fj, xfix_f + 0.05)
        s_stp, x_stp = sec_at(fj, NA["fj_step_x"] + 0.6)               # plain milled section just past the R0.5 corner
        Mb = F * (xc - xfix_f); Ms = F * (xc - NA["fj_step_x"])
        return dict(block=dict(x=xfix_f, M=Mb, Z=s_blk["Z"], t=s_blk["ext"][2][1] - s_blk["ext"][2][0], sig=Mb / s_blk["Z"]),
                    step=dict(x=NA["fj_step_x"], M=Ms, Z=s_stp["Z"], t=s_stp["ext"][2][1] - s_stp["ext"][2][0], sig_nom=Ms / s_stp["Z"],
                              Kt=IN["Kt_step"], sig=IN["Kt_step"] * Ms / s_stp["Z"], Kt_max=IN["Sy_304"] / IN["SF"] / (Ms / s_stp["Z"])))
    C["jaws"] = dict(crit_B=crit(FcB), crit_A=crit(IN["F_mate"]), crit_pull=crit(IN["F_pull"]),
                     front_push=jaw(fj, FcB, xc, xfix_f, 64.0), front_push_A=jaw(fj, IN["F_mate"], xc, xfix_f, 64.0),
                     front_pull=jaw(fj, IN["F_pull"], xc, xfix_f, 64.0),
                     back_push=jaw(bj, FcB, NA["x_anvil"], xfix_b, 64.0), back_push_A=jaw(bj, IN["F_mate"], NA["x_anvil"], xfix_b, 64.0),
                     bar_Z=NA["bar_w"] * NA["bar_t"] ** 2 / 6, bar_I=NA["bar_w"] * NA["bar_t"] ** 3 / 12,
                     gap_Z=NA["bar_w"] * NA["fj_gap_t"] ** 2 / 6, bar_t=NA["bar_t"], gap_t=NA["fj_gap_t"], step_x=NA["fj_step_x"])
    Ms = FcB * (xc - NA["fj_step_x"])
    C["jaws"]["need_t_nom"] = math.sqrt(6 * Ms * IN["SF"] / (IN["Sy_304"] * NA["bar_w"]))
    C["jaws"]["need_t_kt"] = math.sqrt(6 * Ms * IN["Kt_step"] * IN["SF"] / (IN["Sy_304"] * NA["bar_w"]))
    C["jaws"]["clear"] = NA["gap"] - NA["stub"] - (NA["zf0"] + NA["fj_gap_t"] + NA["stroke"])    # open jaw top to the neighbour's stubs
    # jaw screws: jaw tips about the block's front edge; screws behind it in tension, linear with distance
    d = [xfix_f - x for x in NA["jawx"]]; Sd2 = sum(q * q for q in d)
    Mj = FcB * (xc - xfix_f)
    C["jaws"]["jaw_screws"] = dict(d=d, M=Mj, T=[Mj * q / Sd2 for q in d], edge=xfix_f)
    # back jaw clamp screws: load down at the anvil; the jaw bears up... it can only bear on the frame base from below,
    # so it turns about its rear end (x_r) and the clamp screws pull it up (linear with distance from x_r)
    x_r = NA["clamp"][0][0] - 8.0                           # back jaw rear end: first hole 8 mm from it (drawing)
    dc = [c[0] - x_r for c in NA["clamp"]]; Sdc2 = sum(q * q for q in dc)
    Mb = FcB * (NA["x_anvil"] - x_r)
    Tb = [Mb * q / Sdc2 for q in dc]
    C["jaws"]["clamp_screws"] = dict(x_r=x_r, d=dc, M=Mb, T=Tb, Rr=sum(Tb) - FcB, proof=IN["A2_70_proof"] * IN["As_M4"])
    C["jaws"]["inserts"] = dict(M4=IN["insert_M4"], M3=IN["insert_M3"])
    # ---------------------------------------------------------------- 9. foot rail (pull-off): beam cross-check and the finite-element runs
    fea = {}
    for case in ("contact", "clamped", "dec13_contact"):
        p = os.path.join(ROOT, "fea", f"foot_rail_fea_{case}.json")
        if os.path.exists(p):
            fea[case] = json.load(open(p))
    ft = NA["sec"]["foot"]
    s_edge, x_edge = sec_at(ft, 0.0)                          # 15 Dec: the wall alone at the board edge (the tab is behind, the flange starts at x = 43.5)
    Mf = IN["F_pull"] * (xc - x_edge)
    beam = dict(x=x_edge, M=Mf, I=s_edge["I"], Z=s_edge["Z"], sig=Mf / s_edge["Z"])
    ct = fea["contact"]
    ra = ct.get("regions_away") or {k: v for k, v in ct["regions"].items()}
    pk = max(v[0] for v in ra.values())
    gen = max(v[0] for k, v in ra.items() if k not in ("tab", "bridge_tail"))
    C["foot"] = dict(fea=fea, beam=beam, peak=pk, general=gen, regions=ra,
                     F_local_yield=IN["F_pull"] * IN["Sy_301q"] / pk, F_general_yield=IN["F_pull"] * IN["Sy_301q"] / gen,
                     F_local_yield_typ=IN["F_pull"] * IN["Sy_301q_typ"] / pk,
                     F_local_304=IN["F_pull"] * IN["Sy_304"] / pk, F_general_304=IN["F_pull"] * IN["Sy_304"] / gen)
    # ---------------------------------------------------------------- 10. logs: inserts and screws tables, interference lines
    C["logs"] = {}
    for v, txt in (("A", LA_), ("B", LB_)):
        ins = [[c.strip() for c in ln.split("|")] for ln in txt.split("INSERT WALLS")[1].split("FASTENERS")[0].splitlines()[1:] if ln.startswith("  ") and "|" in ln]
        fl = [[c.strip() for c in ln.split("|")] for ln in txt.split("FASTENERS")[1].splitlines()[1:] if ln.startswith("  ") and "|" in ln]
        C["logs"][v] = dict(inserts=ins, fast=fl, interf=[ln for ln in txt.splitlines() if ln.startswith("INTERFERENCES")])
    m = re.search(r"limiter given: moving grip to the fixed grip ([\d.]+) mm", LB_)
    C["B"]["landing_gap"] = float(m.group(1)) if m else None
    return C


if __name__ == "__main__":
    C = calc()
    print("ratio", C["ratio"], "link", C["link"])
    print("A", {k: {a: round(b, 2) for a, b in v.items()} if isinstance(v, dict) else round(v, 1) for k, v in C["A"].items()})
    print("B", {k: (round(v, 2) if isinstance(v, float) else '') for k, v in C["B"].items()})
    for r in C["B"]["hands"]:
        print("  hand", r["xh"], round(r["Fh0"], 1), round(r["RG1"], 1), [round(f, 3) for f in r["hinge_fric"]], {F: {a: round(b, 1) for a, b in q.items()} for F, q in r["sq"].items()})
    for r in C["old"]["rows"]:
        print("  old", r)
    for k, q in C["springs"].items():
        print("spring", k, {a: round(b, 2) for a, b in q.items()})
    print("pins", {k: ({a: round(b, 2) for a, b in v.items()} if isinstance(v, dict) else v) for k, v in C["pins"].items()})
    for k in ("lev_A", "lev_A_stop", "lev_B"):
        print(k, [(r["x"], round(r["M"]), round(r["Z"], 1), round(r["sig"], 1)) for r in C["bend"][k]])
    for g in C["bend"]["grip_B"]:
        print("grip", g["xh"], [(r["x"], round(r["M"]), round(r["sig"], 1)) for r in g["rows"]])
    for v in "AB":
        for c in C["bend"]["fixed"][v]:
            print("fixed", v, c["case"], [(r["x"], round(r["M"]), round(r["sig"], 1)) for r in c["rows"]])
        print("tower", v, [(t["case"], t["z"], round(t["Fz"], 1), round(t["M"]), round(t["sig"], 2)) for t in C["bend"]["tower"][v]])
    print("hinge", C["bend"]["hinge"], C["bend"]["hinge_normal"], C["bend"]["hinge_sec"])
    print("guide", C["guide"])
    for k in ("front_push", "front_push_A", "front_pull", "back_push", "back_push_A"):
        j = C["jaws"][k]; print(k, "sag", round(j["sag"], 3), "worst", {a: round(b, 1) for a, b in j["worst"].items()})
    print("jaw screws", C["jaws"]["jaw_screws"]); print("clamp", C["jaws"]["clamp_screws"])
    print("foot", {k: v for k, v in C["foot"].items() if k != "fea"}, list(C["foot"]["fea"]))
