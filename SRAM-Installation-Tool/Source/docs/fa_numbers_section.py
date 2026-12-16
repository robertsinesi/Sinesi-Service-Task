import numpy as np
from build123d import Box, Pos
def section(sol, normal, pos, bend):
    """Section of a solid cut by the plane `normal` = pos ('x' or 'z').  Returns area, centroid along `bend`
    ('z' or 'x', the coordinate the bending stress varies with), second moment about the centroidal axis, extreme fibre
    distances and the extent of the cut.  Exact for straight edges (tessellated faces)."""
    k = "xyz".index(normal); b = "xyz".index(bend)
    th = 0.02
    slab = Pos(*[pos if i == k else 0 for i in range(3)]) * Box(*[th if i == k else 2000 for i in range(3)])
    s = sol & slab
    if s is None or s.volume == 0:
        return None
    faces = [f for f in s.faces() if abs(abs([f.normal_at().X, f.normal_at().Y, f.normal_at().Z][k]) - 1) < 1e-6
             and [f.center().X, f.center().Y, f.center().Z][k] > pos]
    A = S = I0 = 0.0; lo, hi = 1e9, -1e9; ext = [[1e9, -1e9], [1e9, -1e9], [1e9, -1e9]]
    for f in faces:
        Vt, T = f.tessellate(0.002, 0.05)
        for t in T:
            P = [[Vt[i].X, Vt[i].Y, Vt[i].Z] for i in t]
            o = [i for i in range(3) if i != k]
            (u1, w1), (u2, w2), (u3, w3) = [(p[o[0]], p[o[1]]) for p in P]
            a = abs((u2 - u1) * (w3 - w1) - (u3 - u1) * (w2 - w1)) / 2
            c1, c2, c3 = [p[b] for p in P]
            A += a; S += a * (c1 + c2 + c3) / 3; I0 += a / 6 * (c1 * c1 + c2 * c2 + c3 * c3 + c1 * c2 + c2 * c3 + c3 * c1)
            for p in P:
                lo, hi = min(lo, p[b]), max(hi, p[b])
                for i in range(3):
                    ext[i] = [min(ext[i][0], p[i]), max(ext[i][1], p[i])]
    cg = S / A; I = I0 - A * cg * cg
    return dict(A=A, cg=cg, I=I, c_hi=hi - cg, c_lo=cg - lo, Z=I / max(hi - cg, cg - lo), ext=ext)


