"""Loading a card into the open jaw on the bench: in from below under the lower rail, up to the pads, forward into the far hook, latch released."""
import tool_d as T, check_d as C
from build123d import Pos
S={n:T.moving(n,T.OPEN,latch=1)*p["s"] for n,p in T.PARTS.items()}
bad=0
path=[(-1.3,y,-2.75) for y in (-34,-28,-22,-17,-13,-10,-7,-5,-3,-2,-1,0)]+[(-1.3,0,z) for z in (-2.2,-1.6,-1.0,-.4)]+[(x,0,-.4) for x in (-.8,-.4,0)]
base=T.moving("card",T.OPEN,"hooks"); z0=T.LEDGE-T.S
jaw=T.moving("Front bar",T.OPEN)
for d in path:
    card={k:jaw*Pos(*d)*s for k,s in T.CARD.items()}
    out=[(n,k,round(C.vol(s,q),2)) for n,s in S.items() for k,q in card.items() if C.vol(s,q)>.05]
    bad+=bool(out); print(d,out or 'clear')
print('bad',bad)
