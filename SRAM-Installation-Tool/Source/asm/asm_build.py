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
 "Frame +": (0, 0, 0), "Deep stop": (0, 0, 0), "M3 threaded inserts, rail": (26, 0, 0), "M4 threaded insert, stop": (0, 0, -22), "M4 nut in": (0, -40, 0),
 "Foot rail": (0, 70, -14), "M3 washers, foot rail": (0, 52, -14), "M3 button-head": (0, 90, -14), "Back jaw": (40, 0, -40), "Anvil pad": (40, 0, -24), "M4 flat-head": (0, 0, -70), "M4 nuts": (0, 0, 38),
 "Travel stop": (0, 0, 60),
 "Linear rail": (48, 0, 0), "Rail carriage": (70, 0, 0), "M3 x 8": (36, 0, 0),
 "Front jaw": (120, 0, 62), "Far hook": (138, 0, 62), "Push pads": (120, 0, 46), "Latch guide": (120, 0, 14), "Latch slide": (120, 0, 30), "Latch spring": (120, 0, 30),
 "Carriage block": (112, 0, 96), "M4 threaded inserts, jaw": (112, 0, 82), "Jaw screws": (120, 0, -18), "M3 x 10": (175, 0, 96), "M3 x 30": (190, 0, 96),
 "Limiter spring": (-60, 0, -205), "Spring seat": (-60, 0, -232), "Limiter preload": (-60, 0, -262), "M3 threaded insert, limiter": (-60, 0, -285), "Stop washer": (-60, 0, -40), "Moving grip": (-60, 0, -125), "Grip guide": (-60, -70, -60), "Lever (": (-60, 0, -60),
 "Return spring,": (0, 0, 62), "Return spring cap": (0, 0, 104), "Return spring cross": (0, -52, 64),
 "Lever +": (-60, 0, -60), "Lever pivot": (0, -50, 0), "Link pin": (112, -50, 96), "Latch rod": (-20, -45, -12), "Latch pull knob": (-20, -45, -12),
}
BOM = [  # kind, name, description, quantity, part-name prefix for the colour, which versions ("" = both)
 ("print", "Frame with fixed grip", "One piece: base, tower, grip with the thumb loop, deep stop; channel under the grip for the lever; hole for the return spring", 1, "Frame +", ""),
 ("print", "Lever with moving grip", "With the finger loop and the pocket for the return spring", 1, "Lever +", "A"),
 ("print", "Lever", "With the bar that runs back inside the moving grip (hole for the guide pin, upper seat of the limiter spring) and the pocket for the return spring behind the tower", 1, "Lever (", "B"),
 ("print", "Moving grip with finger loop", "The part the fingers squeeze: hangs on the lever's pivot pin by two hinge plates; the guide pin in its slot stops it at rest and at the full give; the limiter spring, its washer and the preload set screw stand in the back wall of the finger loop", 1, "Moving grip", "B"),
 ("print", "Carriage block", "Joins jaw, carriage and lever", 1, "Carriage block", ""),
 ("print", "Latch slide", "Tongue under the card, tooth that stops the tool at the board edge (sets where the card lines up), ear for the rod", 1, "Latch slide", ""),
 ("print", "Latch guide", "One piece, glued under the front jaw", 1, "Latch guide", ""),
 ("esd", "Push pads", "One piece, glued under the front jaw", 1, "Push pads", ""),
 ("esd", "Anvil pads", "Glued onto the back jaw", 2, "Anvil pad", ""),
 ("bar", "Back jaw", "3/16 × 1 in bar, 156.5 mm, 3 countersunk holes, 2 tapped M3 holes", 1, "Back jaw", ""),
 ("bar", "Front jaw", "3/16 × 1 in bar, 130.5 mm, 3 countersunk holes; nothing milled", 1, "Front jaw", ""),
 ("bar", "Foot rail", "1/16 in (1.59 mm) 4130 steel sheet (normalized), cut and filed, one partial bend, 2 holes; cold-blued or oiled", 1, "Foot rail", ""),
 ("bar", "Far hook", "Machined (CNC or wire EDM) 304 stainless, silver-brazed to the tip of the front jaw", 1, "Far hook", ""),
 ("buy", "Linear rail MGN9", "Unbranded MGN9 rail, bought 200 mm long with its MGN9H block; cut to 50 mm with an abrasive cut-off wheel, the block kept on the rail while cutting", 1, "Linear rail", ""),
 ("buy", "Carriage MGN9H", "Comes on the rail and stays on it (the balls fall out if it slides off)", 1, "Rail carriage", ""),
 ("buy", "Latch rod", "2 mm 304 stainless rod, 71 mm: 6 mm epoxied into the knob, 6 mm into the latch slide's ear", 1, "Latch rod", ""),
 ("print", "Latch pull knob", "Printed; 2.1 mm x 6 mm blind hole for the rod, edges rounded 1 mm", 1, "Latch pull knob", ""),
 ("buy", "Latch spring", "Acxess Spring PC015-125-18000-MW (music wire): 3.18 mm outside diameter, 0.38 mm wire, 25.4 mm free, 0.6 N/mm; 21.9 mm long (2.1 N) with the latch closed, on the guide's 1.6 mm printed pin", 1, "Latch spring", ""),
 ("buy", "Return spring", "Acxess Spring PC030-375-8500-SST (302 stainless): 9.53 mm outside diameter, 0.76 mm wire, 36.6 mm free, 0.66 N/mm; opens the grips by itself (" + ("1.8 N at the hand when open; lower end in the lever behind the tower" if LIM else "3 N at the hand when open; lower end in the moving grip") + "), upper end against the cap", 1, "Return spring,", ""),
 ("print", "Return spring cap", "Plug in the fixed grip with the guide pin for the return spring; held by the cross pin", 1, "Return spring cap", ""),
 ("buy", "Cross pin", "ISO 8734 dowel pin 4 × 20 mm, pressed into the fixed grip on both sides, through the cap", 1, "Return spring cross", ""),
 ("buy", "Limiter spring", "Acxess Spring PC038-360-9000-MW (music wire): 9.14 mm outside diameter, 0.97 mm wire, 35.05 mm free, 2.24 N/mm: 20.5 N at 25.9 mm (72 N on the card); the preload is set with the set screw under it", 1, "Limiter spring", "B"),
 ("buy", "Guide pin", "ISO 8734 dowel pin 4 × 24 mm, pressed into the lever bar, in the slot of the moving grip", 1, "Grip guide", "B"),
 ("buy", "Pivot pin", "ISO 8734 dowel pin 5 × 24 mm, pressed into the two frame ears, turns in the lever", 1, "Lever pivot", "A"),
 ("buy", "Pivot pin", "ISO 8734 dowel pin 5 × 32 mm, pressed into the two frame ears, turns in the lever and the grip's hinge plates", 1, "Lever pivot", "B"),
 ("buy", "Link pin", "ISO 8734 dowel pin 4 × 20 mm, pressed into the two ears of the carriage block, slides in the lever slot", 1, "Link pin", ""),
 ("hw", "M4 × 30 flat-head screw", "Clamp screw into the nut in the tower", 1, "M4 flat-head", ""),
 ("hw", "M4 × 18 flat-head screw", "Clamp screws through back jaw and frame", 2, "M4 flat-head", ""),
 ("hw", "M4 × 16 set screw (ISO 4026, flat point)", "Grip stop, adjustable: the tool's only hard stop on the squeeze", 1, "Travel stop", "A"),
 ("hw", "M3 washer (3.2 × 7 × 0.5)", "Glued flush into the top of the moving grip, where the grip-stop screw lands", 1, "Stop washer", "A"),
 ("hw", "M3 × 16 set screw (ISO 4026, flat point)", "Limiter preload, under the spring; 1.5 mm hex key from below", 1, "Limiter preload", "B"),
 ("print", "Spring seat", "Printed solid disc 9.2 × 2 mm: seat of the limiter spring, loose on the set screw's tip", 1, "Spring seat", "B"),
 ("hw", "M4 × 12 flat-head screw", "Front jaw to carriage block", 3, "Jaw screws", ""),
 ("hw", "M4 nut", "Two on the clamp screws, one in the tower slot (ISO 4032)", 3, "M4 nuts", ""),
  ("hw", "M4 × 8.1 threaded insert (heat-set)", "Three in the carriage block", 3, "M4 threaded inserts, jaw", ""),
 ("hw", "M4 × 8.1 threaded insert (heat-set)", "One in the underside of the fixed grip, for the grip stop set screw", 1, "M4 threaded insert, stop", "A"),
 ("hw", "M3 × 8 cap screw", "Rail to tower", 2, "M3 x 8", ""),
 ("hw", "M3 × 8 button-head screw", "Foot rail: through the tab and a washer into the tapped edge of the back jaw", 2, "M3 button-head", ""),
 ("hw", "M3 washer (3.2 × 7 × 0.5)", "Spacer between the foot rail's tab and the back jaw's edge", 2, "M3 washers, foot rail", ""),
 ("hw", "M3 × 30 cap screw", "Carriage block to carriage, through the whole block", 4, "M3 x 30", ""),
 ("hw", "M3 × 5.7 threaded insert (heat-set)", "Two in the front of the tower", 2, "M3 threaded inserts, rail", ""),
 ("hw", "M3 × 5.7 threaded insert (heat-set)", "One in the underside of the finger loop's back wall, 2 mm up its access hole, for the preload set screw", 1, "M3 threaded insert, limiter", "B"),
]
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
counts = [f"{n('print')} printed parts", "2 printed pads (ESD-safe)", f"{n('bar')} stainless parts", f"{n('buy')} bought parts", f"{screws} screws", f"{nuts} nuts", f"{wsh} washer", f"{ins} threaded inserts"]
scene = dict(variant="limiter" if LIM else "plain", counts=counts, dur={str(k): v for k, v in SP["dur"].items()}, parts=parts, bom=[dict(k=k, n=nm, d=d, q=q, c=col(pre)) for k, nm, d, q, pre, v in BOM])
t = open("asm_template.html").read(); three = open("../figs/three.min.js").read()
out = t.replace("/*THREE*/", three).replace("/*MOTION*/", open("../web/motion.js").read()).replace("/*SCENE*/", json.dumps(scene, separators=(",", ":")))
name = "assembly_B.html" if LIM else "assembly_A.html"
open(name, "w").write(out); print(name, len(parts), "parts;", len(out), "bytes;", counts)
