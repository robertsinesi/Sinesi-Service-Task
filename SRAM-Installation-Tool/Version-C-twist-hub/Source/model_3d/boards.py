"""Boards of the crate for which there is no layout file here: painted to look like the photographs. Traces and small parts are representative only."""
import numpy as np, cairocffi as cairo, cv2, math
from tex import normal, save, nsave, noise
from pcb import text, board, paint, R, Lay
class P:
    def __init__(s, w, h, ppm, seed): s.w, s.h, s.k = w, h, ppm; s.W, s.H = int(w * ppm), int(h * ppm); s.r = np.random.default_rng(seed); s.rgb = cairo.ImageSurface(cairo.FORMAT_RGB24, s.W, s.H); s.c = cairo.Context(s.rgb); s.hh = cairo.ImageSurface(cairo.FORMAT_A8, s.W, s.H); s.hc = cairo.Context(s.hh); s.mm = cairo.ImageSurface(cairo.FORMAT_A8, s.W, s.H); s.mc = cairo.Context(s.mm); [q.scale(ppm, ppm) for q in (s.c, s.hc, s.mc)]
    def on(s, c, h=None, m=None): s.c.set_source_rgb(*[v / 255 for v in c]); s.H_ = h; s.M_ = m
    def do(s, f, stroke=None):
        for q, on in ((s.c, True), (s.hc, s.H_ is not None), (s.mc, s.M_ is not None)):
            if not on: continue
            if q is s.hc: q.set_operator(cairo.OPERATOR_SOURCE); q.set_source_rgba(1, 1, 1, s.H_)
            if q is s.mc: q.set_operator(cairo.OPERATOR_SOURCE); q.set_source_rgba(1, 1, 1, s.M_)
            f(q)
            if stroke: q.set_line_width(stroke); q.set_line_cap(cairo.LINE_CAP_ROUND); q.set_line_join(cairo.LINE_JOIN_ROUND); q.stroke()
            else: q.fill()
    def rect(s, x, y, w, h): s.do(lambda q: q.rectangle(x, y, w, h))
    def disc(s, x, y, r): s.do(lambda q: (q.new_sub_path(), q.arc(x, y, r, 0, 7)))
    def bundle(s, c, n, wd=.2, pitch=.45, free=None):
        """a group of parallel tracks with 45 degree bends"""
        r = s.r; x, y = r.uniform(0, s.w), r.uniform(0, s.h); d = r.integers(0, 4) * 2; pts = [(x, y)]
        for _ in range(r.integers(2, 6)): L = r.uniform(.08, .3) * min(s.w, s.h); a = d * math.pi / 4; x += L * math.cos(a); y += L * math.sin(a); pts.append((x, y)); d = (d + r.choice([-1, 1])) % 8
        P_ = np.array(pts); s.on(c, .25)
        for i in range(n):
            o = (i - n / 2) * pitch; Q = []
            for j in range(len(P_)):
                a = P_[j] - P_[j - 1] if j else P_[1] - P_[0]; b = P_[j + 1] - P_[j] if j < len(P_) - 1 else a; a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); m = a + b; m /= np.linalg.norm(m); nrm = np.array([-m[1], m[0]]); Q.append(P_[j] + nrm * o / max(.4, m @ a))
            s.do(lambda q: [q.line_to(*p) if k else q.move_to(*p) for k, p in enumerate(Q)], wd)
    def via(s, x, y, r=.4): s.on((196, 158, 92), .3, 1.0); s.disc(x, y, r); s.on((22, 20, 24), 0, 0); s.disc(x, y, r * .5)
    def chip(s, x, y, w, h, pitch=.8, sides=4, label=None):
        s.on((196, 198, 202), .5, 1.0)
        for a, L, vert in ((0, w, 0), (1, h, 1)):
            if sides == 2 and vert == 0: continue
            n = int((L - 1) / pitch)
            for i in range(n):
                p = -(n - 1) / 2 * pitch + i * pitch
                if vert: s.rect(x - w / 2 - .9, y + p - pitch * .22, w + 1.8, pitch * .44)
                else: s.rect(x + p - pitch * .22, y - h / 2 - .9, pitch * .44, h + 1.8)
        s.on((34, 35, 38), .95, 0); s.rect(x - w / 2, y - h / 2, w, h); s.on((62, 63, 66), .9, 0); s.disc(x - w / 2 + 1, y - h / 2 + 1, .35)
        if label: s.c.set_source_rgb(.62, .62, .63); [text(s.c, t, x, y + (i - (len(label) - 1) / 2) * h * .2, 0, (h * .12, h * .12), h * .014) for i, t in enumerate(label)]
    def two(s, x, y, L, w, c, v=False):
        s.on((206, 208, 211), .6, 1.0); a, b = (w, L) if v else (L, w); s.rect(x - a / 2, y - b / 2, a, b); s.on(c, .7, 0); a, b = (w * 1.0, L * .56) if v else (L * .56, w); s.rect(x - a / 2, y - b / 2, a, b)
    def small(s, n, box, only=None):
        x0, y0, x1, y1 = box; r = s.r
        for _ in range(n):
            x, y = r.uniform(x0, x1), r.uniform(y0, y1); v = r.random() < .5
            for i in range(r.integers(1, 6)): s.two(x + (0 if v else i * 1.5), y + (i * 1.5 if v else 0), 1.6, .8, (150, 122, 88) if r.random() < .55 else (30, 30, 34), not v)
    def txt(s, t, x, y, h, c=(232, 234, 238), ang=0): s.c.set_line_cap(cairo.LINE_CAP_ROUND); s.c.set_line_join(cairo.LINE_JOIN_ROUND); s.c.set_source_rgb(*[v / 255 for v in c]); text(s.c, t, x, y, ang, (h, h), h * .13)
    def out(s, name, q=84, rough=.33, hscale=.6, lo_=.035, nrm=True):
        a = np.frombuffer(bytes(s.rgb.get_data()), np.uint8).reshape(s.H, s.rgb.get_stride() // 4, 4)[:, :s.W, 2::-1].astype(np.float32) / 255; f = lambda q: np.frombuffer(bytes(q.get_data()), np.uint8).reshape(s.H, q.get_stride())[:, :s.W].astype(np.float32) / 255; h, m = f(s.hh), f(s.mm); lo = cv2.resize(noise(128, 128, 14, 14, 9), (s.W, s.H), interpolation=cv2.INTER_CUBIC); a = a * (1 + lo_ * lo[..., None]); save(name + "_c", a, q); dark = (a.max(2) < .2) & (h > .85); save(name + "_r", np.dstack([np.ones_like(h), np.clip(rough + .05 * lo - .05 * m + .25 * dark, .1, 1), m]), 78)
        if nrm: nsave(name + "_n", normal(cv2.GaussianBlur(h, (0, 0), 1.0) * hscale, 1 / s.k, .55), 84)
        print(name, a.shape)
NAVY, COP = (17, 32, 74), (24, 44, 96)
def fr(w, h, ppm, seed, base=NAVY, cop=COP, nb=60, nv=500):
    p = P(w, h, ppm, seed); p.on(base, .1, 0); p.rect(0, 0, w, h); [p.bundle(cop, int(p.r.integers(3, 14)), max(.2, 1.1 / ppm), max(.5, 2.4 / ppm)) for _ in range(nb)]; [p.via(p.r.uniform(1, w - 1), p.r.uniform(1, h - 1), max(.35, 1.3 / ppm)) for _ in range(nv)]; return p
if __name__ == "__main__":
    # close-up piece of motherboard round the slot, seen from the card's side (x to the right, y up): 125 x 85 mm
    p = fr(125, 85, 14, 101, nb=70, nv=330)
    for x, y in ((8, 8), (117, 8), (117, 77)): p.on((214, 172, 98), .4, 1.0); p.disc(x, y, 3.4); p.on((16, 15, 18), 0, 0); p.disc(x, y, 1.7)
    p.small(16, (30, 58, 120, 82)); p.small(10, (6, 4, 120, 22)); p.chip(100, 68, 7, 9, .8, 2, ["74LVC", "245"]); p.chip(40, 70, 5, 6.2, .65, 2); p.txt("J12", 6, 33, 2.0); p.txt("C214", 88, 78, 1.3); p.out("mb_close")
    # whole motherboard: 400 deep x 366.7 high
    p = fr(400, 366, 4, 102, nb=120, nv=1100); [p.small(1, (10, 10, 390, 356)) for _ in range(150)]
    for x in (10, 200, 390):
        for y in (12, 183, 354): p.on((214, 172, 98), .4, 1.0); p.disc(x, y, 4); p.on((16, 15, 18), 0, 0); p.disc(x, y, 2)
    for i in range(9): p.chip(p.r.uniform(20, 120), p.r.uniform(120, 340), 14, 14, 1.0, 4)
    p.txt("KLM TARGETX 9U MB", 120, 24, 7); p.out("mb")
    # daughter card 96.6 x 52
    p = fr(97, 52, 10, 103, nb=26, nv=260); p.small(46, (4, 4, 92, 48)); p.chip(78, 12, 5, 6, .65, 2); p.chip(78, 40, 5, 6, .65, 2); p.on((206, 188, 150), .8, 0); p.txt("TARGETX DC", 28, 4.5, 2.2); p.out("dc")
    # SCROD 98 x 83.5, component side and back
    B, BC = (18, 58, 112), (24, 72, 134); p = fr(98, 83.5, 12, 104, B, BC, 46, 420); p.small(60, (4, 4, 90, 80)); p.chip(44, 40, 23, 23, 1.0, 0, ["FPGA"]); p.chip(16, 62, 10, 8, .8, 2); p.chip(74, 22, 7, 7, .5, 4); p.chip(16, 20, 12, 12, .5, 4); p.on((190, 192, 196), .9, 1.0); p.rect(66, 58, 7, 4); p.txt("SCROD revA5", 70, 78, 2.4)
    for x, y in ((4, 4), (94, 4), (4, 79.5), (94, 79.5)): p.on((214, 172, 98), .4, 1.0); p.disc(x, y, 3); p.on((16, 15, 18), 0, 0); p.disc(x, y, 1.6)
    p.out("scrod_a")
    p = fr(98, 83.5, 12, 105, B, BC, 40, 520); p.small(120, (8, 8, 90, 76)); p.on((240, 240, 240), .3, 0); p.rect(20, 66, 26, 7); [(p.on((20, 20, 20), .3, 0), p.rect(22 + i * .7, 67, .35 if i % 3 else .55, 4)) for i in range(30)]
    for x, y in ((4, 4), (94, 4), (4, 79.5), (94, 79.5)): p.on((214, 172, 98), .4, 1.0); p.disc(x, y, 3); p.on((16, 15, 18), 0, 0); p.disc(x, y, 1.6)
    p.out("scrod_b")
    # front module 503 x 243.6
    p = fr(503, 244, 3, 106, nb=90, nv=900); [p.small(1, (10, 10, 490, 230)) for _ in range(120)]
    for x in (8, 250, 495):
        for y in (8, 122, 236): p.on((214, 172, 98), .4, 1.0); p.disc(x, y, 4); p.on((16, 15, 18), 0, 0); p.disc(x, y, 2)
    p.out("rhic", 82)
    # backplane 427 x 267, seen from behind: green, rows of plated holes
    G, GC = (14, 88, 62), (20, 104, 74); p = fr(427, 267, 5, 107, G, GC, 60, 300)
    for i in range(21):
        x = 12 + i * 20.32
        for k in (-7.2, 7.2):
            for j in range(100): p.via(x + k, 6 + j * 2.54, .55)
        [p.two(x + 10.1, 20 + j * 31, 3.2, 1.6, (150, 122, 88), True) for j in range(8)]; p.txt(f"R{300 + i}", x + 9.5, 12, 1.8, ang=90)
    p.out("backplane", 82)
    # boards with real layout files
    for f, n, ppm in (("RTM_5V_supply/RTM_5V_supply_SMD", "rtm", 16), ("one2eight_twoPole/one2eight_twoPole_SMD", "fan", 26)):
        from sx import parse
        b = parse(open(R + f + ".kicad_pcb").read()); E = [list(map(float, x[1:3])) for q in b if isinstance(q, list) and any(isinstance(y, list) and y[0] == "layer" and y[1] == "Edge.Cuts" for y in q) for x in q if isinstance(x, list) and x[0] in ("start", "end", "mid")]; E = E or [list(map(float, x[1:3])) for q in b if isinstance(q, list) and q[0] == "gr_poly" and "Edge.Cuts" in str(q) for u in q if isinstance(u, list) and u[0] == "pts" for x in u if isinstance(x, list) and x[0] == "xy"]; E = np.array(E); bb = (*E.min(0), *E.max(0)); print(n, np.round(bb, 2), np.round(E.max(0) - E.min(0), 2))
        paint(board(R + f + ".kicad_pcb", "F", ppm, bb), n + "_f", ppm); paint(board(R + f + ".kicad_pcb", "B", ppm, bb), n + "_b", ppm)
    # small prints
    def label(name, w, h, k, draw, bg=(246, 246, 243), rough=.55): q = P(w, h, k, 1); q.on(bg, 0, 0); q.rect(0, 0, w, h); draw(q); q.out(name, 88, rough, lo_=.012, nrm=False)
    def psu(q):
        K = (24, 24, 26); q.txt("ACE900F", 26, 14, 7, K); q.txt("AC POWER SUPPLY", 30, 26, 3.4, K); q.on(K, 0, 0)
        for i in range(4): q.do(lambda c: c.rectangle(74, 16 + i * 34, 26, 28), .8); q.do(lambda c: (c.move_to(74, 30 + i * 34), c.line_to(100, 30 + i * 34)), .5); q.txt("+", 87, 23 + i * 34, 5, K); q.txt("-", 87, 37 + i * 34, 5, K)
        for i in range(44): q.rect(8 + i * 1.1, 140, .4 + .4 * (i * 7 % 3 == 0), 10)
    label("psu", 110, 161.5, 8, psu)
    def warn(q): q.on((20, 20, 20), 0, 0); q.do(lambda c: (c.move_to(10, 2), c.line_to(18.5, 17), c.line_to(1.5, 17), c.close_path()), 1.3); q.do(lambda c: (c.move_to(11, 6), c.line_to(8.4, 11), c.line_to(11.2, 11), c.line_to(9, 15.4)), 1.1)
    label("warn", 20, 20, 16, warn, (244, 200, 20))
    D, LT = (38, 39, 42), (150, 150, 148)
    def ic(name, w, h, k, rows, dot):
        def dr(q):
            for t, x, y, z, a in rows: q.txt(t, x, y, z, LT, a)
            q.on((24, 24, 26), 0, 0); q.disc(*dot)
        label(name, w, h, k, dr, D, .62)
    ic("ic_u1", 18.4, 12, 40, [("ISSI", 3.6, 3.2, 1.7, 0), ("IS61WV204816BLL-10TLI", 7.2, 6.4, .78, 0), ("AP2X510YD    2519", 6.4, 8.6, .78, 0)], (1.1, 1.1, .45)); ic("ic_u2", 4.9, 3.9, 90, [("1963A33", 2.45, 2.5, .62, 0), ("LT 245", 2.3, 1.4, .5, 0)], (.6, 3.3, .22)); ic("ic_u3", 3, 3, 120, [("226A", 1.5, 1.5, .62, 0)], (.45, .45, .18))
    for n in (93, 94, 95, 97, 98, 99, 101, 102):
        def num(q, n=n): q.c.set_line_cap(cairo.LINE_CAP_ROUND); q.c.set_line_join(cairo.LINE_JOIN_ROUND); q.c.set_source_rgb(.06, .06, .07); r = np.random.default_rng(n); text(q.c, str(n), 9 + r.uniform(-.6, .6), 21 + r.uniform(-.8, .8), r.uniform(-7, 7), (6.6 if n < 100 else 5.2, 8.6), 1.35)
        label(f"num{n}", 18, 36, 12, num, (203, 199, 190), .5)
