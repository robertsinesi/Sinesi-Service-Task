"""light calculated by path tracing and stored for the page: python3 bake.py C|D size samples"""
import sys, os, json, time; VER, RES, SPP = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); WHAT = sys.argv[4].split(",") if len(sys.argv) > 4 else ["rest", "apart", "env"]; os.environ["VER"] = VER; LK = os.environ.get("LOOK", ""); DK = LK == "dark"; SF = {"dark": "_d", "bright": "_b"}.get(LK, "")
sys.path.insert(0, "/home/claude/bl"); sys.path.insert(0, "/home/claude/show")
import contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()): import export as X
from studio import *
BD = X.B.BD; A = np.load(BD + "atlas.npz"); meta = json.loads(str(A["meta"])); K = X.K
def pose(g): return X.front(X.OPEN) if g in ("front", "latch") else X.lever(X.OPEN) if g == "lever" else (np.zeros(3), np.array([0, 0, 0, 1.0]))
def cardpose():
    t, q = X.front(X.OPEN); k = np.array([K["XK"], 0, K["S"] + K["T"]]); t2, q2 = X.about(X.ry(K["KAPPA"]), k); mulq = lambda a, b: np.array([*(a[3] * b[:3] + b[3] * a[:3] + np.cross(a[:3], b[:3])), a[3] * b[3] - a[:3] @ b[:3]]); return t + X.rot(q, t2), mulq(q, q2)
S = reset(); S.cycles.use_denoising = False; img = bpy.data.images.new("L", RES, RES, alpha=False, float_buffer=True); img.colorspace_settings.name = "Non-Color"
def material(name, m):
    c, me, ro = X.B.M[m][:3]; col = X.B.s2l(c)[:3]
    if me: col = (.42, .42, .42)
    if m in ("card top", "card bottom"): col = (.035, .02, .11)
    if m == "motherboard": col = (.012, .022, .07)
    mt = bpy.data.materials.new(name); mt.use_nodes = True; N = mt.node_tree.nodes; b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (*[max(x, .01) for x in col], 1); b.inputs["Roughness"].default_value = .5; b.inputs["Specular IOR Level"].default_value = .4; t = N.new("ShaderNodeTexImage"); t.image = img; N.active = t; t.select = True; return mt
OB = {}; by = {}
for i, (p, g, m) in enumerate(meta): by.setdefault((p, g), []).append((i, m))
for (p, g), L in by.items():
    V, F, U, MI, k = [], [], [], [], 0
    for j, (i, m) in enumerate(L): v, f, l = A[f"v{i}"], A[f"f{i}"], A[f"l{i}"]; V.append(v); F.append(f + k); U.append(l); MI.append(np.full(len(f), j)); k += len(v)
    V, F, U, MI = map(np.concatenate, (V, F, U, MI)); me = bpy.data.meshes.new(p); me.vertices.add(len(V)); me.vertices.foreach_set("co", (V * .001).astype("f4").ravel()); me.loops.add(3 * len(F)); me.loops.foreach_set("vertex_index", F.astype("i4").ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(F), 3, "i4")); me.polygons.foreach_set("material_index", MI.astype("i4")); uv = me.uv_layers.new(name="L"); uv.data.foreach_set("uv", np.stack([U[F.ravel(), 0], 1 - U[F.ravel(), 1]], 1).astype("f4").ravel()); me.update(); me.validate()
    n = np.concatenate([A[f"n{i}"] for i, _ in L]); me.normals_split_custom_set([tuple(x) for x in n[F.ravel()].tolist()]); o = bpy.data.objects.new(p, me); bpy.context.collection.objects.link(o); [me.materials.append(material(f"{p} {m}", m)) for _, m in L]; o["g"] = g; OB[p] = o
R = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1.0]])
def place(ex):
    z = 1e9
    for p, o in OB.items():
        g = o["g"]; t, q = (np.zeros(3), np.array([0, 0, 0, 1.0])) if g == "mb" else cardpose() if g == "card" else pose(g); e = X.EX.get("card" if g == "card" else p, [0, 0, 0])[:3] if ex else (0, 0, 0); t = np.asarray(t) + np.asarray(e, float)
        if g == "mb": t = np.array([0, 400.0, 0]) if ex else t
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (q[3], q[0], q[1], q[2]); o.location = [x * .001 for x in t]; o.hide_render = g == "mb" and not ex
        if not o.hide_render: v = np.empty(3 * len(o.data.vertices), "f4"); o.data.vertices.foreach_get("co", v); z = min(z, float((X.rot(q, v.reshape(-1, 3)) + t * .001)[:, 2].min()))
    return z
if LK == "bright": bright(0); pp = bpy.data.objects["Paper"]
else: pp = paper((.115, .118, .12), z=0, center=(-.05, .02)); dark() if DK else lights(1.0, (-.05, .03, 0)); pp.hide_render = DK
def bake(name, ex):
    z = place(ex); pp.location.z = z - .0002; bpy.context.view_layer.update(); L = [o for o in OB.values() if not o.hide_render]; [o.select_set(False) for o in bpy.data.objects]; [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]; S.cycles.samples = SPP; S.cycles.use_adaptive_sampling = False; b = S.render.bake; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = False; b.margin = 3; b.use_clear = True; b.target = "IMAGE_TEXTURES"; t = time.time(); bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=True, margin=3); a = np.empty(RES * RES * 4, "f4"); img.pixels.foreach_get(a); a = a.reshape(RES, RES, 4)[::-1, :, :3]; np.save(f"{BD}light_{name}{SF}.npy", a.astype("f2")); print("baked", VER, name, a.max(), a.mean(), round(time.time() - t), "s", flush=True)
S.cycles.max_bounces = 3; S.cycles.diffuse_bounces = 3
if "rest" in WHAT: bake("rest", False)
if "apart" in WHAT: bake("apart", True)
if "env" in WHAT:
    [setattr(o, "hide_render", True) for o in OB.values()]; pp.location.z = -.0142
    for o in bpy.data.objects: o.visible_camera = True
    c = camera((-.05, .03, .012), (-.05, 1.03, .012)); c.data.type = "PANO"; c.data.panorama_type = "EQUIRECTANGULAR"; S.render.resolution_x, S.render.resolution_y = 1024, 512; S.cycles.samples = 256; S.cycles.use_denoising = True; S.render.image_settings.file_format = "OPEN_EXR"; S.render.filepath = f"/home/claude/bl/env{SF}.exr"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f"/home/claude/bl/env{SF}.exr"); a = np.array(im.pixels[:], "f4").reshape(512, 1024, 4)[::-1, :, :3]; np.save(f"/home/claude/bl/env{SF}.npy", a); print("env", a.max(), a.mean())
