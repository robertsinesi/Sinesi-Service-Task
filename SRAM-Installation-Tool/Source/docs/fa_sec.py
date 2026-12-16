"""General section properties of a solid cut by an axis-aligned plane: area, centroid, second moments (both in-plane axes and product),
so a stress can be found for any combination of normal force and two bending moments (sigma at every vertex of the cut)."""
import numpy as np
from build123d import Box, Pos

def cut(sol, normal, pos, region=None):
    k = "xyz".index(normal); th = 0.02
    slab = Pos(*[pos if i == k else 0 for i in range(3)]) * Box(*[th if i == k else 4000 for i in range(3)])
    if region is not None:
        lo, hi = region
        c = [(lo[i] + hi[i]) / 2 for i in range(3)]; d = [hi[i] - lo[i] for i in range(3)]
        slab = slab & (Pos(*c) * Box(*d))
    s = sol & slab
    if s is None or s.volume == 0:
        return None
    faces = [f for f in s.faces() if abs(abs([f.normal_at().X, f.normal_at().Y, f.normal_at().Z][k]) - 1) < 1e-6
             and [f.center().X, f.center().Y, f.center().Z][k] > pos]
    o = [i for i in range(3) if i != k]
    A = Sa = Sb = Iaa = Ibb = Iab = 0.0; pts = []
    for f in faces:
        Vt, T = f.tessellate(0.002, 0.05)
        P = np.array([[v.X, v.Y, v.Z] for v in Vt])[:, o]
        pts.append(P)
        for t in T:
            (a1, b1), (a2, b2), (a3, b3) = P[t[0]], P[t[1]], P[t[2]]
            ar = abs((a2 - a1) * (b3 - b1) - (a3 - a1) * (b2 - b1)) / 2
            A += ar; Sa += ar * (a1 + a2 + a3) / 3; Sb += ar * (b1 + b2 + b3) / 3
            Iaa += ar / 6 * (a1*a1 + a2*a2 + a3*a3 + a1*a2 + a2*a3 + a3*a1)
            Ibb += ar / 6 * (b1*b1 + b2*b2 + b3*b3 + b1*b2 + b2*b3 + b3*b1)
            Iab += ar / 12 * (2*a1*b1 + 2*a2*b2 + 2*a3*b3 + a1*b2 + a2*b1 + a1*b3 + a3*b1 + a2*b3 + a3*b2)
    ca, cb = Sa / A, Sb / A
    Iaa -= A * ca * ca; Ibb -= A * cb * cb; Iab -= A * ca * cb
    P = np.vstack(pts)
    return dict(axes="".join("xyz"[i] for i in o), A=A, ca=ca, cb=cb, Iaa=Iaa, Ibb=Ibb, Iab=Iab, pts=P,
                ext=[[float(P[:, 0].min()), float(P[:, 0].max())], [float(P[:, 1].min()), float(P[:, 1].max())]])

def stress(s, N=0.0, Ma=0.0, Mb=0.0):
    """Max |sigma| over the cut for normal force N and 'bending moments' Ma, Mb defined as: sigma = N/A + (bending that varies linearly in a and b).
    Ma = moment whose stress varies along a (i.e. sum F*(a lever) ...): sigma = N/A + (Ma*Ibb - Mb*Iab)/D * (a-ca) + (Mb*Iaa - Ma*Iab)/D * (b-cb)."""
    D = s["Iaa"] * s["Ibb"] - s["Iab"] ** 2
    a = s["pts"][:, 0] - s["ca"]; b = s["pts"][:, 1] - s["cb"]
    sig = N / s["A"] + (Ma * s["Ibb"] - Mb * s["Iab"]) / D * a + (Mb * s["Iaa"] - Ma * s["Iab"]) / D * b
    return float(np.abs(sig).max())

def sig_loads(s, normal, pos, loads, side=+1):
    """Normal stress (max |sigma|) at cut s (normal axis, plane coordinate pos) from the loads on the free body on the `side` of the cut
    (+1: coordinate > pos). loads = [((x, y, z), (Fx, Fy, Fz))]. Also returns the shear force in the plane (for tau ~ V/A)."""
    k = "xyz".index(normal); o = [i for i in range(3) if i != k]
    ek = np.zeros(3); ek[k] = side
    C = np.zeros(3); C[k] = pos; C[o[0]] = s["ca"]; C[o[1]] = s["cb"]
    F = sum((np.array(f, float) for _, f in loads), np.zeros(3))
    M = sum((np.cross(np.array(p, float) - C, np.array(f, float)) for p, f in loads), np.zeros(3))
    ea = np.zeros(3); ea[o[0]] = 1; eb = np.zeros(3); eb[o[1]] = 1
    N = float(F @ ek); Ma = float(M @ np.cross(ea, ek)); Mb = float(M @ np.cross(eb, ek))
    V = float(np.hypot(F[o[0]], F[o[1]]))
    return dict(sig=stress(s, N, Ma, Mb), N=N, Ma=Ma, Mb=Mb, V=V, tau=V / s["A"], A=s["A"])
