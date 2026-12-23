"""Step pictures without any text, cropped, for the slides"""
import cv2, numpy as np, scene as S, video as V
class Quiet(V.Pen):
    def label(s, *a, **k): pass
    def text(s, *a, **k): pass
    def rrect(s, *a, **k): pass
    def line(s, *a, **k): pass
    def dot(s, *a, **k): pass
V.Pen = Quiet
def pic(k, t): F = V.Fr(1920, 1080); return V.SCN[k].draw(F, t).out().copy()
OUT = "/home/claude/deck/Graphs/"
for n, k, L, c in (("on", "07", (4.4, 11.6, 15.0, 19.4, 24.9, 27.0), (0, 1080, 0, 1920)), ("off", "08", (3.6, 9.0, 14.0, 17.2), (0, 1080, 0, 1920)), ("asm", "09", (2.6, 5.7, 6.55, 9.9, 12.3, 14.55), (180, 1080, 250, 1850))):
    for i, t in enumerate(L): im = pic(k, t)[c[0]:c[1], c[2]:c[3]]; cv2.imwrite(f"{OUT}{n}_{i+1}.jpg", cv2.resize(im, None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
print("ok")
