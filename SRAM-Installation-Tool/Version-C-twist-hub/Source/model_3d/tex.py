"""Tileable surface textures, made from numbers (no photographs): colour, normal and occlusion-roughness-metal maps.
Tile sizes are in millimetres, so a layer line is 0.2 mm on every part."""
import numpy as np, cv2, os
O = "/home/claude/show/tex/"; rng = np.random.default_rng(7)
def noise(h, w, sy, sx, seed):
    """periodic smooth noise with unit spread, blurred by sy, sx pixels"""
    r = np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32); f = np.fft.rfft2(r); ky = np.fft.fftfreq(h)[:, None]; kx = np.fft.rfftfreq(w)[None]; f *= np.exp(-2 * np.pi ** 2 * ((ky * sy) ** 2 + (kx * sx) ** 2)); a = np.fft.irfft2(f, s=(h, w)).astype(np.float32); a -= a.mean(); return a / a.std()
def normal(hm, mm_per_px, k=1.0):
    """hm height in mm, v up (row 0 = top of the picture = v 1)"""
    dx = (np.roll(hm, -1, 1) - np.roll(hm, 1, 1)) / (2 * mm_per_px); dy = -(np.roll(hm, -1, 0) - np.roll(hm, 1, 0)) / (2 * mm_per_px); n = np.dstack([-dx * k, -dy * k, np.ones_like(hm)]); n /= np.linalg.norm(n, axis=2)[..., None]; return n
def save(name, img, q=None):
    a = np.clip(img, 0, 1); a = np.round(a * 255).astype(np.uint8)
    if a.ndim == 3: a = a[..., ::-1]
    if q: cv2.imwrite(O + name + ".jpg", a, [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    else: cv2.imwrite(O + name + ".png", a, [cv2.IMWRITE_PNG_COMPRESSION, 9])
def nsave(name, n, q=93): save(name, n * .5 + .5, q)
def orm(name, rough, metal, q=88, ao=None): h, w = rough.shape; save(name, np.dstack([np.ones((h, w)) if ao is None else ao, rough, np.full((h, w), metal) if np.isscalar(metal) else metal]), q)
def s2l(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def l2s(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)
TILE = {}
def tile(n, u, v): TILE[n] = (u, v)
if __name__ == "__main__":
    # ---- cold-finished 1018: drawn along u, faint die lines, a few handling marks
    h, w = 512, 1024; tile("steel", 120, 30); px = 30 / h
    a = noise(h, w, .55, 420, 1); b = noise(h, w, 2.2, 700, 2); c = noise(h, w, 26, 60, 3); d = noise(h, w, .5, 26, 4)
    sc = np.zeros((h, w), np.float32); r = np.random.default_rng(5)
    for i in range(46): x, y = r.uniform(0, w), r.uniform(0, h); L = r.uniform(18, 120); an = r.normal(0, .35); cv2.line(sc, (int(x), int(y)), (int(x + L * np.cos(an)), int(y + L * np.sin(an))), float(r.uniform(.3, 1)), 1, cv2.LINE_AA)
    col = .56 + .007 * a + .005 * b + .008 * c + .015 * sc; save("steel_c", np.dstack([l2s(col * k) for k in (.985, 1.0, 1.02)]), 90); orm("steel_r", .30 + .014 * a + .010 * b + .016 * c + .008 * d - .03 * sc, 1.0); nsave("steel_n", normal(.0007 * a + .0007 * b + .0005 * d - .002 * sc, px))
    # ---- 4130 sheet: mill finish, cloudy grey
    h = w = 768; tile("sheet", 60, 60); px = 60 / h; a = noise(h, w, 28, 40, 11); b = noise(h, w, 1.0, 5, 12); c = noise(h, w, .7, 160, 13); g = noise(h, w, 7, 9, 14)
    save("sheet_c", np.dstack([l2s(np.clip(.29 + .022 * a + .012 * b + .012 * c + .012 * g, .05, 1) * k) for k in (.97, 1.0, 1.05)]), 88); orm("sheet_r", .44 + .035 * a + .03 * b + .025 * g, 1.0); nsave("sheet_n", normal(.0016 * b + .001 * c + .003 * g, px))
    # ---- printed plastic, seen from the side: 0.2 mm layers
    h, w = 1280, 512; tile("layers", 32, 25.6); px = 25.6 / h; LH = 10; nl = h // LH; y = (np.arange(h) % LH + .5) / LH * 2 - 1; r = np.random.default_rng(21)
    prof = np.sqrt(np.clip(1 - (y * .93) ** 2, 0, 1)) * .045; off = r.normal(0, .0045, nl).repeat(LH)[:, None]; wob = noise(nl, w, .01, 70, 22).repeat(LH, 0) * .0035; hm = prof[:, None] + off + wob; hm = cv2.GaussianBlur(np.vstack([hm[-8:], hm, hm[:8]]).astype(np.float32), (3, 3), .7)[8:-8]
    lay = r.normal(0, 1, nl).repeat(LH)[:, None] * np.ones((1, w)); low = noise(h, w, 60, 120, 23); fine = noise(h, w, 1, 9, 24)
    nsave("layers_n", normal(hm, px, .8)); shade = .975 + .006 * lay + .005 * low - .035 * np.clip(1 - prof / .045, 0, 1)[:, None] ** 3; save("layers_c", np.dstack([shade] * 3), 90); orm("layers_r", np.clip(.38 + .015 * lay + .018 * low + .012 * fine + .1 * np.clip(1 - prof / .045, 0, 1)[:, None] ** 2, .2, 1), 0.0)
    # ---- printed plastic, top and bottom faces: 0.42 mm lines at 45 degrees
    h = w = 1024; n = 40; Tm = n * .42 * 2 ** .5; tile("raster", Tm, Tm); px = Tm / h; X, Y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5); s = (X - Y) / w * n; k = np.floor(s).astype(int) % n; q = (s - np.floor(s)) * 2 - 1; r = np.random.default_rng(31)
    pr = np.sqrt(np.clip(1 - (q * .86) ** 2, 0, 1)) * .03; o1 = r.normal(0, 1, n)[k]; along = (X + Y) / w; mod = noise(h, w, 9, 9, 32); hm = pr + .003 * o1 + .0012 * mod; low = noise(h, w, 90, 90, 33)
    nsave("raster_n", normal(hm, px, .75)); shade = .985 + .003 * o1 + .004 * low - .02 * np.clip(np.abs(q) - .75, 0, 1) * 4; save("raster_c", np.dstack([shade] * 3), 90); orm("raster_r", np.clip(.36 + .012 * o1 + .018 * low + .008 * mod + .08 * np.clip(np.abs(q) - .7, 0, 1) * 3, .2, 1), 0.0)
    # ---- screw thread, 1 turn = 1/8 of the tile
    h, w = 256, 32; tile("thread", 4, 1.0); y = (np.arange(h) % 32 + .5) / 32; t = np.abs(y * 2 - 1); hm = np.clip(t, .12, .9)[:, None] * .035 * np.ones((1, w)); nsave("thread_n", normal(np.roll(hm, 0, 0), 1 / h * 1.0 * .7 * 8, 9.0)); save("thread_c", np.dstack([np.clip(.55 + .45 * t, 0, 1)[:, None] * np.ones((1, w))] * 3), 92)
    # ---- crate: brushed aluminium, zinc plate, moulded plastic grain, cable jacket
    h = w = 1024; tile("alu", 160, 160); px = 160 / h; a = noise(h, w, .5, 240, 41); b = noise(h, w, 40, 60, 42); c = noise(h, w, 2, 400, 43); sc = np.zeros((h, w), np.float32); r = np.random.default_rng(44)
    for i in range(90): x, y = r.uniform(0, w), r.uniform(0, h); L = r.uniform(10, 90); an = r.uniform(0, 3.14); cv2.line(sc, (int(x), int(y)), (int(x + L * np.cos(an)), int(y + L * np.sin(an))), float(r.uniform(.2, .8)), 1, cv2.LINE_AA)
    save("alu_c", np.dstack([l2s(np.clip(.64 + .014 * a + .006 * b + .010 * c - .035 * sc, 0, 1) * k) for k in (.985, 1.0, 1.015)]), 86); orm("alu_r", np.clip(.36 + .022 * a + .012 * b + .04 * sc, .15, 1), 1.0, 84); nsave("alu_n", normal(.004 * a + .006 * c, px), 90)
    tile("zinc", 200, 200); px = 200 / h; a = noise(h, w, 3, 3.6, 51); b = noise(h, w, 60, 40, 52); g = noise(h, w, 14, 12, 53); save("zinc_c", np.dstack([l2s(np.clip(.50 + .012 * a + .010 * b + .010 * g, 0, 1) * k) for k in (.93, 1.0, .985)]), 86); orm("zinc_r", np.clip(.36 + .02 * a + .015 * b + .012 * g, .1, 1), 1.0, 84)
    tile("grain", 24, 24); h = w = 512; a = noise(h, w, 1.6, 1.6, 61); nsave("grain_n", normal(.006 * a, 24 / h), 88)
    # twisted-pair flat cable: 17 pairs across 44 mm
    h, w = 768, 512; tile("ribbon", 44, 66); pal = [(150, 92, 60), (222, 214, 200), (196, 60, 52), (222, 214, 200), (226, 140, 50), (222, 214, 200), (232, 204, 70), (222, 214, 200), (92, 150, 88), (222, 214, 200), (74, 104, 176), (222, 214, 200), (128, 92, 160), (222, 214, 200), (150, 150, 156), (222, 214, 200), (60, 60, 66), (222, 214, 200)]
    n = 18; img = np.zeros((h, w, 3), np.float32); hm = np.zeros((h, w), np.float32); Y = np.arange(h) / h; ph = np.random.default_rng(71).uniform(0, 1, n)
    for i in range(n):
        for s in (0, 1):
            for yy in range(h):
                ang = 2 * np.pi * (3 * Y[yy] + ph[i]) + np.pi * s; cx = (i + .5 + .27 * np.cos(ang)) / n * w; z = .5 + .5 * np.sin(ang); x0, x1 = int(cx - .27 * w / n), int(cx + .27 * w / n) + 1; xs = np.arange(max(x0, 0), min(x1, w)); u = (xs + .5 - cx) / (.27 * w / n + .5); hh = np.sqrt(np.clip(1 - u ** 2, 0, 1)) * .5 + z; m = hh > hm[yy, xs]; c = np.array(pal[(2 * i + s) % 18]) / 255; hm[yy, xs[m]] = hh[m]; img[yy, xs[m]] = c * (.72 + .28 * np.clip(hh[m] / 1.5, 0, 1))[:, None]
    save("ribbon_c", img * .97 + .03, 88); nsave("ribbon_n", normal(cv2.GaussianBlur(hm, (0, 0), 1.1) * .5, 44 / w, .8), 88)
    # perforated sheet: holes 5 mm on a 7 mm triangular pitch
    p = 64; hh = int(round(p * 3 ** .5)); hh = 112; w, h = 128, 224; tile("perf", 14, 14 * 3 ** .5); ss = 4; im = np.ones((h * ss, w * ss), np.float32); R = 5 / 14 * w * ss / 2
    for i in range(-1, 4):
        for j in range(-1, 6): cv2.circle(im, (int((i + (.5 if j % 2 else 0)) * w * ss / 2), int(j * h * ss / 4)), int(R), 0, -1)
    al = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA); save("perf_c", np.dstack([np.full((h, w), v) for v in (.80, .81, .82)] + [al])[..., [0, 1, 2, 3]][..., [2, 1, 0, 3]][..., [2, 1, 0, 3]][..., :3]); rgba = np.dstack([np.full((h, w), 206.), np.full((h, w), 207.), np.full((h, w), 209.), al * 255]).astype(np.uint8); cv2.imwrite(O + "perf_c.png", rgba[..., [2, 1, 0, 3]])
    import json; json.dump(TILE, open(O + "tiles.json", "w")); print({f: os.path.getsize(O + f) // 1024 for f in sorted(os.listdir(O))})
