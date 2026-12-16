"""Every number of the force analysis (15 Dec night: vertical handles), computed from the model's numbers (docs/fa/numbers_A.json,
numbers_B.json, written by fa_numbers.py), the model logs, the finite-element results (fea/*.json) and the stated inputs below.
fa_tex.py prints them into the document with the equations they come from; nothing in the document is typed by hand.

The mechanism: the lever turns about a pin along z; its short arm pushes the slider along x through the slider pin; the slider's slot,
slanted 32 degrees, pushes the drive pin, and with it the carriage block and the front jaw, along z. Friction is taken in every
sliding contact: the drive pin in the slot (mu_s), the slider in its guide (mu_g), the pins turning in printed holes (mu_p).

python3 docs/fa_calc.py   -> prints a summary (the document builder imports calc())."""
import os, json, math, re
import numpy as np
import fa_sec

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

IN = dict(
    F_mate=72.0,        # N, largest force to seat an SRAM card (assumed; measure)
    F_pull=40.0,        # N, force to pull a card off (assumed; measure)
    F_sq=150.0,         # N, a hard squeeze of the grips (over-squeeze case)
    mu=(0.15, 0.35),    # friction, greased / dry: steel pin in printed PETG, PETG on PETG (bounds)
    F_drag=(1.0, 2.7),  # N, what the jaw side resists when the return spring opens it: rail seals; plus the jaw, block and carriage lifted against gravity (0.17 kg)
    E_st=193e3,         # MPa, 300-series stainless
    Sy_304=205.0,       # MPa, 304 annealed bar, minimum yield (ASTM A276 / A479)
    Sy_301q=517.0,      # MPa, foot rail sheet: 4130 normalized, minimum yield (AMS 6345)
    Sy_4130a=360.0,     # MPa, 4130 annealed, typical yield (if a supplier substitutes annealed sheet)
    S_petg=36.0,        # MPa, PETG printed, in the plane of the layers (PolyMax PETG-ESD, X-Y)
    S_petg_z=20.0,      # MPa, PETG printed, across the layers (PolyMax PETG-ESD, Z)
    SF=3.0,             # design rule (14 Dec): factor of safety of at least 3 on the strength of ordinary materials
    pin_Sy=1300.0,      # MPa, hardened dowel pin (ISO 8734, HRC 52-62): yield, conservative
    insert_M3=1300.0,   # N, average pull-out of an M3 heat-set insert (3D People white paper)
    insert_M4=2700.0,   # N, same for M4
    MR=17.91, MP=18.62, MY=18.62, C0=3930.0,   # MGN9H static ratings, N m and N: the lower of the two data sources
    A2_70_proof=450.0, As_M3=5.03, As_M4=8.78,
)
R_PIV, R_SPIN = 2.5, 2.0              # friction radii: pivot pin 5 mm, slider pin 4 mm (the pins turn in the lever)
MU_R = 0.01                          # the bearing on the drive pin rolling on the slot's walls (taken high)
IN.update(C0_MR105=167.0, E_petg=2100.0, nu_petg=0.38)   # MR105ZZ static radial rating, N (makers' tables 0.16-0.17 kN); PETG modulus


def J(v):
    return json.load(open(os.path.join(HERE, "fa", f"numbers_{v}.json")))


def log(v):
    return open(os.path.join(ROOT, "log.txt" if v == "A" else "log_limiter.txt")).read()


def S_(d):
    """a stored cut back into what fa_sec.stress wants"""
    if d is None:
        return None
    d = dict(d); d["pts"] = np.array(d["pts"]); return d


def sig(cutd, normal, pos, loads, side):
    return fa_sec.sig_loads(S_(cutd), normal, pos, loads, side)


def z_props(cutd):
    """for a cut normal to x: second moment and section modulus for bending whose stress varies along z (the jaws, the foot rail)"""
    s = S_(cutd); Ibb = s["Ibb"]; c = max(abs(s["pts"][:, 1] - s["cb"]))
    return dict(I=Ibb, Z=Ibb / c, A=s["A"], t=s["ext"][1][1] - s["ext"][1][0])


def calc():
    NA, NB = J("A"), J("B")
    C = dict(IN=IN)
    mu0, mu1 = IN["mu"]
    P = np.array(NA["piv"]); xH = NA["hand_x"]; aH = P[0] - xH
    th = math.radians(NA["wedge_deg"]); s_tr = NA["s_trav"]; L = NA["stroke"]
    rs = NA["rs"]
    G = dict(P=list(P), xH=xH, aH=aH, theta=NA["wedge_deg"], s_trav=s_tr, stroke=L, spin=NA["spin"], dpin=NA["dpin"], slider=NA["slider"],
             channel=NA["channel"], lever=NA["lever"], rs=rs, x_card=NA["x_card"], j1=NA["j1"], x_anvil=NA["x_anvil"], anvil=NA["anvil"],
             yc=NA["yc"], blk_x1=NA["blk_x1"], bx=NA["bx"], jawx=NA["jawx"], clamp=NA["clamp"], car_screws=NA["car_screws"], railz=NA["railz"],
             rail_y=NA["rail_y"], car_face_x=NA["car_face_x"], mz=NA["mz"], piv_len_A=NA["lever"]["piv_len"], piv_len_B=NB["lever"]["piv_len"],
             bar_w=NA["bar_w"], bar_t=NA["bar_t"], foot_t=NA["foot_t"], foot_leg_x0=NA["foot_leg_x0"], wall_top=NA["wall_top"], wall_y=NA["wall_y"],
             tab_x=NA["tab_x"], tab_screws=NA["tab_screws"], flange_x0=NA["flange_x0"], foot_z0=NA["foot_z0"], shoe_t=NA["shoe_t"], gap=NA["gap"],
             stub=NA["stub"], fj_gap_t=NA["fj_gap_t"], fj_step_x=NA["fj_step_x"], zf0=NA["zf0"], spring_names=NB["spring_names"], hand_y=NA["hand_y"],
             gstop=NA["gstop"], gs_boss_top=NA["gs_boss_top"], arm_r=NA["arm_r"], lev_angle=NA["lev_angle"], pin_r=NA["pin_r"], ear_v=NA["lever"]["ear_v"])
    C["geo"] = G
    ZM = NA["spin"][2]
    D = np.array([NA["dpin"]["x"], (NA["slider"]["y"][0] + NA["slider"]["y"][1]) / 2, NA["dpin"]["z"]])     # drive pin, at the middle of the slider's height
    z_wall = NA["slider"]["z"][1] + 0.3                                                                     # the guide's far wall: the slider bears on it when closing
    G["D"] = list(D); G["z_wall"] = z_wall

    # ---------------------------------------------------------------- 1. kinematics and the ideal ratio
    def pin_at(s):
        return np.array([NA["spin"][0] - s_tr * s, NA["spin"][1]])
    def rs_T(s):
        return np.array(rs["T_seat"] if s == 0 else rs["T_open"])
    def rs_F(s):
        return rs["F_seat"] if s == 0 else rs["F_open"]
    def arm_geo(s):
        d = pin_at(s) - P[:2]; r = float(np.hypot(*d)); return d, r
    d0, r0 = arm_geo(0.0)
    ideal = aH * abs(d0[1]) / r0 ** 2 / math.tan(th)            # F_c / F_H, closed, no friction, no return spring
    C["kin"] = dict(r=[arm_geo(s)[1] for s in (0.0, 0.5, 1.0)], dx=[float(arm_geo(s)[0][0]) for s in (0.0, 0.5, 1.0)], dy=float(d0[1]),
                    ideal=ideal, ideal_mid=aH / abs(d0[1]) / math.tan(th), hand_travel=aH * math.radians(abs(NA["lev_angle"])))

    # ---------------------------------------------------------------- 2. statics of the chain, with friction
    def chain(Fz, mu_s, mu_g, mu_p, s=0.0, Frs=None, drive=None):
        """Fz: what resists the drive pin along z (the card, or the jaw's drag when opening). Returns the slider force Fs, the slot's
        own part F_slot, the lever's tangential pin force F_t and its components, the torque the lever needs T (to drive the chain and
        its pin friction, without the return spring), the pivot load R (for a given drive force on the lever, see below)."""
        d, r = arm_geo(s); dx, dy = float(d[0]), abs(float(d[1]))
        phi = math.atan(mu_s)
        F_slot = Fz * math.tan(th + phi)                         # slot: N (cos th - mu sin th) = Fz, x: N (sin th + mu cos th)
        Nslot = Fz / (math.cos(th) - mu_s * math.sin(th))
        Q = Nslot * math.hypot(1.0, mu_s)                         # the drive pin's load (normal and friction)
        Fs = F_slot
        for _ in range(40):
            Fty = Fs * dx / dy
            Fs = F_slot + mu_g * (Fz + abs(Fty))                  # the slider's guide: the side load Fz at the pin, the lever's y push at the fork
        Ft = Fs * r / dy
        return dict(Fz=Fz, F_slot=F_slot, Nslot=Nslot, Q=Q, Fs=Fs, Ft=Ft, Ftx=Fs, Fty=Fs * dx / dy, r=r, dx=dx, dy=dy, T_chain=Ft * r)

    def lever_A(Fc, mu, s=0.0, stop=0.0):
        """version A: hand force F_H at x_H that drives the card force Fc (closing), with the return spring against it; stop = force of the
        grip-stop screw pushing the grip up (over-squeeze)"""
        ch = chain(Fc, MU_R, mu, mu, s)
        Frs = rs_F(s); aRS = P[0] - rs_T(s)[0]
        Fh = (ch["T_chain"] + Frs * aRS + stop * (P[0] - NA["gstop"][0])) / aH
        for _ in range(40):
            Fl = np.array([-ch["Ftx"], -ch["Fty"]]) + np.array([0.0, Frs]) + np.array([0.0, -Fh]) + np.array([0.0, stop])   # forces on the lever but the pivot's
            R = float(np.hypot(*Fl))
            Fh = (ch["T_chain"] + Frs * aRS + stop * (P[0] - NA["gstop"][0]) + mu * (R * R_PIV + ch["Ft"] * R_SPIN)) / aH
        return dict(ch, Fh=Fh, R=R, Rvec=[-float(Fl[0]), -float(Fl[1])], Frs=Frs, aRS=aRS, mu=mu, Fc=Fc, s=s, stop=stop)

    rowsA = {}
    for F in (IN["F_mate"], 84.0):
        rowsA[F] = [lever_A(F, mu) for mu in (0.0, mu0, mu1)]
    C["A"] = dict(rows=rowsA, closed=lever_A(IN["F_mate"], mu1), start=lever_A(0.0, mu1, s=1.0), start_ideal=lever_A(0.0, 0.0, s=1.0),
                  blocked=IN["F_sq"] * ideal)
    # the grip on the stop screw, card seated at F_mate, a hard squeeze F_sq at the grip centre: the stop takes the rest
    Ln = lever_A(IN["F_mate"], 0.0)
    aS = P[0] - NA["gstop"][0]
    Cstop = (IN["F_sq"] * aH - Ln["T_chain"] - Ln["Frs"] * Ln["aRS"]) / aS
    C["A"]["stop"] = dict(x=NA["gstop"][0], a=aS, C=Cstop, sq=lever_A(IN["F_mate"], 0.0, stop=Cstop))
    C["A"]["stop"]["sq"]["Fh"] = IN["F_sq"]

    # ---------------------------------------------------------------- 3. version B: the limiter spring drives the lever
    gl = NB["gl"]; aSp = P[0] - gl["x"]
    S0 = gl["rate"] * (gl["free"] - gl["L0"]); S1 = gl["rate"] * (gl["free"] - gl["L1"])
    def card_B(S, mu, s=0.0):
        """card force when the limiter spring pushes the lever bar with S: bisection on the card force"""
        lo, hi = 0.0, 400.0
        Frs = rs_F(s); aRS = P[0] - rs_T(s)[0]
        for _ in range(60):
            Fc = (lo + hi) / 2; ch = chain(Fc, MU_R, mu, mu, s)
            Fl = np.array([-ch["Ftx"], -ch["Fty"]]) + np.array([0.0, Frs]) + np.array([0.0, -S])
            R = float(np.hypot(*Fl))
            need = ch["T_chain"] + Frs * aRS + mu * (R * R_PIV + ch["Ft"] * R_SPIN)
            if need > S * aSp: hi = Fc
            else: lo = Fc
        return dict(ch, Fc=Fc, R=R, Rvec=[-float(Fl[0]), -float(Fl[1])], S=S)
    Bk = {}
    for mu in (0.0, mu0, mu1):
        Bk[mu] = dict(give=card_B(S0, mu), full=card_B(S1, mu))
    # the tool is calibrated on a kitchen scale: the set screw is turned until the grip gives at F_mate on the card, whatever the friction is.
    def S_for(target, mu):
        lo, hi = 0.0, 60.0
        for _ in range(50):
            m_ = (lo + hi) / 2
            if card_B(m_, mu)["Fc"] > target: hi = m_
            else: lo = m_
        return (lo + hi) / 2
    dS = gl["rate"] * gl["travel"]
    cal = {}
    for mu in (0.0, mu0, mu1):
        S0c = S_for(IN["F_mate"], mu)
        cal[mu] = dict(S0=S0c, S1=S0c + dS, Fc0=IN["F_mate"], full=card_B(S0c + dS, mu))
        cal[mu]["Fc1"] = cal[mu]["full"]["Fc"]
    B1 = max(c_["Fc1"] for c_ in cal.values())
    C["B"] = dict(aS=aSp, S0=S0, S1=S1, L0=gl["L0"], L1=gl["L1"], k=gl["rate"], free=gl["free"], fmax=gl["fmax"], travel=gl["travel"], psi_deg=gl["psi_deg"],
                  rows=Bk, cal=cal, dS=dS, Fc0=IN["F_mate"], Fc1=B1, nominal_ideal=dict(give=Bk[0.0]["give"]["Fc"], full=Bk[0.0]["full"]["Fc"]),
                  nominal_dry=dict(give=Bk[mu1]["give"]["Fc"], full=Bk[mu1]["full"]["Fc"]), nominal_greased=dict(give=Bk[mu0]["give"]["Fc"], full=Bk[mu0]["full"]["Fc"]))
    # the grip: hand F at x_h, the spring S down on the bar = up on the grip at x_S, the hinge on the pivot carries the rest; landed: C on the stop boss
    xC = (NA["lever"]["stop_x"][0] + NA["lever"]["stop_x"][1]) / 2; aC = P[0] - xC
    hands = []
    for xh in (NA["lever"]["loop_in"][1], xH, NA["lever"]["loop_in"][0]):
        ah = P[0] - xh
        Fh0 = S0 * aSp / ah; Fh1 = S1 * aSp / ah
        sq = {}
        for F in (100.0, IN["F_sq"]):
            Cl = (F * ah - S1 * aSp) / aC; RG = F - S1 - Cl
            sq[F] = dict(C=Cl, RG=RG)
        hands.append(dict(xh=xh, ah=ah, Fh0=Fh0, Fh1=Fh1, RG1=Fh1 - S1, sq=sq, hinge_fric=[m * abs(Fh1 - S1) * R_PIV / ah for m in IN["mu"]]))
    C["B"].update(xC=xC, aC=aC, hands=hands)
    # preload set screw (B): on top of the grip; it pushes the printed seat down onto the spring. L = tip - seat - lower end
    ss = NB["ss"]
    def at_tip(tip, give=0.0):
        Ls = tip - ss["wash_t"] - gl["ybot"] - give
        S = gl["rate"] * (gl["free"] - Ls)
        return Ls, S, card_B(S, mu0)["Fc"]
    rng = {}
    for k_, t in dict(min=ss["tip_min"], nom=ss["tip"], max=ss["tip_max"]).items():
        a = at_tip(t); b = at_tip(t, gl["travel"])
        rng[k_] = dict(tip=t, L=a[0], S=a[1], Fc=a[2], L1=b[0], S1=b[1], Fc1=b[2])
    per_turn_S = gl["rate"] * ss["pitch"]; per_turn_F = card_B(S0 + per_turn_S, mu0)["Fc"] - card_B(S0, mu0)["Fc"]
    def mu_for(S):                                        # the friction at which a preload S gives F_mate on the card
        lo, hi = 0.0, 0.8
        for _ in range(40):
            m_ = (lo + hi) / 2
            if card_B(S, m_)["Fc"] > IN["F_mate"]: lo = m_
            else: hi = m_
        return (lo + hi) / 2
    Smax = max(r["S1"] for r in rng.values())
    d3 = 3.0 - 1.22687 * 0.5
    b_ring = (gl["od"] - gl["wire"]) / 2; r0p = 1.0; nu = 0.3; tw = ss["wash_t"]
    sig_disc = 3 * Smax / (2 * math.pi * tw ** 2) * ((1 + nu) * math.log(b_ring / r0p) + 1 - (1 - nu) * r0p ** 2 / (4 * b_ring ** 2))
    C["ss"] = dict(ss, rng=rng, per_turn_S=per_turn_S, per_turn_F=per_turn_F, Smax=Smax, mu_lo=mu_for(rng["max"]["S"]), mu_hi=mu_for(rng["min"]["S"]), d3=d3, tau_thr=Smax / (0.5 * math.pi * 3.0 * 3.0),
                   b_ring=b_ring, r0=r0p, sig_disc=sig_disc, sig_point=Smax / (math.pi * r0p ** 2), insert=IN["insert_M3"], kg_give=IN["F_mate"] / 9.81)

    # ---------------------------------------------------------------- 4. opening: the return spring, and pulling a card off
    op = []
    for s in (0.0, 1.0):
        for Fd in IN["F_drag"]:
            for mu in (mu0, mu1):
                ch = chain(Fd, MU_R, mu, mu, s)                  # the slider pulls the pin back up the slot: the same form with the drag as the load
                Frs = rs_F(s); aRS = P[0] - rs_T(s)[0]
                R = math.hypot(ch["Ftx"], Frs - ch["Fty"])
                need = ch["T_chain"] + mu * (R * R_PIV + ch["Ft"] * R_SPIN)
                op.append(dict(s=s, Fd=Fd, mu=mu, need=need, have=Frs * aRS, margin=Frs * aRS / need, Frs=Frs, aRS=aRS, ch=ch))
    xloop = (NA["lever"]["loop_in"][0] + NA["lever"]["loop_in"][1]) / 2; aL = P[0] - xloop
    pull = {}
    for mu in (0.0, mu0, mu1):
        ch = chain(IN["F_pull"], MU_R, mu, mu, 0.0)
        Frs = rs_F(0.0); aRS = P[0] - rs_T(0.0)[0]
        Fo = (ch["T_chain"] - Frs * aRS) / aL
        for _ in range(30):
            R = math.hypot(ch["Ftx"], ch["Fty"] - Frs - Fo)
            Fo = (ch["T_chain"] + mu * (R * R_PIV + ch["Ft"] * R_SPIN) - Frs * aRS) / aL
        pull[mu] = dict(ch, Fo=Fo, R=R)
    # B: the grip pulls the lever through the guide pin
    gp = gl["gpins"][0]; rho = math.hypot(gp[0] - P[0], gp[1] - P[1])
    Gpin = pull[mu1]["T_chain"] / rho * 1.0
    C["open"] = dict(rows=op, worst=min(op, key=lambda q: q["margin"]), pull=pull, xloop=xloop, aL=aL, rho=rho, Gpin=(pull[mu1]["T_chain"] + mu1 * (pull[mu1]["R"] * R_PIV + pull[mu1]["Ft"] * R_SPIN)) / rho)

    # ---------------------------------------------------------------- 5. springs
    sp = {}
    sp["rs"] = dict(k=rs["rate"], free=rs["free"], solid=rs["solid"], fmax=rs["fmax"], dmax=rs["dmax"], L_seat=rs["L_seat"], L_open=rs["L_open"],
                    F_seat=rs["F_seat"], F_open=rs["F_open"], tilt=rs["tilt_open"], arm_seat=P[0] - rs["T_seat"][0], arm_open=P[0] - rs["T_open"][0])
    sp["rs"]["hand_seat"] = sp["rs"]["F_seat"] * sp["rs"]["arm_seat"] / aH; sp["rs"]["hand_open"] = sp["rs"]["F_open"] * sp["rs"]["arm_open"] / aH
    ls = NA["ls"]
    sp["ls"] = dict(k=ls["rate"], free=ls["free"], solid=ls["solid"], fmax=ls["fmax"], dmax=ls["dmax"], L_closed=ls["L_closed"],
                    L_pulled=ls["L_pulled"], F_closed=ls["rate"] * (ls["free"] - ls["L_closed"]), F_pulled=ls["rate"] * (ls["free"] - ls["L_pulled"]))
    sp["gl"] = dict(k=gl["rate"], free=gl["free"], solid=gl["solid"], fmax=gl["fmax"], dmax=gl["dmax"], L0=gl["L0"], L1=gl["L1"], F0=S0, F1=S1)
    for k, q in sp.items():
        Ls = [q[a] for a in ("L_seat", "L_open", "L_closed", "L_pulled", "L0", "L1") if a in q]
        q["Fmax_used"] = q["k"] * (q["free"] - min(Ls)); q["pct"] = q["Fmax_used"] / q["fmax"] * 100
        q["defl_pct"] = (q["free"] - min(Ls)) / q["dmax"] * 100
    C["springs"] = sp

    # ---------------------------------------------------------------- 6. the design cases for strength (closed, dry friction: the largest forces)
    cA = lever_A(IN["F_mate"], mu1)                      # A: a card seated at 72 N, dry (the largest lever forces)
    mu_c = max(cal, key=lambda m_: cal[m_]["Fc1"])
    cB0 = cal[mu_c]["full"]                              # B, calibrated, full give: the largest card force (jaw side)
    cB = card_B(rng["min"]["S1"], mu1)                   # B, the highest preload the screw allows, full give, dry: the largest lever-side forces
    case = dict(A=cA, B=cB0, B_lever=cB, mu_c=mu_c)
    C["case"] = case
    # ---------------------------------------------------------------- 7. pins and bearings
    lev = NA["lever"]; w_lev = lev["zl"][1] - lev["zl"][0]
    t_ear = lev["ze"][0][1] - lev["ze"][0][0]
    pins = {}
    for v, c in (("A", cA), ("B", cB)):
        Rv = c["R"]; span = w_lev + 0.6 + t_ear
        M = Rv * span / 4
        Ft = c["Ft"]; cheek = (NA["slider"]["spin_len"] - (NA["slider"]["fork_z"][1] - NA["slider"]["fork_z"][0])) / 2   # pin length in each cheek
        dp = NA["dpin"]; emb = dp["riser_top"] - dp["y0"]                          # drive pin: pressed this deep into the riser
        rb = NA["rb"]; y_load = rb["y0"] + rb["w"] / 2
        a_load = y_load - dp["riser_top"]                                           # arm of the bearing's load above the riser's top
        Q = c["Q"]
        p_riser = 6 * Q * a_load / (dp["d"] * emb ** 2) + Q / (dp["d"] * emb)         # largest bearing of the pin on the riser's hole (rigid pin, linear pressure)
        pins[v] = dict(R=Rv, piv_tau=Rv / (2 * math.pi * 2.5 ** 2), piv_bear_lev=Rv / (5.0 * w_lev), piv_bear_ear=Rv / (5.0 * 2 * t_ear), piv_span=span,
                       piv_M=M, piv_sig=M / (math.pi * 5.0 ** 3 / 32),
                       Ft=Ft, spin_tau=Ft / (2 * math.pi * 2.0 ** 2), spin_bear_lev=Ft / (4.0 * w_lev), spin_bear_cheek=Ft / (4.0 * 2 * cheek), cheek=cheek,
                       spin_M=Ft * (w_lev / 2 + 0.3 + cheek / 2) / 2, Q=Q, dpin_tau=Q / (math.pi * dp["d"] ** 2 / 4), dpin_M=Q * a_load,
                       dpin_sig=Q * a_load / (math.pi * dp["d"] ** 3 / 32), dpin_bear_slot=Q / (dp["d"] * (min(NA["slider"]["y"][1], dp["y1"]) - NA["slider"]["y"][0])),
                       dpin_bear_riser=p_riser, emb=emb, a_load=a_load)
        # the bearing: its static rating, and its line contact on the printed slot wall (Hertz, steel on PETG), and how far that wall beds in to spread it to 36 MPa
        Es = 1.0 / ((1 - IN["nu_petg"] ** 2) / IN["E_petg"] + (1 - 0.3 ** 2) / IN["E_st"]); Rr = rb["od"] / 2; Lc = rb["w"]
        bH = math.sqrt(4 * Q * Rr / (math.pi * Lc * Es)); pH = 2 * Q / (math.pi * bH * Lc)
        wfl = Q / (Lc * IN["S_petg"]); dfl = Rr - math.sqrt(Rr ** 2 - (wfl / 2) ** 2)
        pins[v].update(rb_use=Q / IN["C0_MR105"], hertz_p=pH, hertz_b=bH, bed_w=wfl, bed_d=dfl, Es=Es)
    pins.update(w_lev=w_lev, t_ear=t_ear)
    # B: hinge plates on the pivot pin, worst over-squeeze
    RGmax = max(abs(r["sq"][IN["F_sq"]]["RG"]) for r in hands)
    ht = gl["hinge_t"]
    pins["hinge"] = dict(RG=RGmax, per_plate=RGmax / 2, bear=RGmax / 2 / (5.0 * ht), arm=0.3 + ht / 2, M=RGmax / 2 * (0.3 + ht / 2),
                         sig=RGmax / 2 * (0.3 + ht / 2) / (math.pi * 5.0 ** 3 / 32))
    Gp = C["open"]["Gpin"]
    pins["guide"] = dict(rho=C["open"]["rho"], G=Gp, tau=Gp / (2 * math.pi * 2.0 ** 2), bear=Gp / (4.0 * w_lev))
    C["pins"] = pins

    # ---------------------------------------------------------------- 8. printed parts: stresses at the cuts of the real parts
    T = {}
    SA, SB = NA["sec"], NB["sec"]
    yhand = NA["hand_y"]; yspin = NA["spin"][1]
    def run(table, normal, loads_fn, side, keys=None, sel=None):
        out = []
        for k, cd in table.items():
            if cd is None or (sel and not sel(float(k))):
                continue
            pos = float(k)
            r = sig(cd, normal, pos, loads_fn(pos), side)
            out.append(dict(pos=pos, sig=r["sig"], tau=r["tau"], A=r["A"], N=r["N"], Ma=r["Ma"], Mb=r["Mb"]))
        return out
    Spin = lambda c: [((pin_at(0)[0], yspin, ZM), (-c["Ftx"], -c["Fty"], 0.0))]                 # the slider pin's push on the lever
    def lever_loads_A(c, Fh, stop=0.0):
        def f(x):
            L_ = [((xH, yhand, ZM), (0.0, -Fh, 0.0))]
            if rs["x"] < x: L_.append(((rs["x"], rs["yt"], ZM), (0.0, c["Frs"], 0.0)))
            if stop and NA["gstop"][0] < x: L_.append(((NA["gstop"][0], lev["mg_y"][0], ZM), (0.0, stop, 0.0)))
            return L_
        return f
    T["lever_A"] = run(SA["lever_x"], "x", lever_loads_A(cA, cA["Fh"]), -1)
    st = C["A"]["stop"]
    T["lever_A_stop"] = run(SA["lever_x"], "x", lever_loads_A(st["sq"], IN["F_sq"], st["C"]), -1)
    def lever_loads_B(c):
        def f(x):
            L_ = [((gl["x"], gl["ybot"], ZM), (0.0, -c["S"], 0.0))]
            if rs["x"] < x: L_.append(((rs["x"], rs["yt"], ZM), (0.0, rs["F_seat"], 0.0)))
            return L_
        return f
    T["lever_B"] = run(SB["lever_x"], "x", lever_loads_B(cB), -1)
    T["arm_A"] = run(SA["lever_y"], "y", lambda y: Spin(cA), -1)
    T["arm_B"] = run(SB["lever_y"], "y", lambda y: Spin(cB), -1)
    # fixed grip and its finger loop: closing (fingers pull it up at x_H), A's stop / B's landing on the stop boss, the return spring on its boss; pull-off (fingers push the loop's bottom down)
    yloop = lev["fg_y"][0] - lev["loop_h"] - lev["loop_w"]
    def frame_loads(Fup, x_up, y_up, extra):
        def f(x):
            L_ = [((x_up, y_up, ZM), (0.0, Fup, 0.0))] if x_up < x else []
            if rs["x"] < x: L_.append(((rs["x"], rs["yb"], ZM), (0.0, -rs["F_seat"], 0.0)))
            for (px, py, F) in extra:
                if px < x: L_.append(((px, py, ZM), (0.0, F, 0.0)))
            return L_
        return f
    sB_land = hands[1]["sq"][IN["F_sq"]]["C"]
    T["fixed"] = dict(
        A_close=run(SA["frame_x"], "x", frame_loads(cA["Fh"], xH, lev["fg_y"][0], []), -1),
        A_stop=run(SA["frame_x"], "x", frame_loads(IN["F_sq"], xH, lev["fg_y"][0], [(NA["gstop"][0], NA["gs_boss_top"], -st["C"])]), -1),
        B_land=run(SB["frame_x"], "x", frame_loads(IN["F_sq"], xH, lev["fg_y"][0], [(xC, gl["stop_y"], -sB_land)]), -1),
        A_pull=run(SA["frame_x"], "x", frame_loads(-pull[mu1]["Fo"], xloop, yloop, []), -1))
    # the ears: the pivot pin's load (what the lever pushes on the pin), as a cantilever from the tower (the upright ear's help left out)
    def ear_loads(c):
        Rv = np.array(c["Rvec"])                          # the pivot's push on the lever; the lever pushes the pin (and the ears) the other way
        return lambda x: [((P[0], P[1], ZM), (-Rv[0], -Rv[1], 0.0))] if P[0] < x else []
    T["ears"] = dict(A=run(SA["frame_ear"], "x", ear_loads(cA), -1, sel=lambda x: x > P[0]), B=run(SB["frame_ear"], "x", ear_loads(cB), -1, sel=lambda x: x > P[0]))
    # the slider's guide channel: the card force, at the drive pin, on the far wall; cut at the tower's face
    def ch_loads(Fz, zw):
        return lambda x: [((D[0], D[1], zw), (0.0, 0.0, Fz))] if D[0] > x else []
    T["channel"] = dict(A=run(SA["channel"], "x", ch_loads(cA["Fc"], z_wall), +1), B=run(SB["channel"], "x", ch_loads(cB0["Fc"], z_wall), +1),
                        pull=run(SA["channel"], "x", ch_loads(-IN["F_pull"], NA["slider"]["z"][0] - 0.3), +1))
    # the channel's wall as a plate: the slider presses it over the slot's length, the roof holds its top edge (cantilever down from the roof)
    chg = NA["channel"]
    lc = 12.0                                             # length of wall the slider presses (about the slot's footprint)
    arm_w = (chg["ytop"] - chg["roof"]) - D[1]            # from the slider's middle up to the roof's underside
    for v, c in (("A", cA), ("B", cB0)):
        q = c["Fc"] / lc; mw = q * arm_w
        T["channel"]["wall_" + v] = dict(q=q, m=mw, t=chg["t"], sig=6 * mw / chg["t"] ** 2, lc=lc, arm=arm_w)
    # the slider: cuts between the fork and the drive pin carry the drive; in front of the pin only the guide's reaction
    def sl_loads(c):
        def f(x):
            L_ = []
            if D[0] > x:
                L_.append(((D[0], D[1], D[2]), (-c["F_slot"], 0.0, c["Fc"])))                                   # the pin's push on the slider
                L_.append(((D[0], D[1], z_wall), (-(c["Fs"] - c["F_slot"]), 0.0, -c["Fc"])))                       # the guide's reaction and friction
            return L_
        return f
    T["slider"] = dict(A=run(SA["slider"], "x", sl_loads(cA), +1), B=run(SB["slider"], "x", sl_loads(cB0), +1))
    # the tower: what the channel and the ears put on it, cut across its column
    def tw_loads(c):
        Rv = np.array(c["Rvec"])
        return lambda y: [((D[0], D[1], z_wall), (0.0, 0.0, c["Fc"])), ((P[0], P[1], ZM), (-Rv[0], -Rv[1], 0.0))]
    T["tower"] = dict(A=run(SA["tower_y"], "y", tw_loads(cA), +1), B=run(SB["tower_y"], "y", tw_loads(cB0), +1))
    # the carriage block: the front part (y < 16, x > -22) and the riser (x < -25.5) carry the card force to the drive pin and the carriage
    J_ = (NA["x_card"], NA["yc"], NA["zf0"])
    def blk(c):
        Fc = c["Fc"]
        out = {}
        out["y16"] = sig(SA["block"]["y16"], "y", 16.0, [(J_, (0.0, 0.0, Fc))], -1)
        out["x_front"] = sig(SA["block"]["x_front"], "x", -22.0, [(J_, (0.0, 0.0, Fc))], +1)
        out["x_riser"] = sig(SA["block"]["x_riser"], "x", -25.5, [(J_, (0.0, 0.0, Fc))], +1)
        return out
    T["block"] = dict(A=blk(cA), B=blk(cB0))
    # version B: the moving grip and its hinge plates (over-squeeze, hand at each end of the loop and at the centre)
    gr = []
    for r in hands:
        F = IN["F_sq"]; Cl = r["sq"][F]["C"]
        def gl_loads(x, xh=r["xh"], F=F, Cl=Cl):
            L_ = []
            if xh < x: L_.append(((xh, gl["ytop"] + 20, ZM), (0.0, -F, 0.0)))
            if gl["x"] < x: L_.append(((gl["x"], gl["ytop"], ZM), (0.0, S1, 0.0)))
            if xC < x: L_.append(((xC, gl["stop_y"], ZM), (0.0, Cl, 0.0)))
            return L_
        gr.append(dict(xh=r["xh"], rows=run(SB["grip_x"], "x", gl_loads, -1)))
    T["grip_B"] = gr
    C["T"] = T

    # ---------------------------------------------------------------- 9. linear guide (MGN9H) and its screws
    Cc = np.array([NA["car_face_x"] - 3.9, NA["rail_y"], (NA["mz"][0] + NA["mz"][1]) / 2])     # middle of the MGN9H block
    gd = {}
    for v, c in (("A", cA), ("B", cB0)):
        Fc = c["Fc"]; Fx = c["F_slot"]
        loads = [(np.array(J_), np.array([0.0, 0.0, Fc])), (D, np.array([Fx, 0.0, -Fc]))]
        M = sum(np.cross(p - Cc, f) for p, f in loads)
        MP_, MY_, MR_ = abs(M[1]) / 1000, abs(M[0]) / 1000, abs(M[2]) / 1000           # pitch about y, yaw about x (the block's height), roll about the rail (z)
        use = MP_ / IN["MP"] + MY_ / IN["MY"] + MR_ / IN["MR"] + Fx / IN["C0"]
        gd[v] = dict(Fc=Fc, Fx=Fx, MP=MP_, MY=MY_, MR=MR_, use=use, arm_x=J_[0] - D[0], arm_y=D[1] - J_[1], M=M.tolist())
    zs = sorted(set(c[1] for c in NA["car_screws"])); ys = sorted(set(c[0] for c in NA["car_screws"]))
    dz = zs[1] - zs[0]; dy = ys[1] - ys[0]
    gB = gd["B"]
    T_car = gB["MP"] * 1000 / (2 * dz) + gB["MY"] * 1000 / (2 * dy)            # pitch and yaw as tension in one row each, added at the worst screw
    dzr = NA["railz"][1] - NA["railz"][0]
    # the steel rail tips about one end on the tower's face (the PETG under the end yields a little: pivot taken 3 mm in from the end); the screws
    # pull in proportion to their distance from it, T_i = M d_i / sum d^2 (the method used for the jaw screws). No contact at all (a pure couple across the
    # two screws, M / dzr) is the bound, kept for the text.
    rz0, rz1 = NA["rail_z"]
    piv = [rz0 + 3.0, rz1 - 3.0]
    T_rail = max(gB["MP"] * 1000 * max(abs(z - p) for z in NA["railz"]) / sum((z - p) ** 2 for z in NA["railz"]) for p in piv)
    T_rail_couple = gB["MP"] * 1000 / dzr
    C["guide"] = dict(rows=gd, dz=dz, dy=dy, T_car=T_car, T_car_proof=IN["A2_70_proof"] * IN["As_M3"], T_rail=T_rail, T_rail_couple=T_rail_couple, dzr=dzr,
                      rail_d=[abs(z - piv[1]) for z in NA["railz"]], Cc=Cc.tolist())

    # ---------------------------------------------------------------- 10. jaws: bending along the real sections, sag; jaw screws; back jaw screws
    def jaw(secs, F, xF, x_fix, x_end):
        xs = sorted(float(k) for k, s in secs.items() if s is not None and x_fix <= float(k) <= x_end)
        rows_ = []
        for x in xs:
            p = z_props(secs[f"{x:g}"]); M = F * max(0.0, xF - x)
            rows_.append(dict(x=x, M=M, I=p["I"], Z=p["Z"], sig=M / p["Z"], t=p["t"]))
        xa = np.array([r["x"] for r in rows_]); Ia = np.array([r["I"] for r in rows_]); Ma = np.array([r["M"] for r in rows_])
        m = np.maximum(0.0, xF - xa)
        sag = float(np.trapezoid(Ma * m / (IN["E_st"] * Ia), xa))
        return dict(rows=rows_, sag=sag, worst=max(rows_, key=lambda r: r["sig"]), x_fix=x_fix, F=F, xF=xF)
    FcB = cB0["Fc"]; xc = NA["x_card"]
    fj = SA["front_jaw"]; bj = SA["back_jaw"]
    xfix_f = NA["blk_x1"]; xfix_b = NA["bx"]
    def crit(F):
        k = min(fj, key=lambda s: abs(float(s) - (xfix_f + 0.5)))
        p = z_props(fj[k]); Mb = F * (xc - xfix_f)
        return dict(block=dict(x=xfix_f, M=Mb, Z=p["Z"], t=p["t"], sig=Mb / p["Z"]))
    C["jaws"] = dict(crit_B=crit(FcB), crit_A=crit(IN["F_mate"]), crit_pull=crit(IN["F_pull"]),
                     front_push=jaw(fj, FcB, xc, xfix_f, 64.0), front_push_A=jaw(fj, IN["F_mate"], xc, xfix_f, 64.0), front_pull=jaw(fj, IN["F_pull"], xc, xfix_f, 64.0),
                     back_push=jaw(bj, FcB, NA["x_anvil"], xfix_b, 64.0), back_push_A=jaw(bj, IN["F_mate"], NA["x_anvil"], xfix_b, 64.0),
                     bar_Z=NA["bar_w"] * NA["bar_t"] ** 2 / 6, bar_I=NA["bar_w"] * NA["bar_t"] ** 3 / 12)
    C["jaws"]["clear"] = NA["gap"] - NA["stub"] - (NA["zf0"] + NA["fj_gap_t"] + NA["stroke"])
    d = [xfix_f - x for x in NA["jawx"]]; Sd2 = sum(q * q for q in d)
    Mj = FcB * (xc - xfix_f)
    C["jaws"]["jaw_screws"] = dict(d=d, M=Mj, T=[Mj * q / Sd2 for q in d], edge=xfix_f)
    x_r = NA["clamp"][0][0] - 8.0
    dc = [c[0] - x_r for c in NA["clamp"]]; Sdc2 = sum(q * q for q in dc)
    Mb = FcB * (NA["x_anvil"] - x_r); Tb = [Mb * q / Sdc2 for q in dc]
    C["jaws"]["clamp_screws"] = dict(x_r=x_r, d=dc, M=Mb, T=Tb, proof=IN["A2_70_proof"] * IN["As_M4"])

    # ---------------------------------------------------------------- 11. foot rail (pull-off): beam cross-check and the finite-element run
    fea = {}
    for cs in ("contact",):
        p = os.path.join(ROOT, "fea", f"foot_rail_fea_{cs}.json")
        if os.path.exists(p):
            fea[cs] = json.load(open(p))
    ft = SA["foot"]; k0 = min(ft, key=lambda s: abs(float(s)))
    p0 = z_props(ft[k0]); x_edge = float(k0)
    Mf = IN["F_pull"] * (xc - x_edge)
    beam = dict(x=x_edge, M=Mf, I=p0["I"], Z=p0["Z"], sig=Mf / p0["Z"])
    ct = fea["contact"]; ra = ct.get("regions_away") or ct["regions"]
    pk = max(v[0] for v in ra.values()); gen = max(v[0] for k, v in ra.items() if k not in ("tab", "bridge_tail"))
    C["foot"] = dict(fea=fea, beam=beam, peak=pk, general=gen, regions=ra, F_local_yield=IN["F_pull"] * IN["Sy_301q"] / pk)

    # ---------------------------------------------------------------- 12. logs
    C["logs"] = {}
    for v in "AB":
        txt = log(v)
        ins = [[c.strip() for c in ln.split("|")] for ln in txt.split("INSERT WALLS")[1].split("FASTENERS")[0].splitlines()[1:] if ln.startswith("  ") and "|" in ln]
        fl = [[c.strip() for c in ln.split("|")] for ln in txt.split("FASTENERS")[1].splitlines()[1:] if ln.startswith("  ") and "|" in ln]
        C["logs"][v] = dict(inserts=ins, fast=fl, interf=[ln for ln in txt.splitlines() if ln.startswith("INTERFERENCES")])
    m = re.search(r"limiter given: moving grip to the fixed grip ([\d.]+) mm", log("B"))
    C["B"]["landing_gap"] = float(m.group(1)) if m else None
    return C


if __name__ == "__main__":
    C = calc(); IN_ = C["IN"]
    print("kin", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in C["kin"].items()})
    for F, rows in C["A"]["rows"].items():
        print("A", F, [(r["mu"], round(r["Fh"], 1), round(r["Fs"], 1), round(r["Ft"], 1), round(r["R"], 1), round(r["Q"], 1)) for r in rows])
    print("A start", round(C["A"]["start"]["Fh"], 2), round(C["A"]["start_ideal"]["Fh"], 2), "stop C", round(C["A"]["stop"]["C"], 1))
    print("B", {k: round(v, 2) for k, v in C["B"].items() if isinstance(v, float)})
    for h in C["B"]["hands"]: print("  hand", h["xh"], round(h["Fh0"], 1), round(h["Fh1"], 1), {F: {a: round(b, 1) for a, b in q.items()} for F, q in h["sq"].items()})
    print("ss", {k: v for k, v in C["ss"].items() if k in ("per_turn_F", "Smax", "sig_disc", "sig_point")}, {k: {a: round(b, 2) for a, b in r.items()} for k, r in C["ss"]["rng"].items()})
    for q in C["open"]["rows"]: print("open", q["s"], q["Fd"], q["mu"], "need", round(q["need"], 1), "have", round(q["have"], 1), "margin", round(q["margin"], 2))
    print("pull", {mu: round(q["Fo"], 1) for mu, q in C["open"]["pull"].items()}, "guide pin", round(C["open"]["Gpin"], 1))
    for k, q in C["springs"].items(): print("spring", k, {a: round(b, 2) for a, b in q.items()})
    print("pins", {k: ({a: round(b, 2) for a, b in v.items()} if isinstance(v, dict) else v) for k, v in C["pins"].items()})
    T = C["T"]
    for k in ("lever_A", "lever_A_stop", "lever_B", "arm_A", "arm_B"):
        print(k, [(r["pos"], round(r["sig"], 1)) for r in T[k]])
    for k, v in T["fixed"].items(): print("fixed", k, [(r["pos"], round(r["sig"], 1)) for r in v])
    for k in ("ears", "channel", "slider", "tower"):
        for v, rows in T[k].items():
            print(k, v, rows if isinstance(rows, dict) else [(r["pos"], round(r["sig"], 2)) for r in rows])
    for v, b in T["block"].items(): print("block", v, {k: round(q["sig"], 2) for k, q in b.items()})
    for g in T["grip_B"]: print("grip", g["xh"], [(r["pos"], round(r["sig"], 1)) for r in g["rows"]])
    print("guide", {v: {a: (round(b, 3) if isinstance(b, float) else b) for a, b in q.items()} for v, q in C["guide"]["rows"].items()}, round(C["guide"]["T_car"], 1), round(C["guide"]["T_rail"], 1))
    J_ = C["jaws"]; print("jaws", {k: round(J_[k]["worst"]["sig"], 1) for k in ("front_push", "front_push_A", "front_pull", "back_push", "back_push_A")}, J_["jaw_screws"]["T"], J_["clamp_screws"]["T"], round(J_["clear"], 2))
    print("foot", {k: v for k, v in C["foot"].items() if k != "fea"})
