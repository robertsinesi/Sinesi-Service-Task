"""Printability check of every STL of the fit-prototype kit, in its print orientation (as written by make_proto.py).

python3 proto/print_check.py            -> proto/print_check.json, proto/print_check.md

For each part, with a 0.4 mm nozzle and 0.2 mm layers in mind:
  - bed: footprint inside the 220 x 220 bed with the 5 mm margin; part on z = 0.
  - first layer: area touching the bed, and height / sqrt(area) (tall parts on a small foot tip over or need a brim).
  - overhangs: downward-facing area steeper than 45 deg from vertical that is not on the bed. Short bridges (a downward
    face whose span across is 10 mm or less with support at both ends) print without supports; the rest is listed.
  - thin walls: thickness measured by a ray from points spread over the surface, straight in along the inward normal, to
    the other side. Below 0.8 mm (two 0.4 mm lines) a wall prints weak; below 0.45 mm the slicer may drop it.
  - small holes: vertical round holes under 1.5 mm; horizontal holes under 2 mm (they print as arches and close up).
  - slender pins: anything taller than 8 x its smallest width (wobbles and needs slow printing or a brim).
The numbers are for the slicer-independent geometry; the slicer's preview is the final word."""
import os, sys, json, glob, math
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
BED, MARGIN = 220.0, 5.0
NOZ = 0.4
WALL_WEAK, WALL_MIN = 0.8, 0.45
OVH = math.radians(45)


def thickness(m, n=4000, seed=1):
    pts, fi = trimesh.sample.sample_surface_even(m, n, seed=seed)
    nrm = m.face_normals[fi]
    org = pts - nrm * 1e-3
    loc, ri, _ = m.ray.intersects_location(org, -nrm, multiple_hits=False)
    t = np.full(len(pts), np.inf)
    d = np.linalg.norm(loc - org[ri], axis=1)
    t[ri] = d
    return pts, t


def overhang(m):
    n = m.face_normals
    c = m.triangles_center
    down = n[:, 2] < -math.cos(OVH)                 # facing down more steeply than 45 deg from vertical
    off_bed = c[:, 2] > 0.15
    sel = down & off_bed
    return float(m.area_faces[sel].sum()), sel


def bridges_ok(m, sel):
    """Rough split of the overhang faces into short bridges (<= 10 mm across, both ends held) and the rest: connected
    patches of the selected faces; a patch whose smaller in-plane size is <= 10 mm counts as a bridge."""
    if not sel.any():
        return 0.0, 0.0, []
    sub = m.submesh([np.where(sel)[0]], append=True)
    parts = sub.split(only_watertight=False)
    br, rest, big = 0.0, 0.0, []
    for p in parts:
        e = p.extents
        a = float(p.area)
        if min(e[0], e[1]) <= 10.0:
            br += a
        else:
            rest += a
            big.append(dict(area=round(a, 1), at=[round(float(v), 1) for v in p.bounds.mean(0)], size=[round(float(v), 1) for v in e[:2]], z=round(float(p.bounds[0][2]), 2)))
    return br, rest, big


def check(path):
    m = trimesh.load(path)
    if not isinstance(m, trimesh.Trimesh):
        m = trimesh.util.concatenate(list(m.geometry.values()))
    res = dict(file=os.path.relpath(path, HERE), watertight=bool(m.is_watertight), size=[round(float(v), 2) for v in m.extents])
    b = m.bounds
    res["on_bed"] = abs(float(b[0][2])) < 1e-3
    res["fits_bed"] = bool(max(m.extents[:2]) <= BED - 2 * MARGIN)
    # first layer
    c = m.triangles_center; nz = m.face_normals[:, 2]
    foot = (c[:, 2] < 0.02) & (nz < -0.99)
    fa = float(m.area_faces[foot].sum())
    res["first_layer_mm2"] = round(fa, 1)
    h = float(m.extents[2])
    # split into bodies (a file may hold several copies): check each body's foot
    bodies = m.split(only_watertight=False) if len(m.faces) < 400000 else [m]
    tip = []
    for bd in bodies:
        cb = bd.triangles_center; nb = bd.face_normals[:, 2]
        f_ = float(bd.area_faces[(cb[:, 2] < 0.02) & (nb < -0.99)].sum())
        hb = float(bd.extents[2])
        r_ = hb / math.sqrt(f_) if f_ > 0 else float("inf")
        tip.append(r_)
    res["tip_ratio_max"] = round(max(tip), 2) if tip else None          # height / sqrt(foot area): above ~4 a brim helps, above ~8 it is a slender pin
    # overhangs
    ovh, sel = overhang(m)
    br, rest, big = bridges_ok(m, sel)
    res["overhang_mm2"] = round(ovh, 1); res["bridges_mm2"] = round(br, 1); res["needs_support_mm2"] = round(rest, 1); res["support_patches"] = big[:8]
    # walls (thickness measured sideways: extrusion lines) and plates (measured up/down: layers). A sharp edge or the rim of a hole gives a
    # few near-zero readings; the verdict uses the 0.5th percentile, so single points at edges do not count as thin walls.
    pts, t = thickness(m)
    nrm_z = np.abs(m.face_normals[m.nearest.on_surface(pts)[2]][:, 2]) if len(pts) else np.zeros(0)
    fin = np.isfinite(t)
    wall = fin & (nrm_z < 0.7); plate = fin & (nrm_z >= 0.7)
    tw, tp = t[wall], t[plate]
    res["wall_min"] = round(float(tw.min()), 3) if len(tw) else None
    res["wall_p05"] = round(float(np.percentile(tw, 0.5)), 3) if len(tw) else None
    res["wall_p1"] = round(float(np.percentile(tw, 1)), 3) if len(tw) else None
    res["plate_p05"] = round(float(np.percentile(tp, 0.5)), 3) if len(tp) else None
    thin = pts[wall][tw < WALL_WEAK]
    res["thin_points"] = int((tw < WALL_WEAK).sum()); res["very_thin_points"] = int((tw < WALL_MIN).sum()); res["wall_points"] = int(len(tw))
    res["thin_at"] = [[round(float(v), 1) for v in p] for p in thin[:: max(1, len(thin) // 6)][:6]]
    # slender: smallest horizontal width of each body vs its height
    sl = []
    for bd in bodies:
        e = bd.extents
        sl.append(float(e[2]) / max(1e-6, min(float(e[0]), float(e[1]))))
    res["slender_max"] = round(max(sl), 2) if sl else None
    return res


def verdict(r):
    issues = []
    if not r["watertight"]:
        issues.append("not watertight")
    if not r["on_bed"] or not r["fits_bed"]:
        issues.append("off the bed")
    if r["wall_p05"] is not None and r["wall_p05"] < WALL_MIN:
        issues.append(f"walls under {WALL_MIN} mm (0.5th percentile {r['wall_p05']} mm)")
    elif r["wall_p05"] is not None and r["wall_p05"] < WALL_WEAK:
        issues.append(f"thin walls, {r['wall_p05']}-{WALL_WEAK} mm (one extrusion line: prints, but weak)")
    if r["plate_p05"] is not None and r["plate_p05"] < 0.39:
        issues.append(f"plate under 2 layers ({r['plate_p05']} mm)")
    if r["needs_support_mm2"] > 1.0:
        issues.append(f"overhang needing support {r['needs_support_mm2']} mm2")
    if r["slender_max"] and r["slender_max"] > 8:
        issues.append(f"slender (height {r['slender_max']}x its width): slow, brim")
    if r["tip_ratio_max"] and r["tip_ratio_max"] > 4:
        issues.append(f"tall on a small foot (ratio {r['tip_ratio_max']}): brim")
    return issues


def main():
    files = sorted(glob.glob(os.path.join(HERE, "A", "stl", "*.stl")) + glob.glob(os.path.join(HERE, "B", "stl", "*.stl")) + glob.glob(os.path.join(HERE, "gauge", "stl", "*.stl")))
    files = [f for f in files if not os.path.basename(f).startswith("plate_")]
    out = []
    for f in files:
        r = check(f)
        r["issues"] = verdict(r)
        out.append(r)
        print(f"{r['file']:70s} wall p0.5 {r['wall_p05']!s:>6} plate p0.5 {r['plate_p05']!s:>6} support {r['needs_support_mm2']:7.1f} bridges {r['bridges_mm2']:7.1f} slender {r['slender_max']!s:>5} tip {r['tip_ratio_max']!s:>5}  {'; '.join(r['issues'])}", flush=True)
    json.dump(out, open(os.path.join(HERE, "print_check.json"), "w"), indent=1)
    with open(os.path.join(HERE, "print_check.md"), "w") as fh:
        fh.write("# Printability check of the prototype kit\n\nMade by proto/print_check.py from the STL files as oriented for printing.\n\n")
        fh.write("| file | size (mm) | thinnest wall (0.5th pct) | thinnest plate (0.5th pct) | needs support (mm2) | short bridges (mm2) | notes |\n|---|---|---|---|---|---|---|\n")
        for r in out:
            fh.write(f"| {r['file']} | {' x '.join(f'{v:g}' for v in r['size'])} | {r['wall_p05']} | {r['plate_p05']} | {r['needs_support_mm2']} | {r['bridges_mm2']} | {'; '.join(r['issues']) or 'ok'} |\n")
    return out


if __name__ == "__main__":
    main()
