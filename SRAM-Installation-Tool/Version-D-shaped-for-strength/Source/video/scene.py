"""Scene: poses of the tool, springs, flexing bars, crate, camera. The 3D picture is drawn by the same engine as the web pages
(kit/src/film.js in a browser without a window). VER=D or VER=C picks the version."""
import sys, os, json, math, base64, time, cv2, numpy as np
VER = os.environ.get("VER", "D"); CAD = "/home/claude/d" if VER == "D" else "/home/claude/version_c"; HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CAD); os.chdir(HERE)
import contextlib, io
import tool_d as T
A = json.load(open(CAD + "/analysis_d.json"))
OBJ = np.dtype([("m", "f4", 12), ("col", "f4", 3), ("metal", "f4"), ("rough", "f4"), ("emis", "f4"), ("alpha", "f4"), ("edge", "f4"), ("visible", "i4"), ("clip", "i4"), ("bend", "i4"), ("shadow", "i4"), ("zb", "f4"), ("tex", "f4")])
CAM = np.dtype([("eye", "f4", 3), ("right", "f4", 3), ("up", "f4", 3), ("fwd", "f4", 3), ("fx", "f4"), ("cx", "f4"), ("cy", "f4"), ("ortho", "f4"), ("light", "f4", 3), ("key", "f4"), ("amb", "f4"), ("lc", "f4", 3), ("lr", "f4"),
    ("plane", "f4", 4), ("capcol", "f4", 3), ("capmix", "f4"), ("bg0", "f4", 3), ("bg1", "f4", 3), ("fog0", "f4"), ("fog1", "f4"), ("ao_r", "f4"), ("ao_s", "f4"), ("edge_w", "f4"), ("floorfade", "f4"), ("focus", "f4", 3), ("bx0", "f4"), ("bdx", "f4"), ("bn", "i4"), ("floor_obj", "i4"), ("sky", "f4", 3), ("fill", "f4"), ("soft", "f4"), ("softmax", "f4")])
def lin(h):
    if isinstance(h, str): h = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in h]
META = [dict(m) for m in json.load(open(HERE + "/meta.json"))]
if VER == "C":
    for m in META: m["name"] = {"Jaw block screws M3 x 12 button head": "Jaw block screws M3 x 8 button head", "Latch screw M3 x 12 button head and washer": "Latch screw M3 x 10 button head and washer"}.get(m["name"], m["name"])
def addobj(name, **kw): META.append(dict(name=name, **kw))
def basis(ax):
    ax = np.asarray(ax, float); ax /= np.linalg.norm(ax); u = np.cross(ax, [0, 0, 1.0] if abs(ax[2]) < .9 else [1.0, 0, 0]); u /= np.linalg.norm(u); return np.stack([u, np.cross(ax, u), ax], 1)
for nm in ("spring limiter 1", "spring limiter 2", "spring return", "spring lift", "spring latch"): addobj(nm, kind="spring", g="none", col=lin("#cfd1d5"), metal=1, rough=.26)
ARROWS = [f"arrow {i}" for i in range(6)]
for nm in ARROWS: addobj(nm, kind="arrow", col=lin("#0b7a4b"), metal=0, rough=.6)
IDX = {m["name"]: i for i, m in enumerate(META)}; NO = len(META)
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
        s.spr = {}; s.expl = {}; s.force = s.sink = 0.0; s.cardw = 0.0; s.crate = None; c = s.c[0]; c["key"] = 1.18; c["amb"] = .62; c["light"] = (-.95, .55, 1.25); c["sky"] = (0, 0, 1); c["fill"] = .15; c["soft"] = .10; c["softmax"] = 7; c["bg0"] = lin("#f7f9fb"); c["bg1"] = lin("#dde3ea"); c["ao_r"] = 9; c["ao_s"] = 1.25; c["edge_w"] = .55; c["floorfade"] = 900; c["floor_obj"] = -1; c["capcol"] = lin("#e2574c"); c["capmix"] = 0; c["bx0"] = BX[0]; c["bdx"] = BX[1] - BX[0]; c["bn"] = len(BX)
        s.F = 0.0; s.world = np.eye(4); s.world[:3, :3] = R_W; s.mats = {}
        s.bA = np.zeros(len(BX), np.float32); s.bB = np.zeros(len(BX), np.float32)
    def mat(s, name, m4, world=True):
        m = (s.world @ m4) if world else m4; s.mats[name] = m; s.O[IDX[name]]["m"] = m[:3].ravel()
    def pose(s, beta=T.BETA_O, phi=None, dx=0.0, latch=0.0, force=0.0, sink=0.0, card="jaw", expl=None, tool=True, carddx=None, cardloc=None):
        """beta: lever angle; dx: tool along the slot (0 = working position, - = out); latch 0..1; force: N on the card (bends the bars); card: jaw | board | hooks | None"""
        phi = phi_of(beta) if phi is None else phi; expl = expl or {}
        from build123d import Pos
        s.dx = dx; s.beta = beta; s.phi = phi; s.latch = latch; s.expl = expl; s.force = force; s.sink = sink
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
            Lx = min(float(np.linalg.norm(np.subtract(q, p))), T.SPRINGS[k]["free"]); u = np.subtract(q, p) / np.linalg.norm(np.subtract(q, p)); a = np.asarray(p, float) + np.array([dx, 0, 0]) + np.array(expl.get(nm, (0, 0, 0))); s.spr[nm] = ((s.world[:3, :3] @ a + s.world[:3, 3]).tolist(), (s.world[:3, :3] @ u).tolist(), max(Lx, 2)); s.O[IDX[nm]]["visible"] = tool
        zt = T.ZF0 - sink; put("spring limiter 1", "limiter", (T.XR, T.YH[0], T.ZB1), (T.XR, T.YH[0], zt)); put("spring limiter 2", "limiter", (T.XR, T.YH[1], T.ZB1), (T.XR, T.YH[1], zt))
        a, b = T.rs_ends(beta); put("spring return", "return", (a[0], a[1], T.RS_Z), (b[0], b[1], T.RS_Z))
        lq = lambda x: (tilt @ np.array([x, T.SPR_Y, T.SPR_Z, 1]))[:3]; w = lambda x: np.array([0, 0, np.interp(x, BX, s.bA)])
        put("spring latch", "latch", lq(-18.5) + w(-18.5), lq(3.4 - latch * T.LATCH_T) + w(0))
        zl = (tilt @ np.array([T.LSP[0], T.LSP[1], T.ZF0, 1]))[2] + np.interp(T.LSP[0], BX, s.bA); put("spring lift", "return", (T.LSP[0], T.LSP[1], T.ZB1 + 1.6), (T.LSP[0], T.LSP[1], zl))
        # card
        cm = np.eye(4) if card == "board" else None
        if card in ("jaw", "hooks"): cm = M4(t=(dx, 0, 0)) @ loc4(T.moving("card", (phi, beta), "hooks" if card == "hooks" else True))
        if cardloc is not None: cm = cardloc
        if cm is not None: jw = M4(t=(dx, 0, 0)) @ loc4(T.moving("card", (phi, beta), True)); away = lambda m: float(np.linalg.norm(m[:3, 3] - cm[:3, 3])); s.cardw = sm(away(jw), 2, 30) if card == "jaw" else sm(abs(dx), 4, 60)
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
    def draw(s): return ENG.draw(s)
def sm(x, a, b): x = min(max((x - a) / (b - a), 0), 1); return x * x * (3 - 2 * x)
WEB = {"spring limiter 1": "Limiter spring 1", "spring limiter 2": "Limiter spring 2", "spring return": "Return spring", "spring lift": "Lift spring", "spring latch": "Latch spring", "mb board": "Motherboard", "mb plug": "Motherboard plug", "mb scrod": "SCROD edge", "mb rhic": "RHIC tops", "next board": "Next board"}
class Engine:
    """the drawing engine of the pages, in a browser without a window"""
    def __init__(s): s.pg = None; s.n = int(os.environ.get("SAMPLES", "6")); s.ms = []
    def start(s):
        from playwright.sync_api import sync_playwright
        s.pw = sync_playwright().start(); s.br = s.pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"]); s.pg = s.br.new_page(viewport=dict(width=1280, height=720)); s.er = []
        s.pg.on("pageerror", lambda e: s.er.append(str(e)[:600])); s.pg.on("console", lambda m: s.er.append(m.text[:900]) if m.type == "error" else None)
        s.pg.goto(f"file:///home/claude/kit/dist/film_{VER}.html"); s.pg.wait_for_function("window.ready||window.bad", timeout=240000); assert not s.pg.evaluate("window.bad||0"), (s.pg.evaluate("window.bad"), s.er[:3])
    def state(s, F):
        c = F.c[0]; objs = []; spr = []; near = 0
        vis = {m["name"]: float(F.O[i]["alpha"]) if F.O[i]["visible"] and F.O[i]["alpha"] > .004 else 0.0 for i, m in enumerate(META)}; clip = []
        cuts = any(F.O[IDX[n]]["clip"] and vis[n] for n in TOOL); fx = float(np.linalg.norm(F.expl.get("Front bar", (0, 0, 0)))); tool = any(vis[n] for n in TOOL)
        bare = max(1 - min(vis["Front bar"], vis["Back bar"]), sm(fx, 4, 50), .85 if cuts else 0) if tool else 1.0; free = bare * (.5 if cuts and not fx else 1)
        for i, m in enumerate(META):
            n, k = m["name"], m["kind"]; r = F.O[i]
            if k == "floor" or not vis[n]: continue
            if k == "spring": spr.append([WEB[n], *F.spr[n]]); continue
            if k == "crate" and F.crate is None: continue
            tk = 1.0 if k == "arrow" else float(np.clip(1 - r["tex"], 0, 1)) if not np.allclose(r["col"], m["col"], atol=1e-5) else 0.0
            objs.append([WEB.get(n, n), [float(x) for x in r["m"]], vis[n], [float(x) for x in r["col"]], tk, float(r["emis"]), int(r["clip"]), max(sm(float(np.linalg.norm(F.expl.get(n, (0, 0, 0)))), 1, 26), bare if k == "tool" else 0)])
            if r["clip"]: clip.append(WEB.get(n, n))
        for n in SPRN:
            if F.O[IDX[n]]["clip"] and vis[n]: clip.append(WEB[n])
        l3 = lambda q: [float(x) for x in c[q]]; d = float(np.linalg.norm(c["focus"] - c["eye"])); fl = IDX["floor"]
        return dict(W=F.W, H=F.H, n=s.n, F=float(F.force), sink=float(F.sink), objs=objs, spr=spr, world=[float(x) for x in F.world[:3].ravel()], free=free if tool else 0, cardw=max(F.cardw, bare if vis["card PCB"] else 0), clip=clip, plane=[float(x) for x in c["plane"]],
            cam=dict(eye=l3("eye"), right=l3("right"), up=l3("up"), fwd=l3("fwd"), fx=float(c["fx"]), cx=float(c["cx"]), cy=float(c["cy"]), dist=d), near=max(4.0, d - 700), far=d + (4000 if F.crate else 1200), centre=l3("focus"), floor=float(F.O[fl]["m"][11]) if F.O[fl]["visible"] else None, crate=F.crate, yaw=math.pi, ex=getattr(F, "ex", 1.0), matte=getattr(F, "matte", 1.0))
    def draw(s, F):
        if s.pg is None: s.start()
        t = time.time(); j = s.pg.evaluate("s=>film.draw(s)", s.state(F)); s.ms.append(time.time() - t)
        assert not s.er or all("GPU" in e or "GL Driver" in e for e in s.er), s.er[:3]
        return cv2.imdecode(np.frombuffer(base64.b64decode(j), np.uint8), cv2.IMREAD_COLOR)
SPRN = [m["name"] for m in META if m["kind"] == "spring"]; ENG = Engine()
