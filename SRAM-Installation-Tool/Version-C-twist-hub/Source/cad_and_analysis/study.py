import numpy as np, math
XH,XR,xJ=-40.,-104.,64.; xA,xB=52.5,79.75; fB=(xJ-xA)/(xB-xA); fA=1-fB
X=np.linspace(XR,88,1921); dx=X[1]-X[0]
def width_front(x):
    w=np.full_like(x,25.4); w[(x>-5)&(x<43.5)]=14.3+2.4
    d=np.abs(x-XH); m=d<4; w[m]-=2*np.sqrt(16-d[m]**2)
    for q in(-52.3,-27.7): d=np.abs(x-q); m=d<1.45; w[m]-=4*np.sqrt(1.45**2-d[m]**2)
    d=np.abs(x-80); m=d<2; w[m]-=4*np.sqrt(4-d[m]**2); return w
def width_back(x):
    w=np.full_like(x,25.4); d=np.abs(x-XH); m=d<1.9; w[m]-=2*np.sqrt(1.9**2-d[m]**2)
    for q in(-93.,): d=np.abs(x-q); m=d<2.25; w[m]-=4*np.sqrt(2.25**2-d[m]**2)
    return w
def solve(t,w,E,front=True):
    I=w*t**3/12; W=w*t**2/6
    # unit card force: moment (card side) and hub
    F=1.0; Fh=F*(xJ-XR)/(XH-XR); Rr=Fh-F
    M=np.where(X>xB,0,np.where(X>xA,fB*(xB-X),F*(xJ-X)))
    if front:  # hub spread on two screw rows
        for q in(-52.3,-27.7): M=M-np.where(X<q,Fh/2*(q-X),0)
    else: M=M-np.where(X<XH,Fh*(XH-X),0)
    k=M/(E*I); th=np.concatenate([[0],np.cumsum((k[1:]+k[:-1])/2*dx)]); y=np.concatenate([[0],np.cumsum((th[1:]+th[:-1])/2*dx)])
    yh=np.interp(XH,X,y) if not front else .5*(np.interp(-52.3,X,y)+np.interp(-27.7,X,y)); y0=y[0]
    s=(yh-y0)/(XH-XR); y=y-y0-s*(X-XR)
    c=fA*np.interp(xA,X,y)+fB*np.interp(xB,X,y); return M,abs(c),np.abs(M)/W
def gap_open(t,phi=.0276): return 19.7-1.0-(8.35+t+phi*(X-XR))
flat=np.full_like(X,4.7625)
def arcf(tmax,x0,R): return np.where(X<x0,tmax,tmax-(X-x0)**2/(2*R))
prof={'flat 3/16':(flat,flat)}
tf=arcf(7.9375,-95.6,3685)
tb=np.maximum(np.where(X<-45,7.9375,7.9375-(X+45)**2/(2*602)),4.7625)
prof['curved from 5/16']=(tf,tb)
for nm,(a,b) in prof.items():
    for mat,E in(('steel',205e3),('6061',69e3)):
        Mf,cf,sf=solve(a,width_front(X),E); Mb,cb,sb=solve(b,width_back(X),E,False)
        g=gap_open(a); m=X>=0
        print(f"{nm:18s} {mat:6s} flex/N front {cf*1e3:.2f} back {cb*1e3:.2f} um -> {72.4*(cf+cb):.2f} mm at 72 N; peak nominal stress at 82 N: front {82*sf.max():.0f} at {X[sf.argmax()]:.0f}, back {82*sb.max():.0f} at {X[sb.argmax()]:.0f}; gap open min {g[m].min():.2f} at {X[m][g[m].argmin()]:.0f}, tip {g[-1]:.2f}; notch {82*np.interp(-4.5,X,sf):.0f}")
