from topo import *; from dom2 import *
def rr(u0, v0, u1, v1, r): return sbox(u0 + r, v0 + r, u1 - r, v1 - r).buffer(r)
HOLE = rr(106, 7, 150, 28.5, 7.0)
def lever(h=.7, budgetinfo=True):
    LV0, LV1 = local(levs[0], T.BETA_S), local(levs[1], T.BETA_S)
    G = Grid(-16.1, -17.5, 182.0, 35.0, h)
    f0, f1 = lever_forbidden(0, .8), lever_forbidden(1, .8)
    env = Polygon([(-13, -13), (14, -13), (60, -7), (176, -7), (176, 7), (160, 34.5), (96, 34.5), (40, 30), (9, 19), (4, 14.4), (-13, 13)])
    keep0 = LV0.intersection(sbox(-20, -20, 14, 20)).union(LV0.intersection(sbox(24, -20, 46, -3.5).intersection(Point(35, -9).buffer(9.5))))      # hub, stops, the return spring's seat
    stop = local(Polygon([(T.XE_, 14.45), (T.XE_, 17.6), (T.XE_ - 5, 17.6), (T.XE_ - 8, 11.0)]), T.BETA_O); keep0 = keep0.difference(local(sbox(T.XE_, 9.0, 20, 40), T.BETA_O)).union(stop)      # the corner that stops on the foot rail's end
    skin = HOLE.buffer(5.5).difference(HOLE); land = sbox(160, -7, 173, -3); 
    dom0, dom1 = env.difference(f0).union(keep0), env.difference(f1)
    in0, in1 = G.inside(dom0), G.inside(dom1); UT = 60.0                         # full height from here on
    thick = np.where(G.cx >= UT, 19.9, 6.0); act = np.where(G.cx >= UT, in1, in0) & ~G.inside(HOLE); 
    bore = Point(0, 0).buffer(3.3); solid = (G.inside(keep0) | G.inside(skin) | G.inside(land)) & ~G.inside(bore); act &= ~G.inside(bore); act &= ~(np.hypot(G.cx, G.cy) < 12.7) | solid
    seat = G.inside(LV0.intersection(Point(35, -9).buffer(9.5)))
    pr = np.hypot(G.px, G.py); fix = (pr < 10.4) & (pr > 3)
    near = lambda u0, u1, v0, v1: (G.px > u0) & (G.px < u1) & (G.py > v0) & (G.py < v1)
    import analysis_d as S
    TqD, TqG = S.hand(S.FULL, .35)[1], S.hand(S.FULL, .15)[1]
    Ls = []
    for uc in (116, 128, 140): C = (150 * uc - TqD) / 168; Ls.append([(near(uc - 12, uc + 12, 5.4, 6.9), (0, -150.)), (near(163, 173, -6.9, -5.4), (0, C))])
    Ls.append([(near(116, 140, 5.4, 6.9), (0, -40.))])                                                          # the stroke with a sticky thread, no stop yet
    # pulled open against the open stop, 50 N; the stop's corner sits at the end of the foot rail
    a = math.radians(T.BETA_O); X, Y = T.XE_, 15.3; us = -(X - hub[0]) * math.cos(a) + (Y - hub[1]) * math.sin(a); vs = (X - hub[0]) * math.sin(a) + (Y - hub[1]) * math.cos(a)
    nx, ny = -math.cos(a) * 0 + 0, 0
    d = np.array([-(1) * math.cos(a), 1 * math.sin(a)])    # the rail's end pushes the lever towards -x (world): in (u, v)
    d = np.array([-(-1) * math.cos(a), (-1) * math.sin(a)]); arm = us * d[1] - vs * d[0]; PULL = 30.; Fs = PULL * 128 / abs(arm); sg = -np.sign(arm)
    Ls.append([(near(116, 140, 28.6, 30.4), (0, PULL)), (np.hypot(G.px - us, G.py - vs) < 1.6, tuple(sg * Fs * d))])
    Ls.append([(near(30, 40, -9, -4), (5., 14.))])                                                              # the return spring's push, and a knock
    print("open stop at", round(us, 1), round(vs, 1), "force", round(Fs), "N dir", d * sg, "torque dry", round(TqD))
    P = Problem(G, act, solid, thick, fix, Ls)
    P.mask = (np.hypot(G.cx - us, G.cy - vs) > 4.0)[tuple(P.el.T)].astype(float)          # the pressed spot at the stop itself is not a stress to design by
    now = np.where(G.cx >= 70, G.inside(LV1), G.inside(LV0)) & ~G.inside(bore); nt = np.where(G.cx >= 70, 19.9, 6.0)
    return G, P, dict(now=now, nt=nt, fix=fix, Ls=Ls, LV0=LV0, LV1=LV1, dom0=dom0, dom1=dom1, thick=thick, solid=solid)
def judge(G, mask, thick, fix, Ls):
    """2D check of a finished shape: volume, peak per load case, map"""
    Q = Problem(G, mask, mask, thick, fix, Ls); U = Q.solve(np.ones(Q.n)); vm, _ = Q.stress(U); return Q.vol.sum(), vm.max(0), (Q.F * U).sum(0), Q, vm
def picture(G, P, r, vm, fn, vmax=10):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    I = np.full(P.act.shape, np.nan); I[P.act] = r; W = np.full(P.act.shape, np.nan); W[P.act] = np.where(r > .5, vm.max(1), np.nan); ex = [G.x0, G.x0 + G.nx * G.h, G.y0, G.y0 + G.ny * G.h]
    fig, ax = plt.subplots(2, 1, figsize=(16, 2 * 16 * G.ny / G.nx + 1)); ax[0].imshow(I.T, origin="lower", cmap="Greys", extent=ex); ax[1].imshow(W.T, origin="lower", cmap="turbo", vmin=0, vmax=vmax, extent=ex); plt.tight_layout(); plt.savefig(fn, dpi=60); plt.close()
if __name__ == "__main__":
    import sys, pickle
    h = .7; G, P, X = lever(h); print(P.n, "elements", P.N, "dof; domain", round(P.vol.sum(), 1), "cm3, always solid", round(P.vol[~P.free].sum(), 1))
    if 0: v, pk, cp, Q, vm = judge(G, X["now"], X["nt"], X["fix"], X["Ls"]); print("present: vol", round(v, 1), "peaks", pk.round(1), "comp", cp.round(0)); picture(G, Q, np.ones(Q.n), vm, "lever_now.png")
    for V in map(float, sys.argv[1].split(",")):
        t0 = time.time(); x, r, hs, sn = optimise(P, V, iters=int(sys.argv[2]), log=40); vm, _ = P.stress(P.solve(r)); print(f"V {V}: vol {hs[-1][4]:.1f} peaks {(vm * ((r > .5) * P.mask)[:, None]).max(0).round(1)} comp {(P.F * P.solve(r)).sum(0).round(0)}  {time.time() - t0:.0f} s", flush=True)
        pickle.dump(dict(V=V, x=x, r=r, hist=hs, snaps=sn, act=P.act, h=h), open(f"lever_{V:.0f}.pkl", "wb")); picture(G, P, r, vm, f"lever_{V:.0f}.png")
