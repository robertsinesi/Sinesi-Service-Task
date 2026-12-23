"""One thread design -> stress in the lever's hub (cut out of the lever at u = 40) and in the jaw block's ring.  Uses the thread code of tool_d.py and the solver of fea_d.py."""
import sys, os, json, math, re, types, pickle, numpy as np, time
sys.path.insert(0, "/home/claude/d"); SRC = open("/home/claude/d/tool_d.py").read(); FSRC = open("/home/claude/d/fea_d.py").read(); CON = json.load(open("/home/claude/thread/const.json"))
_i = SRC.index("HG = 7.0"); _j = SRC.index("# ------------------------------------------------------------------ lever with hub") if False else SRC.index("CONE_H = float(")
PRE = "\n".join([l for l in SRC[_i:_j].split("\n") if l.startswith(("HG", "GF", "RS_", "_p0", "UH")) and "body" not in l] + ["def rod(p, ang, l0, l1, d, z=RS_Z):\n    c = (p[0] + (l0 + l1) / 2 * math.cos(ang), p[1] + (l0 + l1) / 2 * math.sin(ang)); return Pos(c[0], c[1], z) * Rot(0, 0, math.degrees(ang)) * Rot(0, 90, 0) * Cylinder(d / 2, l1 - l0)"])
HS = float(os.environ.get("HS", .8))
def build(v, ring=True):
    """v: NT R_ROOT R_TIP FR_ROOT FR_TIP root tip FOOT CONEH MOUTH"""
    os.environ["THR"] = ",".join(str(q) for q in v[:7]); os.environ["FOOT"], os.environ["CONEH"], os.environ["MOUTH"] = map(str, v[7:10]); ns = {"__file__": "/home/claude/d/tool_d.py", "__name__": "lite"}
    a = SRC[:SRC.index("STEEL, ESD, FRAME")]; exec(a, ns)
    b = SRC[SRC.index("CONE_H = float("):SRC.index('add("Lever with twist hub"')]; k = SRC.index("RS_U"); ns["PARTS"] = {}
    exec("def lev(u, v, beta): a = math.radians(beta); return (HUB[0] - u * math.cos(a) + v * math.sin(a), HUB[1] + u * math.sin(a) + v * math.cos(a))", ns); exec(PRE, ns)
    exec(b, ns)
    exec("lever = lever & prism([LP(-20, -30), LP(40, -30), LP(40, 45), LP(-20, 45)], ZH0 - 1, ZH1 + 1)", ns)
    ns['MOUTH'] = float(v[9])
    if ring:
        exec("XS1, XS2 = -52.4, -27.6\nSCR3 = [(XS1, -8.3), (XS1, 8.3), (XS2, -8.3), (XS2, 8.3)]\nblk = box(-59.0, -21, -13.6, 12.65, ZRB, ZF0) + cylz(*HUB, ZRH, ZRB + .1, 2 * 12.35)", ns)
        d = SRC[SRC.index("MOUTH = float("):SRC.index("SPR_Y, SPR_Z = 9.2")]; exec(d, ns); exec("for x, y in SCR3: blk -= cylz(x, y, ZRING - 1, ZF0 + 1, 3.4) + cylz(x, y, ZRH - 1, ZSCR, 6.1)", ns)
    return types.SimpleNamespace(**{k: q for k, q in ns.items() if not k.startswith("__")})
def fe(T, case, mu, refine=True):
    from build123d import export_step
    sol = (T.lever if case == "lever" else T.blk).solids(); sol = max(sol, key=lambda q: q.volume); STEP = f"/tmp/lt_{os.getpid()}.step"; export_step(sol, STEP); ns = dict(CASE=case, STEP=STEP, T=T, GL=(0, 0), EGL=1, XG=0, E=2100.0, NU=.38, near=lambda v, a, t=.05: np.abs(v - a) < t, np=np, math=math, os=os, json=json, sys=sys, hx=T.HUB[0], hy=T.HUB[1])
    exec("import gmsh, skfem, pypardiso\nfrom skfem.models.elasticity import linear_elasticity, lame_parameters\nfrom skfem.helpers import sym_grad, trace, eye\nfrom scipy.spatial import cKDTree\nLOADS, FIXES = [], []", ns); hx, hy = T.HUB; near = ns["near"]
    exec(FSRC[FSRC.index("def carries(c):"):FSRC.index("def near(v, a")], ns); carries = ns["carries"]; FH = 278.0; al = math.atan((T.FR_ROOT - T.FR_TIP) / 2 * 2 * math.pi * T.RTM / T.NT / (T.R_TIP - T.R_ROOT)); lam = math.atan(T.LEAD / (2 * math.pi * T.RTM)); m_ = mu / math.cos(al); t_ = math.tan(lam); Tq = FH * T.RTM * (t_ + m_) / (1 - m_ * t_) + mu * FH * 4.1
    R = lambda c: np.hypot(c[0] - hx, c[1] - hy)
    if case == "lever":
        a = math.radians(T.BETA_S); d = np.array([-math.cos(a), math.sin(a)]); U = lambda c: (c[0] - hx) * d[0] + (c[1] - hy) * d[1]
        ns["LOADS"].append((lambda c, m: (R(c) > T.R_ROOT - .05) & (R(c) < T.R_TIP + .1) & (c[2] > T.ZRH) & (c[2] < T.ZH1 - .45) & (m[2] < -.12) & carries(c), ("p", 2, FH, Tq), "thread")); n3 = np.array([math.sin(a), math.cos(a), 0]); d3 = np.array([d[0], d[1], 0]); V = lambda c: (c[0] - hx) * n3[0] + (c[1] - hy) * n3[1]; Vh = Tq / 128; vm_ = 7.0; Ph = Vh * 88 / 16.0
        ns["LOADS"] += [(lambda c, m: near(U(c), 40, .1), -Vh * n3, "hand"), (lambda c, m: near(U(c), 40, .1) & (V(c) > vm_), Ph * d3, "moment"), (lambda c, m: near(U(c), 40, .1) & (V(c) < vm_), -Ph * d3, "moment")]
        ns["FIXES"] += [(lambda c, m: near(R(c), 3.3, .12) & (c[2] < 5.2), "bore"), (lambda c, m: near(c[2], T.ZSEAT - .08) & (R(c) < 4.8), "washer")]; h = 2.2
    else:
        ns["LOADS"].append((lambda c, m: (R(c) > T.R_ROOT + .2) & (R(c) < T.R_TIP + .5) & (c[2] < T.ZH1 - .45) & (c[2] > T.ZRH + .6) & (m[2] > .12), ("p", 2, -FH, Tq), "thread")); ns["FIXES"].append((lambda c, m: near(c[2], T.ZSCR) & (np.min([np.hypot(c[0] - x, c[1] - y) for x, y in T.SCR3], axis=0) < 3.1), "screws")); h = 1.8
    exec(FSRC[FSRC.index("def run(h, balls=()):"):FSRC.index("m, vm, sz, aw, dp, info = run(H)")].replace("global CONTACT; CONTACT", "CONTACT").replace("range(25)", "range(5)"), ns); run = ns["run"]; import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        if refine == "fast":
            B_ = [((hx + 9.9 * math.cos(math.radians(g)), hy + 9.9 * math.sin(math.radians(g)), 1.8), 2.2, .5) for g in ((90, 126, 162, 198) if case == 'lever' else (95, 150, 210, 272))]; m, vm, sz, aw, dp, info = run(h, B_)
        else: m, vm, sz, aw, dp, info = run(h)
        if refine is True:
            o = np.argsort(-np.where(aw, vm, -1)); si = []
            for i in o:
                p = m.p[:, i]
                if all(np.linalg.norm(p - q) > 6 for q in si): si.append(p)
                if len(si) == 3: break
            m, vm, sz, aw, dp, info = run(h, [(tuple(map(float, p)), 3.0, .55) for p in si])
    # a steadier figure than one node: mean of the 6 highest nodes
    k = np.sort(np.where(aw, vm, 0))[-6:].mean(); z = np.sort(np.where(aw, sz, 0))[-6:].mean(); i = int(np.argmax(np.where(aw, vm, 0))); return float(k), float(z), [round(float(q), 1) for q in m.p[:, i]], int(m.p.shape[1])
def geometric_ok(v):
    """the ring comes 0.6 mm lower at the end of the squeeze and may tilt: its bevelled mouth must not touch the foot (0.1 mm spare)"""
    NT, rr, rt, a, b, f1, f2, F, C, M = v; r = np.linspace(rr + .02, rt + 1.6, 200); zf = np.where(r > rt + F, .1, np.where(r > rt, .1 + F - np.sqrt(np.maximum(0, F**2 - (F - (r - rt))**2)) if False else .1 + (F - np.sqrt(np.maximum(0, F**2 - (rt + F - r)**2))), .1 + F + C * (rt - r) / (rt - rr + .3))); r1, r0 = rt + .55, rr + .2; zm = np.where(r >= r1, 1.3, 1.3 + M * (r1 - r) / (r1 - r0)); return float((zm - .7 - zf).min())
if __name__ == "__main__":
    t = time.time(); v = [10, 9.5, 10.4, .54, .41, 1.1, .45, .8, .6, 1.0]; print("gap", geometric_ok(v)); T = build(v); print("built", time.time() - t, T.lever.volume, T.blk.volume)
    for c in ("lever", "jaw"): print(c, fe(T, c, .35), round(time.time() - t))
