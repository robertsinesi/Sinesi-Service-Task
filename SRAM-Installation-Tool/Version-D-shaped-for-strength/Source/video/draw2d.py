"""Text, labels, chart and captions drawn on the rendered frames with cairo"""
import cairocffi as cr, numpy as np, math
INK, GREY, LINE, GREEN, RED, ORANGE, BLUE = [tuple(int(h[i:i+2], 16) / 255 for i in (1, 3, 5)) for h in ("#17202a", "#5b6673", "#8b96a3", "#0b7a4b", "#c62b2b", "#c8640f", "#2f6ea5")]
class Pen:
    def __init__(s, img):
        h, w = img.shape[:2]; s.w, s.h = w, h; s.buf = np.empty((h, w, 4), np.uint8); s.buf[..., :3] = img; s.buf[..., 3] = 255
        s.sf = cr.ImageSurface.create_for_data(s.buf.reshape(-1), cr.FORMAT_ARGB32, w, h, w * 4); s.c = cr.Context(s.sf); s.k = h / 1080
    def out(s): s.sf.flush(); return s.buf[..., :3]
    def font(s, size, bold=False, face="Inter"): s.c.select_font_face(face, cr.FONT_SLANT_NORMAL, cr.FONT_WEIGHT_BOLD if bold else cr.FONT_WEIGHT_NORMAL); s.c.set_font_size(size * s.k)
    def width(s, t, size, bold=False): s.font(size, bold); return s.c.text_extents(t)[4] / s.k
    def text(s, t, x, y, size=34, col=INK, a=1.0, bold=False, align="l"):
        if a <= 0: return
        s.font(size, bold); w = s.c.text_extents(t)[4]; x = x * s.k - (w if align == "r" else w / 2 if align == "c" else 0); s.c.set_source_rgba(*col, a); s.c.move_to(x, y * s.k); s.c.show_text(t)
    def rrect(s, x, y, w, h, r, fill=None, a=1.0, stroke=None, lw=2):
        c = s.c; k = s.k; x, y, w, h, r = x*k, y*k, w*k, h*k, r*k; c.new_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2); c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
        if fill is not None: c.set_source_rgba(*fill, a); (c.fill_preserve if stroke else c.fill)()
        if stroke: c.set_source_rgba(*stroke, min(1, a * 1.1)); c.set_line_width(lw * k); c.stroke()
    def line(s, pts, col=INK, a=1.0, lw=2.5, dash=None):
        if a <= 0 or len(pts) < 2: return
        c = s.c; c.new_path(); c.move_to(*[v * s.k for v in pts[0]]); [c.line_to(*[v * s.k for v in p]) for p in pts[1:]]; c.set_source_rgba(*col, a); c.set_line_width(lw * s.k); c.set_line_join(cr.LINE_JOIN_ROUND); c.set_line_cap(cr.LINE_CAP_ROUND); c.set_dash([d * s.k for d in dash] if dash else []); c.stroke(); c.set_dash([])
    def dot(s, x, y, r=6, col=INK, a=1.0): s.c.new_path(); s.c.arc(x * s.k, y * s.k, r * s.k, 0, 7); s.c.set_source_rgba(*col, a); s.c.fill()
    def poly(s, pts, col, a=.4, stroke=None, lw=2):
        c = s.c; c.new_path(); [c.line_to(p[0] * s.k, p[1] * s.k) for p in pts]; c.close_path(); c.set_source_rgba(*col, a); (c.fill_preserve if stroke else c.fill)()
        if stroke: c.set_source_rgba(*stroke, min(1, a * 2)); c.set_line_width(lw * s.k); c.stroke()
    def label(s, t, p, q, a=1.0, col=INK, size=30, sub=None, bold=True, side=None):
        """pill with text at q, thin line to the point p (1080-line pixels)"""
        if a <= 0: return
        w = max(s.width(t, size, bold), s.width(sub, size * .8) if sub else 0) + 36; h = size * 1.62 + (size * 1.12 if sub else 0); x, y = q[0] - w / 2, q[1] - h / 2
        ex, ey = min(max(p[0], x + 12), x + w - 12), (y + h if p[1] > q[1] + h / 2 else y if p[1] < q[1] - h / 2 else q[1])
        if y < p[1] < y + h: ex = x if p[0] < q[0] else x + w
        s.line([p, (ex, ey)], col, a * .9, 2.5); s.dot(*p, 6.5, (1, 1, 1), a); s.dot(*p, 4.5, col, a); s.rrect(x, y, w, h, 12, (1, 1, 1), a * .93, col, 2)
        s.text(t, q[0], y + size * 1.17, size, col, a, bold, "c")
        if sub: s.text(sub, q[0], y + size * 2.2, size * .8, GREY, a, False, "c")
    def chip(s, t, a=1.0, n=None):
        """chapter title, top left"""
        if a <= 0: return
        s.rrect(56, 48, s.width(t, 40, True) + 56 + (0), 74, 14, (1, 1, 1), .9 * a); s.rrect(56, 48, 10, 74, 5, GREEN, a); s.text(t, 88, 99, 40, INK, a, True)
    def caption(s, t, a=1.0, size=34):
        """subtitle, bottom centre, up to two lines"""
        if not t or a <= 0: return
        words, lines, cur = t.split(), [], ""
        for w in words:
            if s.width(cur + " " + w, size) > 1420 and cur: lines.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        lines.append(cur); W = max(s.width(l, size) for l in lines) + 60; H = len(lines) * size * 1.35 + 30; y = 1080 - 40 - H
        s.rrect(960 - W / 2, y, W, H, 14, (.07, .09, .12), .78 * a)
        for i, l in enumerate(lines): s.text(l, 960, y + 18 + size * (1.0 + 1.35 * i), size, (1, 1, 1), a, False, "c")
