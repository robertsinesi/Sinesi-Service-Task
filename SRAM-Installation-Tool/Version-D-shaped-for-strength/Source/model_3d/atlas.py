"""one light-map layout for all parts: every surface gets its own place, at the same scale"""
import sys, time, numpy as np, contextlib, io, xatlas, json
def pack(items, res, pad=3, name=""):
    """items: (V, N, U, F); returns the same with a second set of coordinates"""
    t0 = time.time(); A = xatlas.Atlas()
    for V, N, U, F in items: A.add_mesh(V.astype("f4"), F.astype("u4"), N.astype("f4"))
    c = xatlas.ChartOptions(); c.max_iterations = 1; c.normal_deviation_weight = 2.0; c.max_cost = 4.0; p = xatlas.PackOptions(); p.resolution = res; p.padding = pad; p.bilinear = True; p.bruteForce = False; p.rotate_charts = True; A.generate(c, p); out = []
    for i, (V, N, U, F) in enumerate(items): vm, f, uv = A[i]; out.append((V[vm], N[vm], U[vm], uv.astype("f4"), f.astype("i4")))
    print(name, "atlas", A.width, A.height, "pages", A.atlas_count, "charts", A.chart_count, "used %.0f%%" % (100 * A.utilization), "texels/unit %.2f" % A.texels_per_unit, round(time.time() - t0), "s", flush=True); return out, A.width, A.height, A.texels_per_unit
if __name__ == "__main__":
    with contextlib.redirect_stdout(io.StringIO()): import build as B
    L, items = [], []
    for p in B.J["parts"]:
        by = {}
        for q in p["prims"]:
            for m, v, n, uv, i in B.split_prim(p, q):
                if len(i): by.setdefault(m, []).append(B.compact(v, n, uv, i))
        for m, S in by.items():
            V, N, U, F, k = [], [], [], [], 0
            for v, n, u, i in S: V.append(v); N.append(n); U.append(u); F.append(i + k); k += len(v)
            V, N, U, F = map(np.concatenate, (V, N, U, F)); K = np.round(np.concatenate([V / 1e-3, N / 4e-3, U / 1e-4], 1)).astype(np.int64); _, ix, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); F = inv.reshape(-1)[F]; a = np.linalg.norm(np.cross(V[ix][F[:, 1]] - V[ix][F[:, 0]], V[ix][F[:, 2]] - V[ix][F[:, 0]]), axis=1); F = F[a > 1e-9]; L.append((p["name"], p["group"], m)); items.append((V[ix], N[ix], U[ix], F))
    out, w, h, d = pack(items, int(sys.argv[1]), name=B.VER); np.savez(B.BD + "atlas.npz", w=w, h=h, meta=json.dumps(L), **{f"{k}{i}": a for i, o in enumerate(out) for k, a in zip(("v", "n", "u", "l", "f"), o)}); print("vertices", sum(len(o[0]) for o in out), "from", sum(len(i[0]) for i in items))
