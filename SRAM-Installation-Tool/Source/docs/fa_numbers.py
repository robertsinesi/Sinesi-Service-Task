"""Numbers and outlines for the force analysis, taken from the model (one version per run).

python3 docs/fa_numbers.py [limiter]   ->  docs/fa/numbers_A.json | numbers_B.json, docs/fa/lines_A.pkl | lines_B.pkl
Everything the force analysis uses comes from here: the model's own constants, its spring and pin geometry, and the section
properties of the real parts (sliced from the solids, holes and pockets included).  The outlines are hidden-line side and
top views of the parts each free-body diagram needs."""
import sys, os, json, math, pickle
LIM = len(sys.argv) > 1 and sys.argv[1] == "limiter"
os.environ["SRAM_VARIANT"] = "limiter" if LIM else "plain"
os.environ["SRAM_THREADS"] = "0"
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE); os.chdir(ROOT)
_a = sys.argv; sys.argv = ["x", "/tmp/fa_model_" + ("B" if LIM else "A")]; os.makedirs(sys.argv[1], exist_ok=True)
import sram_tool as ST
sys.argv = _a
import numpy as np
from build123d import Box, Pos
import lineart as LA

V = "B" if LIM else "A"
OUT = os.path.join(HERE, "fa"); os.makedirs(OUT, exist_ok=True)
part = lambda pre: next(p for p in ST.PARTS if p["name"].startswith(pre))


def section(sol, normal, pos, bend):
    """Section of a solid cut by the plane `normal` = pos ('x' or 'z').  Returns area, centroid along `bend`
    ('z' or 'x', the coordinate the bending stress varies with), second moment about the centroidal axis, extreme fibre
    distances and the extent of the cut.  Exact for straight edges (tessellated faces)."""
    k = "xyz".index(normal); b = "xyz".index(bend)
    th = 0.02
    slab = Pos(*[pos if i == k else 0 for i in range(3)]) * Box(*[th if i == k else 2000 for i in range(3)])
    s = sol & slab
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
    cg = S / A; I = I0 - A * cg * cg
    return dict(A=A, cg=cg, I=I, c_hi=hi - cg, c_lo=cg - lo, Z=I / max(hi - cg, cg - lo), ext=ext)


N = dict(version=V, lim=LIM)
# ---------------------------------------------------------------- inputs and geometry
P = ST.P
N.update(f_spec=P["f_spec"], stack=P["stack"], stroke=P["stroke"], bar_t=P["bar_t"], bar_w=P["bar_w"], pcb_t=P["pcb_t"], gap=P["gap"], stub=P["stub"],
         fj_gap_t=P["fj_gap_t"], fj_step_x=ST.FJ_STEP_X, zf0=ST.ZF0, zf1=ST.ZF1, zf1g=ST.ZF1G, zb0=ST.ZB0, zb1=ST.ZB1)
# names of the bought springs, as the model's parts list gives them
N["spring_names"] = {k: next(p["name"] for p in ST.PARTS if p["name"].startswith(pre)).split(",", 1)[1].strip()
                     for k, pre in (("rs", "Return spring,"), ("ls", "Latch spring,")) }
N["piv"] = list(ST.PIV); N["link"] = list(ST.LINK); N["hand_x"] = ST.RS_HAND_X
j1 = part("J1 80-pin").get("solid").bounding_box(); N["j1"] = [j1.min.X, j1.max.X]; N["x_card"] = (j1.min.X + j1.max.X) / 2
an = part("Anvil pad").get("solid"); big = max(an.solids(), key=lambda s: s.volume).bounding_box()
N["anvil"] = [big.min.X, big.max.X]; N["x_anvil"] = (big.min.X + big.max.X) / 2
N["blk_x1"] = ST.BLK_X1; N["jawx"] = list(ST.JAWX); N["bx"] = ST.BX; N["clamp"] = [list(c) for c in ST.CLAMP]; N["hold"] = [list(h) for h in ST.HOLD]
N["car_screws"] = [list(c) for c in ST.CAR_SCREWS]; N["railz"] = list(ST.RAILZ); N["rail_face_x"] = -52.0; N["car_face_x"] = -42.0
N["lw_half"] = ST.LW; N["cb_ear"] = ST.CB_EAR; N["ear_y"] = [ST.YC - 10, ST.YC - ST.CB_EAR]
N["lev_angle"] = ST.LEV_ANGLE
N.update(yc=ST.YC, yh=ST.YH, h_shift=ST.H_SHIFT, yb=[ST.YB0, ST.YB1], yhb=[ST.YHB0, ST.YHB1], lev_top=ST.LEV_TOP, piv_len=ST.PIV_LEN, foot_t=ST.FOOT_T, foot_leg_x0=ST.FOOT_LEG_X0, wall_top=ST.WALL_TOP, wall_y=[ST.WALL_Y0, ST.WALL_Y1], tab_x=[ST.TAB_X0, ST.TAB_X1], tab_screws=ST.TAB_SCREWS, flange_x0=ST.FLANGE_X0, hinge_ztop=getattr(ST, "HINGE_ZTOP", 0.0))
# link pin in the lever's slot, over the stroke
lk = [ST.link_in_lever(s) for s in (0.0, 0.5, 1.0)]
N["link_in_lever"] = [list(p) for p in lk]
N["link_r"] = [math.hypot(p[0] - ST.PIV[0], p[1] - ST.PIV[1]) for p in lk]
N["slot_r"] = ST.SLOT_R; N["slot_x"] = list(ST.SLOT_X); N["slot_z"] = list(ST.SLOT_Z)
# springs
N["rs"] = dict(free=ST.RS_FREE, rate=ST.RS_RATE, solid=ST.RS_SOLID, fmax=ST.RS_FMAX, dmax=ST.RS_DMAX, od=ST.RS_OD, wire=ST.RS_WIRE, nt=ST.RS_NT,
               x=ST.RS_X, arm=ST.RS_ARM, L_seat=ST.rs_geometry(0.0)["L"], L_open=ST.rs_geometry(1.0)["L"], F_seat=ST.rs_force(0.0), F_open=ST.rs_force(1.0),
               tilt_open=ST.rs_geometry(1.0)["tilt"], tilt_seat=ST.rs_geometry(0.0)["tilt"], guide_d=ST.RS_GUIDE_D, id=ST.RS_ID)
N["ls"] = dict(free=ST.LS_FREE, rate=ST.LS_RATE, solid=ST.LS_SOLID, fmax=ST.LS_FMAX, dmax=ST.LS_DMAX, od=ST.LS_OD, wire=ST.LS_WIRE, nt=ST.LS_NT,
               L_closed=ST.LS_INST, L_pulled=ST.LS_PULLED, travel=ST.LATCH_T, G=ST.SPR_G)
if LIM:
    N["gl"] = dict(od=ST.GL_OD, wire=ST.GL_WIRE, free=ST.GL_FREE, rate=ST.GL_RATE, solid=ST.GL_SOLID, nt=ST.GL_NT, fmax=ST.GL_FMAX, dmax=ST.GL_DMAX,
                   x=ST.GS_X, arm=ST.GL_ARM, L0=ST.gl_len(0.0), L1=ST.gl_len(1.0), travel=ST.GL_TRAVEL, psi=ST.PSI, inst_nominal=ST.GL_INST,
                   kb_w=ST.KB_W, kb_z=[ST.KB_Z0, ST.KB_Z1], gpins=[list(g) for g in ST.GPINS], gslots=[[g[0], g[1], g[2]] for g in ST.GSLOTS],
                   gslot_r=ST.GSLOT_R, hinge_t=ST.HINGE_T, hinge_r=ST.HINGE_R, hinge_y=[list(h) for h in ST.HINGE_Y], hinge_z=[54.0, ST.HINGE_ZTOP],
                   hw_top=ST.HW_TOP, psi_deg=ST.PSI_DEG, ref=ST.SPRING_REF, f_set=ST.F_SET, set=ST.GL_SET)
    # preload set screw under the spring's lower seat (version B)
    N["ss"] = dict(len=ST.SS_LEN, ins_l=ST.SS_INS_L, rec=ST.SS_REC, wash_t=ST.SS_WASH_T, wash_od=ST.SS_WASH_OD, tip=ST.SS_TIP, tip_min=ST.SS_TIP_MIN,
                   tip_max=ST.SS_TIP_MAX, ins_top=ST.SS_INS_TOP, gs_ztop=ST.GS_ZTOP, gs_zbot=ST.GS_ZBOT, loop_z0=ST.LOOP_Z0, access_d=6.5, pitch=0.5)   # access hole: 6.5 in sram_tool.py (a literal there)
    N["spring_names"]["gl"] = next(p["name"] for p in ST.PARTS if p["name"].startswith("Limiter spring,")).split(",", 1)[1].strip()
else:
    N["gstop"] = list(ST.GSTOP)
# ---------------------------------------------------------------- sections of the real parts
sec = {}
lever = part("Lever (printed)" if LIM else "Lever + moving grip")["solid"]
sec["lever"] = {f"{x:g}": section(lever, "x", x, "z") for x in (-150, -130, -110, -96, -90, -85, -80, -76, -74, -72, -70, -66, -61, -56, -45, -35, -30, -27, -24)}
fj = part("Front jaw")["solid"]
sec["front_jaw"] = {f"{x:g}": section(fj, "x", x, "z") for x in sorted(set(np.r_[np.arange(-10.9, 0, 0.5), np.arange(0, 64.1, 1.0), [-10.95, -3.55, -3.45, -3.25, -3.0, -2.9, -2.5]].round(2)))}
bj = part("Back jaw")["solid"]
sec["back_jaw"] = {f"{x:g}": section(bj, "x", x, "z") for x in np.r_[np.arange(-23, 64.1, 0.5)].round(2)}
ft = part("Foot rail")["solid"]
sec["foot"] = {f"{x:g}": section(ft, "x", x, "z") for x in np.r_[np.arange(-40, -12.5, 0.5), np.arange(-12.5, 64.1, 0.25)].round(3)}
fr = part("Frame +")["solid"]
sec["tower"] = {f"{z:g}": section(fr, "z", z, "x") for z in (2.5, 4.0, 6.0, 10.0, 20.0, 30.0, 40.0, 50.0)}
sec["fixed_grip"] = {f"{x:g}": section(fr, "x", x, "z") for x in (-187, -183, -178, -170, -160, -150, -140, -130, -120, -114, -105, -95, -85, -75)}
sec["carriage_block"] = {f"{z:g}": section(part("Carriage block")["solid"], "z", z, "x") for z in (12.0, 20.0, 30.0, 40.0, 48.0)}
if LIM:
    gr = part("Moving grip")["solid"]
    sec["grip"] = {f"{x:g}": section(gr, "x", x, "z") for x in (-185, -175, -160, -145, -130, -115, -100, -96, -90, -80, -70, -66)}
N["sec"] = sec
# ---------------------------------------------------------------- outlines for the figures (hidden-line views)
side, top = LA.View(**LA.SIDE), LA.View(**LA.TOP)
d2 = [p for p in ST.PARTS if p["group"] == "d2"]
groups = {
    "lever": [p for p in d2 if p["name"].startswith(("Lever +", "Lever ("))],
    "grip": [p for p in d2 if p["name"].startswith("Moving grip")],
    "limspring": [p for p in d2 if p["name"].startswith("Limiter spring")],
    "moving": [p for p in d2 if p["name"].startswith(("Front jaw", "Far hook", "Carriage block", "Rail carriage", "Push pads", "Latch guide", "Latch slide", "Jaw screws", "M3 x 30", "M4 threaded inserts, jaw"))],
    "fixed": [p for p in d2 if p["name"].startswith(("Frame +", "Deep stop", "Back jaw", "Anvil pad", "Foot rail", "Linear rail", "M4 flat-head", "M4 nut", "M3 button-head", "Return spring cap", "Return spring cross"))],
    "foot": [p for p in d2 if p["name"].startswith("Foot rail")],
    "pins": [p for p in d2 if p["name"].startswith(("Lever pivot", "Link pin", "Grip guide"))],
    "springs": [p for p in d2 if p["name"].startswith(("Return spring,", "Limiter spring", "Latch spring"))],
    "card": [p for p in ST.PARTS if p["group"] == "card"],
    "board": [p for p in ST.PARTS if p["name"].startswith(("Motherboard", "MB 80-pin"))],
    "frame": [p for p in d2 if p["name"].startswith(("Frame +", "Deep stop"))],
    "backjaw": [p for p in d2 if p["name"].startswith(("Back jaw", "Anvil pad"))],
}
lines = {}
for g, ps in groups.items():
    if not ps:
        continue
    sols = [p["chk"] for p in ps]
    lines[g + "_side"] = LA.hlr(sols, side)[0]
for g in ("foot", "fixed"):
    lines[g + "_top"] = LA.hlr([p["chk"] for p in groups[g]], top)[0]
# the whole tool in its working pose, side view, with one owner per line
allp = d2 + groups["card"] + groups["board"]
vis, hid = LA.hlr([p["chk"] for p in allp], side)
lines["all_side"] = vis
pickle.dump(lines, open(os.path.join(OUT, f"lines_{V}.pkl"), "wb"))
json.dump(N, open(os.path.join(OUT, f"numbers_{V}.json"), "w"), indent=1, default=float)
print("ok", V, {k: len(v) for k, v in lines.items()})
