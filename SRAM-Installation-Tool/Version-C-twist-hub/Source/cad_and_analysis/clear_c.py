"""Smallest gap between the tool (and the card in it) and everything around it, all eight boards, open / closed / sliding."""
import sys, json, base64, numpy as np, manifold3d as mf, trimesh
import tool_c as T, check_c as C
from build123d import Pos
def man_mesh(v, f):
    m = trimesh.Trimesh(v, f, process=True); m.merge_vertices(); return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
def man_solid(s):
    v, t = s.tessellate(0.02, 0.15); v = np.array([(p.X, p.Y, p.Z) for p in v]); return man_mesh(v, np.array(t))
D = json.load(open(T.REPO + "/Source/crate/crate_data.json")); CV = np.frombuffer(base64.b64decode(D["verts"]), dtype="<i2").reshape(-1, 3) / 10.0; CI = np.frombuffer(base64.b64decode(D["idx"]), dtype="<u2"); n_idx = sum(p[7] for p in D["parts"])
if CI.size != n_idx: CI = np.frombuffer(base64.b64decode(D["idx"]), dtype="<u4")
loc = CI.max() < max(p[5] for p in D["parts"]) + 1
TP = {}
for n, p in T.PARTS.items():
    if "spring" in n.lower() and n != "x": continue
    TP[n] = [man_solid(s) for s in p["s"].solids()]
CARDM = {k: [man_solid(s) for s in v.solids()] for k, v in T.CARD.items()}
R_ = np.array([[0, -1.0, 0], [0, 0, 1.0], [-1.0, 0, 0]])       # crate (X, Y, Z) to tool: x = yf - Y, y = Z - za, z = xs - X
SKIP = ("Ribbon & HV cables", "Network & fiber cables", "Harness (new)", "Fanout (new)", "Fiber tray & patch panel")
SL = {8: ("MB1", 93), 9: ("MB2", 94), 12: ("MB3", 95), 13: ("MB4", 97), 16: ("MB5", 98), 17: ("MB6", 99), 19: ("MB7", 101), 20: ("MB8", 102)}
BB = {p[0]: (CV[p[4]:p[4]+p[5]].min(0), CV[p[4]:p[4]+p[5]].max(0)) for p in D["parts"]}
def around(slot, reach=45):
    k, _ = SL[slot]; mb, mz = BB[f"motherboard_{k}_s{slot}"], BB[f"{k}_mezz_conn"]; yf, xs, za = mb[1][1], mb[0][0], (mz[0][2] + mz[1][2]) / 2; out = []
    for n, g, c, o, v0, kk, i0, ni in D["parts"]:
        if g in SKIP or n == "front_bar_top_rear" or n.startswith("SRAM_aux"): continue
        lo, hi = BB[n]; a = [yf - hi[1], lo[2] - za, xs - hi[0]]; b = [yf - lo[1], hi[2] - za, xs - lo[0]]
        if a[0] > 90 + 5 or b[0] < -330 or a[1] > 130 or b[1] < -40 or a[2] > reach or b[2] < -reach: continue
        if n in (f"motherboard_{k}_s{slot}", f"{k}_mezz_conn", f"SRAM_aux_{k}_s{slot}"): continue
        v = CV[v0:v0+kk]; q = np.stack([yf - v[:, 1], v[:, 2] - za, xs - v[:, 0]], 1); f = CI[i0:i0+ni].reshape(-1, 3).astype(int) - (0 if loc else v0)
        m = man_mesh(q, f)
        if m.status() != mf.Error.NoError or m.volume() <= 0: m = mf.Manifold.hull_points(q.astype(np.float32))
        out.append((n, g, m, a, b))
    if slot - 1 in SL:                            # the card on the board behind, from KiCad (the crate model draws it as a 9.8 mm block)
        for cn, cs in T.CARD.items():
            for so in cs.solids():
                bb = so.bounding_box(); out.append(("SRAM card behind: " + cn, "card", man_solid(Pos(0, 0, -21.3) * so), [bb.min.X, bb.min.Y, bb.min.Z - 21.3], [bb.max.X, bb.max.Y, bb.max.Z - 21.3]))
    bx = Pos(125/2+0.0, 0, 0) ; from build123d import Box
    if slot + 1 in SL or True:
        so = T.box(0, 125, -45, 40, T.GAP - T.STUB, T.GAP + T.T); out.append(("next board's solder pins (1 mm allowed)", "env", man_solid(so), [0, -45, T.GAP - T.STUB], [125, 40, T.GAP + T.T]))
    return out
def gaps(poses, env, limit=8.0, parts=None):
    best = {}
    for tag, pose, dx, latch, card in poses:
        S = [(n, [m.transform(C.m34(T.moving(n, pose, latch=latch))).translate([dx, 0, 0]) for m in ms]) for n, ms in TP.items() if parts is None or n in parts]
        if card: S.append(("card", [m.transform(C.m34(T.moving("card", pose, "hooks" if card == "hooks" else True))).translate([dx, 0, 0]) for ms in CARDM.values() for m in ms]))
        for n, ms in S:
            for m in ms:
                bx = m.bounding_box()
                for en, g, em, a, b in env:
                    if any(bx[i] - limit > b[i] or bx[i+3] + limit < a[i] for i in range(3)): continue
                    d = m.min_gap(em, limit)
                    if d < best.get((n, en), (limit,))[0]: best[(n, en)] = (d, tag)
    return best
if __name__ == "__main__":
    P = [("open", T.OPEN, 0, 0, "hooks"), ("seated", T.SEATED, 0, 0, None)] + [(f"open, {-d} mm out", T.OPEN, d, 0, "hooks") for d in (-15, -40, -70, -100)] + [("open, 2.5 deeper", T.OPEN, 2.5, 1, None)]
    res = {}
    for slot in SL:
        env = around(slot); b = gaps(P, env); top = sorted(((v[0], k[0], k[1], v[1]) for k, v in b.items()))[:9]; res[SL[slot][1]] = top
        print("board", SL[slot][1], "|", "; ".join(f"{d:.2f} {a[:16]} - {e} ({t})" for d, a, e, t in top[:7]), flush=True)
    json.dump(res, open("clear_c.json", "w"), default=float, indent=0)
