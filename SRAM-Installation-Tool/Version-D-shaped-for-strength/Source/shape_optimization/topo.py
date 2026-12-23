"""Topology optimisation of a flat printed part (plane stress, thickness varies from zone to zone, every wall runs straight up from the bed).
Minimises the peak stress (p-norm of von Mises over all elements and load cases) for a given amount of plastic.
Density method: filter, smooth step (Heaviside) with growing sharpness, relaxed stress, method of moving asymptotes."""
import numpy as np, scipy.sparse as sp, pypardiso, time
from shapely import contains_xy
from mmapy import mmasub
E0, NU = 2100.0, 0.38
def KE():
    g = np.array([-1, 1]) / np.sqrt(3); D = 1 / (1 - NU**2) * np.array([[1, NU, 0], [NU, 1, 0], [0, 0, (1 - NU) / 2]]); K = np.zeros((8, 8))
    for a in g:
        for b in g:
            K += Bm(a, b).T @ D @ Bm(a, b) / 4
    return K, D
def Bm(a, b):          # unit square element, nodes (0,0) (1,0) (1,1) (0,1); result per mm needs /h, K is free of h
    dx = np.array([-(1 - b), (1 - b), (1 + b), -(1 + b)]) / 2; dy = np.array([-(1 - a), -(1 + a), (1 + a), (1 - a)]) / 2
    B = np.zeros((3, 8)); B[0, ::2] = dx; B[1, 1::2] = dy; B[2, ::2] = dy; B[2, 1::2] = dx; return B
class Grid:
    def __init__(s, x0, y0, x1, y1, h):
        s.h = h; s.nx, s.ny = int(round((x1 - x0) / h)), int(round((y1 - y0) / h)); s.x0, s.y0 = x0, y0
        s.cx, s.cy = np.meshgrid(x0 + (np.arange(s.nx) + .5) * h, y0 + (np.arange(s.ny) + .5) * h, indexing="ij"); s.px, s.py = np.meshgrid(x0 + np.arange(s.nx + 1) * h, y0 + np.arange(s.ny + 1) * h, indexing="ij")
    def inside(s, poly): return contains_xy(poly, s.cx, s.cy)
class Problem:
    """act: elements that may hold plastic; solid: always plastic; thick: thickness map; fix: boolean on nodes; loads: list of list of (node mask, (Fx, Fy))"""
    def __init__(s, G, act, solid, thick, fix, loads, rfil=3.6):
        s.G = G; s.act = act | solid; s.solid = solid; s.idx = -np.ones(act.shape, int); s.el = np.argwhere(s.act); n = len(s.el); s.n = n; s.idx[s.act] = np.arange(n); s.t = thick[s.act]; s.free = ~solid[s.act]
        nid = lambda i, j: i * (G.ny + 1) + j
        i, j = s.el.T; en = np.stack([nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)], 1); used, inv = np.unique(en, return_inverse=True); en = inv.reshape(en.shape); s.used = used; s.en = en
        s.ed = np.stack([2 * en, 2 * en + 1], 2).reshape(n, 8); s.nd = 2 * len(used); s.K0, s.D = KE(); s.I = np.repeat(s.ed, 8, 1).ravel(); s.J = np.tile(s.ed, (1, 8)).ravel()
        fx = fix.ravel()[used]; s.fd = ~np.repeat(fx, 2); s.map = -np.ones(s.nd, int); s.map[s.fd] = np.arange(s.fd.sum()); k = (s.map[s.I] >= 0) & (s.map[s.J] >= 0); s.k = k
        s.i2, s.j2 = s.map[s.I[k]], s.map[s.J[k]]; s.N = s.fd.sum(); A = sp.csr_matrix((np.arange(1, k.sum() + 1), (np.arange(k.sum()), np.arange(k.sum())))) if False else None
        key = s.i2.astype(np.int64) * s.N + s.j2; uq, s.pos = np.unique(key, return_inverse=True); s.ci = (uq % s.N).astype(np.int32); r = (uq // s.N); s.ip = np.concatenate([[0], np.cumsum(np.bincount(r, minlength=s.N))]).astype(np.int32); s.nnz = len(uq)
        s.F = np.zeros((s.N, len(loads)))
        for c, L in enumerate(loads):
            for m, (Fx, Fy) in L:
                q = np.where(m.ravel()[used])[0]; assert len(q), ("no nodes for load", c); f = np.zeros(s.nd); f[2 * q] = Fx / len(q); f[2 * q + 1] = Fy / len(q); s.F[:, c] += f[s.fd]
        s.B = Bm(0., 0.) / G.h; V = np.array([[1, -.5, 0], [-.5, 1, 0], [0, 0, 3]]); DB = E0 * s.D @ s.B; s.M = DB.T @ V @ DB
        # filter
        R = rfil / G.h; w = int(np.ceil(R)); rr, cc, vv = [], [], []
        for a in range(-w, w + 1):
            for b in range(-w, w + 1):
                d = R - np.hypot(a, b)
                if d <= 0: continue
                ii, jj = i + a, j + b; ok = (ii >= 0) & (ii < G.nx) & (jj >= 0) & (jj < G.ny); q = np.full(n, -1); q[ok] = s.idx[ii[ok], jj[ok]]; ok = q >= 0; rr.append(np.where(ok)[0]); cc.append(q[ok]); vv.append(np.full(ok.sum(), d))
        H = sp.csr_matrix((np.concatenate(vv), (np.concatenate(rr), np.concatenate(cc))), (n, n)); s.H = H / sum(max(R - np.hypot(p, q), 0) for p in range(-w, w + 1) for q in range(-w, w + 1)); s.vol = s.t * G.h**2 / 1000; s.ps = pypardiso.PyPardisoSolver(mtype=11)
    def solve(s, rho, p=3.0, emin=1e-6):
        Ee = E0 * (emin + (1 - emin) * rho**p) * s.t; v = (Ee[:, None] * s.K0.ravel()[None]).ravel()[s.k]; K = sp.csr_matrix((np.bincount(s.pos, v, s.nnz), s.ci, s.ip), (s.N, s.N)); s.K = K
        s.ps.factorize(K); U = s.ps.solve(K, s.F.copy()); return U.reshape(s.N, -1)
    def full(s, U): u = np.zeros((s.nd, U.shape[1])); u[s.fd] = U; return u
    def stress(s, U):
        u = s.full(U)[s.ed]; return np.sqrt(np.maximum(np.einsum("nic,ij,njc->nc", u, s.M, u), 1e-12)), u        # of the solid material
    def physical(s, x, beta, eta=.5):
        y = np.where(s.free, x, 1.0); y = s.H @ y; th = np.tanh(beta * eta); q = th + np.tanh(beta * (1 - eta)); r = (th + np.tanh(beta * (y - eta))) / q; dr = beta * (1 - np.tanh(beta * (y - eta))**2) / q
        r = np.where(s.free, r, 1.0); dr = np.where(s.free, dr, 0.0); return r, dr
    def back(s, dfdr, dr): g = s.H.T @ (dfdr * dr); return np.where(s.free, g, 0)
def optimise(P, vol, iters=260, pn=(8, 12), x0=None, log=None, move=.15, betas=(1, 1.5, 2, 3, 4, 6, 8, 11, 14), cw=0.0, snap=4, de=.18):
    """vol in cm3 for the whole part (solid zones included)"""
    n = P.n; fr = P.free; m = fr.sum(); x = np.full(n, min(1.0, max(.15, (vol - P.vol[~fr].sum()) / P.vol[fr].sum()))) if x0 is None else x0.copy(); xo1 = xo2 = x[fr][:, None].copy(); low = np.full((m, 1), 0.0); upp = np.full((m, 1), 1.0); hist, snaps = [], []; scale = None; q = .5; c = 1.0; tt = time.time()
    steps = np.linspace(0, iters, len(betas) + 1).astype(int)
    for it in range(iters):
        lv = np.searchsorted(steps, it, side="right") - 1; beta = betas[min(lv, len(betas) - 1)]; pp = pn[0] + (pn[1] - pn[0]) * min(1, it / (.6 * iters)); r, dr = P.physical(x, beta, .5 + de); rb, _ = P.physical(x, beta, .5); rd, ddr = P.physical(x, beta, .5 - de); U = P.solve(r); vm, ue = P.stress(U)      # judged on the version 'printed too thin', plastic counted on the version 'too thick': keeps every wall and every gap wide
        w = P.vol / P.vol.sum() * getattr(P, 'mask', 1.0); sr = r[:, None]**q * vm; S = (w[:, None] * (sr / 10)**pp).sum(); pnv = 10 * S**(1 / pp); pk = float(((np.where(r > .5, 1, 0) * getattr(P, 'mask', 1.0))[:, None] * vm).max())
        # d pn / d u and d rho
        a = 10 * S**(1 / pp - 1) / 10 * w[:, None] * (sr / 10)**(pp - 1); dr1 = (a * q * r[:, None]**(q - 1) * vm).sum(1)
        g = np.einsum("nc,ij,njc->nic", a * r[:, None]**q / vm, P.M, ue); f = np.stack([np.bincount(P.ed.ravel(), g[:, :, k].ravel(), P.nd) for k in range(g.shape[2])], 1)[P.fd]; lam = P.ps.solve(P.K, f.copy()).reshape(P.N, -1); le = P.full(lam)[P.ed]
        dE = E0 * (1 - 1e-6) * 3 * r**2 * P.t; dr2 = -(np.einsum("nic,ij,njc->n", le, P.K0, ue)) * dE; df = dr1 + dr2
        comp = float((P.F * U).sum())
        if cw: dcomp = -np.einsum("nic,ij,njc->n", ue, P.K0, ue) * dE; df = df / pnv + cw * dcomp / comp; f0 = np.log(pnv) + cw * np.log(comp)
        else: df = df / pnv; f0 = np.log(pnv)
        gx = P.back(df, dr)[fr][:, None]; V = float((P.vol * rb).sum()); Vd = float((P.vol * rd).sum()); vt = vol * Vd / V if it % 10 == 0 or it == 0 else vt; gv = P.back(P.vol / vt, ddr)[fr][None]; xv = x[fr][:, None]
        s_ = 1 / max(np.abs(gx).max(), 1e-12); s_ = min(s_, 50.0 * 10)
        xmma, *_r, low, upp = mmasub(1, m, it + 1, xv, np.zeros((m, 1)) + 1e-3, np.ones((m, 1)), xo1, xo2, np.array([[f0 * 10]]), gx * 10, np.array([[20 * (Vd / vt - 1)]]), gv * 20, low, upp, 1.0, np.zeros((1, 1)), np.full((1, 1), 1000.0), np.zeros((1, 1)) + 1.0, move=move * (.8 if beta < 3 else .35 if beta < 8 else .2))
        xo2, xo1 = xo1, xv; x = x.copy(); x[fr] = xmma.ravel(); hist.append((it, beta, pnv, pk, V, comp))
        if it % snap == 0 or it == iters - 1: snaps.append(np.round(rb * 255).astype(np.uint8))
        if log and it % log == 0: print(f"{it:4d} beta {beta:4.1f} pn {pnv:6.2f} peak {pk:6.2f} vol {V:6.2f} comp {comp:8.1f}  {time.time() - tt:5.0f} s", flush=True)
    return x, rb, hist, snaps
