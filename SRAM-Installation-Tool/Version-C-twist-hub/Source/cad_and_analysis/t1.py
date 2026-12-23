import sys; sys.path.insert(0,'/home/claude/c')
import tool_c as T, check_c as C, math, time
print('beta open',T.BETA_O,'seated',T.BETA_S,'gapc',T.GAPC)
S=T.SEATED
for d in (-.3,-.05,0,.02,.05,.1): print('ring up',d, round(C.thread(S,d),3), end=' | ')
print()
for b in (T.BETA_O,49,46,43,40,T.BETA_S):
    p=(C.phi_of(b),b); print(round(b,1), 'phi %.4f'%p[0], [ (d,round(C.thread(p,d),2)) for d in (-.4,-.2,-.1,0,.05,.1,.2)])
print('shut',C.thread(T.SHUT))
L=T.PARTS["Lever with twist hub"]["s"]; FR=T.PARTS["Foot rail"]["s"]
for b in (30,T.BETA_S,45,T.BETA_O-.3,T.BETA_O,T.BETA_O+1): print('lever/foot',round(b,1),round(C.vol(T.moving("Lever with twist hub",(0,b))*L,FR),3))
