"""Interactive 3D pages of version C, straight from the CAD model: tool_C_how_it_works.html and tool_C_assembly.html"""
import sys, json, base64, contextlib, io, os, csv, numpy as np
sys.path.insert(0, "/home/claude/c")
with contextlib.redirect_stdout(io.StringIO()): import tool_c as T, analysis_c as S
from build123d import *
N = json.load(open("/home/claude/docs/nums.json"))
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def tess(shape, tol, ang):
    vs, ns, fs = [], [], []; k = 0
    for s in shape.solids():
        for fc in s.faces():
            v, t = fc.tessellate(tol, ang); v = np.array([(p.X, p.Y, p.Z) for p in v]); t = np.array(t, int)
            if len(t) == 0: continue
            fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v)
            for j in range(3): np.add.at(n, t[:, j], fn)
            n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; vs.append(v); ns.append(n); fs.append(t + k); k += len(v)
    return np.concatenate(vs), np.concatenate(ns), np.concatenate(fs)
def pack(name, shape, g, col, metal=0, rough=.55, tol=.05, ang=.28, **k):
    v, n, f = tess(shape, tol, ang); return dict(n=name, g=g, c=col, m=metal, r=rough, v=b64(np.round(v * 100).astype("<i2")), k=b64(np.round(n * 127).astype("i1")), i=b64(f.astype("<u2" if len(v) < 65536 else "<u4")), w=int(len(v) >= 65536), **k)
COL = {"Front bar": ("#b9c0c8", .75, .38), "Back bar": ("#b9c0c8", .75, .38), "Foot rail": ("#8f9caa", .7, .45), "Body with fixed grip": ("#e07b1f", 0, .55), "Lever with twist hub": ("#f0b429", 0, .55), "Jaw block": ("#c9562a", 0, .55), "Latch slide with finger tab": ("#c62b2b", 0, .5)}
P = []
for n, p in T.PARTS.items():
    if "spring" in n.lower() and "screw" not in n: continue
    c, m, r = COL.get(n, ("#2a2e35", 0, .7) if p["mat"] == "ESD-PETG" else (p["c"], .6, .4)); fine = n in ("Lever with twist hub", "Jaw block"); P.append(pack(n, p["s"], p["g"], c, m, r, tol=.03 if fine else .06, ang=.2 if fine else .32))
card = import_step(T.REPO + "/Source/card3d/sram_card_tool_frame.step"); CC = {"PCB": "#1e6b3c", "U1": "#23262b", "U2": "#23262b", "U3": "#23262b", "J1": "#1c1e22", "J2": "#1c1e22"}
for ch in card.children: P.append(pack("card " + ch.label, ch, "card", CC.get(ch.label, "#b58a5a"), 0, .5, tol=.12, ang=.6))
P.append(pack("Motherboard", T.box(0, 125, -45, 40, -T.T, 0), "mb", "#23663b")); P.append(pack("Motherboard plug", T.ENV["Motherboard plug"], "mb", "#1a1c20")); P.append(pack("Next board", T.box(0, 125, -45, 40, T.GAP, T.GAP + T.T), "nb", "#23663b")); P.append(pack("SCROD edge", T.box(-6, 92, 17.05, 18.65, .5, 12), "mb2", "#24508a")); P.append(pack("RHIC tops", T.box(-40, 6, -45, -13.95, -1.6, 0) + T.box(-20, 6, -45, -13.95, -7, 8.5), "mb2", "#3a3f47"))
X = np.linspace(-110, 90, 41)
K = dict(XR=T.XR, HUB=T.HUB, ZPIV=T.ZPIV, OPEN=T.BETA_O, SEAT=T.BETA_S, SHUT=T.BETA_C, LEAD=T.LEAD, RTM=T.RTM, LATCH=T.LATCH_T, DEEP=T.DEEP, KAPPA=T.KAPPA, XK=T.XK, LEDGE=T.LEDGE, S=T.S, T=T.T, YH=T.YH, ZB1=T.ZB1, ZF0=T.ZF0, LSP=T.LSP, RSB=T.RS_B, RSU=T.RS_U, RSV=T.RS_V, RSZ=T.RS_Z, SPY=T.SPR_Y, SPZ=T.SPR_Z, SP=T.SPRINGS, off=S.off, flex=S.cf + S.cb, KJ=S.KJ, FTH=S.F_TH, RAT=S.RAT, c=S.c, a=S.a, kl=T.SPRINGS["limiter"]["k"], bx=[float(X[0]), float(X[1] - X[0])], wf=[round(float(S.wf(x)) * 1e3, 4) for x in X], wb=[round(float(S.wb(x)) * 1e3, 4) for x in X], F=N["F"], FJ=N["FJ"], gap=N["bars"]["tapered, 5/16 in"]["gap"], s0=N["bars"]["flat 3/16 in"]["front"], s2=N["bars"]["tapered, 5/16 in"]["front"], x0=N["bars"]["flat 3/16 in"]["flex"], x2=N["bars"]["tapered, 5/16 in"]["flex"], hand=N["hand"]["0.15"], U1=N["clear"][f"clear_{N['F']:.0f}"]["U1"], padA=T.PAD_A, padB=T.PAD_B)
bom = []
with open("/mnt/user-data/outputs/Version C - twist hub/tool_C_parts_list_and_cost.csv") as f:
    for r in csv.DictReader(f):
        if (r.get("item") or "").isdigit(): bom.append([r["part"], r["qty_per_tool"], r["kind"], r["material"], r["specification"], r["note"]])
SC = json.dumps(dict(parts=P, K=K, bom=bom), separators=(",", ":"), default=float); three = open(T.REPO + "/Source/figs/three.min.js").read(); tpl = open("template.html").read()
for pg, ti, fn in (("how", "SRAM tool, version C: how it works", "tool_C_how_it_works.html"), ("asm", "SRAM tool, version C: assembly", "tool_C_assembly.html")):
    h = tpl.replace("/*PAGE*/", pg).replace("<!--TITLE-->", ti).replace("/*THREE*/", three).replace("/*STEPS*/", open(f"steps_{pg}.js").read()).replace('"/*SCENE*/"', SC); open(fn, "w").write(h); print(fn, round(len(h) / 1e6, 1), "MB")
