"""constants of version C for the pages, from the model and its analysis -> src/metaC.json (also show/src)"""
import sys, json, csv, contextlib, io, numpy as np
sys.path.insert(0, "/home/claude/cf")
with contextlib.redirect_stdout(io.StringIO()): import tool_c as T, analysis_c as S
N = json.load(open("/home/claude/docs_F/nums.json")); old = json.load(open("/home/claude/keep/metaC.json")); X = np.linspace(-110, 90, 41); B = N["bars"]
K = dict(XR=T.XR, HUB=T.HUB, ZPIV=T.ZPIV, OPEN=T.BETA_O, SEAT=T.BETA_S, SHUT=T.BETA_C, LEAD=T.LEAD, RTM=T.RTM, LATCH=T.LATCH_T, DEEP=T.DEEP, KAPPA=T.KAPPA, XK=T.XK, LEDGE=T.LEDGE, S=T.S, T=T.T, YH=T.YH, ZB1=T.ZB1, ZF0=T.ZF0, LSP=T.LSP, RSB=T.RS_B, RSU=T.RS_U, RSV=T.RS_V, RSZ=T.RS_Z, SPY=T.SPR_Y, SPZ=T.SPR_Z, SP=T.SPRINGS, off=S.off, flex=S.cf + S.cb, KJ=S.KJ, FTH=S.F_TH, RAT=S.RAT, c=S.c, a=S.a, kl=T.SPRINGS["limiter"]["k"], bx=[float(X[0]), float(X[1] - X[0])], wf=[round(float(S.wf(x)) * 1e3, 4) for x in X], wb=[round(float(S.wb(x)) * 1e3, 4) for x in X], F=N["F"], FJ=N["FJ"], gap=B["tapered, 5/16 in"]["gap"], s0=B["flat 3/16 in"]["front"], s2=B["tapered, 5/16 in"]["front"], x0=B["flat 3/16 in"]["flex"], x2=B["tapered, 5/16 in"]["flex"], hand=N["hand"]["0.15"], U1=N["clear"][f"clear_{N['F']:.0f}"]["U1"], padA=T.PAD_A, padB=T.PAD_B)
bom = {}
for r in csv.DictReader(open("/mnt/user-data/outputs/Version C - twist hub/tool_C_parts_list_and_cost.csv")):
    if (r.get("item") or "").isdigit(): bom[r["item"]] = [r[k] for k in ("part", "qty_per_tool", "kind", "material", "specification", "note")]
o = dict(old, K=K, bom=bom); s = json.dumps(o, separators=(",", ":"), default=float)
for f in ("src/metaC.json", "/home/claude/show/src/metaC.json"): open(f, "w").write(s)
q = json.loads(s)["K"]; assert set(old["K"]) == set(q); print({k: (old["K"][k], v) for k, v in q.items() if not isinstance(v, (list, dict)) and abs(v - old["K"][k]) > 1e-3}); print([k for k in ("HUB", "RSB", "LSP", "YH", "padA", "padB") if old["K"][k] != q[k]], len(bom), len(old["bom"]))
