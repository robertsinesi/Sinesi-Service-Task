"""the models as ordinary .glb files (metres, y up) for Blender, PowerPoint, 3D Viewer and other programs; the tool carries two animations"""
import json, math, numpy as np, contextlib, io, sys
with contextlib.redirect_stdout(io.StringIO()): import build as B
VER = B.VER; O = "/home/claude/show/dist/"; META = json.load(open("/home/claude/show/src/meta.json" if VER == "D" else "/home/claude/show/src/metaC.json")); K = META["K"]; import re
ex = open("/home/claude/show/src/content.js").read(); s = ex[ex.index("export const EXPL={") + len("export const EXPL="):]; s = s[:s.index("};") + 1].replace("M3 x 12 button head and washer", "M3 x 10 button head and washer" if VER == "C" else "M3 x 12 button head and washer").replace("screws M3 x 12", "screws M3 x 8" if VER == "C" else "screws M3 x 12").replace("[LEVER]", '"Lever with twist hub"').replace("[BODY]", '"Body with fixed grip"').replace("card:", '"card":'); s = re.sub(r"(?<=[\[,])(-?)\.(\d)", r"\g<1>0.\2", s); EX = json.loads(s)
phi = lambda b: (lambda l: l / (K["HUB"][0] - K["XR"] + (K["RTM"] if l > 0 else 0)))((b - K["SEAT"]) / 360 * K["LEAD"])
def ry(a): return np.array([0, math.sin(a / 2), 0, math.cos(a / 2)])
def rz(a): return np.array([0, 0, math.sin(a / 2), math.cos(a / 2)])
def rot(q, v): u, w = q[:3], q[3]; v = np.asarray(v, float); return v + 2 * np.cross(u, np.cross(u, v) + w * v)
def about(q, p): return np.asarray(p, float) - rot(q, p), q
def front(b): return about(ry(-phi(b)), (K["XR"], 0, K["ZPIV"]))
def lever(b): return about(rz(-math.radians(b - K["SEAT"])), (*K["HUB"], 0))
def lev(u, v, b): b = math.radians(b); return K["HUB"][0] - u * math.cos(b) + v * math.sin(b), K["HUB"][1] + u * math.sin(b) + v * math.cos(b)
def ends(n, b):
    f = lambda p: (lambda t, q: t + rot(q, p))(*front(b))
    if n.startswith("Hinge"): y = K["YH"][int(n[-1]) - 1]; return np.array([K["XR"], y, K["ZB1"]]), np.array([K["XR"], y, K["ZF0"]])
    if n == "Return spring": e = lev(K["RSU"], K["RSV"], b); return np.array([*K["RSB"], K["RSZ"]]), np.array([*e, K["RSZ"]])
    if n == "Lift spring": x, y = K["LSP"]; return np.array([x, y, K["ZB1"] + 1.6]), np.array([x, y, f((x, y, K["ZF0"]))[2]])
    return f((-18.5, K["SPY"], K["SPZ"])), f((3.4, K["SPY"], K["SPZ"]))
KD = {"Hinge spring 1": "limiter", "Hinge spring 2": "limiter", "Return spring": "return", "Lift spring": "return", "Latch spring": "latch"}
def coil(k, L):
    s = K["SP"][k]; r = (s["od"] - s["wire"]) / 2; w = s["wire"]; na = s["n"] - 2; pi = (L - 3 * w) / na; P = []
    for i in range(round(s["n"] * 24) + 1): t = i / 24; z = w / 2 + w * t if t <= 1 else L - w / 2 - w * (s["n"] - t) if t >= s["n"] - 1 else 1.5 * w + pi * (t - 1); a = 2 * math.pi * t; P.append((r * math.cos(a), r * math.sin(a), z))
    from cables import tube; v, n, u, f = tube(np.array(P), w / 2, 10); return v, n, f
def trs(n, b, L0):
    p, q = ends(n, b); d = q - p; L = min(np.linalg.norm(d), K["SP"][KD[n]]["free"]); d /= np.linalg.norm(d); c = np.cross([0, 0, 1], d); w = 1 + d[2]; r = np.array([*c, w]); r /= np.linalg.norm(r); return p, r, np.array([1, 1, L / L0])
ez = lambda t, a, b: (lambda x: x ** 3 * (x * (6 * x - 15) + 10))(min(1, max(0, (t - a) / (b - a))))
OPEN = K["OPEN"]; L0 = {n: min(float(np.linalg.norm(np.subtract(*ends(n, OPEN)))), K["SP"][KD[n]]["free"]) for n in KD}
def tool(fn, card):
    P = B.J["parts"]; keep = [p for p in P if p["group"] != "mb" and (card or p["group"] != "card")]; B.J["parts"] = keep
    G = B.GLB(); W = G.write; G.write = lambda f: None; g0 = B.GLB; B.GLB = lambda: G; B.tool_glb(fn, 0, False, springs=[(n, *coil(KD[n], L0[n])) for n in KD], mb=False); B.GLB = g0; B.J["parts"] = P; N = G.j["nodes"]; root = 0; N[root]["name"] = "SRAM card tool, version " + VER; G.j["asset"]["copyright"] = "KLM SRAM service task, University of Hawaii"
    ts = np.linspace(0, 6, 73); bs = [OPEN + (K["SHUT"] - OPEN) * (ez(t, .5, 2.6) - ez(t, 3.6, 5.6)) for t in ts]; te = np.linspace(0, 6, 73); sq, xp = dict(name="Squeeze", channels=[], samplers=[]), dict(name="Take apart", channels=[], samplers=[]); ti, tj = G.acc(ts.astype("f4")[:, None], "SCALAR", mm=True), G.acc(te.astype("f4")[:, None], "SCALAR", mm=True)
    def ch(A, tin, node, path, a): a = np.asarray(a, "f4"); A["samplers"].append(dict(input=tin, output=G.acc(a, {"translation": "VEC3", "scale": "VEC3", "rotation": "VEC4"}[path]), interpolation="LINEAR")); A["channels"].append(dict(sampler=len(A["samplers"]) - 1, target=dict(node=node, path=path)))
    for i, n in enumerate(N):
        g = n.get("extras", {}).get("g"); nm = n["name"]
        if g is None: continue
        f = (lambda b: trs(nm, b, L0[nm])) if g == "spring" else (lambda b: (*front(b), np.ones(3))) if g in ("front", "latch", "card") else (lambda b: (*lever(b), np.ones(3))) if g == "lever" else (lambda b: (np.zeros(3), np.array([0, 0, 0, 1.0]), np.ones(3)))
        if g == "card":
            t, q = front(OPEN); k = np.array([K["XK"], 0, K["S"] + K["T"]]); t2, q2 = about(ry(K["KAPPA"]), k); mulq = lambda a, b: np.array([*(a[3] * b[:3] + b[3] * a[:3] + np.cross(a[:3], b[:3])), a[3] * b[3] - a[:3] @ b[:3]]); f = lambda b: (lambda T, Q: (T + rot(Q, t2), mulq(Q, q2), np.ones(3)))(*front(b))
        t, q, s = f(OPEN); n["translation"], n["rotation"], n["scale"] = [float(x) for x in t], [float(x) for x in q], [float(x) for x in s]
        if g != "back":
            R = [f(b) for b in bs]; ch(sq, ti, i, "translation", [r[0] for r in R]); ch(sq, ti, i, "rotation", [r[1] for r in R])
            if g == "spring": ch(sq, ti, i, "scale", [r[2] for r in R])
        e = EX.get("card" if g == "card" else nm.replace("Hinge", "Limiter"), [0, 0, 0])
        if any(e[:3]): d = e[3] if len(e) > 3 else 0; ch(xp, tj, i, "translation", [t + np.array(e[:3]) * ez(ez(x, .4, 2.8) - ez(x, 3.6, 5.8), d, d + .62 if d else .85) for x in te])
    G.j["animations"] = [sq, xp]; W(fn); return G
if __name__ == "__main__":
    tool(O + f"tool_{VER}.glb", False); tool(O + f"tool_{VER}_with_card.glb", True); VER == "D" and B.crate_glb(O + "crate.glb", 0)
    P = B.J["parts"]; B.J["parts"] = [p for p in P if p["group"] == "card"]; B.tool_glb(O + "sram_card.glb", 0, False); B.J["parts"] = P
