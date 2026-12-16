"""Check the "how it works" walkthrough for parts passing through each other.

Usage:  python3 explain_check.py [limiter] [N]

Takes the steps straight from template.html (node steps_json.js), moves every part exactly as the page's place() does,
and goes through each step's transition: from the previous step's pose, through the step's "seq" phases (each a partial
state, played one after the other), to the step's own pose.  At N samples per phase it intersects every pair of parts
that is on screen in either of the two steps (the page's opac() rules: hide, focus, ctx), using the model's solids
(plain shanks, SRAM_THREADS=0) and the real SRAM card from card3d/.  A pair clashes when it overlaps by more than
0.05 mm3 more than in the finished, seated pose (so designed contacts such as the mated connector do not count).
Prints one line per clash and "walkthrough clashes: N".
"""
import os, sys, json, math, subprocess, io, contextlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
VAR = "limiter" if "limiter" in sys.argv[1:] else "plain"
NS = next((int(a) for a in sys.argv[1:] if a.isdigit()), 16)
os.environ["SRAM_THREADS"] = "0"
if VAR == "limiter": os.environ["SRAM_VARIANT"] = "limiter"
sys.path.insert(0, ROOT)
with contextlib.redirect_stdout(io.StringIO()):
    import sram_tool as st
import trimesh, manifold3d as mf

STEPS = json.loads(subprocess.check_output(["node", os.path.join(HERE, "steps_json.js"), os.path.join(HERE, "template.html"), VAR]))
D, STEPS = STEPS["D"], STEPS["steps"]
L, DEEP, LT, LIMT = st.L, 2.5, 5.0, 3.2

# ---- parts as the page shows them: tool + env from PARTS (card boxes replaced by the real card)
parts = [p for p in st.PARTS if p["group"] != "card"] + st.card3d_parts()
def mesh_of(sol, tol=0.08):
    v, t = sol.tessellate(tol, 0.4)
    m = trimesh.Trimesh(np.array([[a.X, a.Y, a.Z] for a in v]), np.array(t), process=True)
    m.merge_vertices()
    return m
M = []
for p in parts:
    sol = p.get("web", p.get("chk", p["solid"]))
    tm = mesh_of(sol)
    try:
        man = mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))
        if man.status() != mf.Error.NoError or man.volume() <= 0: raise ValueError(man.status())
    except Exception as e:                     # not a closed mesh: use its convex pieces' hull as a stand-in, and say so
        man = mf.Manifold.hull_points(np.asarray(tm.vertices, np.float32)); print("  note: convex hull used for", p["name"], e)
    M.append(dict(name=p["name"], group=p["group"], motion=p.get("motion"), man=man, sp=({"len0": p["web_spec"][4]} if p.get("web_spec") else None)))

def is_(n, k): return n.startswith(k)
def visible(it, s):
    n = it["name"]
    if any(is_(n, k) or it["group"] == k for k in s["hide"]): return False
    if not s["focus"]: return True
    return any(is_(n, k) for k in s["focus"]) or any(is_(n, k) for k in s["ctx"])

def T(tx=0, ty=0, tz=0):
    m = np.eye(4); m[:3, 3] = (tx, ty, tz); return m
def rot_y_about(px, pz, a):
    c, s_ = math.cos(a), math.sin(a)
    R = np.array([[c, 0, s_, 0], [0, 1, 0, 0], [-s_, 0, c, 0], [0, 0, 0, 1]])
    return T(px, 0, pz) @ R @ T(-px, 0, -pz)
def rot_axis(ax, a):
    x, y, z = np.array(ax, float) / np.linalg.norm(ax); c, s_, C = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[c + x * x * C, x * y * C - z * s_, x * z * C + y * s_, 0], [y * x * C + z * s_, c + y * y * C, y * z * C - x * s_, 0],
                     [z * x * C - y * s_, z * y * C + x * s_, c + z * z * C, 0], [0, 0, 0, 1]])
def scale_about(px, py, pz, sx, sy, sz):
    S = np.diag([sx, sy, sz, 1.0]); return T(px, py, pz) @ S @ T(-px, -py, -pz)

def place(it, s):                            # same as place() in template.html
    n, g = it["name"], it["group"]; tx = tz = 0.0; X = s["toolX"] + DEEP * s["deep"]
    if g == "d2": tx = X
    if g == "card": tx = X * s["cardT"] + s["cardX"]; tz = L * s["cardLift"] - s["cardDrop"]
    mo = it["motion"] or {}
    if is_(n, "Latch slide") or is_(n, "Latch rod") or is_(n, "Latch pull knob"): tx -= LT * s["latch"]
    m = T(tx, s["cardY"] if g == "card" else 0.0, tz)
    R = math.pi / 180
    if g != "card" and mo.get("type") == "translate": m = m @ T(*[v * s["jaw"] for v in mo["vec"]])        # jaw lift (0, 0, 5), slider (-8, 0, 0)
    if mo.get("type") == "rotate":
        ax = mo.get("axis", [0, 1, 0]); ang = (mo.get("angle", 0) * s["jaw"] + mo.get("lim", 0) * s["lim"]) * R
        p = mo["point"]; m = m @ T(*p) @ rot_axis(ax, ang) @ T(-p[0], -p[1], -p[2])
    if mo.get("type") == "zspring":
        b = mo["bot"]; ln0 = it["sp"]["len0"]; m = m @ scale_about(b[0], b[1], b[2], 1, 1, (ln0 + mo["dz"] * s["jaw"]) / ln0)
    if mo.get("type") == "rspring":
        a = 0.0 if mo.get("bfix") else mo["angle"] * s["jaw"] * R; at = (mo["angle"] * s["jaw"] + mo.get("tlim", 0) * s["lim"]) * R
        px, py = mo["point"][0], mo["point"][1]
        def rot(x, y, an): return px + (x - px) * math.cos(an) - (y - py) * math.sin(an), py + (x - px) * math.sin(an) + (y - py) * math.cos(an)
        bx, by = rot(mo["bot"][0], mo["bot"][1], a); tx_, ty_ = rot(mo["top"][0], mo["top"][1], at)
        dx, dy = tx_ - bx, ty_ - by; ln = math.hypot(dx, dy); th = math.atan2(-dx, dy); RR = mo.get("r", 4.765)
        eb, et = RR * abs(math.sin(th - a)), RR * abs(math.sin(th - at)); ln0 = it["sp"]["len0"]
        m = m @ T(bx, by, 0) @ rot_axis([0, 0, 1], th) @ T(0, eb, 0) @ np.diag([1, (ln - eb - et) / ln0, 1, 1]) @ T(-mo["bot"][0], -mo["bot"][1], 0)
    if is_(n, "Latch spring"): m = m @ scale_about(st.LS_X0, 0, 0, (st.LS_INST - LT * s["latch"]) / st.LS_INST, 1, 1)
    return m

def moved(it, m): return it["man"].transform(m[:3, :])
def overlap(a, b):
    if not (a.bounding_box()[3] > b.bounding_box()[0] - 1e-9): pass
    ba, bb = a.bounding_box(), b.bounding_box()
    if any(ba[i + 3] < bb[i] or bb[i + 3] < ba[i] for i in range(3)): return 0.0
    return (a ^ b).volume()

# reference: the finished, seated pose
REF = dict(D)
refm = [moved(it, place(it, REF)) for it in M]
ref_ov = {}
def ref_overlap(i, j):
    if (i, j) not in ref_ov: ref_ov[(i, j)] = overlap(refm[i], refm[j])
    return ref_ov[(i, j)]

def states(i):
    """Poses along the transition into step i, as path() in template.html plays them: previous pose -> seq phases
    (cut:1 = jump, checked only at the pose it jumps to) -> step pose."""
    a = dict(D, **STEPS[i - 1]["st"]); b = dict(D, **STEPS[i]["st"])
    segs = []; cur = dict(a)
    for ph in STEPS[i]["seq"]:
        nxt = dict(cur, **{k: v for k, v in ph.items() if k in D}); segs.append((cur, nxt, bool(ph.get("cut")))); cur = nxt
    segs.append((cur, b, False))
    out = []
    for k0, k1, cut in segs:
        us = [1.0] if cut else np.linspace(0, 1, NS + 1)[1:]
        if not out and not cut: out.append((0, dict(k0)))
        for u in us:
            out.append((len(out), {k: k0[k] + (k1[k] - k0[k]) * u for k in D}))
    return segs, out

total = 0
for i in range(1, len(STEPS)):
    s0, s1 = STEPS[i - 1], STEPS[i]
    vis = [k for k, it in enumerate(M) if visible(it, s0) or visible(it, s1)]
    keys, poses = states(i)
    worst = {}
    for n_, s in poses:
        mm = {k: moved(M[k], place(M[k], s)) for k in vis}
        for a_ in range(len(vis)):
            for b_ in range(a_ + 1, len(vis)):
                ka, kb = vis[a_], vis[b_]
                if M[ka]["group"] == "env" and M[kb]["group"] == "env": continue
                v = overlap(mm[ka], mm[kb]) - ref_overlap(ka, kb)
                if v > 0.05:
                    key = (M[ka]["name"], M[kb]["name"])
                    if key not in worst or v > worst[key][0]: worst[key] = (v, n_ / len(poses))
    total += len(worst)
    print(f"step {i:2d} {s1['ti'][:55]:55s} moves {len(keys)}  clashes {len(worst)}")
    for (a_, b_), (v, u) in sorted(worst.items(), key=lambda x: -x[1][0]):
        print(f"      {v:9.2f} mm3 at {u:4.2f}  {a_}  <->  {b_}")
print("walkthrough clashes:", total)
