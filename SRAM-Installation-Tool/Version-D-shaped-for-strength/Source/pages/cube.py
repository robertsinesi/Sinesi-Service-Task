"""reflections blurred in advance: six faces, six roughness steps (1/6 .. 1), sizes 128 .. 4; and a tile of smooth noise"""
import numpy as np, cv2, json, sys
sys.path.insert(0, "/home/claude/bl"); from prefilter import dome, dirs, look
def face(n):
    t = (np.arange(n) + .5) / n * 2 - 1; s, t = np.meshgrid(t, t); o = np.ones_like(s); d = [(o, -t, -s), (-o, -t, s), (s, o, t), (s, -o, -t), (s, -t, o), (-s, -t, -o)]; d = np.stack([np.stack(q, -1) for q in d]); return d / np.linalg.norm(d, axis=-1, keepdims=True)
def run(src, lift, out):
    a = dome(np.load(src), lift); mip = [a]
    while mip[-1].shape[0] > 16: mip.append(cv2.resize(mip[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    rows = []
    for i in range(6):
        n = 128 >> i; N = face(n); r = (i + 1) / 6; al = r * r; t = np.where(np.abs(N[..., 1:2]) < .99, np.array([0, 1., 0]), np.array([1., 0, 0])); T = np.cross(t, N); T /= np.linalg.norm(T, axis=-1, keepdims=True); B = np.cross(N, T); S = [48, 96, 160, 256, 400, 600][i]; acc = np.zeros(N.shape); W = np.zeros(N.shape[:3] + (1,))
        for k in range(S):
            e1, e2 = (k + .5) / S, (k * .6180339887) % 1; ct = np.sqrt((1 - e1) / (1 + (al * al - 1) * e1)); st = np.sqrt(1 - ct * ct); ph = 2 * np.pi * e2; H = T * (st * np.cos(ph)) + B * (st * np.sin(ph)) + N * ct; l = 2 * ct * H - N; nl = (l * N).sum(-1, keepdims=True)
            if 2 * ct * ct - 1 <= 0: continue
            D = al * al / (np.pi * (ct * ct * (al * al - 1) + 1) ** 2); lod = max(0, min(len(mip) - 1, int(round(.5 * np.log2(max(1e-6, (a.shape[0] * a.shape[1] / (2 * np.pi ** 2)) * 4 / (S * D) )) ))))
            acc += look(mip, l.reshape(6 * n, n, 3), lod).reshape(acc.shape) * nl; W += nl
        rows.append((acc / W).reshape(6 * n, n, 3))
    w = 128 + 64; at = np.zeros((768, w, 3), "f4"); at[:, :128] = rows[0]; y = 0
    for q in rows[1:]: at[y:y + q.shape[0], 128:128 + q.shape[1]] = q; y += q.shape[0]
    at = np.maximum(at, 1e-5); m = at.max(2); e = np.ceil((np.log2(m * 1.004) + 8) * 16).clip(0, 255); s = 2 ** (e / 16 - 8); rgb = np.round((at / s[..., None]).clip(0, 1) * 255).astype("u1"); cv2.imwrite(out, np.hstack([rgb[..., ::-1], np.repeat(e.astype("u1")[..., None], 3, 2)]), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(out, a.shape, y)
B = "/home/claude/show/build/"; run("/home/claude/bl/env_b.npy", .45, "assets/cube_l.png"); run("/home/claude/bl/env_d.npy", .16, "assets/cube_d.png")
# noise: 64 cells, four texels to a cell, smooth, four independent channels
rng = np.random.default_rng(3); g = rng.random((64, 64, 3)); t = (np.arange(256) + .5) / 4 - .5; i = np.floor(t).astype(int); f = t - i; f = f * f * (3 - 2 * f); X0, X1 = i % 64, (i + 1) % 64; A = g[X0][:, X0] * (1 - f)[None, :, None] + g[X0][:, X1] * f[None, :, None]; C = g[X1][:, X0] * (1 - f)[None, :, None] + g[X1][:, X1] * f[None, :, None]; q = A * (1 - f)[:, None, None] + C * f[:, None, None]; cv2.imwrite("assets/noise.png", np.round(q * 255).astype("u1"), [cv2.IMWRITE_PNG_COMPRESSION, 9])
