"""Pictures for the proposal, from the same scenes"""
import cv2, numpy as np, scene as S, tool_c as T, crate as C, video as V
from draw2d import *
OUT="/mnt/user-data/outputs/Version C - twist hub/Pictures/"
def pic(k, t, chip=False):
    s=V.SCN[k]; F=V.Fr(1920,1080); c=s.chip; p=s.draw(F,t); return p.out().copy()
def save(n, im): cv2.imwrite(OUT+n, im, [cv2.IMWRITE_PNG_COMPRESSION, 6]); print(n, im.shape)
# hero
F=S.Frame(1920,1080); V.plain(F); F.pose(beta=T.BETA_O,card="jaw"); F.floor(-62); F.cam((-290,190,430),(-52,30,0),fov=25,lr=210); save("1_tool_open_with_card.png",F.draw())
save("2_cutaway_hub.png",pic("04",10.0)[60:]); save("3_force_limit.png",pic("05",14.0)[100:980]); save("10_tapered_bars.png",pic("12",21.7)[0:930]); save("11_tool_closed.png",(lambda F:(V.plain(F),F.pose(beta=T.BETA_S,card="jaw"),F.floor(-62),F.cam((-230,230,430),(-52,24,0),fov=24,lr=210),F.draw())[-1])(S.Frame(1920,1080))); save("4_pads_and_clearances.png",pic("06",13.0)[100:960]); save("5_exploded.png",pic("03",8.4))
# in the crate, board 97
F=S.Frame(1920,1080); F.board(False); C.place(F,13); F.c[0]["ao_r"]=14
for n in S.CRATE:
    g=S.META[S.IDX[n]]["cg"]
    if g in ("Ribbon & HV cables","Network & fiber cables","Harness (new)","Fanout (new)","Fiber tray & patch panel"): F.O[S.IDX[n]]["visible"]=0
    if g=="SRAM card (new)" and not n.endswith("s13"): F.show(n,True,col="#ff8a1f",emis=.35)
F.pose(beta=T.BETA_S,card="board",force=60); F.cam((-330,500,300),(5,40,18),fov=30,lr=330,world=False); p=Pen(F.draw())
p.label("Tool on board 97", V.P(F,F.on("Lever with twist hub",T.lev(150,8,T.BETA_S)+(8,)),False),(520,150),1); save("6_in_the_crate_board_97.png",p.out().copy())
def panel(ims, cols, w=960):
    h=int(w*9/16); ims=[cv2.resize(i,(w,h),interpolation=cv2.INTER_AREA) for i in ims]; rows=[]; pad=8
    for i in range(0,len(ims),cols): rows.append(np.hstack(sum([[x,np.full((h,pad,3),255,np.uint8)] for x in ims[i:i+cols]],[])[:-1])); rows.append(np.full((pad,rows[0].shape[1],3),255,np.uint8))
    return np.vstack(rows[:-1])
save("7_assembly_steps.png",panel([pic("09",t) for t in (2.6,5.7,6.55,9.9,12.3,14.55)],2))
save("8_putting_a_card_on.png",panel([pic("07",t) for t in (4.0,11.6,15.0,19.4,24.9,27.0)],2))
save("9_taking_a_card_off.png",panel([pic("08",t) for t in (3.6,9.0,14.0,17.2)],2))
