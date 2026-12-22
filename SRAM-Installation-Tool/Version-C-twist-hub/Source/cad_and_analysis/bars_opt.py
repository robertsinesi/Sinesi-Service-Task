import numpy as np, bars_c as B, tool_c as T, json
X=B.X; F=78.85
def lam(base, dbl, x1, comp=True):
    t=np.full_like(X,base); d=np.where(X<x1,dbl,0.)
    if comp: return t+d, None
    return (t**3+d**3)**(1/3), t   # equivalent thickness for stiffness when the two only lie on each other
def ev(name,tf,tb,ts=None,outer=None):
    Mf,cf,sf=B.solve(tf,B.w_front(X),1); Mb,cb,sb=B.solve(tb,B.w_back(X),0)
    if ts is not None:   # unbonded: stress in the thicker leaf = M t/ (2 I)
        If=B.w_front(X)*tf**3/12; Ib=B.w_back(X)*tb**3/12; sf=np.abs(Mf)*ts/2/If; sb=np.abs(Mb)*ts/2/Ib
    o=outer if outer is not None else tf
    print(f"{name:46s} front {F*sf.max():5.0f} at x {X[sf.argmax()]:6.1f}  back {F*sb.max():5.0f} at {X[sb.argmax()]:6.1f}  flex72 {72.4*(cf+cb):.2f}  gap {B.gap_open(o):.2f} behind {B.gap_back(o):.2f}  mass {B.mass(o,o):.0f}")
ev("flat 3/16",B.flat,B.flat); ev("taper 5/16",B.tap,B.tap)
st=np.where(X<-1,7.9375,4.7625); ev("step milled 5/16->3/16 at -1",st,st)
for d,n in ((3.175,"1/8"),(4.7625,"3/16")):
    for x1 in (-1,-6,-10,-14):
        t,_=lam(4.7625,d,x1); ev(f"3/16 + {n} strip to x={x1}, glued",t,t)
    t,s=lam(4.7625,d,-10,False); o,_=lam(4.7625,d,-10); ev(f"3/16 + {n} strip to -10, glue failed",t,t,np.full_like(X,4.7625),o)
# shear in the glue line
for d in (3.175,4.7625):
    h=4.7625+d; V=max(F, F*104/64); tau=V*(25.4*d*(4.7625/2+d/2+(h/2-(4.7625+d)/2)))/1
    I=25.4*h**3/12; Q=25.4*d*(h/2-d/2); print("glue shear",d, round(V*Q/(I*25.4),2),"MPa; force to carry in the strip at the hub", round(F*104*Q/I))
