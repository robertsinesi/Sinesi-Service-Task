import numpy as np, contextlib, io
with contextlib.redirect_stdout(io.StringIO()): exec(open('study.py').read())
T0={'3/16':4.7625,'1/4':6.35,'5/16':7.9375}
def taper(t0,x1,s,tmin=2.5): return np.maximum(np.where(X<x1,t0,t0-s*(X-x1)),tmin)
def back_gap(t):   # to the card on the board behind (21.3 mm pitch), KiCad heights
    z=21.3-np.where((X>-.8)&(X<.1),7.6,np.where((X>16.5)&(X<22.6),8.353,np.where((X>30)&(X<37.6),8.45,np.where((X>35)&(X<40.3),7.6,np.where((X>8)&(X<50),7.05,np.where(X>-5.9,6.6,0))))))
    g=z-6.1-t; m=X>-5.9; return g[m].min(),X[m][g[m].argmin()]
rows=[]
def rep(nm,tf,tb,rho=7.85):
    Mf,cf,sf=solve(tf,width_front(X),205e3); Mb,cb,sb=solve(tb,width_back(X),205e3,False)
    g=gap_open(tf); m=X>=0; gb,xb=back_gap(tb)
    mass=(np.sum(tf*width_front(X))+np.sum(tb*width_back(X)))*dx*1e-3*rho + 9*25.4*(tf[0]+tb[0])*1e-3*rho
    print(f"{nm:44s} flex {72.4*(cf+cb):.2f} mm | front {82*sf.max():5.1f} MPa @{X[sf.argmax()]:.0f} back {82*sb.max():5.1f} @{X[sb.argmax()]:.0f} | next board {g[m].min():.2f} @{X[m][g[m].argmin()]:.0f} tip {g[-1]:.2f} | behind {gb:.2f} @{xb:.0f} | {mass:.0f} g")
f3=np.full_like(X,4.7625); rep('flat 3/16 (as delivered)',f3,f3)
rep('flat 1/4 (does not fit)',f3*0+6.35,f3*0+6.35)
rep('5/16 arc, tangent at hinge',tf,np.minimum(tf,7.9375-np.maximum(X+45,0)*.0382))
for t in('1/4','5/16'):
    for s,x1 in((.0276,-45.6),(.0382,-45),(.034,-45),(.0382,-30)):
        if t=='1/4': x1=x1+30
        rep(f'{t} straight taper {s} from {x1:.0f}, both',taper(T0[t],x1,s),taper(T0[t],x1,s))
# sagging circle: hump centred on the hub
for R in(1200,1600,2000):
    h=np.where(X<-45,7.9375,7.9375-(X+45)**2/(2*R)); rep(f'5/16 curved forward of hub R {R}',np.maximum(h,2.5),np.maximum(h,2.5))
