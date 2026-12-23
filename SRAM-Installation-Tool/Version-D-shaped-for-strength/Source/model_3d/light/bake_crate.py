"""stored light of the crate, one slot in full, the other seven share it"""
import sys, os, json, time; RES, SPP = int(sys.argv[1]), int(sys.argv[2]); LK = os.environ.get("LOOK", ""); DK = LK == "dark"; SF = {"dark": "_d", "bright": "_b"}.get(LK, "")
sys.path.insert(0, "/home/claude/bl"); sys.path.insert(0, "/home/claude/show")
import contextlib, io, pickle, numpy as np
with contextlib.redirect_stdout(io.StringIO()): import build as B
from studio import *
C = B.C; AT = pickle.load(open(B.BD + "crate_atlas.pkl", "rb")); S = reset(); S.cycles.use_denoising = False; S.cycles.max_bounces = 3; S.cycles.diffuse_bounces = 3
img = bpy.data.images.new("L", RES, RES, alpha=False, float_buffer=True); img.colorspace_settings.name = "Non-Color"; MT = {}
AVG = {"mb": (.012, .022, .07), "dc": (.012, .022, .07), "rhic": (.012, .022, .07), "scrod_a": (.01, .05, .16), "scrod_b": (.01, .05, .16), "backplane": (.01, .10, .05), "ribbon": (.35, .30, .24), "card top": (.035, .02, .11), "card bottom": (.035, .02, .11), "psu": (.8, .8, .78), "warn": (.8, .55, .02)}
def material(m):
    if m in MT: return MT[m]
    c, me, ro = B.M[m][:3]; col = AVG.get(m) or ((.05, .025, .15) if m[:3] in ("rtm", "fan") else B.s2l(c)[:3]); col = (.42, .42, .42) if me and m not in AVG and m[:3] not in ("rtm", "fan") else col; mt = bpy.data.materials.new(m); mt.use_nodes = True; N = mt.node_tree.nodes; b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (*[max(x, .012) for x in col], 1); b.inputs["Roughness"].default_value = .5; t = N.new("ShaderNodeTexImage"); t.image = img; N.active = t; t.select = True; MT[m] = mt; return mt
OB = []; COV = []
for Nd in C.NODES:
    if Nd.name in ("Network and fiber cables", "Conduits", "Power harness", "High-voltage cables"): continue
    V, F, U, MI, NN, k, ms = [], [], [], [], [], 0, []; has = True
    for j, (mt, v, n, uv, f) in enumerate(Nd.prims()):
        z = AT.get((Nd.name, j))
        if z: v, n, uv, l, f = z
        else: l = np.zeros((len(v), 2), "f4"); has = False
        V.append(v); F.append(f + k); U.append(l); NN.append(n); MI.append(np.full(len(f), j)); k += len(v); ms.append(B.REN.get(mt, mt))
    V, F, U, MI, NN = map(np.concatenate, (V, F, U, MI, NN)); q = np.asarray(V, "f8") * np.array([-1, -1, 1]) * .001; me = bpy.data.meshes.new(Nd.name); me.vertices.add(len(V)); me.vertices.foreach_set("co", q.astype("f4").ravel()); me.loops.add(3 * len(F)); me.loops.foreach_set("vertex_index", F.astype("i4").ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(F), 3, "i4")); me.polygons.foreach_set("material_index", MI.astype("i4")); uv = me.uv_layers.new(name="L"); uv.data.foreach_set("uv", np.stack([U[F.ravel(), 0], 1 - U[F.ravel(), 1]], 1).astype("f4").ravel()); me.update()
    [me.materials.append(material(m)) for m in ms]
    for s, no, d in (C.INST if Nd.kw.get("proto") else [(16, 0, (0, 0, 0))]):
        o = bpy.data.objects.new(f"{Nd.name} {no}", me); bpy.context.collection.objects.link(o); o.location = (-d[0] * .001, -d[1] * .001, d[2] * .001)
        if has and s == 16: (COV if Nd.kw.get("wall") or Nd.kw.get("cover") else OB).append(o)
pp = paper((.6, .603, .606) if LK == "bright" else (.115, .118, .12), z=-.2115, back=6, r=2, center=(-.242, 0)); pp.scale = (3, 3, 1); pp.hide_render = DK
w = bpy.data.worlds.new("W"); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; e = N.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(f"/home/claude/bl/env{SF}.exr"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, -math.pi / 2); tc = N.new("ShaderNodeTexCoord"); L.new(tc.outputs["Generated"], mp.inputs[0]); L.new(mp.outputs[0], e.inputs[0]); L.new(e.outputs[0], N["Background"].inputs[0]); w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 1024
S.cycles.samples = SPP; S.cycles.use_adaptive_sampling = False; b = S.render.bake; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = False; b.margin = 3; b.target = "IMAGE_TEXTURES"
def go(L, clear, show):
    for o in COV: o.hide_render = not show
    [o.select_set(False) for o in bpy.data.objects]; [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]; t = time.time(); bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=clear, margin=3); print("baked", len(L), round(time.time() - t), "s", flush=True)
go(OB, True, False); go(COV, False, True); a = np.empty(RES * RES * 4, "f4"); img.pixels.foreach_get(a); np.save(B.BD + f"light_crate{SF}.npy", a.reshape(RES, RES, 4)[::-1, :, :3].astype("f2")); print("done", a.max())
