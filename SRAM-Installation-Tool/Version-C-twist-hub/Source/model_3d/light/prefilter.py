"""reflections, blurred in advance for every roughness, and the soft light from all directions as nine numbers per colour: prefilter.py"""
import numpy as np, cv2, json, os
def dome(a, lift):
    h, w = a.shape[:2]; a = np.roll(a, -w // 4, 1).astype("f4"); t = np.pi * (np.arange(h) + .5) / h; el = np.pi / 2 - t; b = np.dstack([cv2.GaussianBlur(np.hstack([np.minimum(a[..., c], 6)] * 3), (0, 0), w / 14)[:, w:2 * w] for c in range(3)]); up = (1 / (1 + np.exp(-el / .06)))[:, None, None]; d = (.42 + .75 * np.clip(np.sin(el), 0, 1))[:, None, None]
    return a + lift * .20 * b * up + d * up * np.array([.97, 1, 1.03], "f4") * .42 * lift
def dirs(w, h):  # three.js: u = atan(z, x) / 2pi + .5, row 0 = up
    u = (np.arange(w) + .5) / w; v = (np.arange(h) + .5) / h; ph = (u - .5) * 2 * np.pi; el = np.pi / 2 - v * np.pi; P, E = np.meshgrid(ph, el); return np.stack([np.cos(E) * np.cos(P), np.sin(E), np.cos(E) * np.sin(P)], -1)
def look(a, d, lod):
    h, w = a[lod].shape[:2]; u = (np.arctan2(d[..., 2], d[..., 0]) / (2 * np.pi) + .5) * w - .5; v = (np.pi / 2 - np.arcsin(np.clip(d[..., 1], -1, 1))) / np.pi * h - .5; q = np.hstack([a[lod][:, -1:], a[lod], a[lod][:, :1]]); return cv2.remap(q, (u + 1).astype("f4"), v.astype("f4"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def run(src, lift, out):
    a = dome(np.load(src), lift); D = dirs(a.shape[1], a.shape[0]); sa = np.cos(np.arcsin(np.clip(D[..., 1], -1, 1))) * (2 * np.pi / a.shape[1]) * (np.pi / a.shape[0])
    x, y, z = D[..., 0], D[..., 1], D[..., 2]; Y = [.282095 * np.ones_like(x), .488603 * y, .488603 * z, .488603 * x, 1.092548 * x * y, 1.092548 * y * z, .315392 * (3 * z * z - 1), 1.092548 * x * z, .546274 * (x * x - y * y)]; A = [np.pi] + [2 * np.pi / 3] * 3 + [np.pi / 4] * 5; SH = [[float((a[..., c] * Yk * sa).sum() * Ak) for c in range(3)] for Yk, Ak in zip(Y, A)]
    mip = [a]; 
    while mip[-1].shape[0] > 16: mip.append(cv2.resize(mip[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    L = [cv2.resize(a, (512, 256), interpolation=cv2.INTER_AREA)]; N = 7; rng = np.random.default_rng(1)
    for i in range(1, N):
        w, h = 512 >> i, 256 >> i; r = i / (N - 1); al = r * r; n = dirs(w, h); t = np.where(np.abs(n[..., 1:2]) < .99, np.array([0, 1., 0]), np.array([1., 0, 0])); T = np.cross(t, n); T /= np.linalg.norm(T, axis=-1, keepdims=True); Bt = np.cross(n, T); S = 400; acc = np.zeros((h, w, 3)); W = np.zeros((h, w, 1)); lod = min(len(mip) - 1, max(0, int(round(i * .55))))
        for k in range(S):
            e1, e2 = (k + .5) / S, (k * .6180339887) % 1; ct = np.sqrt((1 - e1) / (1 + (al * al - 1) * e1)); st = np.sqrt(1 - ct * ct); ph = 2 * np.pi * e2; H = T * (st * np.cos(ph)) + Bt * (st * np.sin(ph)) + n * ct; l = 2 * ct * H - n; nl = (l * n).sum(-1, keepdims=True)
            if ct * ct * 2 - 1 <= 0: continue
            acc += look(mip, l, lod) * nl; W += nl
        L.append((acc / W).astype("f4"))
    H = sum(l.shape[0] for l in L); at = np.zeros((H, 512, 3), "f4"); y = 0
    for l in L: at[y:y + l.shape[0], :l.shape[1]] = l; y += l.shape[0]
    at = np.maximum(at, 1e-5); m = at.max(2); e = np.ceil((np.log2(m * 1.004) + 8) * 16).clip(0, 255); s = 2 ** (e / 16 - 8); rgb = np.round((at / s[..., None]).clip(0, 1) * 255).astype("u1"); cv2.imwrite(out, np.hstack([rgb[..., ::-1], np.repeat(e.astype("u1")[..., None], 3, 2)]), [cv2.IMWRITE_PNG_COMPRESSION, 9]); up = sum(SH[0][c] * .282095 + SH[1][c] * .488603 for c in range(3)) / 3
    # light from above without the added dome, for the share of light that a spot gets
    a0 = np.roll(np.load(src), -a.shape[1] // 4, 1); cu = np.maximum(y * 0 + D[..., 1], 0); k = float((a0.mean(2) * cu * sa).sum() / (a.mean(2) * cu * sa).sum()); print(out, os.path.getsize(out) // 1024, "KB up", round(up, 3), "kE", round(k, 4)); return dict(sh=[[round(v, 5) for v in r] for r in SH], ke=round(k, 4))
if __name__ == "__main__":
    B = "/home/claude/show/build/"; j = dict(light=run("env_b.npy", .45, B + "env_l.png"), dark=run("env_d.npy", .16, B + "env_dk.png")); json.dump(j, open(B + "env.json", "w"), separators=(",", ":"))
