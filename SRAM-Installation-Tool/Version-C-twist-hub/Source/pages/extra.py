"""boards and shop pieces for the step pages and the slides: extra.py C|D  -> assets/extraV.json, assets/deckV.json"""
import sys, json, io, contextlib, numpy as np
V = sys.argv[1]; SRC = "/home/claude/c_before" if V == "C" else "/home/claude/c"; sys.path.insert(0, SRC); sys.path.insert(0, "/home/claude/web")
with contextlib.redirect_stdout(io.StringIO()): import tool_c as T
from build123d import *; import packer as K_; pack = K_.pack; from matplotlib import colormaps
BLUE = "#1f2d63"; GAP = getattr(T, "GAP", 18.1)
P = [pack("Next board", T.box(0, 125, -45, 40, T.GAP, T.GAP + T.T), "nb", BLUE, 0, .45), pack("SCROD edge", T.box(-6, 92, 17.05, 18.65, .5, 12), "mb2", "#22408a", 0, .45), pack("RHIC tops", T.box(-40, 6, -45, -13.95, -1.6, 0) + T.box(-20, 6, -45, -13.95, -7, 8.5), "mb2", "#2c3138", 0, .5)]
json.dump(dict(parts=P), open(f"assets/extra{V}.json", "w"), separators=(",", ":"), default=float)
Z = Pos(0, 0, -T.GAP - T.T); P.append(pack("Board behind", Z * T.box(0, 125, -45, 40, -T.T, 0), "bb", BLUE, 0, .45)); card = import_step(T.REPO + "/Source/card3d/sram_card_tool_frame.step")
for ch in card.children: P.append(pack("behind " + ch.label, Z * ch, "bb", {"PCB": "#33307e", "U1": "#23262b", "U2": "#23262b", "U3": "#23262b", "J1": "#d8d2bf", "J2": "#e4e4de"}.get(ch.label, "#b58a5a"), 0, .5, tol=.2, ang=.8))
f = T.PARTS["Front bar"]["s"]; zf = T.ZF0; S1, S2 = "#c3c3c0", "#aab4c0"; drills = [[q[0], q[1], 2.5] for q in T.SCR3] + [[T.XR, y, 4.5] for y in T.YH] + [[*T.HUB, 8.0]] + [[q[0], q[1], 4.0] for q in T.STUD]; stl = dict(s="steel")
if V == "D":
    z1 = T.ZF0 + T.BAR_1; bar_, strip = T.box(T.BAR_X0, T.XTIP, T.YB0, T.YB1, zf, z1), T.box(*T.XSF, T.YB0, T.YB1, z1, z1 + T.STRIP); nb = T.box(T.U2_NOTCH[0] - .01, T.U2_NOTCH[1] + .01, T.YB0 - 1, T.U2_NOTCH[2] + .01, zf - 1, z1 + 5) & (bar_ + strip); notch = nb - f
    P += [pack("old lever", import_brep("/home/claude/web/deck/old_lever.brep"), "old", "#f5ae12", 0, .55, tol=.05, ang=.3, s="petg"), pack("old body", import_brep("/home/claude/web/deck/old_body.brep"), "old", "#ea6c12", 0, .55, tol=.08, ang=.35, s="petg"),
          pack("mk bar", bar_, "make", S1, 1, .3, **stl), pack("mk strip", strip, "make", S2, 1, .3, **stl), pack("mk rest1", T.box(T.XTIP + 1.5, T.XTIP + 90, T.YB0, T.YB1, zf, z1), "make", S1, 1, .3, **stl), pack("mk rest2", T.box(T.XSF[1] + 1.5, T.XSF[1] + 60, T.YB0, T.YB1, z1, z1 + T.STRIP), "make", S2, 1, .3, **stl), pack("mk glue", T.box(T.XSF[0] - .3, T.XSF[1] + .3, T.YB0 - .3, T.YB1 + .3, z1 - .15, z1 + .15), "make", "#3b3f45", 0, .8), pack("mk drilled", f + notch, "make", S1, 1, .3, **stl), pack("mk notch", notch, "make", S1, 1, .3, **stl)]
else:
    bb = f.bounding_box(); ztop = bb.max.Z; full = T.box(bb.min.X, bb.max.X, T.YB0, T.YB1, zf, ztop)
    N_ = T.U2_NOTCH; nbx = T.box(N_[0] - .01, N_[1] + .01, T.YB0 - 1, N_[2] + .01, zf - 1, ztop + 1)
    # the sheet bar before the taper is milled: same holes, full thickness; what the mill takes off
    solidf = f + (nbx & full); wedge = full - f; wedge = wedge - nbx
    ws = [s for s in wedge.solids()]; big = [s for s in ws if s.volume > 1000]; print("wedge pieces", [round(s.volume) for s in ws])
    P += [pack("mk bar", full, "make", S1, 1, .3, **stl), pack("mk rest1", T.box(bb.max.X + 1.5, bb.max.X + 90, T.YB0, T.YB1, zf, ztop), "make", S1, 1, .3, **stl)]
    w = big[0] if len(big) == 1 else Compound(big); P.append(pack("mk wedge", w, "make", S2, 1, .3, **stl)); tap = full
    for s in big: tap = tap - s
    P.append(pack("mk tapered", tap, "make", S1, 1, .3, **stl)); nt = nbx & tap; P += [pack("mk drilled", f + nt, "make", S1, 1, .3, **stl), pack("mk notch", nt, "make", S1, 1, .3, **stl)]
for i, (x, y, d) in enumerate(drills): P.append(pack(f"mk drill {i}", T.cylz(0, 0, 0, 46, d) + T.conez(0, 0, -d * .3, 0, .2, d), "make", "#d0a53a", 1, .3, tol=.1, ang=.5))
CM = (colormaps["YlOrRd"](np.linspace(.02, 1, 256))[:, :3] * 255).astype(int); FEA = []
D = json.load(open("/home/claude/web/deck/deck_numbers.json" if V == "D" else "assets/numsC.json"))
for q in D["fea"]:
    p = K_.fea_mesh(q.get("file") or f"{SRC}/fea_{q['case']}.npz", "fea " + q["case"], q["max"], q.get("clip")); FEA.append(dict(txt=q.get("txt", ""), v=q.get("view", "fea"), n=q["case"], t=q["title"], mpa=q["mpa"], c=p.pop("ctr"), x=q["x"], y=q["y"], az=q["az"], el=q["el"], s=q["s"], cx=q["cx"], cy=q["cy"])); P.append(p)
json.dump(dict(parts=P, lut=CM.ravel().tolist(), fea=FEA, drills=drills), open(f"assets/deck{V}.json", "w"), separators=(",", ":"), default=float); import os; print(V, os.path.getsize(f"assets/extra{V}.json") // 1024, os.path.getsize(f"assets/deck{V}.json") // 1024, "KB", [p["n"] for p in P])
