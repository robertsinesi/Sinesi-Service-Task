"""Straight slant, curves and filing errors compared with the beam model (net sections as built)."""
import numpy as np, json, bars_c as B, tool_c as T
from scipy.optimize import minimize
F=json.load(open("analysis_c.json"))["FULL"]; X=B.X; wf,wb=B.w_front(X),B.w_back(X)
wf=np.where((X>-5)&(X<43.5),16.7,wf)
def ev(tf,tb):
    _,cf,sf=B.solve(tf,wf,1); _,cb,sb=B.solve(tb,wb,0); return F*sf.max(),X[sf.argmax()],F*sb.max(),72.4*(cf+cb),B.gap_open(tf),B.gap_back(tb),B.mass(tf,tb)
def show(n,tf,tb): r=ev(tf,tb); print(f"{n:46s} front {r[0]:5.1f} at {r[1]:6.1f} back {r[2]:5.1f}  flex {r[3]:.2f}  next board {r[4]:.2f}  behind {r[5]:.2f}  {r[6]:.0f} g"); return r
show("straight slant (now)",B.tap,B.tap); show("old curved back",B.arcF,B.arcB)
# best smooth curve that keeps the slant's gaps: knots, monotone
K=np.array([-104,-60,-45,-25,-5,15,43,64,88.])
g0,gb0=B.gap_open(B.tap),B.gap_back(B.tap)
def prof(q): return np.interp(X,K,q)
def cost(q):
    t=prof(q); _,c,s=B.solve(t,wf,1); g=B.gap_open(t); return F*s.max()+ 30*c*72.4 +1e3*max(0,g0-g)**2+1e2*np.sum(np.clip(np.diff(q)[2:],0,None)**2)+1e3*np.sum(np.clip(q-7.9375,0,None)**2)+1e3*np.sum(np.clip(3.2-q,0,None)**2)
best=None
for s in range(4):
    r=minimize(cost,np.array([T.bar_t(k) for k in K])+np.random.default_rng(s).normal(0,.1,len(K)),method="Nelder-Mead",options=dict(maxiter=6000,xatol=1e-3,fatol=1e-4))
    if best is None or r.fun<best.fun: best=r
print("best front curve", dict(zip(K,best.x.round(2)))); show("best front curve with the same gap",prof(best.x),B.tap)
for e in (-.5,-.3,.3): show(f"slant sanded {e:+.1f} mm off everywhere past -45",np.where(X>-45,B.tap+e,B.tap),np.where(X>-45,B.tap+e,B.tap))
show("dip of 0.5 mm over 20 mm at the notch",B.tap-.5*np.exp(-((X-5)/10)**2),B.tap); show("dip of 0.5 mm at the hub",B.tap-.5*np.exp(-((X+35)/10)**2),B.tap-.5*np.exp(-((X+35)/10)**2))
A=lambda t:float(np.trapezoid(7.9375-t,X)*25.4/1000); print("steel to take off per bar: slant %.1f cm3, %.0f g; curve %.1f cm3"%(A(B.tap),A(B.tap)*7.85,A(prof(best.x))))
