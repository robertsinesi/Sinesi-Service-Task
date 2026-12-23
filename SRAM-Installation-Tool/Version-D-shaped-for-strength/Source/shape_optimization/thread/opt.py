"""Shape search for the hub's thread: a statistical model of all designs tried so far picks the next one (Bayesian optimisation)."""
import json, os, time, numpy as np, warnings; warnings.filterwarnings("ignore")
import lite as L
from sklearn.gaussian_process import GaussianProcessRegressor as GP; from sklearn.gaussian_process.kernels import Matern, WhiteKernel, ConstantKernel as Ck
from scipy.stats import norm, qmc
#       R_ROOT depth FR_ROOT FR_TIP root  FOOT CONEH MOUTH
lo = np.array([9.2, .90, .44, .30, .70, .50, .30, .70]); hi = np.array([9.55, 1.05, .66, .46, 1.60, 1.10, 1.50, 1.70]); x0 = np.array([9.5, .9, .54, .41, 1.1, .8, .6, 1.0])
vec = lambda x: [10, round(x[0], 3), round(x[0] + x[1], 3), round(x[2], 3), round(x[3], 3), round(x[4], 3), .4, round(x[5], 3), round(x[6], 3), round(x[7], 3)]
LOG = "log.json"; H = json.load(open(LOG)) if os.path.exists(LOG) else []; REF = dict(lv=13.93, lz=8.78, jv=11.82, jz=6.56)       # full models of the present design, dry thread
def ok(x): v = vec(x); val = 2 * np.pi * x[0] / 10 * (1 - x[2]); return L.geometric_ok(v) > .1 and x[2] > x[3] + .06 and x[4] < val / 2 * .84 and x[0] + x[1] <= 10.42 and x[3] <= .43
def ev(x):
    t = time.time()
    try: T = L.build(vec(x), ring=False); a, b, p, n = L.fe(T, "lever", .35, "fast"); r = dict(x=list(map(float, x)), lv=a, lz=b, at=p, s=round(time.time() - t))
    except Exception as e: r = dict(x=list(map(float, x)), fail=str(e)[:90], s=round(time.time() - t))
    H.append(r); json.dump(H, open(LOG, "w")); return r
def score(r):
    if "fail" in r: return None
    k = H[0]; return max(r["lv"] / k["lv"] * REF["lv"] / 36, r["lz"] / k["lz"] * REF["lz"] / 20)
if __name__ == "__main__":
    if not H: print(ev(x0), flush=True)
    S = [p for p in qmc.scale(qmc.Sobol(8, seed=3).random(1024), lo, hi) if ok(p)]; NI, NT = 0, 32
    while len(H) < NT:
        if False: x = S[len(H)]
        else:
            g = [(h["x"], score(h)) for h in H if score(h)]; X = (np.array([q[0] for q in g]) - lo) / (hi - lo); Y = np.log([q[1] for q in g]); m = GP(Ck(.05) * Matern(np.full(8, .6), (.15, 6), nu=2.5) + WhiteKernel(1e-3, (1e-5, 1e-2)), normalize_y=True, n_restarts_optimizer=2).fit(X, Y); C = np.random.default_rng(len(H)).uniform(0, 1, (6000, 8)); b = np.clip(X[Y.argmin()], 0, 1); C = np.r_[C, np.clip(b + np.random.default_rng(7 + len(H)).normal(0, .12, (6000, 8)), 0, 1)]; mu, sd = m.predict(C, return_std=True); ym = min([y for y, q in zip(Y, g) if q[0][1] > .89]); z = (ym - .003 - mu) / sd; ei = (ym - .003 - mu) * norm.cdf(z) + sd * norm.pdf(z)
            for i in np.argsort(-ei): x = lo + C[i] * (hi - lo); 
            for i in np.argsort(-ei):
                x = lo + C[i] * (hi - lo)
                if ok(x): break
        r = ev(x); s = score(r); best = min(score(q) for q in H if score(q) and q['x'][1] > .89); print(len(H), np.round(x, 2), {k: round(v, 2) for k, v in r.items() if k in ("lv", "lz", "jv", "jz")}, r.get("fail", ""), "factor", round(1 / s, 2) if s else None, "best", round(1 / best, 2), r["s"], "s", flush=True)
