"""Numbers and outlines for the force analysis, taken from the model (one version per run). 15 Dec night: vertical handles.

python3 docs/fa_numbers.py [limiter]   ->  docs/fa/numbers_A.json | numbers_B.json, docs/fa/lines_A.pkl | lines_B.pkl
Everything the force analysis uses comes from here: the model's own constants, its spring and pin geometry, and the section
properties of the real parts (cut from the solids, holes and pockets included; fa_sec.py keeps both bending axes and the product
of inertia, so a cut can take a normal force and two moments at once). The outlines are hidden-line views for the figures."""
import sys, os, json, math, pickle
LIM = len(sys.argv) > 1 and sys.argv[1] == "limiter"
os.environ["SRAM_VARIANT"] = "limiter" if LIM else "plain"
os.environ["SRAM_THREADS"] = "0"
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE); os.chdir(ROOT)
_a = sys.argv; sys.argv = ["x", "/tmp/fa_model_" + ("B" if LIM else "A")]; os.makedirs(sys.argv[1], exist_ok=True)
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import sram_tool as ST
sys.argv = _a
import numpy as np
from scipy.spatial import ConvexHull
import fa_sec
import lineart as LA

V = "B" if LIM else "A"
OUT = os.path.join(HERE, "fa"); os.makedirs(OUT, exist_ok=True)
part = lambda pre: next(p for p in ST.PARTS if p["name"].startswith(pre))


def sec(sol, normal, pos, region=None):
    """cut properties, with the outline reduced to its convex hull (the largest stress of a linear field is on the hull)"""
    s = fa_sec.cut(sol, normal, pos, region)
    if s is None:
        return None
    P = s["pts"]
    try:
        P = P[ConvexHull(P).vertices]
    except Exception:
        pass
    s["pts"] = P.round(4).tolist()
    return s


def bb(sol):
    b = sol.bounding_box(); return [[b.min.X, b.max.X], [b.min.Y, b.max.Y], [b.min.Z, b.max.Z]]


N = dict(version=V, lim=LIM)
P = ST.P
N.update(f_spec=P["f_spec"], stack=P["stack"], stroke=P["stroke"], bar_t=P["bar_t"], bar_w=P["bar_w"], pcb_t=P["pcb_t"], gap=P["gap"], stub=P["stub"],
         fj_gap_t=P["fj_gap_t"], fj_step_x=ST.FJ_STEP_X, zf0=ST.ZF0, zf1=ST.ZF1, zf1g=ST.ZF1G, zb0=ST.ZB0, zb1=ST.ZB1, yc=ST.YC, yb=[ST.YB0, ST.YB1])
N["spring_names"] = {k: next(p["name"] for p in ST.PARTS if p["name"].startswith(pre)).split(",", 1)[1].strip()
                     for k, pre in (("rs", "Return spring,"), ("ls", "Latch spring,")) }
j1 = part("J1 80-pin")["solid"].bounding_box(); N["j1"] = [j1.min.X, j1.max.X]; N["x_card"] = (j1.min.X + j1.max.X) / 2
an = part("Anvil pad")["solid"]; big = max(an.solids(), key=lambda s: s.volume).bounding_box()
N["anvil"] = [big.min.X, big.max.X]; N["x_anvil"] = (big.min.X + big.max.X) / 2
N["blk_x1"] = ST.BLK_X1; N["jawx"] = list(ST.JAWX); N["bx"] = ST.BX; N["clamp"] = [list(c) for c in ST.CLAMP]
N["car_screws"] = [list(c) for c in ST.CAR_SCREWS]; N["car_face_x"] = ST.CAR_FACE; N["mz"] = [ST.MZ0, ST.MZ1]; N["rail_y"] = ST.RAIL_Y
N["railz"] = list(ST.RAILZ); N["rail_z"] = [ST.RAIL_Z0, ST.RAIL_Z1]; N["tower_x"] = list(ST.TOWER_X)
N.update(foot_t=ST.FOOT_T, foot_leg_x0=ST.FOOT_LEG_X0, wall_top=ST.WALL_TOP, wall_y=[ST.WALL_Y0, ST.WALL_Y1], tab_x=[ST.TAB_X0, ST.TAB_X1], tab_screws=ST.TAB_SCREWS,
         flange_x0=ST.FLANGE_X0, foot_z0=ST.FOOT_Z0, shoe_t=ST.SHOE_T)
# ---------------------------------------------------------------- the mechanism (closed: s = 0; open: s = 1)
N["piv"] = list(ST.PIV); N["hand_x"] = ST.HAND_X; N["arm_r"] = ST.ARM_R; N["lev_angle"] = ST.LEV_ANGLE
N["spin"] = [ST.SPIN_X0, ST.SPIN_Y, ST.ZM]; N["s_trav"] = ST.S_TRAV; N["wedge_deg"] = math.degrees(ST.WEDGE)
N["rb"] = dict(od=ST.RB_OD, id=ST.RB_ID, w=ST.RB_W, y0=ST.RB_Y0, wash=ST.RB_WASH)
N["dpin"] = dict(x=ST.TONGUE[0], z=ST.TONGUE[1], d=ST.TP_D, L=ST.TP_LEN, y0=ST.TP_Y0, y1=ST.TP_Y1, riser_top=ST.RISER_Y1, slot_w=ST.G_W)
N["slider"] = dict(x=[ST.SL_X0, ST.SL_X1], y=[ST.SY0, ST.SY1], z=[ST.SZ0, ST.SZ1], spin_len=ST.SPIN_LEN, fork_z=[ST.ZL0 - 0.3, ST.ZL1 + 0.3])
N["channel"] = dict(x1=ST.CH_X1, t=ST.CH_T, roof=ST.CH_R, y0=ST.CH_Y0, ytop=ST.TOWER_YTOP)
N["lever"] = dict(zl=[ST.ZL0, ST.ZL1], zg=[ST.ZG0, ST.ZG1], ze=[list(z) for z in ST.ZE], piv_len=ST.PIV_LEN, grip_x=[ST.GRIP_X0, ST.GRIP_X1],
                  mg_y=[ST.MG_Y0, ST.MG_Y1], fg_y=[ST.FG_Y0, ST.FG_Y1], loop_x=list(ST.LOOP_X), loop_in=list(ST.LOOP_IN), loop_h=ST.LOOP_H, loop_w=ST.LOOP_W,
                  ear_v=list(ST.EAR_V), ear_top=ST.EAR_TOP, ear_up_y0=ST.EAR_UP_Y0, stop_x=list(ST.STOP_X))
N["pin_r"] = [math.hypot(ST.SPIN_X0 - ST.S_TRAV * s - ST.PIV[0], ST.SPIN_Y - ST.PIV[1]) for s in (0.0, 0.5, 1.0)]
N["hand_y"] = ST.MG_Y1                                                  # the hand presses on the top of the moving grip (A) / of the grip shell (B)
# springs
g0, g1 = ST.rs_geometry(0.0), ST.rs_geometry(1.0)
N["rs"] = dict(free=ST.RS_FREE, rate=ST.RS_RATE, solid=ST.RS_SOLID, fmax=ST.RS_FMAX, dmax=ST.RS_DMAX, od=ST.RS_OD, wire=ST.RS_WIRE, nt=ST.RS_NT, id=ST.RS_ID,
               x=ST.RS_X, yb=ST.RS_YB, yt=ST.RS_YT, L_seat=g0["L"], L_open=g1["L"], F_seat=ST.rs_force(0.0), F_open=ST.rs_force(1.0),
               T_seat=list(g0["T"]), T_open=list(g1["T"]), tilt_open=g1["tilt"], tilt_bot=g1["tilt_bot"], guide_d=ST.RS_GUIDE_D, guide_dt=ST.RS_GUIDE_DT,
               guide_lb=ST.RS_GUIDE_LB, guide_lt=ST.RS_GUIDE_LT)
N["ls"] = dict(free=ST.LS_FREE, rate=ST.LS_RATE, solid=ST.LS_SOLID, fmax=ST.LS_FMAX, dmax=ST.LS_DMAX, od=ST.LS_OD, wire=ST.LS_WIRE, nt=ST.LS_NT,
               L_closed=ST.LS_INST, L_pulled=ST.LS_PULLED, travel=ST.LATCH_T, G=ST.SPR_G)
if LIM:
    N["gl"] = dict(od=ST.GL_OD, wire=ST.GL_WIRE, free=ST.GL_FREE, rate=ST.GL_RATE, solid=ST.GL_SOLID, nt=ST.GL_NT, fmax=ST.GL_FMAX, dmax=ST.GL_DMAX,
                   x=ST.GS_X, arm=ST.GL_ARM, L0=ST.gl_len(0.0), L1=ST.gl_len(1.0), travel=ST.GL_TRAVEL, psi=ST.PSI, inst_nominal=ST.GL_INST,
                   ybot=ST.GS_YBOT, ytop=ST.GS_YTOP, kb_y=[ST.KB_Y0, ST.KB_Y1], kb_z=[ST.KB_Z0, ST.KB_Z1], pocket_d=ST.GP_KD, bore_d=ST.GP_HD,
                   gpins=[list(g) for g in ST.GPINS], gslots=[[g[0], g[1], g[2]] for g in ST.GSLOTS], gslot_r=ST.GSLOT_R,
                   hinge_t=ST.HINGE_T, hinge_r=ST.HINGE_R, hinge_y=list(ST.HINGE_Y), hinge_z=[list(h) for h in ST.HINGE_Z],
                   psi_deg=ST.PSI_DEG, ref=ST.SPRING_REF, f_set=ST.F_SET, set=ST.GL_SET, stop_y=ST.STOP_Y, ceil_y0=ST.CEIL_Y0)
    N["ss"] = dict(len=ST.SS_LEN, ins_l=ST.SS_INS_L, rec=ST.SS_REC, wash_t=ST.SS_WASH_T, wash_od=ST.SS_WASH_OD, tip=ST.SS_TIP, tip_min=ST.SS_TIP_MIN,
                   tip_max=ST.SS_TIP_MAX, ins_bot=ST.SS_INS_BOT, loop_top=ST.LOOP_TOP, access_d=6.5, pitch=0.5)
    N["spring_names"]["gl"] = next(p["name"] for p in ST.PARTS if p["name"].startswith("Limiter spring,")).split(",", 1)[1].strip()
else:
    N["gstop"] = list(ST.GSTOP); N["gs_boss_top"] = ST.GS_BOSS_TOP
# ---------------------------------------------------------------- sections of the real parts
S = {}
lever = part("Lever (printed)" if LIM else "Lever + moving grip")["chk"]
S["lever_x"] = {f"{x:g}": sec(lever, "x", x) for x in ([-188, -182, -175, -165, -150, -140, -130, -120, -115] if not LIM else [-185, -175, -160, -140, -125, -115])
                + [-111, -108, -104, -100, -96, -92, -88.5]}
S["lever_y"] = {f"{y:g}": sec(lever, "y", y, ((-95, y - 1, -10), (-60, y + 1, 40))) for y in (55.5, 52.0, 48.0, 45.0)}   # short arm (below the pivot boss)
fr = part("Frame +")["chk"]
S["frame_x"] = {f"{x:g}": sec(fr, "x", x, ((x - 1, -40, -30), (x + 1, 34.5, 60))) for x in (-186, -180, -170, -160, -150, -140, -130, -120, -112, -108, -100, -90, -80, -70)}   # the fixed grip (y < 34.5) with its loop
S["frame_ear"] = {f"{x:g}": sec(fr, "x", x, ((x - 1, ST.EAR_UP_Y0 - 0.01, -5), (x + 1, 80, 30))) for x in (-92.0, -87.0, -73.0, -68.0)}            # the ears' upper part, both ears in the cut
S["frame_earv"] = {f"{y:g}": sec(fr, "y", y, ((ST.EAR_V[0] - 0.01, y - 1, -5), (ST.EAR_V[1] + 0.01, y + 1, 30))) for y in (36.0, 40.0, 44.0)}      # the ears' upright part
S["channel"] = {f"{x:g}": sec(fr, "x", x, ((x - 1, ST.CH_Y0 - 0.01, -10), (x + 1, 60, 40))) for x in (-51.9, -46.0, -40.0, -36.5)}               # walls and roof
S["tower_y"] = {f"{y:g}": sec(fr, "y", y, ((-70, y - 1, -10), (-51.9, y + 1, 50))) for y in (16.0, 22.0, 30.0, 36.0)}                              # the tower's column
sl = part("Slider")["chk"]
S["slider"] = {f"{x:g}": sec(sl, "x", x) for x in (-70.0, -60.0, -52.0, -45.0, -40.0, -36.5, -33.0, -29.0, -26.0)}
blk = part("Carriage block")["chk"]
S["block"] = dict(y16=sec(blk, "y", 16.0), x_riser=sec(blk, "x", -25.5), x_front=sec(blk, "x", -22.0), y30=sec(blk, "y", 30.0))
if LIM:
    gr = part("Moving grip")["chk"]
    S["grip_x"] = {f"{x:g}": sec(gr, "x", x) for x in (-188, -182, -175, -165, -150, -130, -116, -112, -108, -100, -92, -86)}
fj = part("Front jaw")["solid"]
S["front_jaw"] = {f"{x:g}": sec(fj, "x", x) for x in sorted(set(np.r_[np.arange(-2.5, 0, 0.5), np.arange(0, 64.1, 1.0)].round(2)))}
bj = part("Back jaw")["solid"]
S["back_jaw"] = {f"{x:g}": sec(bj, "x", x) for x in np.r_[np.arange(-12, 64.1, 0.5)].round(2)}
ft = part("Foot rail")["solid"]
S["foot"] = {f"{x:g}": sec(ft, "x", x) for x in np.r_[np.arange(-12.5, 64.1, 0.5)].round(3)}
N["sec"] = S
N["bb"] = {k: bb(part(k)["chk"]) for k in ("Frame +", "Slider", "Carriage block", "Rail carriage", "Linear rail", "Front jaw", "Back jaw", "Lever")}
# ---------------------------------------------------------------- outlines for the figures: the tool seen from +z (component side), and from +y
d2 = [p for p in ST.PARTS if p["group"] == "d2"]
groups = {
    "lever": [p for p in d2 if p["name"].startswith(("Lever +", "Lever ("))],
    "grip": [p for p in d2 if p["name"].startswith("Moving grip")],
    "slider": [p for p in d2 if p["name"].startswith(("Slider", "Drive pin"))],
    "moving": [p for p in d2 if p["name"].startswith(("Front jaw", "Far hook", "Carriage block", "Rail carriage", "Push pads", "Latch guide", "Latch slide", "M4 threaded inserts, jaw", "Jaw screws"))],
    "frame": [p for p in d2 if p["name"].startswith(("Frame +", "Deep stop"))],
    "fixed": [p for p in d2 if p["name"].startswith(("Back jaw", "Anvil pad", "Foot rail", "Linear rail", "M4 flat-head", "M4 nut"))],
    "springs": [p for p in d2 if p["name"].startswith(("Return spring,", "Limiter spring"))],
    "pins": [p for p in d2 if p["name"].startswith(("Lever pivot", "Slider pin", "Grip guide"))],
    "card": [p for p in ST.PARTS if p["group"] == "card"],
    "board": [p for p in ST.PARTS if p["name"].startswith(("Motherboard", "MB 80-pin"))],
}
lines = {}
views = dict(z=LA.View(**LA.TOP), x=LA.View(**LA.SIDE))      # z: from the component side, x right, y up; x: from the RHIC side (-y), x right, z up
for g, ps in groups.items():
    if not ps:
        continue
    sols = [p["chk"] for p in ps]
    lines[g + "_z"] = LA.hlr(sols, views["z"])[0]
    if g in ("moving", "card", "board", "frame", "fixed", "slider"):
        lines[g + "_x"] = LA.hlr(sols, views["x"])[0]
pickle.dump(lines, open(os.path.join(OUT, f"lines_{V}.pkl"), "wb"))
json.dump(N, open(os.path.join(OUT, f"numbers_{V}.json"), "w"), indent=0, default=float)
print("ok", V, {k: len(v) for k, v in lines.items()})
