"""Bars compared: flat, curved, tapered. Stress along the bar, flex, gaps, mass. -> bars_c.json"""
import json, numpy as np, tool_c as T
XH, XR, xJ = T.HUB[0], T.XR, 64.0; xA, xB = sum(T.PAD_A[:2]) / 2, sum(T.PAD_B[:2]) / 2; fB = (xJ - xA) / (xB - xA); fA = 1 - fB
X = np.linspace(XR, 88, 1921); dx = X[1] - X[0]
def w_front(x):
    w = np.full_like(x, 25.4); w[(x > -5) & (x < 43.5)] = 16.7; d = np.abs(x - XH); m = d < 4; w[m] -= 2 * np.sqrt(16 - d[m]**2)
    for q in (T.XS1, T.XS2): d = np.abs(x - q); m = d < 1.45; w[m] -= 4 * np.sqrt(1.45**2 - d[m]**2)
    return w
def w_back(x):
    w = np.full_like(x, 25.4); d = np.abs(x - XH); m = d < 1.9; w[m] -= 2 * np.sqrt(1.9**2 - d[m]**2); d = np.abs(x + 93); m = d < 2.25; w[m] -= 4 * np.sqrt(2.25**2 - d[m]**2); return w
def solve(t, w, front, E=205e3):
    """per newton on the card: moment, flex at the connector, bending stress"""
    I = w * t**3 / 12; W = w * t**2 / 6; Fh = (xJ - XR) / (XH - XR); M = np.where(X > xB, 0, np.where(X > xA, fB * (xB - X), xJ - X))
    if front:
        for q in (T.XS1, T.XS2): M = M - np.where(X < q, Fh / 2 * (q - X), 0)
    else: M = M - np.where(X < XH, Fh * (XH - X), 0)
    k = M / (E * I); th = np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2 * dx)]); y = np.concatenate([[0], np.cumsum((th[1:] + th[:-1]) / 2 * dx)])
    yh = np.interp(XH, X, y) if not front else .5 * (np.interp(T.XS1, X, y) + np.interp(T.XS2, X, y)); y = y - yh / (XH - XR) * (X - XR)
    return M, abs(fA * np.interp(xA, X, y) + fB * np.interp(xB, X, y)), np.abs(M) / W
flat = np.full_like(X, 4.7625); tap, tapB = np.array([T.bar_t(x) for x in X]), np.array([T.bar_t(x, T.XSB) for x in X])   # as built: bar and strip
tapO = 7.9375 - .034 * np.maximum(0, X + 45)
arcF = 7.9375 - np.maximum(X + 95.6, 0)**2 / (2 * 3685); arcB = np.maximum(np.where(X < -45, 7.9375, 7.9375 - (X + 45)**2 / (2 * 602)), 4.7625)
def gap_open(t): m = X >= 0; return float((T.GAP - T.STUB - (T.ZF0 + t + T.PHI_OPEN * (X - XR)))[m].min())
def gap_back(t):
    z = 21.3 - np.where((X > -.8) & (X < .1), 7.6, np.where((X > 16.5) & (X < 22.6), 8.353, np.where((X > 8) & (X < 50), 7.6, np.where(X > -5.9, 6.6, 0)))) - 6.1 - t; return float(z[X > -5.9].min())
def mass(tf, tb): return float((np.sum(tf * w_front(X)) + np.sum(tb * w_back(X))) * dx + 9 * 25.4 * (tf[0] + tb[0])) * 7.85e-3
if __name__ == "__main__":
    F = json.load(open("analysis_c.json"))["FULL"]; out = {"F": F}
    for n, tf, tb in (("flat 3/16 in", flat, flat), ("curved, 5/16 in", arcF, arcB), ("tapered, 5/16 in", tapO, tapO), ("strip, 3/16 + 1/8 in", tap, tapB)):
        Mf, cf, sf = solve(tf, w_front(X), 1); Mb, cb, sb = solve(tb, w_back(X), 0)
        out[n] = dict(front=F * sf.max(), back=F * sb.max(), flex=72.4 * (cf + cb), gap=gap_open(tf), gapb=gap_back(tb), mass=mass(tf, tb), tip=float(tf[-1])); print(n, {k: round(v, 2) for k, v in out[n].items()})
        np.savez(f"bars_{n.split()[0].strip(',')}.npz", X=X, sf=F * sf, sb=F * sb, tf=tf, tb=tb, Mf=F * Mf, Mb=F * Mb)
    json.dump(out, open("bars_c.json", "w"), indent=1)
