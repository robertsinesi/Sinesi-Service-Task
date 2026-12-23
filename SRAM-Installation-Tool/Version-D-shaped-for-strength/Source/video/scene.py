"""Scene: poses of the tool, springs, flexing bars, crate, camera; draws a frame with librender.so"""
import sys, json, math, ctypes, numpy as np
sys.path.insert(0, "/home/claude/d")
import contextlib, io
import tool_d as T
A = json.load(open("/home/claude/d/analysis_d.json"))
OBJ = np.dtype([("m", "f4", 12), ("col", "f4", 3), ("metal", "f4"), ("rough", "f4"), ("emis", "f4"), ("alpha", "f4"), ("edge", "f4"), ("visible", "i4"), ("clip", "i4"), ("bend", "i4"), ("shadow", "i4"), ("zb", "f4"), ("tex", "f4")])
CAM = np.dtype([("eye", "f4", 3), ("right", "f4", 3), ("up", "f4", 3), ("fwd", "f4", 3), ("fx", "f4"), ("cx", "f4"), ("cy", "f4"), ("ortho", "f4"), ("light", "f4", 3), ("key", "f4"), ("amb", "f4"), ("lc", "f4", 3), ("lr", "f4"),
    ("plane", "f4", 4), ("capcol", "f4", 3), ("capmix", "f4"), ("bg0", "f4", 3), ("bg1", "f4", 3), ("fog0", "f4"), ("fog1", "f4"), ("ao_r", "f4"), ("ao_s", "f4"), ("edge_w", "f4"), ("floorfade", "f4"), ("focus", "f4", 3), ("bx0", "f4"), ("bdx", "f4"), ("bn", "i4"), ("floor_obj", "i4"), ("sky", "f4", 3), ("fill", "f4"), ("soft", "f4"), ("softmax", "f4")])
L = ctypes.CDLL("/home/claude/vid4/librender.so"); PT = ctypes.c_void_p
def lin(h):
    if isinstance(h, str): h = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in h]
Q = np.load("/home/claude/vid4/meshes.npz"); META = json.load(open("/home/claude/vid4/meta.json"))
def tube_mesh(path, r, sides=9):
    P = np.asarray(path, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    ref = np.zeros_like(P); c = P.mean(0); ax = P[-1] - P[0]; ax = ax / (np.linalg.norm(ax) + 1e-9)
    n1 = np.cross(d, ax); n1 /= np.linalg.norm(n1, axis=1)[:, None] + 1e-9; n2 = np.cross(d, n1)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False); N = n1[:, None] * np.cos(a)[None, :, None] + n2[:, None] * np.sin(a)[None, :, None]
    return (P[:, None] + r * N).reshape(-1, 3), N.reshape(-1, 3)
def tube_faces(n, sides=9):
    i = np.arange(n - 1)[:, None] * sides; j = np.arange(sides)[None]; a = i + j; b = i + (j + 1) % sides; c = a + sides; e = b + sides
    return np.concatenate([np.stack([a, b, e], -1).reshape(-1, 3), np.stack([a, e, c], -1).reshape(-1, 3)])
def basis(ax):
    ax = np.asarray(ax, float); ax /= np.linalg.norm(ax); u = np.cross(ax, [0, 0, 1.0] if abs(ax[2]) < .9 else [1.0, 0, 0]); u /= np.linalg.norm(u); return np.stack([u, np.cross(ax, u), ax], 1)
def coil_pts(k, L): s = T.SPRINGS[k]; return np.array(T.coil(s["od"], s["wire"], s["n"], L, 20))
# ---- dynamic objects appended to the static meshes: 4 springs, arrows
v, n, f, o, vo = [Q[k] for k in ("v", "n", "f", "o", "vo")]; v = v.copy(); n = n.copy()
DYN = {}
def addobj(name, V, N, F, **kw):
    global v, n, f, o, vo
    i = len(META); META.append(dict(name=name, v0=len(v), nv=len(V), nf=len(F), **kw)); f = np.concatenate([f, (F + len(v)).astype(np.int32)]); o = np.concatenate([o, np.full(len(F), i, np.int32)]); vo = np.concatenate([vo, np.full(len(V), i, np.int32)])
    v = np.concatenate([v, V.astype(np.float32)]); n = np.concatenate([n, N.astype(np.float32)])
for nm, k, L0 in (("spring limiter 1", "limiter", 14.45), ("spring limiter 2", "limiter", 14.45), ("spring return", "return", 30.0), ("spring lift", "return", 13.0), ("spring latch", "latch", 21.9)):
    P = coil_pts(k, L0); V, N = tube_mesh(P, T.SPRINGS[k]["wire"] / 2); addobj(nm, V, N, tube_faces(len(P)), kind="spring", g="none", col=lin("#cfd1d5" if "limiter" in nm else "#b9bbbf"), metal=1, rough=.26)
def arrow_mesh(L, r=2.2, head=7.0, rh=5.2, seg=24):
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); prof = [(0, 0), (0, r), (L - head, r), (L - head, rh), (L, 0)]; V, N, F = [], [], []; k = 0
    for (z0, r0), (z1, r1) in zip(prof[:-1], prof[1:]):
        nz, nr = -(r1 - r0), (z1 - z0); l = math.hypot(nz, nr); nz, nr = nz / l, nr / l
        for z, q in ((z0, r0), (z1, r1)): V.append(np.stack([q * np.cos(a), q * np.sin(a), np.full(seg, z)], 1)); N.append(np.stack([nr * np.cos(a), nr * np.sin(a), np.full(seg, nz)], 1))
        i = np.arange(seg); j = (i + 1) % seg; F += [np.stack([k + i, k + j, k + seg + j], 1), np.stack([k + i, k + seg + j, k + seg + i], 1)]; k += 2 * seg
    return np.concatenate(V), np.concatenate(N), np.concatenate(F)
ARROWS = []
for i in range(6):
    V, N, F = arrow_mesh(30.0); addobj(f"arrow {i}", V, N, F, kind="arrow", col=lin("#0b7a4b"), metal=0, rough=.6); ARROWS.append(f"arrow {i}")
# contact patches of pads / parts, drawn as thin plates in colour
IDX = {m["name"]: i for i, m in enumerate(META)}; NO = len(META)
f = np.ascontiguousarray(f.astype(np.int32)); o = np.ascontiguousarray(o); vo = np.ascontiguousarray(vo); v = np.ascontiguousarray(v); n = np.ascontiguousarray(n)
uv = np.ascontiguousarray(np.concatenate([Q["uv"], np.zeros((len(v) - len(Q["uv"]), 2), np.float32)])); tm = np.ascontiguousarray(np.concatenate([Q["tm"], np.full(len(f) - len(Q["tm"]), -1, np.int32)])); MATS = np.load("/home/claude/vid4/mats.npy"); TXI = np.load("/home/claude/vid4/texidx.npy"); TXB = np.fromfile("/home/claude/vid4/tex.bin", np.uint8)
L.set_tex(*[a.ctypes.data_as(PT) for a in (uv, tm, MATS, TXB, TXI)], len(TXI), v.ctypes.data_as(PT), f.ctypes.data_as(PT), len(f))
TOOL = [m["name"] for m in META if m["kind"] == "tool"]; CARD = [m["name"] for m in META if m["kind"] == "card"]; CRATE = [m["name"] for m in META if m["kind"] == "crate"]
R_W = np.array([[0, 0, -1.0], [-1, 0, 0], [0, 1, 0]])      # tool axes to the room: x into the crate = -Y, y up = Z, z = -X
def M4(R=np.eye(3), t=(0, 0, 0)): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = t; return m
def loc4(l):
    t = l.wrapped.Transformation(); return np.array([[t.Value(i, j) for j in (1, 2, 3, 4)] for i in (1, 2, 3)] + [[0, 0, 0, 1.0]])
def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def rot_ax(ax, a):
    ax = np.asarray(ax, float) / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
# bars' flex per newton at the card, along x (from analysis_d's beam model)
with contextlib.redirect_stdout(io.StringIO()):
    import analysis_d as S
BX = np.linspace(-120, 100, 111)
WF = np.array([S.wf(x) for x in BX]); WB = np.array([S.wb(x) for x in BX])      # wb: already downwards
def phi_of(beta):
    l = (beta - T.BETA_S) / 360 * T.LEAD; return l / (T.HUB[0] - T.XR + (T.RTM if l > 0 else 0))
class Frame:
    """one picture: call pose(), show(), cam(), then draw()"""
    def __init__(s, W=1920, H=1080):
        s.W, s.H = W, H; s.O = np.zeros(NO, OBJ); s.c = np.zeros(1, CAM); I = np.eye(4)[:3].ravel()
        for i, m in enumerate(META): s.O[i] = (I, m["col"], m["metal"], m["rough"], 0, 1, 1, 0, 0, 0, 1, 0, 1 if m["kind"] in ("tool", "card", "mb", "nb", "crate") else 0)
        s.v, s.n = v, n; c = s.c[0]; c["key"] = 1.18; c["amb"] = .62; c["light"] = (-.95, .55, 1.25); c["sky"] = (0, 0, 1); c["fill"] = .15; c["soft"] = .10; c["softmax"] = 7; c["bg0"] = lin("#f7f9fb"); c["bg1"] = lin("#dde3ea"); c["ao_r"] = 9; c["ao_s"] = 1.25; c["edge_w"] = .55; c["floorfade"] = 900; c["floor_obj"] = -1; c["capcol"] = lin("#e2574c"); c["capmix"] = 0; c["bx0"] = BX[0]; c["bdx"] = BX[1] - BX[0]; c["bn"] = len(BX)
        s.F = 0.0; s.world = np.eye(4); s.world[:3, :3] = R_W; s.mats = {}
        s.bA = np.zeros(len(BX), np.float32); s.bB = np.zeros(len(BX), np.float32)
    def mat(s, name, m4, world=True):
        m = (s.world @ m4) if world else m4; s.mats[name] = m; s.O[IDX[name]]["m"] = m[:3].ravel()
    def pose(s, beta=T.BETA_O, phi=None, dx=0.0, latch=0.0, force=0.0, sink=0.0, card="jaw", expl=None, tool=True, carddx=None, cardloc=None):
        """beta: lever angle; dx: tool along the slot (0 = working position, - = out); latch 0..1; force: N on the card (bends the bars); card: jaw | board | hooks | None"""
        phi = phi_of(beta) if phi is None else phi; expl = expl or {}
        from build123d import Pos
        s.dx = dx; s.beta = beta; s.phi = phi; s.latch = latch
        cache = {}
        for nm in TOOL:
            if nm == "Lift spring": continue
            g = T.PARTS[nm]["g"]
            if g not in cache: cache[g] = loc4(T.moving(nm, (phi, beta), latch=latch))
            m = M4(t=np.array([dx, 0, 0]) + np.array(expl.get(nm, (0, 0, 0)))) @ cache[g]; s.mat(nm, m); s.O[IDX[nm]]["visible"] = tool
            s.O[IDX[nm]]["bend"] = 1 if g in ("front", "latch") else 2 if g == "back" and "Body" not in nm else 0
        s.bA[:] = WF * force; s.bB[:] = WB * force
        if sink: s.bA += (-sink * np.clip((T.HUB[0] - BX) / (T.HUB[0] - T.XR), 0, 2)).astype(np.float32)
        tilt = cache["front"]; s.front = tilt
        # springs
        def put(nm, k, p, q, bendz=0):
            Lx = min(float(np.linalg.norm(np.subtract(q, p))), T.SPRINGS[k]["free"]); q = np.asarray(p, float) + np.subtract(q, p) / np.linalg.norm(np.subtract(q, p)) * Lx; P = coil_pts(k, max(Lx, 2)) @ basis(np.subtract(q, p)).T + np.asarray(p) + np.array([dx, 0, 0]) + np.array(expl.get(nm, (0, 0, 0)))
            V, N = tube_mesh(P, T.SPRINGS[k]["wire"] / 2); a = META[IDX[nm]]; s.v[a["v0"]:a["v0"] + a["nv"]] = V; s.n[a["v0"]:a["v0"] + a["nv"]] = N; s.mat(nm, np.eye(4)); s.O[IDX[nm]]["visible"] = tool
        zt = T.ZF0 - sink; put("spring limiter 1", "limiter", (T.XR, T.YH[0], T.ZB1), (T.XR, T.YH[0], zt)); put("spring limiter 2", "limiter", (T.XR, T.YH[1], T.ZB1), (T.XR, T.YH[1], zt))
        a, b = T.rs_ends(beta); put("spring return", "return", (a[0], a[1], T.RS_Z), (b[0], b[1], T.RS_Z))
        lq = lambda x: (tilt @ np.array([x, T.SPR_Y, T.SPR_Z, 1]))[:3]; w = lambda x: np.array([0, 0, np.interp(x, BX, s.bA)])
        put("spring latch", "latch", lq(-18.5) + w(-18.5), lq(3.4 - latch * T.LATCH_T) + w(0))
        zl = (tilt @ np.array([T.LSP[0], T.LSP[1], T.ZF0, 1]))[2] + np.interp(T.LSP[0], BX, s.bA); put("spring lift", "return", (T.LSP[0], T.LSP[1], T.ZB1 + 1.6), (T.LSP[0], T.LSP[1], zl))
        # card
        cm = np.eye(4) if card == "board" else None
        if card in ("jaw", "hooks"): cm = M4(t=(dx, 0, 0)) @ loc4(T.moving("card", (phi, beta), "hooks" if card == "hooks" else True))
        if cardloc is not None: cm = cardloc
        for nm in CARD: s.O[IDX[nm]]["visible"] = card is not None; s.mat(nm, cm if cm is not None else np.eye(4)); s.O[IDX[nm]]["bend"] = 0
        return s
    def show(s, names, on=True, **kw):
        for nm in ([names] if isinstance(names, str) else names):
            r = s.O[IDX[nm]]; r["visible"] = on
            if "col" in kw and "tex" not in kw: r["tex"] = 0
            for k, x in kw.items(): r[k] = lin(x) if k == "col" and isinstance(x, str) else x
    def board(s, on=True, nxt=False, scrod=True, rhic=True):
        for nm in ("mb board", "mb plug", "mb scrod", "mb rhic", "next board"): s.mat(nm, np.eye(4)); s.O[IDX[nm]]["visible"] = on
        s.show("next board", nxt); s.show("mb scrod", on and scrod); s.show("mb rhic", on and rhic)
    def floor(s, z, on=True): s.O[IDX["floor"]]["visible"] = on; s.O[IDX["floor"]]["edge"] = 0; s.O[IDX["floor"]]["shadow"] = 0; s.mat("floor", M4(t=(0, 0, z)), world=False); s.c[0]["floor_obj"] = IDX["floor"]
    def arrow(s, i, p, q, col="#0b7a4b", on=1.0, width=1.0):
        p, q = np.asarray(p, float), np.asarray(q, float); L_ = np.linalg.norm(q - p); nm = ARROWS[i]
        if on <= 0 or L_ < 1e-3: s.O[IDX[nm]]["visible"] = 0; return
        B = basis(q - p); m = np.eye(4); m[:3, :3] = B @ np.diag([width, width, L_ / 30.0]); m[:3, 3] = p; s.mat(nm, m); s.show(nm, True, col=col, alpha=min(on, 1.0), shadow=0, edge=.6, emis=.25)
    def cam(s, eye, at, fov=28.0, ortho=0.0, lr=170.0, up=(0, 0, 1), shift=(0, 0), world=True, lc=None):
        """eye, at in tool axes unless world=False; fov: vertical degrees; shift: move the picture, in pixels"""
        c = s.c[0]; w = lambda p: (s.world @ np.append(np.asarray(p, float), 1))[:3] if world else np.asarray(p, float)
        E, P = w(eye), w(at); f_ = P - E; f_ /= np.linalg.norm(f_); r = np.cross(f_, up); r /= np.linalg.norm(r); u = np.cross(r, f_)
        c["eye"], c["right"], c["up"], c["fwd"] = E, r, u, f_; c["fx"] = s.H / 2 / math.tan(math.radians(fov) / 2); c["cx"], c["cy"] = s.W / 2 + shift[0], s.H / 2 + shift[1]; c["ortho"] = ortho; c["lc"] = w(lc) if lc is not None else P; c["lr"] = lr; c["focus"] = P
    def section(s, normal, d, names=None, mix=0.0):
        """cut away the side where normal . p + d < 0 (tool axes)"""
        R, t = s.world[:3, :3], s.world[:3, 3]; nw = R @ np.asarray(normal, float); s.c[0]["plane"] = (*nw, d - nw @ t); s.c[0]["capmix"] = mix
        for i, m in enumerate(META): s.O[i]["clip"] = 0
        for nm in names: s.O[IDX[nm]]["clip"] = 1
    def project(s, p, world=True):
        c = s.c[0]; P = (s.world @ np.append(np.asarray(p, float), 1))[:3] if world else np.asarray(p, float); d = P - c["eye"]; z = d @ c["fwd"]
        if c["ortho"] > 0: return float(c["cx"] + d @ c["right"] * c["ortho"]), float(c["cy"] - d @ c["up"] * c["ortho"])
        return float(c["cx"] + d @ c["right"] / z * c["fx"]), float(c["cy"] - d @ c["up"] / z * c["fx"])
    def on(s, name, p):                 # a point fixed on a part, where it is now (room axes)
        return (s.mats[name] @ np.append(np.asarray(p, float), 1))[:3]
    _size = None
    def draw(s):
        if Frame._size != (s.W, s.H): L.init(s.W, s.H); Frame._size = (s.W, s.H)
        out = np.empty((s.H, s.W, 3), np.uint8); P = lambda a: a.ctypes.data_as(PT)
        L.render(P(s.v), P(s.n), P(vo), len(vo), P(f), P(o), len(f), P(s.O), P(s.c), P(s.bA), P(s.bB), P(out)); return out
