"""The lever against every part near it, from open to shut: smallest distance and overlap (mm, mm3)"""
import tool_c as T, check_c as C
L=T.PARTS["Lever with twist hub"]["s"]
for f in (1,.85,.7,.5,.3,.15,0,-1):
    pose=T.SHUT if f<0 else (T.PHI_OPEN*f,T.BETA_S+(T.BETA_O-T.BETA_S)*f); l=T.moving("Lever with twist hub",pose)*L; o=[]
    for n in ("Foot rail","Front bar","Latch slide with finger tab","Jaw block","Body with fixed grip"):
        q=T.moving(n,pose)*T.PARTS[n]["s"]; o.append((n[:9],round(l.distance_to(q),2),round(C.vol(l,q),2)))
    print(f,o,flush=True)
