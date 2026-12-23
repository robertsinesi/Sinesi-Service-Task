"""Paint a KiCad board side the way a finished board looks: copper under mask, gold, tin and silk screen, straight from the .kicad_pcb"""
import sys, math, numpy as np, cairocffi as cairo, cv2, re
sys.path.insert(0, "/home/claude/robertsinesi/sinesi-service-task/SRAM-Installation-Tool/Source/card3d")
from sx import parse
from HersheyFonts import HersheyFonts
from tex import normal, save, nsave, orm, noise
HF = HersheyFonts(); HF.load_default_font("futural")
R = "/home/claude/robertsinesi/sinesi-service-task/Finalized-Boards/"
fl = float
def g(n, k): return next((x for x in n if isinstance(x, list) and x[0] == k), None)
def al(n, k): return [x for x in n if isinstance(x, list) and x[0] == k]
class Lay:
    def __init__(s, W, H, M): s.sf = cairo.ImageSurface(cairo.FORMAT_A8, W, H); s.c = cairo.Context(s.sf); s.c.set_matrix(M); s.c.set_source_rgba(1, 1, 1, 1); s.c.set_line_cap(cairo.LINE_CAP_ROUND); s.c.set_line_join(cairo.LINE_JOIN_ROUND); s.W, s.H = W, H
    def a(s): return np.frombuffer(bytes(s.sf.get_data()), np.uint8).reshape(s.H, s.sf.get_stride())[:, :s.W].astype(np.float32) / 255
def poly(c, P):
    c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; c.close_path()
def text(c, t, x, y, ang, size, th, just=(), mirror=False):
    """stroke text like KiCad's; ang in degrees, counter-clockwise"""
    L = t.replace("\\n", "\n").strip("\n").split("\n"); c.save(); c.translate(x, y); c.rotate(-math.radians(ang)); 
    if mirror: c.scale(-1, 1)
    c.set_line_width(th); lh = size[1] * 1.62; n = len(L)
    for i, s in enumerate(L):
        sg = [((a[0] / 21, (9 - a[1]) / 21), (b[0] / 21, (9 - b[1]) / 21)) for a, b in HF.lines_for_text(s)]
        if not sg: continue
        X = [p[0] for q in sg for p in q]; x0, x1 = min(X), max(X); w = (x1 - x0) * size[0] * .95; ox = 0 if "left" in just else -w if "right" in just else -w / 2; base = size[1] / 2 if not ({"bottom", "top"} & set(just)) else 0 if "bottom" in just else size[1]; base += -(n - 1 - i) * lh if "bottom" in just else (i - (n - 1) / 2) * lh
        for a, b in sg: c.move_to(ox + (a[0] - x0) * size[0] * .95, base - a[1] * size[1]); c.line_to(ox + (b[0] - x0) * size[0] * .95, base - b[1] * size[1])
        c.stroke()
    c.restore()
def board(path, side, ppm, bbx, not_fitted=(), all_tin=False):
    """bbx = (x0, y0, x1, y1) in KiCad mm; returns colour, orm, normal. Bottom side comes unmirrored (seen through the board)"""
    b = parse(open(path).read()); W, H = int(round((bbx[2] - bbx[0]) * ppm)), int(round((bbx[3] - bbx[1]) * ppm)); M = cairo.Matrix(ppm, 0, 0, ppm, -bbx[0] * ppm, -bbx[1] * ppm)
    S = "F" if side == "F" else "B"; cu, mask, silk, tin, hole = (Lay(W, H, M) for _ in range(5)); CU, MA, SI = S + ".Cu", S + ".Mask", S + ".SilkS"; lay = {CU: cu.c, MA: mask.c, SI: silk.c}
    def item(n, kind, T=lambda x, y: (x, y)):
        q = g(n, "layer"); q = q and lay.get(q[1])
        if q is None: return
        st = g(n, "stroke"); w = fl(g(st, "width")[1]) if st else fl(g(n, "width")[1]) if g(n, "width") else .1; f = g(n, "fill"); fill = f and f[1] in ("yes", "solid"); p = lambda k: T(*map(fl, g(n, k)[1:3])); q.set_line_width(max(w, .06))
        if kind == "line": q.move_to(*p("start")); q.line_to(*p("end")); q.stroke(); return
        if kind == "rect":
            a, c = [tuple(map(fl, g(n, k)[1:3])) for k in ("start", "end")]; poly(q, [T(a[0], a[1]), T(c[0], a[1]), T(c[0], c[1]), T(a[0], c[1])])
        if kind == "circle": a, c = p("center"), p("end"); q.new_sub_path(); q.arc(*a, math.dist(a, c), 0, 7)
        if kind == "poly": poly(q, [T(fl(u[1]), fl(u[2])) for u in al(g(n, "pts"), "xy")])
        if kind == "arc":
            A, B, C = np.array(p("start")), np.array(p("mid")), np.array(p("end")); D = 2 * (A[0] * (B[1] - C[1]) + B[0] * (C[1] - A[1]) + C[0] * (A[1] - B[1]))
            if abs(D) < 1e-9: return
            u = ((A @ A) * (B[1] - C[1]) + (B @ B) * (C[1] - A[1]) + (C @ C) * (A[1] - B[1])) / D; v = ((A @ A) * (C[0] - B[0]) + (B @ B) * (A[0] - C[0]) + (C @ C) * (B[0] - A[0])) / D; r = math.dist((u, v), A); an = [math.atan2(P[1] - v, P[0] - u) for P in (A, B, C)]; pos = (an[1] - an[0]) % (2 * math.pi) < (an[2] - an[0]) % (2 * math.pi); q.new_sub_path(); (q.arc if pos else q.arc_negative)(u, v, r, an[0], an[2]); q.stroke(); return
        if fill: q.fill_preserve()
        q.stroke() if w > 0 else q.new_path()
    def txt(n, s, T, extra=0):
        q = g(n, "layer"); q = q and lay.get(q[1]); h = g(n, "hide")
        if q is None or (h and h[1] == "yes"): return
        rc = g(n, "render_cache")
        if rc:
            for pl in al(rc, "polygon"):
                for pt in al(pl, "pts"): poly(q, [(fl(u[1]), fl(u[2])) for u in al(pt, "xy")])
            q.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); q.fill(); q.set_fill_rule(cairo.FILL_RULE_WINDING); return
        a = g(n, "at"); x, y = T(fl(a[1]), fl(a[2])); an = fl(a[3]) if len(a) > 3 else 0; e = g(n, "effects"); f = g(e, "font"); sz = g(f, "size"); th = fl(g(f, "thickness")[1]) if g(f, "thickness") else .15; J = g(e, "justify"); J = J[1:] if J else []; lock = g(n, "unlocked"); an %= 360
        if extra and not (lock and lock[1] == "yes") and 90 < an <= 270: an -= 180
        text(q, s, x, y, an, (fl(sz[2]), fl(sz[1])), th, J, "mirror" in J)
    I = lambda x, y: (x, y)
    for z in al(b, "zone"):
        for f in al(z, "filled_polygon"):
            if g(f, "layer")[1] == CU: poly(cu.c, [(fl(u[1]), fl(u[2])) for u in al(g(f, "pts"), "xy")]); cu.c.fill()
    for s in al(b, "segment") + al(b, "arc"):
        if g(s, "layer")[1] == CU:
            cu.c.set_line_width(fl(g(s, "width")[1])); cu.c.move_to(*map(fl, g(s, "start")[1:3])); cu.c.line_to(*map(fl, g(s, "end")[1:3])); cu.c.stroke()
    for v in al(b, "via"):
        x, y = map(fl, g(v, "at")[1:3]); r = fl(g(v, "size")[1]) / 2; d = fl(g(v, "drill")[1]) / 2
        for q in (cu.c, mask.c): q.new_sub_path(); q.arc(x, y, r, 0, 7); q.fill()
        hole.c.new_sub_path(); hole.c.arc(x, y, d, 0, 7); hole.c.fill()
    for n in b:
        if isinstance(n, list) and n[0][:3] == "gr_":
            if n[0] == "gr_text": txt(n, n[1], I)
            elif n[0][3:] in ("line", "rect", "circle", "poly", "arc"): item(n, n[0][3:])
    for f in al(b, "footprint"):
        a = g(f, "at"); fx, fy = fl(a[1]), fl(a[2]); th = math.radians(fl(a[3])) if len(a) > 3 else 0; c, s = math.cos(th), math.sin(th); T = lambda x, y, fx=fx, fy=fy, c=c, s=s: (fx + x * c + y * s, fy - x * s + y * c); ref = next((p[2] for p in al(f, "property") if p[1] == "Reference"), "?")
        for n in f:
            if not isinstance(n, list): continue
            if n[0][:3] == "fp_" and n[0][3:] in ("line", "rect", "circle", "poly", "arc"): item(n, n[0][3:], T)
            if n[0] == "fp_text": txt(n, n[2].replace("${REFERENCE}", ref), T, 1)
            if n[0] == "property": txt(n, n[2], T, 1)
        for p in al(f, "pad"):
            L = g(p, "layers")[1:]; on = lambda k: k in L or "*." + k.split(".")[1] in L or ("F&B." + k.split(".")[1]) in L
            if not on(CU) and not on(MA): continue
            pa = g(p, "at"); x, y = T(fl(pa[1]), fl(pa[2])); an = math.radians(fl(pa[3])) if len(pa) > 3 else 0; w, h = map(fl, g(p, "size")[1:3]); sh = p[3]; dr = g(p, "drill"); fit = ref not in not_fitted and not ref.startswith("TP") and ref[0] in "RCUDJFQL" and p[2] != "np_thru_hole"
            for q, ok in ((cu.c, on(CU)), (mask.c, on(MA)), (tin.c, on(MA) and fit)):
                if not ok: continue
                q.save(); q.translate(x, y); q.rotate(-an)
                if sh in ("circle", "oval") or sh == "roundrect":
                    r = min(w, h) / 2 if sh != "roundrect" else min(w, h) * fl(g(p, "roundrect_rratio")[1]); X, Y = w / 2 - r, h / 2 - r; q.new_sub_path(); q.arc(X, Y, r, 0, math.pi / 2); q.arc(-X, Y, r, math.pi / 2, math.pi); q.arc(-X, -Y, r, math.pi, 1.5 * math.pi); q.arc(X, -Y, r, 1.5 * math.pi, 2 * math.pi); q.close_path()
                else: q.rectangle(-w / 2, -h / 2, w, h)
                q.fill(); q.restore()
            if dr and dr[1] != "oval": hole.c.new_sub_path(); hole.c.arc(x, y, fl(dr[1]) / 2, 0, 7); hole.c.fill()
    return {k: v.a() for k, v in dict(cu=cu, mask=mask, silk=silk, tin=tin, hole=hole).items()}
def paint(A, name, ppm, base=(31, 15, 78), over=(41, 21, 96), q=88, flip=False):
    cu, m, si, tin, ho = (A[k] for k in ("cu", "mask", "silk", "tin", "hole")); H, W = cu.shape; c3 = lambda t: np.array(t, np.float32)[None, None] / 255; k = cv2.GaussianBlur(cu, (0, 0), .9)[..., None]; col = c3(base) * (1 - k) + c3(over) * k; lo = noise(256, 256, 30, 30, 5); lo = cv2.resize(lo, (W, H), interpolation=cv2.INTER_CUBIC); col = col * (1 + .02 * lo[..., None])
    gold, tn, fr = c3((226, 184, 104)), c3((205, 207, 210)), c3((150, 134, 92)); met = m * cu; t = np.clip(tin, 0, 1) * met; bare = m * (1 - cu)
    for w, cc in ((bare, fr), (met, gold), (t, tn), (si * (1 - met), c3((236, 238, 240)))): col = col * (1 - w[..., None]) + cc * w[..., None]
    col = col * (1 - ho[..., None] * .82); hgt = cv2.GaussianBlur(cu * .035 * (1 - .15 * m) + si * .018 - bare * .01 + t * .05, (0, 0), 1.3); rough = .30 * (1 - met) + .27 * met; rough = rough * (1 - si * (1 - met)) + .62 * si * (1 - met) + .02 * lo; metal = met * (1 - ho)
    if flip: col, rough, metal, hgt = col[:, ::-1], rough[:, ::-1], metal[:, ::-1], hgt[:, ::-1]
    save(name + "_c", col, q); save(name + "_r", np.dstack([np.ones((H, W)), np.clip(rough, .1, 1), metal]), 80); nsave(name + "_n", normal(hgt.astype(np.float32), 1 / ppm, .8), 88); print(name, col.shape)
if __name__ == "__main__":
    X0, Y0 = 98.3417, 114.2838; bb = [-5.9, -12.9, 85.1, 12.1838]; K = (bb[0] + X0, Y0 - bb[3], bb[2] + X0, Y0 - bb[1]); P = R + "KLM_aux_SRAM_INA226/SRAM_exp.kicad_pcb"
    for s, n in (("F", "card_top"), ("B", "card_bottom")): paint(board(P, s, 40, K, not_fitted={"J3"}), n, 40)
