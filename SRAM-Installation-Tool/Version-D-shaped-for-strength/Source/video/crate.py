import json, base64, numpy as np, scene as S, tool_d as T
D = json.load(open(T.REPO + "/Source/crate/crate_data.json")); V = np.frombuffer(base64.b64decode(D["verts"]), dtype="<i2").reshape(-1, 3) / 10.0
CR = {p[0]: (p[1], V[p[4]:p[4] + p[5]].min(0), V[p[4]:p[4] + p[5]].max(0)) for p in D["parts"]}
SL = {8: "MB1", 9: "MB2", 12: "MB3", 13: "MB4", 16: "MB5", 17: "MB6", 19: "MB7", 20: "MB8"}; NAME = {8: 93, 9: 94, 12: 95, 13: 97, 16: 98, 17: 99, 19: 101, 20: 102}
def anchor(slot):
    k = SL[slot]; mb, mz = CR[f"motherboard_{k}_s{slot}"], CR[f"{k}_mezz_conn"]; return np.array([mb[1][0], mb[2][1], (mz[1][2] + mz[2][2]) / 2])
def place(F, slot, on=True, hide=()):
    """crate around the tool's slot, in room axes"""
    t = anchor(slot); m = S.M4(t=-t); F.crate = [float(x) for x in m[:3].ravel()] if on else None; F.ex = 1.3
    for n in S.CRATE:
        F.mat(n, m, world=False); r = F.O[S.IDX[n]]; r["visible"] = on; op = S.META[S.IDX[n]].get("op", 1); r["alpha"] = 1.0 if op > .95 else max(op * .5, .05); r["edge"] = .55; r["shadow"] = op > .95
        if n == f"SRAM card {NAME[slot]}" or any(h in n for h in hide): r["visible"] = 0
    return t
