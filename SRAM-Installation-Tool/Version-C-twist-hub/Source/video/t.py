import cv2, numpy as np, scene as S, tool_c as T, crate as C
F=S.Frame(960,540); ims=[]
F.board(False); t=C.place(F,13); print('anchor',t, [ (n) for n in S.CRATE if 'SRAM' in n][:3])
print({g:(np.min([C.CR[n][1] for n in C.CR if C.CR[n][0]==g],0)-t, np.max([C.CR[n][2] for n in C.CR if C.CR[n][0]==g],0)-t) for g in ("Rack","Front section","Motherboards","RHIC","Fanout (new)")})
F.pose(beta=T.BETA_O,dx=-60,card="jaw"); c=F.c[0]; c["ao_r"]=30
for eye,at,fov,lr in (((-1500,2200,700),(0,-100,0),34,1300),((-500,1000,350),(0,-60,-30),30,600),((-260,430,190),(0,20,0),30,260),((230,460,160),(-10,30,0),30,260)):
    F.cam(eye,at,fov=fov,lr=lr,world=False); ims.append(F.draw())
cv2.imwrite('t1.png',np.vstack([np.hstack(ims[:2]),np.hstack(ims[2:])]))
