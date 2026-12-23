"""clean the stored light and write it as pictures for the page: enc.py rest.npy apart.npy outdir | env"""
import sys, numpy as np, cv2, pyoidn as o
LMAX = 3.0
def light(a, fn, q=93):
    a = np.maximum(np.nan_to_num(a.astype("f4")), 0); b = o.denoise.denoise(np.ascontiguousarray(a), filter_type="RTLightmap") if hasattr(o.denoise, "denoise") else o.denoise(np.ascontiguousarray(a), filter_type="RTLightmap"); e = (a.sum(2) == 0); b[e] = 0; k = e.astype("u1")
    for _ in range(3):                      # fill the gaps between the pieces, so that nothing dark leaks in
        w = cv2.blur((1 - k).astype("f4"), (3, 3)); c = cv2.blur(b * (1 - k)[..., None].astype("f4"), (3, 3)); f = (k == 1) & (w > 1e-4); b[f] = (c / np.maximum(w, 1e-4)[..., None])[f]; k[f] = 0
    p = np.clip(np.sqrt(np.clip(b, 0, LMAX) / LMAX), 0, 1); cv2.imwrite(fn, np.round(p * 255).astype("u1")[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, q]); import os; print(fn, a.shape, os.path.getsize(fn) // 1024, "KB"); return b
def env(a, fn, lift=1.0):
    """reflections: the Blender studio with a wide soft dome added, so that steel never turns black when the picture is turned round"""
    h, w = a.shape[:2]; a = np.roll(a, -w // 4, 1).astype("f4"); t = np.pi * (np.arange(h) + .5) / h; el = np.pi / 2 - t; cosw = np.maximum(np.sin(el), 0) * np.sin(t); up = lambda q: (q.mean(1).mean(1) * cosw).sum() / cosw.sum()
    b = np.dstack([cv2.GaussianBlur(np.hstack([np.minimum(a[..., c], 6)] * 3), (0, 0), w / 14)[:, w:2 * w] for c in range(3)]); dome = (.42 + .75 * np.clip(np.sin(el), 0, 1)) * (1 / (1 + np.exp(-el / .06))); g = a + lift * .20 * b * (1 / (1 + np.exp(-el / .06)))[:, None, None] + dome[:, None, None] * np.array([.97, 1, 1.03], "f4") * .42 * lift
    k = up(a) / up(g); print("dome: light from above", round(float(up(a)), 3), "->", round(float(up(g)), 3), "kE", round(float(k), 4)); a = g
    a = np.maximum(a, 1e-5); m = a.max(2); e = np.ceil((np.log2(m * 1.004) + 8) * 16).clip(0, 255); s = 2 ** (e / 16 - 8); r = np.round((a / s[..., None]).clip(0, 1) * 255).astype("u1"); cv2.imwrite(fn, np.hstack([r[..., ::-1], np.repeat(e.astype("u1")[..., None], 3, 2)]), [cv2.IMWRITE_PNG_COMPRESSION, 9]); import os; print(fn, os.path.getsize(fn) // 1024, "KB")
if __name__ == "__main__":
    if sys.argv[1] == "env": env(np.load("/home/claude/bl/env.npy"), sys.argv[2])
    elif sys.argv[1] == "dark": env(np.load("/home/claude/bl/env_d.npy"), "/home/claude/show/build/dk_env.png", .16)
    elif sys.argv[1] == "bright": env(np.load("/home/claude/bl/env_b.npy"), "/home/claude/show/build/env.png", .45)
    elif sys.argv[1] == "crate": q = sys.argv[2]; light(np.load(f"/home/claude/show/build/light_crate_{q}.npy"), "/home/claude/show/build/" + ("dk_c.webp" if q == "d" else "crate_light.webp"), 92)
    else:
        d, q = sys.argv[1:3]; light(np.load(d + f"/light_rest_{q}.npy"), d + ("/dk_a.webp" if q == "d" else "/light_a.webp")); light(np.load(d + f"/light_apart_{q}.npy"), d + ("/dk_b.webp" if q == "d" else "/light_b.webp"))
