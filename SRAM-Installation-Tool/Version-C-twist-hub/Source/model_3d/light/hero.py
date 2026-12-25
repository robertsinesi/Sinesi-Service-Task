"""demonstration pictures: hero.py VER out kind W H spp   kind = rest | apart"""
import sys; sys.path.insert(0, "/home/claude/bl")
from studio import *
V, out, kind, W, H, spp = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
S = reset(); O = load(f"/home/claude/show/dist/tool_{V}.glb")
if kind == "apart":
    n = 0
    for o in O:
        if o.animation_data:
            ad = o.animation_data
            for t in ad.nla_tracks: t.mute = "apart" not in t.name.lower() and "apart" not in t.strips[0].name.lower()
            a = [t for t in ad.nla_tracks if not t.mute]
            if a: s = a[0].strips[0]; ad.action = s.action; ad.action_slot = s.action_slot if hasattr(s, "action_slot") else ad.action_slot; n += 1; end = s.action.frame_range[1]
            [setattr(t, "mute", True) for t in ad.nla_tracks]
    S.frame_set(int(sys.argv[7]) if len(sys.argv) > 7 else int(end)); print("moved", n, "frame", S.frame_current, end)
bpy.context.view_layer.update(); P = [o.matrix_world @ Vector(c) for o in O if o.type == "MESH" for c in o.bound_box]; lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]; print("box", lo, hi)
bright(lo[2] - (.0002 if kind == "rest" else .03))
c = Vector([(a + b) / 2 for a, b in zip(lo, hi)]); d = Vector((-.288, -.655, .496)).normalized()
f = 85; r = max(((p - c) - d * (p - c).dot(d)).length for p in P); dist = r / math.tan(math.atan(36 * H / W / 2 / f)) * .82 if kind == "apart" else .84; rt = d.cross(Vector((0, 0, 1))).normalized() * -1; up = d.cross(rt); up = up if up.z > 0 else -up; c = c + (rt * .017 - up * .020 if kind == "rest" else Vector()); camera(tuple(c + d * dist), tuple(c), f, 0, W, H); S.cycles.adaptive_threshold = .03; render(out, spp)
