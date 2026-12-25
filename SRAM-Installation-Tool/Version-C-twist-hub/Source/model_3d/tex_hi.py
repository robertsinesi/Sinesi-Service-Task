"""steel and sheet metal at twice the pixels per millimetre (17 and 26 px/mm)"""
import numpy as np, cv2; from tex import noise, normal, save, nsave, orm, l2s
h, w = 1024, 2048; px = 30 / h; K = 2
a0 = noise(h, w, .6, 700, 101); a = noise(h, w, .55 * K, 420 * K, 1); b = noise(h, w, 2.2 * K, 700 * K, 2); c = noise(h, w, 26 * K, 60 * K, 3); d = noise(h, w, .5 * K, 26 * K, 4)
sc = np.zeros((h, w), np.float32); r = np.random.default_rng(5)
for i in range(46): x, y = r.uniform(0, w), r.uniform(0, h); L = r.uniform(18, 120) * K; an = r.normal(0, .35); cv2.line(sc, (int(x), int(y)), (int(x + L * np.cos(an)), int(y + L * np.sin(an))), float(r.uniform(.3, 1)), 1, cv2.LINE_AA)
for i in range(60): x, y = r.uniform(0, w), r.uniform(0, h); L = r.uniform(10, 60); an = r.normal(0, .8); cv2.line(sc, (int(x), int(y)), (int(x + L * np.cos(an)), int(y + L * np.sin(an))), float(r.uniform(.15, .5)), 1, cv2.LINE_AA)
col = .56 + .004 * a0 + .006 * a + .005 * b + .008 * c + .015 * sc; save("steel_c", np.dstack([l2s(col * k) for k in (.985, 1.0, 1.02)]), 91); orm("steel_r", .30 + .008 * a0 + .012 * a + .010 * b + .016 * c + .008 * d - .03 * sc, 1.0, 88); nsave("steel_n", normal(.0003 * a0 + .0006 * a + .0007 * b + .0005 * d - .0016 * sc, px), 92)
h = w = 1536; px = 60 / h; a = noise(h, w, 28 * K, 40 * K, 11); b = noise(h, w, 1.0 * K, 5 * K, 12); b0 = noise(h, w, .9, 3.2, 112); c = noise(h, w, .7 * K, 160 * K, 13); g = noise(h, w, 7 * K, 9 * K, 14)
save("sheet_c", np.dstack([l2s(np.clip(.29 + .022 * a + .010 * b + .007 * b0 + .012 * c + .012 * g, .05, 1) * k) for k in (.97, 1.0, 1.05)]), 89); orm("sheet_r", .44 + .035 * a + .025 * b + .015 * b0 + .025 * g, 1.0, 87); nsave("sheet_n", normal(.0014 * b + .0005 * b0 + .001 * c + .003 * g, px), 91)
