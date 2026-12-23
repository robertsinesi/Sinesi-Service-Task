"""Assembly: front bar (jaw block, latch, pads on it) lowered onto the hub while the lever turns; bars level; foot rail not on yet."""
import tool_d as T, check_d as C, numpy as np, manifold3d as mf
from build123d import Pos
FR=[n for n,p in T.PARTS.items() if p["g"] in("front","latch") and n not in("Jaw block","Latch spring")]
C.thread(T.SEATED); L,J=C._MC["Lever with twist hub"],C._MC["Jaw block"]
bad=0
for d in (0,.5,1,1.77,2.5,3.5,4.5,5.2,6,8,12,20,30):
    b=T.BETA_S+min(d,5.6)/T.LEAD*360; lev=T.moving("Lever with twist hub",(0,b))
    v=(L.transform(C.m34(lev))^J.translate([0,0,d])).volume(); ls=lev*T.PARTS["Lever with twist hub"]["s"]
    o=[(n,round(x,2)) for n in FR if (x:=C.vol(ls,Pos(0,0,d)*T.PARTS[n]["s"]))>.05]
    st=[(n,m,round(x,2)) for n in FR+["Jaw block"] for m in ("Body with fixed grip","Pivot top screw 6-32 x 3/16 and washer","Back bar","Pivot standoff 6-32 x 3/8") if (x:=C.vol(Pos(0,0,d)*T.PARTS[n]["s"],T.PARTS[m]["s"]))>.05]
    lb=round(C.vol(ls,T.PARTS["Body with fixed grip"]["s"]),2); bad+=v>.3 or bool(o) or bool(st) or lb>.05
    print(f"{d:5.1f} mm up, lever {b:5.1f} deg: thread {v:.2f} mm3, lever/front {o}, front/back {st}, lever/body {lb}")
print("bad",bad)
