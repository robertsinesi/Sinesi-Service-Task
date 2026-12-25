"""Pictures for the proposal, from the film's scenes and the same detailed model: VER=C RES=2560x1440 SAMPLES=12 python3 pics.py outdir [names]"""
import sys, os, cv2, numpy as np, scene as S, tool_c as T, crate as C, video as V
from draw2d import *
OUT = sys.argv[1] + "/"; os.makedirs(OUT, exist_ok=True); W, H = V.W, V.H; only = sys.argv[2:]; k_ = H / 1080
def pic(k, t): s = V.SCN[k]; F = V.Fr(W, H); return s.draw(F, t).out().copy()
def save(n, f):
    if only and n.split("_")[0] not in only: return
    im = f(); cv2.imwrite(OUT + n + ".png", im, [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(n, im.shape, os.path.getsize(OUT + n + ".png") // 1024, "KB", flush=True)
cr = lambda im, a, b: im[int(a * k_):int(b * k_)]
def hero(beta, card, eye=(-290, 190, 430), at=(-54, 40, 0), fov=28):
    F = S.Frame(W, H); V.plain(F); F.pose(beta=beta, card=card); F.floor(-14.2); F.cam(eye, at, fov=fov, lr=210); return F.draw()
EYE = eval(os.environ.get('EYE', '(-210, 520, 330)'))
def crate():
    F = S.Frame(W, H); F.board(False); C.place(F, 13); F.c[0]["ao_r"] = 14; F.c[0]["softmax"] = 16
    for n in S.CRATE:
        if S.META[S.IDX[n]]["cg"] in ("Ribbon & HV cables", "Network & fiber cables", "Harness (new)", "Fanout (new)", "Fiber tray & patch panel"): F.O[S.IDX[n]]["visible"] = 0
    [F.show(n, False) for n in S.CRATE if "ide wall" in n]; F.pose(beta=T.BETA_S, card="board", force=60); F.cam(EYE, (-12, 82, 4), fov=28, lr=330, world=False); p = Pen(F.draw()); p.label("Tool on board 97", V.P(F, F.on("Lever with twist hub", T.lev(150, 8, T.BETA_S) + (8,)), False), (420, 200), 1); return p.out().copy()
def panel(ims, cols, w=1280):
    h = int(w * 9 / 16); ims = [cv2.resize(i, (w, h), interpolation=cv2.INTER_AREA) for i in ims]; rows = []; pad = 10
    for i in range(0, len(ims), cols): rows.append(np.hstack(sum([[x, np.full((h, pad, 3), 255, np.uint8)] for x in ims[i:i + cols]], [])[:-1])); rows.append(np.full((pad, rows[0].shape[1], 3), 255, np.uint8))
    return np.vstack(rows[:-1])
v7, v8 = V.SCN["07"].v, V.SCN["08"].v; a, b, c, d = [v7[k] for k in ("07a", "07b", "07c", "07d")]; e, f, g = [v8[k] for k in ("08a", "08b", "08c")]; q = V.SCN["13"].D / 4
save("1_tool_open_with_card", lambda: hero(T.BETA_O, "jaw")); save("2_cutaway_hub", lambda: pic("04", 10.0)); save("3_force_limit", lambda: cr(pic("05", 14.0), 100, 990)); save("4_pads_and_clearances", lambda: cr(pic("06", 11.0), 100, 960)); save("5_exploded", lambda: pic("03", 7.8)); save("6_in_the_crate_board_97", crate)
save("7_assembly_steps", lambda: panel([pic("09", t) for t in (2.6, 5.7, 6.75, 9.9, 12.3, 14.55)], 2))
save("8_putting_a_card_on", lambda: panel([pic("07", t) for t in (a + 3.6, b + 2.2, b + 5.7, c + 3.6, d + 2.2, d + 3.9)], 2)); save("9_taking_a_card_off", lambda: panel([pic("08", t) for t in (e + 3.2, f + 2.4, f + 7.4, g + 1.2)], 2))
save("10_tapered_bars", lambda: cr(pic("12", V.SCN["12"].v["12b"] + 3), 0, 930)); save("11_tool_closed", lambda: hero(T.BETA_C, None)); save("13_rounded_corners", lambda: panel([pic("13", q * (i + .5)) for i in range(4)], 2))
if S.ENG.pg: S.ENG.br.close(); S.ENG.pw.stop()
