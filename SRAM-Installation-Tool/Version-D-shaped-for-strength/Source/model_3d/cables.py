"""centre lines of the cables in the box model, rounded into natural bends"""
import numpy as np
from collections import defaultdict, Counter
def centre(v, f):
    u, inv = np.unique(np.round(v, 1), axis=0, return_inverse=True); f = inv.reshape(-1)[f]; fn = np.cross(u[f[:, 1]] - u[f[:, 0]], u[f[:, 2]] - u[f[:, 0]]); N = np.zeros_like(u); [np.add.at(N, f[:, j], fn) for j in range(3)]; return u, f
def joints(v, f):
    """groups of points on one ring: connected through short edges; long edges join rings"""
    u, f = centre(v, f); E = set(tuple(sorted((a, b))) for t in f for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])) if a != b); E = np.array(sorted(E)); L = np.linalg.norm(u[E[:, 0]] - u[E[:, 1]], axis=1); ext = np.sort(np.ptp(u, axis=0)); r = None
    return u, E, L
def path(v, f, r):
    u, E, L = joints(v, f); par = list(range(len(u)))
    def fd(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for (a, b), l in zip(E, L):
        if l < 2.3 * r: par[fd(a)] = fd(b)
    G = defaultdict(list); [G[fd(i)].append(i) for i in range(len(u))]; C = {k: u[g].mean(0) if len(g) < 40 else (u[g].min(0) + u[g].max(0)) / 2 for k, g in G.items()}; ad = defaultdict(Counter)
    for (a, b), l in zip(E, L):
        if fd(a) != fd(b): ad[fd(a)][fd(b)] += 1; ad[fd(b)][fd(a)] += 1
    ends = [k for k in C if len(ad[k]) <= 1]; k = ends[0] if ends else next(iter(C)); P, seen = [C[k]], {k}
    while True:
        n = [q for q in ad[k] if q not in seen]
        if not n: break
        k = n[0]; seen.add(k); P.append(C[k])
    return np.array(P), len(C)
def smooth(P, R, step=None):
    """round every corner with a radius up to R"""
    Q = [P[0]]
    for i in range(1, len(P) - 1):
        a, b = P[i - 1] - P[i], P[i + 1] - P[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b); d = min(R, .48 * la, .48 * lb); p0, p1 = P[i] + a / la * d, P[i] + b / lb * d; Q += [(1 - t) ** 2 * p0 + 2 * t * (1 - t) * P[i] + t * t * p1 for t in np.linspace(0, 1, 9)]
    Q.append(P[-1]); Q = np.array(Q); Q = Q[np.r_[True, np.linalg.norm(np.diff(Q, axis=0), axis=1) > .05]]
    if step is None: return Q, None
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; k = max(2, int(s[-1] / step) + 1); t = np.linspace(0, s[-1], k); return np.stack([np.interp(t, s, Q[:, j]) for j in range(3)], 1), t
def tube(P, r, m=12, k=100):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.cross(T[0], [0.3, .5, .8]); n /= np.linalg.norm(n); a = np.linspace(0, 2 * np.pi, m + 1); V, N, U = [], [], []; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for i in range(len(P)): n = n - T[i] * (n @ T[i]); n /= np.linalg.norm(n); b = np.cross(T[i], n); q = np.cos(a)[:, None] * n + np.sin(a)[:, None] * b; V.append(P[i] + r * q); N.append(q); U.append(np.stack([a / 6.283, np.full(m + 1, s[i] / k)], 1))
    F = [t for i in range(len(P) - 1) for j in range(m) for c in ((i * (m + 1) + j),) for t in ((c, c + 1, c + m + 2), (c, c + m + 2, c + m + 1))]; return np.concatenate(V), np.concatenate(N), np.concatenate(U), np.array(F)
if __name__ == "__main__":
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()): import crate_geo as C
    for n, r in (("cable_JTAG_98", 3), ("cable_TTD_98", 3), ("cable_JTAG_93", 3), ("fiber_98", 1.6), ("fiber_93", 1.6), ("RHIC_5_HV_cable", 3), ("jumper_22AWG_MB5_0", 1), ("trunk_12AWG_cable", 3.5), ("PSU_lead_1", 2)):
        P, k = path(*C.raw(n), r); print(n, k, len(P), P.round(0).tolist()[:14])
