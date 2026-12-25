"""Photo studio for the tool in Blender: sweep, soft boxes with falloff, camera; used for pictures, the light maps and the page's reflections"""
import bpy, math, sys, os, time, numpy as np
from mathutils import Vector, Matrix
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .02; S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; S.cycles.max_bounces = 8; S.cycles.diffuse_bounces = 4; S.cycles.glossy_bounces = 5; S.cycles.caustics_reflective = False; S.cycles.caustics_refractive = False; S.cycles.sample_clamp_indirect = 6; S.render.threads_mode = "AUTO"; return S
def load(fn):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=fn); return [o for o in bpy.data.objects if o not in old]
def emit(name, strength, col=(1, 1, 1), edge=.35):
    """soft box: bright middle, darker rim"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); t = N.new("ShaderNodeTexCoord"); v = N.new("ShaderNodeVectorMath"); v.operation = "SUBTRACT"; v.inputs[1].default_value = (.5, .5, 0); ab = N.new("ShaderNodeVectorMath"); ab.operation = "ABSOLUTE"; s = N.new("ShaderNodeSeparateXYZ"); mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; r = N.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs[1].default_value = .5; r.inputs[2].default_value = .5 - edge / 2; r.inputs[3].default_value = 0; r.inputs[4].default_value = strength
    L.new(t.outputs["UV"], v.inputs[0]); L.new(v.outputs[0], ab.inputs[0]); L.new(ab.outputs[0], s.inputs[0]); L.new(s.outputs[0], mx.inputs[0]); L.new(s.outputs[1], mx.inputs[1]); L.new(mx.outputs[0], r.inputs[0]); L.new(r.outputs[0], e.inputs[1]); L.new(e.outputs[0], o.inputs[0]); return m
def box(name, pos, at, w, h, strength, col=(1, 1, 1), edge=.35):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (w, h, 1); d = (Vector(at) - Vector(pos)).normalized(); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.location = pos; o.data.materials.append(emit(name, strength, col, edge)); o.visible_camera = False; return o
def paper(col, rough=.75, z=0.0, back=1.2, r=.7, name="Paper", center=(0, 0)):
    """seamless sweep: flat, then a wide curve up"""
    V, F = [], []; W = 5.0; P = [(-3.0, 0)] + [(back + r * math.sin(a), r - r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 24)] + [(back + r, 4.0)]
    for y, zz in P: V += [(-W + center[0], y + center[1], z + zz), (W + center[0], y + center[1], z + zz)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); [setattr(p, "use_smooth", True) for p in me.polygons]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = .25; me.materials.append(m); return o
def lights(k=1.0, c=(0, 0, 0)):
    c = Vector(c); f = lambda *p: tuple(c + Vector(p)); box("Top", f(-.30, .22, 1.10), f(0, 0, 0), 1.3, .80, 8.5 * k, (1, .985, .96)); box("Left strip", f(-1.35, -.25, .55), f(0, 0, .02), .32, 1.5, 7 * k, (.93, .97, 1)); box("Back rim", f(.75, 1.25, .62), f(0, 0, .03), 1.3, .30, 12 * k, (1, .99, .97)); box("Front fill", f(.9, -1.5, .5), f(0, 0, 0), .8, .8, 1.3 * k, (1, 1, 1))
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .33, .36, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .16 * k
def camera(eye, at, lens=85, fstop=0, W=1920, H=1080):
    c = bpy.data.cameras.new("Cam"); o = bpy.data.objects.new("Cam", c); bpy.context.collection.objects.link(o); o.location = eye; d = Vector(at) - Vector(eye); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("-Z", "Y"); c.lens = lens; c.clip_start = .01; c.clip_end = 50
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = d.length
    S = bpy.context.scene; S.camera = o; S.render.resolution_x = W; S.render.resolution_y = H; return o
def render(fn, spp): S = bpy.context.scene; S.cycles.samples = spp; S.render.filepath = fn; S.render.image_settings.file_format = "PNG"; t = time.time(); bpy.ops.render.render(write_still=True); print("rendered", fn, round(time.time() - t), "s", flush=True)
def dark(k=1.0, c=(-.05, .03, 0)):
    """one-light scene: black room, a long strip overhead, a cool rim from behind, a narrow kicker, hardly any fill"""
    c = Vector(c); f = lambda *p: tuple(c + Vector(p))
    box("Key strip", f(.05, .40, .74), f(0, 0, 0), 1.25, .20, 30 * k, (1, .965, .91), .5); box("Rim", f(-.70, 1.05, .16), f(0, 0, .02), 1.2, .22, 26 * k, (.60, .81, 1), .5); box("Kicker", f(1.15, -.35, .22), f(0, 0, 0), .12, .9, 20 * k, (.88, .95, 1), .5); box("Edge strip", f(-.15, -1.25, .20), f(0, 0, 0), 1.7, .10, 7.5 * k, (.86, .94, 1), .5); box("Front fill", f(-.5, -1.3, .8), f(0, 0, 0), 1.3, .7, .9 * k, (.86, .93, 1), .6); box("Under", f(0, -.1, -.9), f(0, 0, 0), 1.2, .8, .6 * k, (.55, .75, 1), .6)
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .45, .55, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .022 * k
def bright(z, k=1.0, c=(-.05, .03, 0), tone=.60):
    """high-key studio for showing: near-white sweep, big soft top light, crisp strip for the steel, darker sides so that edges keep their outline"""
    paper((tone, tone * 1.005, tone * 1.01), z=z, center=(c[0], c[1])); c = Vector(c); f = lambda *p: tuple(c + Vector(p))
    box("Top", f(-.25, .20, 1.15), f(0, 0, 0), 1.35, .85, 5.6 * k, (1, .99, .975)); box("Strip", f(-1.25, -.35, .55), f(0, 0, .02), .26, 1.5, 7 * k, (.95, .98, 1)); box("Back rim", f(.75, 1.25, .62), f(0, 0, .03), 1.3, .26, 9 * k, (1, 1, 1)); box("Front fill", f(.9, -1.5, .5), f(0, 0, 0), .8, .8, 1.2 * k, (1, 1, 1))
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .33, .36, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .30 * k
