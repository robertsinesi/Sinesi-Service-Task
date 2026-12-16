"""Build the self-contained assembly page for one version of the tool.
python3 asm_build.py            -> assembly_A.html  (version A, no force limiter; reads ../out/viewer_data.json)
python3 asm_build.py limiter    -> assembly_B.html  (version B, force limiter;    reads ../out_limiter/viewer_data.json)"""
import json, sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "web"))
from pack import pack
import json, sys, numpy as np
LIM = len(sys.argv) > 1 and sys.argv[1] == "limiter"
D = json.load(open("../out_limiter/viewer_data.json" if LIM else "../out/viewer_data.json"))
import asm_paths
SP = asm_paths.spec(LIM); ASM = SP["P"]   # assembly order and paths: see asm_paths.py (checked by asm_check.py)
# exploded overview: own vectors so the parts spread out clearly
EXP = {
 "Frame +": (0, 0, 0), "Deep stop": (0, 0, 0), "M3 threaded inserts, rail": (26, 0, 0), "M4 threaded insert, stop": (0, 30, 0), "M4 nut in": (0, -40, 0),
 "Foot rail": (0, 70, -14), "Foot rail shoe": (0, 70, -14), "M3 washers, foot rail": (0, 52, -14), "M3 button-head": (0, 90, -14),
 "Back jaw": (40, 0, -40), "Anvil pad": (40, 0, -24), "M4 flat-head": (0, 0, -70), "M4 nuts": (0, 0, 38),
 "Travel stop": (0, 40, 0),
 "Linear rail": (48, 0, 0), "Rail carriage": (70, 0, 0), "M3 x 8": (36, 0, 0),
 "Front jaw": (120, 0, 62), "Far hook": (138, 0, 62), "Push pads": (120, 0, 46), "Latch guide": (120, 0, 14), "Latch slide": (120, 0, 30), "Latch spring": (120, 0, 30),
 "Carriage block": (112, 0, 96), "M4 threaded inserts, jaw": (112, 0, 82), "Jaw screws": (120, 0, -18), "M3 x 18": (170, 0, 96),
 "Slider": (0, 40, 0), "Drive pin (": (0, 80, 0), "Drive pin bearing": (0, 58, 0), "Drive pin washer": (0, 50, 0), "Slider pin": (0, 0, 50),
 "Limiter spring": (-60, 0, -205), "Spring seat": (-60, 0, -232), "Limiter preload": (-60, 0, -262), "M3 threaded insert, limiter": (-60, 0, -285), "Stop washer": (-60, 0, -40), "Moving grip": (-60, 0, -125), "Grip guide": (-60, -70, -60), "Lever (": (-60, 0, -60),
 "Return spring,": (-60, 0, -30),
 "Lever +": (-60, 0, -60), "Lever pivot": (0, 0, 50), "Latch rod": (-20, -45, -12), "Latch pull knob": (-20, -45, -12),
}
import importlib.util
_s = importlib.util.spec_from_file_location("bomdesc", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "bom_page.py")); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
BOM = _m.page_bom(LIM)
BOM = [b for b in BOM if b[5] in ("", "B" if LIM else "A")]
def split(p):
    """the separate solids of a part as (vertices, triangles), sorted by z then x of their centre"""
    V = np.array(p["v"]).reshape(-1, 3); T = np.array(p["t"]).reshape(-1, 3)
    key = {}; w = np.array([key.setdefault(tuple(np.round(v, 2)), len(key)) for v in V]); par = list(range(len(key)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for t in T:
        r = [find(w[i]) for i in t]; par[r[1]] = r[0]; par[r[2]] = r[0]
    comp = np.array([find(w[t[0]]) for t in T]); out = []
    # a threaded screw's mesh comes in pieces (head, shank, thread) that touch but share no vertex: pieces whose boxes meet are one solid
    cs = sorted(set(comp)); bb = {c: (V[T[comp == c].flatten()].min(0), V[T[comp == c].flatten()].max(0)) for c in cs}
    for i, c in enumerate(cs):
        for d in cs[i + 1:]:
            (l1, h1), (l2, h2) = bb[c], bb[d]
            if np.all(l1 <= h2 + 0.05) and np.all(l2 <= h1 + 0.05):
                r1, r2 = find(c), find(d)
                if r1 != r2: par[r2] = r1
    comp = np.array([find(c) for c in comp])
    for c in sorted(set(comp)):
        tt = T[comp == c]; idx = sorted(set(tt.flatten())); m = {j: i for i, j in enumerate(idx)}
        out.append((V[idx], np.vectorize(m.get)(tt)))
    return sorted(out, key=lambda o: (round(float((o[0][:, 2].min() + o[0][:, 2].max()) / 2), 1), round(float((o[0][:, 0].min() + o[0][:, 0].max()) / 2), 1)))
parts = []
for p in D["parts"]:
    if p["group"] != "d2": continue
    key = next((k for k in sorted(ASM, key=len, reverse=True) if p["name"].startswith(k)), None)
    assert key, p["name"]
    a = ASM[key]; ek = next(k for k in sorted(EXP, key=len, reverse=True) if p["name"].startswith(k))
    subs = [(np.array(p["v"]).reshape(-1, 3), np.array(p["t"]).reshape(-1, 3), a["K"])] if "split" not in a else [(v, t, k) for (v, t), k in zip(split(p), a["split"])]
    assert "split" not in a or len(split(p)) == len(a["split"]), (p["name"], len(split(p)))
    for V, T, K in subs:
        c = ((V.min(0) + V.max(0)) / 2).round(2).tolist()
        q = dict(name=p["name"], color=p["color"], motion=p["motion"], v=V.round(3).flatten().tolist(), t=T.flatten().tolist(), st=a["st"], K=K,
                 B=a.get("B"), bs=a.get("bs", 0), bl=bool(a.get("bl")), X=list(EXP[ek]), c=c)
        if "sp" in p: assert len(subs) == 1; q["sp"], q["u"] = p["sp"], p["u"]          # a real coil: the page compresses it along its axis
        if p.get("fast"): q["fast"] = 1
        parts.append(pack(q))
col = lambda pre: next(p["color"] for p in parts if p["name"].startswith(pre))
n = lambda k: sum(b[3] for b in BOM if b[0] == k)
screws = sum(b[3] for b in BOM if "screw" in b[1]); nuts = sum(b[3] for b in BOM if "nut" in b[1]); ins = sum(b[3] for b in BOM if "insert" in b[1]); wsh = sum(b[3] for b in BOM if "washer" in b[1])
counts = [f"{n('print')} printed parts", f"{n('esd')} printed ESD-safe parts", f"{n('bar')} metal parts", f"{n('buy')} bought parts", f"{screws} screws", f"{nuts} nuts", f"{wsh} washer" + ("s" if wsh != 1 else ""), f"{ins} threaded inserts"]
scene = dict(variant="limiter" if LIM else "plain", counts=counts, dur={str(k): v for k, v in SP["dur"].items()}, parts=parts, bom=[dict(k=k, n=nm, d=d, q=q, c=col(pre)) for k, nm, d, q, pre, v in BOM])
t = open("asm_template.html").read(); three = open("../figs/three.min.js").read()
out = t.replace("/*THREE*/", three).replace("/*MOTION*/", open("../web/motion.js").read()).replace("/*SCENE*/", json.dumps(scene, separators=(",", ":")))
name = "assembly_B.html" if LIM else "assembly_A.html"
open(name, "w").write(out); print(name, len(parts), "parts;", len(out), "bytes;", counts)
