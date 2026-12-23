"""geometry + textures -> glb files: one set for the page (compact) and one set to reuse anywhere"""
import json, sys, numpy as np, os, math
from glb import GLB
import crate_geo as C
VER = os.environ.get("VER", "D"); O = "/home/claude/show/"; BD = O + "build" + ("" if VER == "D" else VER) + "/"; TX = O + "tex/"; J = json.load(open(BD + "geo_tool.json")); B = open(BD + "geo_tool.bin", "rb").read(); TI = json.load(open(TX + "tiles.json"))
A = lambda q, t, k: np.frombuffer(B, t, q[1], q[0]).reshape(-1, k)
s2l = lambda h: [round(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4, 4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))] + [1.0]
# name: (base colour, metal, rough, colour map, orm map, normal map, normal strength, extra)
CC = lambda f, r: {"KHR_materials_clearcoat": dict(clearcoatFactor=f, clearcoatRoughnessFactor=r)}
IOR = lambda n: {"KHR_materials_ior": dict(ior=n)}
AN = lambda a, r=0: {"KHR_materials_anisotropy": dict(anisotropyStrength=a, anisotropyRotation=r)}
M = {"steel": ("#ffffff", 1, 1, "steel_c", "steel_r", "steel_n", 1, AN(.45)), "sheet": ("#ffffff", 1, 1, "sheet_c", "sheet_r", "sheet_n", 1, {}), "aluminium": ("#dcdee2", 1, .3, None, None, None, 1, {}), "zinc": ("#c3c6cc", 1, .36, None, None, None, 1, {}), "stainless": ("#d3d4d6", 1, .24, None, None, None, 1, {}), "stainless thread": ("#d3d4d6", 1, .3, "thread_c", None, "thread_n", 1, {}), "brass": ("#d9b25f", 1, .3, None, None, None, 1, {}),
     "springs": ("#c9ccd2", 1, .26, None, None, None, 1, {}), "spring steel blue": ("#7f9fc4", 1, .3, None, None, None, 1, {})}
for n, c in (("orange", "#ea6c12"), ("yellow", "#f5ae12"), ("red orange", "#cf3f17"), ("red", "#bf1719")):
    M[f"petg {n} side"] = (c, 0, 1, "layers_c", "layers_r", "layers_n", 1, IOR(1.57)); M[f"petg {n} face"] = (c, 0, 1, "raster_c", "raster_r", "raster_n", .8, IOR(1.57))
M["petg black side"] = ("#25272b", 0, 1.0, "layers_c", "layers_r", "layers_n", 1, {}); M["petg black face"] = ("#25272b", 0, 1.0, "raster_c", "raster_r", "raster_n", .8, {})
PB = lambda n: ("#ffffff", 1, 1, n + "_c", n + "_r", n + "_n", 1, {})
M |= {"card top": PB("card_top"), "card bottom": PB("card_bottom"), "motherboard": PB("mb_close"), "fr4": ("#8d7a4e", 0, .6, None, None, None, 1, {}), "fr4 blue": ("#75704e", 0, .6, None, None, None, 1, {}), "ic": ("#2a2b2e", 0, .55, None, None, None, 1, {}), "tin": ("#c9ccd0", 1, .32, None, None, None, 1, {}), "gold": ("#e3b765", 1, .28, None, None, None, 1, {}), "connector": ("#ddd6c2", 0, .5, None, None, None, 1, {}), "white plastic": ("#ebebe6", 0, .42, None, None, None, 1, {}), "resistor": ("#1c1c1f", 0, .35, None, None, None, 1, {}), "ceramic": ("#8d7355", 0, .5, None, None, None, 1, {}), "led": ("#efe9c4", 0, .3, None, None, None, 1, {}),
      "ic u1": ("#ffffff", 0, .6, "ic_u1_c", None, None, 1, {}), "ic u2": ("#ffffff", 0, .55, "ic_u2_c", None, None, 1, {}), "ic u3": ("#ffffff", 0, .55, "ic_u3_c", None, None, 1, {})}
for n in ("mb", "dc", "scrod_a", "scrod_b", "rhic", "backplane", "rtm_f", "rtm_b", "fan_f", "fan_b"): M[n] = PB(n)
M |= {"alu": ("#ffffff", 1, 1, "alu_c", "alu_r", "alu_n", .7, {}), "panel": ("#dadcde", 1, 1, "alu_c", "alu_r", "alu_n", .5, {}), "zinc plate": ("#ffffff", 1, 1, "zinc_c", "zinc_r", None, 1, {}), "perf": ("#ffffff", 1, .42, "perf_c", None, None, 1, "MASK"), "ribbon": ("#ffffff", 0, .6, "ribbon_c", None, "ribbon_n", .8, {}), "black": ("#0a0a0b", 0, .9, None, None, None, 1, {}), "black plastic": ("#1c1d20", 0, .55, None, None, "grain_n", .5, {}), "black paint": ("#1a1b1d", 0, .48, None, None, "grain_n", .6, {}), "red plastic": ("#b51f2b", 0, .42, None, None, None, 1, {}), "yellow plastic": ("#e9c61a", 0, .5, None, None, None, 1, {}), "gold plastic": ("#d9ad2c", 0, .5, None, None, None, 1, {}), "aqua plastic": ("#46b9c4", 0, .45, None, None, None, 1, {}), "cream": ("#dcd5bf", 0, .48, None, None, None, 1, {}), "label grey": ("#cbc7be", 0, .55, None, None, "grain_n", .7, {}), "chip": ("#28292c", 0, .55, None, None, None, 1, {}), "copper": ("#b9835f", 1, .38, None, None, None, 1, {}),
      "cable red": ("#b3202a", 0, .42, None, None, None, 1, {}), "cable grey": ("#a9adb3", 0, .45, None, None, None, 1, {}), "cable black": ("#17181a", 0, .42, None, None, None, 1, {}), "cable blue": ("#2336a0", 0, .38, None, None, None, 1, {}), "cable burgundy": ("#8c1f4a", 0, .38, None, None, None, 1, {}), "cable aqua": ("#3fc0cc", 0, .4, None, None, None, 1, {}), "psu": ("#ffffff", 0, .5, "psu_c", None, None, 1, {}), "warn": ("#ffffff", 0, .5, "warn_c", None, None, 1, {})}
for n in (93, 94, 95, 97, 98, 99, 101, 102): M[f"num{n}"] = ("#ffffff", 0, .55, f"num{n}_c", None, None, 1, {})
REN = {"zinc": "zinc plate"}
def mat(G, n, webp):
    if n in G.ma: return n
    c, me, ro, tc, tr, tn, ns, ex = M[n]; p = dict(baseColorFactor=s2l(c), metallicFactor=me, roughnessFactor=ro); m = dict(pbrMetallicRoughness=p); fn = lambda t: TX + t + (".png" if os.path.exists(TX + t + ".png") else ".jpg"); q = webp and 82
    if tc: p["baseColorTexture"] = dict(index=G.image(fn(tc), webp and 88))
    if tr: p["metallicRoughnessTexture"] = dict(index=G.image(fn(tr), webp and 78))
    if tn: m["normalTexture"] = dict(index=G.image(fn(tn), webp and 86), scale=ns)
    if ex == "MASK": m["alphaMode"] = "MASK"; m["alphaCutoff"] = .5; m["doubleSided"] = True
    elif ex: m["extensions"] = ex
    G.material(n, m); return n
TILEOF = {"steel": "steel", "sheet": "sheet"}
def tuv(mt, uv):
    k = "layers" if mt.endswith(" side") and mt.startswith("petg") else "raster" if mt.startswith("petg") else TILEOF.get(mt)
    return uv / np.array(TI[k]) if k else uv
def rigid(v, i, uvfix=None): return v, i
def split_prim(p, q):
    """finer materials than the CAD knows: threads on screw shanks, printed chip tops, connector pins"""
    v, n, uv, i = A(q["v"], np.float32, 3), A(q["n"], np.float32, 3), A(q["uv"], np.float32, 2), A(q["i"], np.uint32, 3); m, nm = q["mat"], p["name"]; V, NN = v[i], n[i]; c = V.mean(1); fn = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
    if m in ("stainless",) and "screw" in nm.lower():
        ax = 1 if nm.startswith("Foot rail") else 2; o = [a for a in range(3) if a != ax]; R = {"6-32": 1.76, "M4": 2.02, "M3": 1.52}; r = next(R[k] for k in R if k in nm); done = np.zeros(len(i), bool); cen = SC[nm]; d = np.min([np.hypot(c[:, o[0]] - x, c[:, o[1]] - y) for x, y in cen], 0); rad = np.min([np.abs((c[:, o[0]] - x) * fn[:, o[0]] + (c[:, o[1]] - y) * fn[:, o[1]]) for x, y in cen], 0); side = (np.abs(fn[:, ax]) < .1) & (d < r + .03) & (d > r * .82); sg = np.min([((c[:, o[0]] - x) * fn[:, o[0]] + (c[:, o[1]] - y) * fn[:, o[1]]) * np.where(np.hypot(c[:, o[0]] - x, c[:, o[1]] - y) < r + .1, 1, np.nan) for x, y in cen], 0) if len(cen) == 1 else np.nanmax([np.where(np.hypot(c[:, o[0]] - x, c[:, o[1]] - y) < r + .1, (c[:, o[0]] - x) * fn[:, o[0]] + (c[:, o[1]] - y) * fn[:, o[1]], -1) for x, y in cen], 0); side &= sg > 0
        pit = {"6-32": .794, "M4": .7, "M3": .5}[next(k for k in R if k in nm)]; tu = np.stack([V[..., o[0]] / 4, V[..., ax] / (8 * pit)], -1); return [("stainless", v, n, uv, i[~side]), ("stainless thread", V[side].reshape(-1, 3), NN[side].reshape(-1, 3), tu[side].reshape(-1, 2), np.arange(3 * side.sum()).reshape(-1, 3))]
    if m == "ic":
        lo, hi = v.min(0), v.max(0); top = fn[:, 2] > .9; k = nm[-2:].lower()
        if k == "u3": lead = np.abs(c[:, 0] - 37.76) > 1.52; lo, hi = np.array([36.26, -9.52, 0]), np.array([39.26, -6.52, 0]); top &= ~lead & (c[:, 2] > 7.4)
        else: lead = np.zeros(len(i), bool)
        t = np.stack([(V[..., 1] - lo[1]) / (hi[1] - lo[1]), (V[..., 0] - lo[0]) / (hi[0] - lo[0])], -1); return [("ic", v, n, uv, i[~top & ~lead]), ("ic " + k, V[top].reshape(-1, 3), NN[top].reshape(-1, 3), t[top].reshape(-1, 2), np.arange(3 * top.sum()).reshape(-1, 3))] + ([("tin", v, n, uv, i[lead])] if lead.any() else [])
    if nm == "card J2":
        ys = [-3.496, -6.036, -8.576, -11.116]; pin = np.zeros(len(i), bool)
        for y in ys: pin |= (np.abs(V[..., 1] - y) < .36).all(1)
        pin &= (V[..., 0] > -3.1).all(1) | ((np.abs(fn[:, 0]) < 2) & (np.ptp(V[..., 2], axis=1) < .75) & (V[..., 0].min(1) > -12.9) & (np.abs(c[:, 2] - J2Z) < .4)); return [("white plastic", v, n, uv, i[~pin]), ("tin", v, n, uv, i[pin])]
    if nm in ("card J1", "Motherboard plug"): return [("connector", v, n, uv, i)]
    if nm == "Motherboard" and m == "motherboard": z = fn[:, 2] > 0; t = np.stack([V[..., 0] / 125, 1 - (V[..., 1] + 45) / 85], -1); return [("motherboard", V[z].reshape(-1, 3), NN[z].reshape(-1, 3), t[z].reshape(-1, 2), np.arange(3 * z.sum()).reshape(-1, 3)), ("motherboard", V[~z].reshape(-1, 3), NN[~z].reshape(-1, 3), np.stack([1 - t[~z][..., 0], t[~z][..., 1]], -1).reshape(-1, 2), np.arange(3 * (~z).sum()).reshape(-1, 3))]
    return [(m, v, n, tuv(m, uv), i)]
def compact(v, n, uv, i):
    u, k = np.unique(i.reshape(-1), return_inverse=True); return v[u], n[u], uv[u], k.reshape(-1, 3)
sys.path.insert(0, {"C": "/home/claude/version_c", "D": "/home/claude/d"}[VER]); import tool_d as T
def centres():
    from build123d import GeomType
    R = {}
    for nm, p in T.PARTS.items():
        if "screw" in nm.lower():
            ax = 1 if nm.startswith("Foot rail") else 2; o = [a for a in range(3) if a != ax]; S = set()
            for s in p["s"].solids():
                if s.volume < 20 and "washer" in nm and s.bounding_box().size.Z * s.bounding_box().size.Y < 6: continue
                b = s.bounding_box(); q = [(b.min.X + b.max.X) / 2, (b.min.Y + b.max.Y) / 2, (b.min.Z + b.max.Z) / 2]; S.add((round(q[o[0]], 2), round(q[o[1]], 2)))
            R[nm] = sorted(S)
    return R
SC = centres(); print(SC)
q = next(p for p in J["parts"] if p["name"] == "card J2")["prims"][0]; vv = A(q["v"], np.float32, 3); pz = vv[(vv[:, 0] > -3) & (vv[:, 0] < -1.2)]; J2Z = float((pz[:, 2].min() + pz[:, 2].max()) / 2) if len(pz) else 1.8; print("J2 pin height", J2Z, len(pz))
def tool_glb(fn, webp, edges, groups=None, springs=None, mb=True):
    G = GLB(); root = G.node("SRAM tool version " + VER, rotation=[-math.sqrt(.5), 0, 0, math.sqrt(.5)], scale=[1, 1, 1] if webp else [.001] * 3) if not webp else None; tri = 0
    if webp:                        # the page's version carries the light-map coordinates
        Z = np.load(BD + "atlas.npz"); by = {}; [by.setdefault((n, g), []).append((i, m)) for i, (n, g, m) in enumerate(json.loads(str(Z["meta"])))]
        for (nm, g), L in by.items(): pr = [G.prim(Z[f"v{i}"], Z[f"n{i}"], Z[f"u{i}"], Z[f"f{i}"], mat(G, m, webp), uv2=Z[f"l{i}"]) for i, m in L]; tri += sum(len(Z[f"f{i}"]) for i, _ in L); G.node(nm, root, mesh=G.mesh(nm, pr), extras=dict(g=g, part=nm))
        G.write(fn); print("   triangles", tri); return G
    for p in J["parts"]:
        if p["group"] == "mb" and not mb: continue
        pr, by = [], {}
        for q in p["prims"]:
            for m, v, n, uv, i in split_prim(p, q):
                if len(i): by.setdefault(m, []).append(compact(v, n, uv, i))
        for m, L in by.items():
            V, N, U, F, k = [], [], [], [], 0
            for v, n, u, i in L: V.append(v); N.append(n); U.append(u); F.append(i + k); k += len(v)
            V, N, U, F = map(np.concatenate, (V, N, U, F)); K = np.round(np.concatenate([V / 1e-3, N / 4e-3, U / 1e-4], 1)).astype(np.int64); _, ix, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); F = inv.reshape(-1)[F]; pr.append(G.prim(V[ix], N[ix], U[ix], F, mat(G, m, webp))); tri += len(F)
        nd = G.node(p["name"], root, mesh=G.mesh(p["name"], pr), extras=dict(g=p["group"], part=p["name"]))
    if springs:
        for nm, v, n, i in springs: G.node(nm, root, mesh=G.mesh(nm, [G.prim(v, n, np.zeros((len(v), 2)), i, mat(G, "spring steel blue" if "Hinge" in nm else "springs", webp))]), extras=dict(g="spring", part=nm)); tri += len(i)
    G.write(fn); print("   triangles", tri); return G
def edge_file():
    o, H = bytearray(), {}
    for p in J["parts"]:
        if p["edges"] and not (p["group"] == "card" and p["name"] not in ("card PCB", "card U1", "card U2", "card U3", "card J1", "card J2")): e = A(p["edges"], np.float32, 3); H[p["name"]] = [len(o), len(e)]; o += np.round(e * 100).astype("<i2").tobytes()
    json.dump(H, open(BD + "edges.json", "w")); open(BD + "edges.bin", "wb").write(o); print("edges", len(o) / 1e6, "MB")
NOLIGHT = ("Network and fiber cables", "Conduits", "Power harness", "High-voltage cables", "Backplane connectors")
def crate_atlas():
    import pickle; fn = BD + "crate_atlas.pkl"
    if os.path.exists(fn): return pickle.load(open(fn, "rb"))
    import atlas; K, L = [], []
    for N in C.NODES:
        if N.name in NOLIGHT: continue
        for k, (mt, v, n, uv, f) in enumerate(N.prims()): a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1); K.append((N.name, k)); L.append((v, n, uv, f[a > 1e-7]))
    out, w, h, d = atlas.pack(L, 2048, 2, "crate"); D = dict(zip(K, out)); pickle.dump(D, open(fn, "wb")); return D
def crate_glb(fn, webp):
    """prototype nodes are shared by the eight slots"""
    G = GLB(); root = G.node("KLM crate", rotation=[0, .7071068 * 0, 0, 1]) if webp else G.node("KLM crate", rotation=[-math.sqrt(.5), 0, 0, math.sqrt(.5)], scale=[.001] * 3); tri = 0; mesh = {}
    AT = crate_atlas() if webp else {}
    for N in C.NODES:
        pr = []
        for k, (mt, v, n, uv, f) in enumerate(N.prims()):
            m = REN.get(mt, mt); z = AT.get((N.name, k))
            if z: v, n, uv, l, f = z; pr.append((m, G.prim(v, n, uv, f, mat(G, m, webp), uv2=l)))
            else: pr.append((m, G.prim(v, n, uv, f, mat(G, m, webp)))); tri += len(f) * (8 if N.kw.get("proto") else 1)
        if N.kw.get("proto"):
            for s, no, d in C.INST:
                P = [dict(p, material=G.ma[mat(G, f"num{no}", webp)]) if m.startswith("num") else p for m, p in pr]
                if N.kw.get("label") or s == 8: mesh[(N.name, s if N.kw.get("label") else 0)] = G.mesh(N.name, P)
                G.node(f"{N.name} {no}", root, mesh=mesh[(N.name, s if N.kw.get("label") else 0)], translation=[float(x) for x in d], extras=dict(cg=N.group, slot=s, board=no, kind=N.name, **{k: v for k, v in N.kw.items() if k not in ("proto",)}))
        else: G.node(N.name, root, mesh=G.mesh(N.name, [p for _, p in pr]), extras=dict(cg=N.group, kind=N.name, **N.kw))
    G.write(fn); print("   triangles", tri)
if __name__ == "__main__":
    edge_file(); tool_glb(BD + "tool_web.glb", 1, True); VER == "D" and crate_glb(BD + "crate_web.glb", 1)
    json.dump({n: [c, me, ro] for n, (c, me, ro, *_) in M.items()}, open(O + "build/mats.json", "w"))
