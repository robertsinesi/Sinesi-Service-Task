"""the detailed, textured geometry for the film renderer -> meshes.npz, meta.json, mats.npy, tex.bin"""
import sys, json, contextlib, io, numpy as np, cv2, os
sys.path.insert(0, "/home/claude/show")
with contextlib.redirect_stdout(io.StringIO()): import build as B
C, T = B.C, B.T
def lin(h): return B.s2l(h)[:3]
V, N, U, F, O, VO, TM, META = [], [], [], [], [], [], [], []; nv = 0; MI = {}; ML = []; TX = {}; TL = []
def tex(fn):
    if fn is None: return -1
    if fn not in TX: TX[fn] = len(TL); p = B.TX + fn; a = cv2.imread(p + (".png" if os.path.exists(p + ".png") else ".jpg"))[..., ::-1]; h, w = a.shape[:2]; k = lambda x: 2 ** round(np.log2(x)); a = cv2.resize(a, (k(w), k(h)), interpolation=cv2.INTER_AREA if k(w) <= w else cv2.INTER_LINEAR); TL.append(np.ascontiguousarray(a))
    return TX[fn]
def mat(n):
    if n not in MI: c, me, ro, tc, tr, tn, ns, ex = B.M[n]; MI[n] = len(ML); ML.append((lin(c), me, ro, tex(tc), tex(tr), tex(tn), ns))
    return MI[n]
def obj(name, prims, col, metal, rough, **kw):
    """prims: (material, v, n, uv, faces)"""
    global nv; i = len(META); v0 = nv; k = 0; nf = 0
    for m, v, n, u, f in prims: v, n, u, f = B.compact(np.asarray(v), np.asarray(n), np.asarray(u), np.asarray(f)); V.append(v.astype("f4")); N.append(n.astype("f4")); U.append(u.astype("f4")); F.append(f.astype("i4") + nv); TM.append(np.full(len(f), mat(m), "i4")); O.append(np.full(len(f), i, "i4")); VO.append(np.full(len(v), i, "i4")); nv += len(v); nf += len(f)
    META.append(dict(name=name, v0=v0, nv=nv - v0, nf=nf, col=col, metal=metal, rough=rough, **kw))
G = {"mb": "mb"}
for p in B.J["parts"]:
    g = p["group"]
    if g in ("mb",): continue
    pr = [q for r in p["prims"] for q in B.split_prim(p, r) if len(q[4])]; m0 = B.M[pr[0][0]]; obj(p["name"], pr, lin(m0[0]), int(m0[1]), .4, kind="card" if g == "card" else "tool", g=g)
bd = {p["name"]: p for p in B.J["parts"]}
def pr_of(n): p = bd[n]; return [q for r in p["prims"] for q in B.split_prim(p, r) if len(q[4])]
navy = lin("#14264e")
obj("mb board", pr_of("Motherboard"), navy, 0, .35, kind="mb"); obj("mb plug", pr_of("Motherboard plug"), lin("#ddd6c2"), 0, .5, kind="mb")
obj("next board", [(m, v + np.array([0, 0, T.GAP + T.T], "f4"), n, u, f) for m, v, n, u, f in pr_of("Motherboard")], navy, 0, .35, kind="nb")
def boxes(L):
    s = C.Node("tmp", "tmp"); [s.box(*a, **k) for a, k in L]; r = [q for q in s.prims()]; C.NODES.remove(s); return [(B.REN.get(m, m), v, n, u, f) for m, v, n, u, f in r]
obj("mb scrod", boxes([(((-6, 17.05, .5), (92, 18.65, 12), "fr4 blue"), dict(c=.15, face={"-y": ("scrod_a", (0, 1), (2, 1)), "+y": ("scrod_b", (0, 1), (2, 1))}))]), navy, 0, .4, kind="mb")
obj("mb rhic", boxes([(((-40, -45, -1.6), (6, -13.95, 0), "fr4 blue"), dict(c=.2, face={"+z": ("rhic", (0, 1), (1, 1)), "-z": ("rhic", (0, 1), (1, 1))})), (((-20, -45, -7), (6, -13.95, 8.5), "black plastic"), dict(c=.5))]), lin("#3a3f47"), 0, .6, kind="mb")
i = len(META); v = np.array([(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)], "f4"); V.append(v); N.append(np.tile(np.array([0, 0, 1], "f4"), (4, 1))); U.append(np.zeros((4, 2), "f4")); F.append(np.array([(0, 1, 2), (0, 2, 3)], "i4") + nv); TM.append(np.full(2, -1, "i4")); O.append(np.full(2, i, "i4")); VO.append(np.full(4, i, "i4")); META.append(dict(name="floor", v0=nv, nv=4, nf=2, col=lin("#eceff3"), metal=0, rough=.9, kind="floor")); nv += 4
for q in C.NODES:
    P = [(B.REN.get(m, m), v, n, u, f) for m, v, n, u, f in q.prims()]; m0 = B.M[P[0][0]]; kw = dict(kind="crate", cg=q.group, node=q.name, op=.3 if q.name in ("Top cover", "Side wall left", "Side wall right") else 1)
    if q.kw.get("proto"):
        for s, no, d in C.INST: obj(f"{q.name} {no}", [((f"num{no}" if m.startswith("num") else m), v + np.array(d, "f4"), n, u, f) for m, v, n, u, f in P], lin(m0[0]), int(m0[1]), .45, **kw)
    else: obj(q.name, P, lin(m0[0]), int(m0[1]), .45, **kw)
np.savez("meshes.npz", v=np.concatenate(V), n=np.concatenate(N), uv=np.concatenate(U), f=np.concatenate(F), o=np.concatenate(O), vo=np.concatenate(VO), tm=np.concatenate(TM)); json.dump(META, open("meta.json", "w"), default=float)
D = np.dtype([("col", "f4", 3), ("metal", "f4"), ("rough", "f4"), ("tc", "i4"), ("tr", "i4"), ("tn", "i4"), ("ns", "f4")]); np.save("mats.npy", np.array([(m[0], m[1], m[2], m[3], m[4], m[5], m[6]) for m in ML], D))
off, blob, idx = 0, [], []
for a in TL:                       # mip chains, one after the other
    while True:
        h, w = a.shape[:2]; idx.append((off, w, h, 0)); blob.append(a.tobytes()); off += a.nbytes
        if h == 1 and w == 1: break
        a = cv2.resize(a, (max(1, w // 2), max(1, h // 2)), interpolation=cv2.INTER_AREA).reshape(max(1, h // 2), max(1, w // 2), 3)
    idx.append((-1, 0, 0, 0))
open("tex.bin", "wb").write(b"".join(blob)); np.save("texidx.npy", np.array(idx, "i4")); print(len(META), "objects", nv, "vertices", sum(map(len, F)), "triangles", len(ML), "materials", len(TL), "pictures", off / 1e6, "MB")
