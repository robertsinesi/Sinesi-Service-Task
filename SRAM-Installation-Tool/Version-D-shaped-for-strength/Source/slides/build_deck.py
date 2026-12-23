"""The slides as ONE html file, like version B's deck: native slides, live 3D and animated charts.  -> tool_D_presentation.html"""
import sys, json, base64, contextlib, io, os, subprocess, numpy as np
sys.path.insert(0, "/home/claude/d"); sys.path.insert(0, "/home/claude/web"); HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
with contextlib.redirect_stdout(io.StringIO()): import tool_d as T, analysis_d as A
from build123d import *
from matplotlib import colormaps
import packer as K_
pack, b64 = K_.pack, K_.b64
N = json.load(open("/home/claude/docs/nums.json")); BC = json.load(open("/home/claude/d/bars_d.json")); D = json.load(open("deck_numbers.json"))
P, K = K_.scene_parts(T), K_.constants(T, A, N)
# ---- extra bodies: the board behind with its card, the old plastic parts, the bar on its way through the shop, stress-coloured parts
Z = Pos(0, 0, -T.GAP - T.T); P.append(pack("Board behind", Z * T.box(0, 125, -45, 40, -T.T, 0), "bb", "#23663b"))
card = import_step(T.REPO + "/Source/card3d/sram_card_tool_frame.step")
for ch in card.children: P.append(pack("behind " + ch.label, Z * ch, "bb", {"PCB": "#1e6b3c", "U1": "#23262b", "U2": "#23262b", "U3": "#23262b", "J1": "#1c1e22", "J2": "#1c1e22"}.get(ch.label, "#b58a5a"), 0, .5, tol=.2, ang=.8))
P.append(pack("old lever", import_brep("old_lever.brep"), "old", "#f0b429", 0, .55, tol=.05, ang=.3)); P.append(pack("old body", import_brep("old_body.brep"), "old", "#e07b1f", 0, .55, tol=.08, ang=.35))
f = T.PARTS["Front bar"]["s"]; zf, z1 = T.ZF0, T.ZF0 + T.BAR_1; bar_, strip = T.box(T.BAR_X0, T.XTIP, T.YB0, T.YB1, zf, z1), T.box(*T.XSF, T.YB0, T.YB1, z1, z1 + T.STRIP); nb = T.box(T.U2_NOTCH[0] - .01, T.U2_NOTCH[1] + .01, T.YB0 - 1, T.U2_NOTCH[2] + .01, zf - 1, z1 + 5) & (bar_ + strip); notch = nb - f
S1, S2 = "#b9c0c8", "#9fb0c0"
P += [pack("mk bar", bar_, "make", S1, .75, .38), pack("mk strip", strip, "make", S2, .75, .38), pack("mk rest1", T.box(T.XTIP + 1.5, T.XTIP + 90, T.YB0, T.YB1, zf, z1), "make", S1, .75, .38), pack("mk rest2", T.box(T.XSF[1] + 1.5, T.XSF[1] + 60, T.YB0, T.YB1, z1, z1 + T.STRIP), "make", S2, .75, .38), pack("mk glue", T.box(T.XSF[0] - .3, T.XSF[1] + .3, T.YB0 - .3, T.YB1 + .3, z1 - .15, z1 + .15), "make", "#3b3f45", 0, .8), pack("mk drilled", f + notch, "make", S1, .75, .38), pack("mk notch", notch, "make", S1, .75, .38)]
drills = [[x, y, d] for x, y, d in [(q[0], q[1], 2.5) for q in T.SCR3] + [(T.XR, y, 4.5) for y in T.YH] + [(*T.HUB, 8.0)] + [(q[0], q[1], 4.0) for q in T.STUD]]
for i, (x, y, d) in enumerate(drills): P.append(pack(f"mk drill {i}", T.cylz(0, 0, 0, 46, d) + T.conez(0, 0, -d * .3, 0, .2, d), "make", "#c9a227", .8, .3, tol=.1, ang=.5))
CM = (colormaps["YlOrRd"](np.linspace(.02, 1, 256))[:, :3] * 255).astype(int); FEA = []
for q in D["fea"]:
    p = K_.fea_mesh(q.get("file") or f"/home/claude/d/fea_{q['case']}.npz", "fea " + q["case"], q["max"], q.get("clip")); FEA.append(dict(txt=q.get("txt", ""), v=q.get("view", "fea"), n=q["case"], t=q["title"], mpa=q["mpa"], c=p.pop("ctr"), x=q["x"], y=q["y"], az=q["az"], el=q["el"], s=q["s"], cx=q["cx"], cy=q["cy"])); P.append(p)
SC = dict(parts=P, K=K, lut=CM.ravel().tolist(), fea=FEA, drills=drills)
# ---- numbers for the charts
X = np.union1d(np.linspace(-113, 88.5, 160), [-3.0, -2.9]); bf, bs = np.load("/home/claude/d/bars_flat.npz"), np.load("/home/claude/d/bars_strip.npz"); it = lambda b, k: np.round(np.interp(X, b["X"], b[k]), 3).tolist(); wx = np.linspace(-110, 90, 41)
F = N["F"]; w = lambda fn: [round(float(fn(min(max(x, T.XR), 86))) * F, 4) for x in X]
NU = dict(D["N"], F=F, FJ=N["FJ"], lim=N["FTH"], turn=N["OP"] - T.BETA_C, hand=[N["hand"]["0.15"], N["hand"]["0.35"], N["hand_off"]["0.15"]], clr=N["clear"][f"clear_{F:.0f}"], FA=A.fA * F, FB=A.fB * F, Fh=N["Fh"], Rh=N["Rh"], xsf=T.XSF, xsb=T.XSB, stiff=int(max(0, T.OVER * A.RAT - A.off + 4) / (A.cf + A.cb) // 50 * 50), bend=dict(X=np.round(X, 2).tolist(), sf=it(bf, "sf"), ss=it(bs, "sf"), wf=w(A.wf), wb=w(A.wb)))
# ---- pictures, fonts, film
def font(path, chars): out = "/tmp/f.woff2"; subprocess.run(["pyftsubset", path, "--output-file=" + out, "--flavor=woff2", "--unicodes=U+0020-007E,U+00A0-00FF,U+2013,U+2014,U+2018-201D,U+2026,U+2192,U+2212,U+2265,U+2264,U+0101,U+02BB", "--layout-features=*"], check=True); return base64.b64encode(open(out, "rb").read()).decode()
im = lambda fn, mime: f"data:{mime};base64," + base64.b64encode(open(fn, "rb").read()).decode()
from PIL import Image
q = Image.open("/home/claude/deck/Graphs/UH_Manoa_Logo_hd.png").convert("RGBA"); q.resize((660, int(660 * q.size[1] / q.size[0])), Image.LANCZOS).save("/tmp/wm.png", optimize=True); q = Image.open("/home/claude/deck/Graphs/uh_logo.png").convert("RGBA"); q.resize((160, int(160 * q.size[1] / q.size[0])), Image.LANCZOS).save("/tmp/seal.png", optimize=True)
IMG = dict(wordmark=im("/tmp/wm.png", "image/png"), seal=im("/tmp/seal.png", "image/png"), clear_front=im("/home/claude/docs/fig/clear_front.png", "image/png"), crate=im("crate.mp4", "video/mp4"))
TOPO = json.load(open("topo_anim.json"))
FD = "/usr/share/texmf/fonts/opentype/public/lm/"; css = open("style.css").read().replace("@@FREG@@", font(FD + "lmsans10-regular.otf", "")).replace("@@FBOLD@@", font(FD + "lmsans10-bold.otf", ""))
j = lambda o: json.dumps(o, separators=(",", ":"), default=float, ensure_ascii=False).replace("</", "<\\/")
three = open(T.REPO + "/Source/figs/three.min.js").read(); js = "\n".join(open(f).read() for f in ("engine.js", "views.js", "charts.js", "slides.js", "main.js"))
h = open("page.html").read()
for k, v in (("/*CSS*/", css), ("/*THREE*/", three), ("/*SCENE*/", j(SC)), ("/*NUMS*/", j(NU)), ("/*IMG*/", j(IMG)), ("/*TOPO*/", j(TOPO)), ("/*JS*/", js)): assert h.count(k) == 1, k; h = h.replace(k, v)
open("tool_D_presentation.html", "w").write(h); print("tool_D_presentation.html", round(len(h.encode()) / 1e6, 2), "MB; scene", round(len(j(SC)) / 1e6, 2), "topo", round(len(j(TOPO)) / 1e6, 2), "images", round(len(j(IMG)) / 1e6, 2))
