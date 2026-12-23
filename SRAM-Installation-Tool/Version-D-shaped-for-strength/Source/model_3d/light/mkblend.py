"""studio scene as a .blend, ready to render: mkblend.py VER out.blend"""
import sys; sys.path.insert(0, "/home/claude/bl")
from studio import *
V, out = sys.argv[1:3]; S = reset(); O = load(f"/home/claude/show/dist/tool_{V}.glb"); P = [o.matrix_world @ Vector(c) for o in O if o.type == "MESH" for c in o.bound_box]; lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
paper((.115, .1175, .1185), z=lo[2] - .0002, center=(-.05, .02)); lights(1.0, (-.05, .03, 0)); c = Vector([(a + b) / 2 for a, b in zip(lo, hi)]) + Vector((0, 0, .012)); d = Vector((-.288, -.655, .496)).normalized(); camera(tuple(c + d * .86), tuple(c), 85, 0, 1920, 1080)
S.cycles.device = "GPU"; S.cycles.samples = 128; S.cycles.adaptive_threshold = .02; S.render.fps = 30; S.render.use_persistent_data = True; S.render.filepath = "//render_" + V + ".png"
print("actions", [a.name for a in bpy.data.actions], "tracks", sum(len(o.animation_data.nla_tracks) for o in O if o.animation_data)); print({im.name: (tuple(im.size), bool(im.packed_file)) for im in bpy.data.images})
for a in bpy.data.screens: pass
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print(bpy.app.version_string, os.path.getsize(out) / 1e6, "MB")
