"""Path check of the assembly: moves every part along its assembly path and looks for parts passing through each other.
python3 asm_check.py [limiter]     prints every clash (step, parts, largest overlap in mm3, where on the path)."""
import sys, os, itertools
LIM = len(sys.argv) > 1 and sys.argv[1] == "limiter"
os.environ["SRAM_VARIANT"] = "limiter" if LIM else "plain"
os.environ.setdefault("SRAM_THREADS", "0")      # plain shanks (heads and shanks true size): the threaded solids make the boolean checks far slower
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE); os.chdir(ROOT)
import sram_tool as M
from build123d import Pos
os.chdir(HERE)
import asm_paths
SP = asm_paths.spec(LIM); P = SP["P"]; SOLO = SP["solo"]; LAST = SP["last"]
TOL = 0.05; N = int(os.environ.get("N", "30"))

def interp(K, u):
    if u <= K[0][0]: return tuple(K[0][1:])
    for a, b in zip(K, K[1:]):
        if u <= b[0]:
            f = (u - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            return tuple(a[i] + (b[i] - a[i]) * f for i in (1, 2, 3))
    return tuple(K[-1][1:])

items = []
for p in M.PARTS:
    if p["group"] != "d2": continue
    key = next(k for k in sorted(P, key=len, reverse=True) if p["name"].startswith(k))
    subs = [(p["name"], p["solid"], P[key])]
    if "split" in P[key]:
        sol = sorted(p["solid"].solids(), key=lambda s_: (round(s_.center().Z, 1), round(s_.center().X, 1)))
        assert len(sol) == len(P[key]["split"]), (p["name"], len(sol))
        subs = [(f'{p["name"]} #{i + 1}', s_, dict(P[key], K=P[key]["split"][i])) for i, s_ in enumerate(sol)]
    for nm, so, sp in subs:
        bb = so.bounding_box()
        items.append(dict(name=nm, solid=so, s=sp, lo=(bb.min.X, bb.min.Y, bb.min.Z), hi=(bb.max.X, bb.max.Y, bb.max.Z)))

def off(it, k, u):
    s = it["s"]; o = [0, 0, 0]
    a = interp(s["K"], 0 if k < s["st"] else (u if k == s["st"] else 1))
    b = interp(s["B"], 0 if k < s["bs"] else (u if k == s["bs"] else 1)) if "B" in s else (0, 0, 0)
    return tuple(round(a[i] + b[i], 4) for i in range(3))

base = {}
def vol(a, oa, b, ob):
    for i in range(3):
        if a["lo"][i] + oa[i] > b["hi"][i] + ob[i] - 1e-6 or b["lo"][i] + ob[i] > a["hi"][i] + oa[i] - 1e-6: return 0.0
    rel = tuple(round(oa[i] - ob[i], 4) for i in range(3)); key = (a["name"], b["name"], rel)
    if key not in base:
        base[key] = M.vol(Pos(*rel) * a["solid"], b["solid"])
    return base[key]

bad = {}
for k in range(1, LAST + 1):
    us = sorted(set([i / N for i in range(N + 1)] + [kf[0] for it in items for kf in it["s"]["K"] + it["s"].get("B", [])] + [kf[0] + d for it in items for kf in it["s"]["K"] + it["s"].get("B", []) for d in (-.004, .004) if 0 <= kf[0] + d <= 1]))
    vis = [it for it in items if (it["s"]["st"] in SOLO[k] if k in SOLO else k >= it["s"]["st"])]
    for u in us:
        offs = [off(it, k, u) for it in vis]
        for (a, oa), (b, ob) in itertools.combinations(zip(vis, offs), 2):
            if not (a["s"]["st"] == k or b["s"]["st"] == k or a["s"].get("bs") == k or b["s"].get("bs") == k): continue
            if a["name"].split(" #")[0] == b["name"].split(" #")[0]: continue
            v = vol(a, oa, b, ob)
            if v <= TOL: continue
            fin = vol(a, (0, 0, 0), b, (0, 0, 0))      # overlap of the finished model (press fits, threads)
            if v > fin + TOL:
                key = (k, a["name"], b["name"])
                if key not in bad or v > bad[key][0]: bad[key] = (v, u, fin)
                bad.setdefault((key, "n"), [0, 1, 0]); r = bad[(key, "n")]; r[0] += 1; r[1] = min(r[1], u); r[2] = max(r[2], u)
print("version", "B" if LIM else "A", "- clashes on the assembly paths:", sum(1 for x in bad if len(x) == 3))
for key in sorted(x for x in bad if len(x) == 3):
    v, u, fin = bad[key]; r = bad[(key, "n")]
    print(f"  step {key[0]:2d}: {key[1][:34]:34s} x {key[2][:34]:34s} max {v:8.2f} mm3 at u={u:.2f} (u {r[1]:.2f}..{r[2]:.2f}; finished {fin:.2f})")

# ---- the exploded overview ("All parts"): no two parts may overlap where they are laid out
import re, ast
src = open(os.path.join(HERE, "asm_build.py")).read(); EXP = ast.literal_eval(re.search(r"EXP = (\{.*?\n\})", src, re.S).group(1))
ex = [(it, EXP[next(k for k in sorted(EXP, key=len, reverse=True) if it["name"].startswith(k))]) for it in items]
hits = [(a["name"], b["name"], round(v, 2)) for (a, oa), (b, ob) in itertools.combinations(ex, 2) if a["name"].split(" #")[0] != b["name"].split(" #")[0]
        for v in [vol(a, tuple(oa), b, tuple(ob))] if v > TOL]
print("exploded overview: overlapping parts:", len(hits)); [print("  ", h) for h in hits]
