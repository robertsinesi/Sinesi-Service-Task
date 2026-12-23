from topo import *; from dom2 import *
import analysis_d as S
FXA = math.radians(T.GF)
def f2w(s, v): return T.fix(s, v)
def frr(s0, v0, s1, v1, r):      # rounded rectangle in the grip's own frame, returned in world coordinates
    p = sbox(s0 + r, v0 + r, s1 - r, v1 - r).buffer(r); a = FXA; c, q = math.cos(a), math.sin(a); return af.affine_transform(p, [-c, q, q, c, T.G0[0], T.G0[1]])
HOLE = frr(35, -29.5, 86, -7, 8.0)
def body(h=.7):
    B = bod; low, high = B[0.0].union(B[3.0]).difference(Point(*T.LSP).buffer(5.5)), B[9.0].union(B[13.5])
    G = Grid(-196.0, -13.0, -61.0, 78.0, h); fb0 = body_forbidden(0, .8); fb1 = body_forbidden(1, .8)
    top = Polygon([f2w(-40, 7), f2w(94, 7), f2w(94, 60), f2w(110, 60), f2w(110, -60), f2w(-40, -60)])                      # room for the hand between the grips: nothing above the grip's top line but the stop post
    env = Polygon([(-114, -11.1), (-87, -11.1), (-87, 14.3), f2w(2, 7), f2w(94, 7), f2w(94, T.on_lever(94)), f2w(104, T.on_lever(104)), f2w(104, 0), f2w(100, -14), f2w(92, -35.5), f2w(40, -35.5), (-132, -11.1)])
    right = low.intersection(sbox(-86.9, -20, -50, 30))                                                                          # spring posts between the bars: as they are
    blockz = sbox(-116, -30, -77, T.YB1 + 1.2)                                                                                   # over the bars' rear end: only 10.6 mm high
    dom = env.difference(fb1).union(right); pk = [Point(T.XR, y).buffer(5.1) for y in T.YH] + [Point(*q).buffer(2.8) for q in T.BODY_SCR]; holes = unary_union(pk + [HOLE])
    keep = unary_union([p.buffer(3.0) for p in pk] + [right]); skin = HOLE.buffer(5.5).difference(HOLE); la = Polygon([f2w(94.0, T.on_lever(94)), f2w(104, T.on_lever(104)), f2w(104, T.on_lever(104) - 5), f2w(94.0, T.on_lever(94) - 5)])
    # clamp faces on the bar
    thick = np.where(G.inside(blockz), 10.6, 20.1); thick = np.where(G.cx > -87, 7.0, thick)
    act = G.inside(dom) & ~G.inside(holes); solid = (G.inside(keep) | G.inside(skin) | G.inside(la)) & ~G.inside(holes) & (G.inside(env) | G.inside(right))
    fix = np.min([np.hypot(G.px - x, G.py - y) for x, y in T.BODY_SCR], axis=0) < 5.2
    d = np.array([-math.cos(FXA), math.sin(FXA)]); n = np.array([math.sin(FXA), math.cos(FXA)]); s = (G.px - T.G0[0]) * d[0] + (G.py - T.G0[1]) * d[1]; v = (G.px - T.G0[0]) * n[0] + (G.py - T.G0[1]) * n[1]
    b = math.radians(T.BETA_C); nl = np.array([math.sin(b), math.cos(b)]); lvv = (G.px - hub[0]) * nl[0] + (G.py - hub[1]) * nl[1]
    near = lambda s0, s1, v0, v1: (s > s0) & (s < s1) & (v > v0) & (v < v1); TqD = S.hand(S.FULL, .35)[1]; Ls = []
    postm = (s > 95) & (s < 103) & (lvv < -T.HG - .1) & (lvv > -T.HG - 1.6)
    for sc, uc in ((48, 116), (60, 128), (72, 140)): C = (150 * uc - TqD) / 168; Ls.append([(near(sc - 13, sc + 13, -6.9, -5.4), tuple(150 * n)), (postm, tuple(-C * nl))])
    Ls.append([(near(47, 73, -6.9, -5.4), tuple(40 * n))])                                    # the stroke with a sticky thread
    Ls.append([(near(47, 73, -31.1, -29.6), tuple(-30 * n))])                                 # pulled open
    rs = np.hypot(G.px - T.RS_B[0], G.py - T.RS_B[1]) < 3; Ls.append([(rs, (14., 5.))])
    now = np.where(G.inside(blockz) | (G.cx > -87), G.inside(low), G.inside(high)) & ~G.inside(holes); P = Problem(G, act, solid, thick, fix, Ls)
    return G, P, dict(pockets=pk, keep=keep.intersection(env.union(right)), land=la, env=env, right=right, now=now, nt=thick, fix=fix, Ls=Ls, thick=thick, solid=solid, dom=dom, holes=holes)
if __name__ == "__main__":
    import sys, pickle; from lever_setup import judge, picture
    h = .7; G, P, X = body(h); print(P.n, "elements", P.N, "dof; domain", round(P.vol.sum(), 1), "cm3, always solid", round(P.vol[~P.free].sum(), 1))
    v, pk, cp, Q, vm = judge(G, X["now"], X["nt"], X["fix"], X["Ls"]); print("present: vol", round(v, 1), "peaks", pk.round(1), "comp", cp.round(0)); picture(G, Q, np.ones(Q.n), vm, "body_now.png")
    for V in map(float, sys.argv[1].split(",")) if sys.argv[1] != "0" else []:
        t0 = time.time(); x, r, hs, sn = optimise(P, V, iters=int(sys.argv[2]), log=40); vm, _ = P.stress(P.solve(r)); print(f"V {V}: vol {hs[-1][4]:.1f} peaks {(vm * (r > .5)[:, None]).max(0).round(1)} comp {(P.F * P.solve(r)).sum(0).round(0)}  {time.time() - t0:.0f} s", flush=True)
        pickle.dump(dict(V=V, x=x, r=r, hist=hs, snaps=sn, act=P.act, h=h), open(f"body_{V:.0f}.pkl", "wb")); picture(G, P, r, vm, f"body_{V:.0f}.png")
