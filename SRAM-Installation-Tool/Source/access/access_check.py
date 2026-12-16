"""Tool-access check of the SRAM installation tool (report only; changes nothing in the model).

python3 access/access_check.py          -> both versions (each in its own process), writes access/results_A.json, results_B.json, access_report.md
python3 access/access_check.py A|B      -> one version only (results_<V>.json), then rewrites the report from whatever results exist

CHECK 1  heat-set inserts: each insert is pressed into its bare printed part. Soldering iron envelope along the hole axis from the hole mouth outward:
         tip dia 6 mm for 0..15 mm, iron body dia 12 mm for 15..120 mm. Obstacle = the part's own material in front of the mouth plane.
CHECK 2  screws: at the assembly step where the screw goes in (asm/asm_paths.py), driver envelope along the screw axis from the head top outward:
         shaft dia = key x 1.6 for 0..40 mm, handle dia 12 for 40..120 mm. Obstacles = every part placed before the screw (earlier steps, and earlier
         in the same step by its key frames), in its pose at that moment. If the shaft is blocked, an L-key (ISO 2936 arm lengths) is tried sideways.
         Also: the same envelope in the finished tool (can the screw be reached later), information only.
         Nuts: open-end wrench (jaws 3 mm, handle to 100 mm) in the six directions along the nut's flats; captive slots noted.
CHECK 3  dowel pins pressed into printed holes: punch (pin d - 0.5) for 0..30 mm, then dia 12 (press ram / hammer) to 120 mm, from the pin's trailing end
         along the push direction; the opposite side (support) is reported for information.
Model: sram_tool.py with SRAM_THREADS=0 (plain shanks; heads true size). Version A = default, B = SRAM_VARIANT=limiter."""
import os, sys, json, math, subprocess

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

# ---------------------------------------------------------------------------------------------- tool data
KEY = {"csk3": 2.0, "csk4": 2.5, "btn3": 2.0, "btn4": 2.5, "cap3": 2.5, "cap4": 3.0, "set3": 1.5, "set4": 2.0}       # hex key across flats (mm)
KEY_STD = {"csk": "ISO 10642", "btn": "ISO 7380", "cap": "ISO 4762", "set": "ISO 4026"}
LKEY = {1.5: (45, 14), 2.0: (50, 16), 2.5: (56, 18), 3.0: (63, 20)}                                  # ISO 2936 long / short arm
SHAFT_L, HANDLE_D, TOOL_L = 40.0, 12.0, 120.0
IRON = [(0.0, 15.0, 6.0, "tip"), (15.0, 120.0, 12.0, "iron body")]
# screws: part-name prefix -> (kind, size)
SCREWS = {"M4 flat-head screws, frame clamp": ("csk", 4), "M3 button-head screws, foot rail tab": ("btn", 3), "M3 x 8 cap screws, rail": ("cap", 3),
          "M3 x 30 cap screws, carriage": ("cap", 3), "Jaw screws, M4 x 12 flat head": ("csk", 4), "Travel stop: grip stop set screw": ("set", 4), "Limiter preload set screw": ("set", 3)}
NUTS = {"M4 nuts, frame clamp": 4, "M4 nut in the tower slot": 4}
PINS = ("Lever pivot pin", "Link pin", "Return spring cross pin", "Grip guide pin")
NUT_AF = {3: 5.5, 4: 7.0}
MARGIN = 15.0                                                                                        # obstacles farther than this from an envelope are not measured


def run_version(V):
    LIM = V == "B"
    os.environ["SRAM_VARIANT"] = "limiter" if LIM else "plain"
    os.environ["SRAM_THREADS"] = "0"
    sys.argv = [sys.argv[0]]                                           # sram_tool makes the folder named in argv[1]: keep its default (out / out_limiter, already there)
    sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "asm"))
    cwd = os.getcwd(); os.chdir(ROOT)
    import sram_tool as M
    os.chdir(cwd)
    import asm_paths
    from build123d import Pos, Rot, Cylinder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    SP = asm_paths.spec(LIM); AP = SP["P"]; SOLO = SP["solo"]; LAST = SP["last"]
    AX = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}

    # ---------------- geometry helpers
    def bbox(sh):
        b = Bnd_Box(); BRepBndLib.Add_s(sh, b); p0, p1 = b.CornerMin(), b.CornerMax()
        return (p0.X(), p0.Y(), p0.Z()), (p1.X(), p1.Y(), p1.Z())

    def common(a, b):
        op = BRepAlgoAPI_Common(a, b); op.Build()          # no fuzzy value: with one, the common with the half-space box comes out empty
        return op.Shape() if op.IsDone() else None

    def volume(sh):
        g = GProp_GProps(); BRepGProp.VolumeProperties_s(sh, g); return abs(g.Mass())

    def dist(a, b):
        d = BRepExtrema_DistShapeShape(a, b); d.Perform()
        return d.Value() if d.IsDone() else float("nan")

    def overlap(lo1, hi1, lo2, hi2, m=0.0):
        return all(lo1[i] <= hi2[i] + m and lo2[i] <= hi1[i] + m for i in range(3))

    def cyl_along(o, ax, a0, a1, dia):
        d = AX[ax]; c = [o[i] + d[i] * (a0 + a1) / 2 for i in range(3)]
        r = Rot(0, 90, 0) if d[0] else Rot(90, 0, 0) if d[1] else Rot(0, 0, 0)
        return Pos(*c) * r * Cylinder(dia / 2, a1 - a0)

    def halfspace(o, ax, s0):
        d = AX[ax]; lo = [-2000.0] * 3; hi = [2000.0] * 3
        i = [k for k in range(3) if d[k]][0]
        if d[i] > 0: lo[i] = o[i] + s0
        else: hi[i] = o[i] - s0
        return M.box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]).wrapped

    def interp(K, u):
        if u <= K[0][0]: return tuple(K[0][1:])
        for a, b in zip(K, K[1:]):
            if u <= b[0]:
                f = (u - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
                return tuple(a[i] + (b[i] - a[i]) * f for i in (1, 2, 3))
        return tuple(K[-1][1:])

    def arrive(K):
        """first u from which the key frames stay at zero offset"""
        u = K[-1][0]
        for kf in reversed(K):
            if any(abs(v) > 1e-9 for v in kf[1:]): break
            u = kf[0]
        return u

    # ---------------- items: every solid of every tool part, with its assembly spec (as asm/asm_check.py builds them)
    items = []
    for p in M.PARTS:
        if p["group"] != "d2": continue
        key = next(k for k in sorted(AP, key=len, reverse=True) if p["name"].startswith(k))
        sp = AP[key]
        sols = sorted(p["chk"].solids(), key=lambda s_: (round(s_.center().Z, 1), round(s_.center().X, 1)))
        if "split" in sp:
            assert len(sols) == len(sp["split"])
        for i, so in enumerate(sols):
            s2 = dict(sp, K=sp["split"][i]) if "split" in sp else sp
            nm = p["name"] + (f" #{i + 1}" if len(sols) > 1 else "")
            lo, hi = bbox(so.wrapped)
            items.append(dict(name=nm, part=p["name"], kind=p["kind"], solid=so, s=s2, lo=lo, hi=hi))

    def off(it, k, u):
        s = it["s"]
        a = interp(s["K"], 0 if k < s["st"] else (u if k == s["st"] else 1))
        b = interp(s["B"], 0 if k < s["bs"] else (u if k == s["bs"] else 1)) if "B" in s else (0, 0, 0)
        return tuple(a[i] + b[i] for i in range(3))

    def t_arr(it, k):
        """when the item is in place during step k (None: not yet)"""
        s = it["s"]
        if s["st"] > k: return None
        ua = arrive(s["K"]) if s["st"] == k else 0.0
        ub = arrive(s["B"]) if ("B" in s and s["bs"] == k) else 0.0
        if "B" in s and s["bs"] > k and s["st"] < k: ub = 0.0
        return max(ua, ub)

    def present(k, u, me):
        vis = [it for it in items if (it["s"]["st"] in SOLO[k] if k in SOLO else k >= it["s"]["st"])]
        out = []
        for it in vis:
            if it is me: continue
            ta = t_arr(it, k)
            if ta is None or ta > u + 1e-9: continue
            o = off(it, k, u)
            out.append((it, o))
        return out

    def finished(me):
        return [(it, (0.0, 0.0, 0.0)) for it in items if it is not me]

    def moved(it, o):
        return (Pos(*o) * it["solid"]).wrapped if any(abs(v) > 1e-9 for v in o) else it["solid"].wrapped

    def check_env(segs, obst, hs=None):
        """segs: [(label, TopoDS solid)], obst: [(name, TopoDS)]. Returns per segment: min clearance, nearest, hits [(name, vol, lo, hi)]"""
        res = []
        for lab, sh in segs:
            lo, hi = bbox(sh)
            best, near, hits = None, None, []
            for nm, ob in obst:
                olo, ohi = bbox(ob)
                if not overlap(lo, hi, olo, ohi, MARGIN): continue
                ob2 = common(ob, hs) if hs is not None else ob
                if ob2 is None: continue
                try:
                    if volume(ob2) < 1e-6: continue
                except Exception:
                    pass
                d = dist(sh, ob2)
                if d < 1e-4:
                    c = common(sh, ob2); v = volume(c) if c is not None else 0.0
                    if v > 1e-3:
                        clo, chi = bbox(c); hits.append((nm, v, clo, chi)); d = 0.0
                    else:
                        d = 0.0
                if best is None or d < best: best, near = d, nm
            res.append(dict(seg=lab, clear=best, near=near, hits=hits))
        return res

    def max_clear_d(make, obst, hs, dmax):
        """largest diameter of a segment (make(d) -> TopoDS) that hits nothing (bisection to 0.02 mm)"""
        lo_, hi_ = 0.0, dmax
        for _ in range(9):
            m = (lo_ + hi_) / 2
            if check_env([("x", make(m))], obst, hs)[0]["hits"]: hi_ = m
            else: lo_ = m
        return round(lo_, 2)

    def axial(o, ax, lo, hi):
        """range of a hit along the axis, measured from the start point o"""
        d = AX[ax]; i = [k for k in range(3) if d[k]][0]
        a, b = (lo[i] - o[i]) * d[i], (hi[i] - o[i]) * d[i]
        return min(a, b), max(a, b)

    def summarize(res, o, ax):
        hits = []
        for r in res:
            for nm, v, lo, hi in r["hits"]:
                a, b = axial(o, ax, lo, hi)
                hits.append(dict(seg=r["seg"], part=nm, vol=round(v, 2), a=round(a, 1), b=round(b, 1)))
        segs = [dict(seg=r["seg"], clear=None if r["clear"] is None else round(r["clear"], 2), near=r["near"]) for r in res]
        return hits, segs

    rows = []
    # ================================================================ CHECK 1: inserts (bare printed part)
    FR = next(p for p in M.PARTS if p["name"].startswith("Frame + fixed grip"))
    DS = next(p for p in M.PARTS if p["name"].startswith("Deep stop (part of the frame)"))
    BL = next(p for p in M.PARTS if p["name"].startswith("Carriage block"))
    reg = []                                                           # (label, insert part, M, mouth point, iron direction (outward from the mouth), hole d, depth, printed part(s))
    for rz in M.RAILZ:
        reg.append((f"M3 x 5.7 insert, rail, z={rz:g}", "M3 threaded inserts, rail", 3, (-52.0, M.YC, rz), "+x", M.ihd3, M.ihdep3, [FR, DS]))
    if not LIM:
        reg.append(("M4 x 8.1 insert, grip stop", "M4 threaded insert, stop screw", 4, (M.GSTOP[0], M.GSTOP[1], M.GS_ZB), "-z", M.ihd4s, M.ihdep4s, [FR, DS]))
    for hx in M.JAWX:
        reg.append((f"M4 x 8.1 insert, jaw, x={hx:g}", "M4 threaded inserts, jaw", 4, (hx, M.YC, M.ZF1), "-z", M.ihd4, M.ihdep4, [BL]))
    if LIM:
        _h, _d = M.ins_hole(3, M.SS_INS_L)
        reg.append(("M3 x 5.7 insert, limiter set screw", "M3 threaded insert, limiter", 3, (M.GS_X, M.YH, M.LOOP_Z0 + M.SS_REC), "-z", _h, M.SS_INS_L, [next(p for p in M.PARTS if p["name"] == M.GRIP_NAME)]))
    for lab, ipart, d, o, ax, hd, dep, prts in reg:
        # cross-check with the insert solid: its mouth end is at o along the axis
        ins = [it for it in items if it["part"].startswith(ipart) and all(it["lo"][i] - 0.5 <= o[i] <= it["hi"][i] + 0.5 for i in range(3))]
        assert ins, lab
        hs = halfspace(o, ax, 0.02)
        segs = [(f"{t} d{dd:g} {a0:g}-{a1:g} mm", cyl_along(o, ax, a0, a1, dd).wrapped) for a0, a1, dd, t in IRON]
        res = check_env(segs, [(p["name"].split(" (")[0], p["solid"].wrapped) for p in prts], hs)
        hits, sg = summarize(res, o, ax)
        for g, (a0, a1, dd, t) in zip(sg, IRON):
            if any(h["seg"] == g["seg"] for h in hits):
                g["max_d"] = max_clear_d(lambda d_: cyl_along(o, ax, a0, a1, d_).wrapped, [(p["name"].split(" (")[0], p["solid"].wrapped) for p in prts], hs, dd)
        rows.append(dict(check="insert", item=lab, loc=[round(v, 2) for v in o], axis=ax, tool="iron: tip d6 x 15, body d12 to 120",
                         step="before assembly (bare part)", part=prts[0]["name"].split(" (")[0], hole=f"d{hd:g} x {dep:.1f}",
                         clear="yes" if not hits else "no", hits=hits, segs=sg))
        print(lab, rows[-1]["clear"], sg, hits, flush=True)

    # ================================================================ CHECK 2: screws
    for it in items:
        key = next((k for k in SCREWS if it["part"].startswith(k)), None)
        if key is None: continue
        kind, size = SCREWS[key]
        ks = KEY[f"{kind}{size}"]
        s = it["s"]; k = s["st"]; u = arrive(s["K"])
        start = interp(s["K"], 0.0)
        i = max(range(3), key=lambda j: abs(start[j])); ax = ("+" if start[i] > 0 else "-") + "xyz"[i]     # the driver is on the side the screw comes from
        lo, hi = it["lo"], it["hi"]
        o = [(lo[j] + hi[j]) / 2 for j in range(3)]; o[i] = hi[i] if start[i] > 0 else lo[i]           # head top (or the set screw's socket end)
        hs = halfspace(o, ax, 0.02)

        def env_segs(oo):
            return [(f"shaft d{ks * 1.6:.1f} 0-{SHAFT_L:g} mm", cyl_along(oo, ax, 0, SHAFT_L, ks * 1.6).wrapped),
                    (f"handle d{HANDLE_D:g} {SHAFT_L:g}-{TOOL_L:g} mm", cyl_along(oo, ax, SHAFT_L, TOOL_L, HANDLE_D).wrapped)]
        me_off = off(it, k, u)
        o_now = [o[j] + me_off[j] for j in range(3)]
        obst = [(ot["name"], moved(ot, oo)) for ot, oo in present(k, u, it)]
        res = check_env(env_segs(o_now), obst, halfspace(o_now, ax, 0.02))
        hits, sg = summarize(res, o_now, ax)
        for g in sg:
            if any(h["seg"] == g["seg"] for h in hits):
                a0, a1, dd = (0, SHAFT_L, ks * 1.6) if g["seg"].startswith("shaft") else (SHAFT_L, TOOL_L, HANDLE_D)
                g["max_d"] = max_clear_d(lambda d_: cyl_along(o_now, ax, a0, a1, d_).wrapped, obst, halfspace(o_now, ax, 0.02), dd)
        clear = "yes" if not hits else "no"
        lkey = None
        if hits:                                                       # L-key (ISO 2936): one arm in the socket along the axis, the other across, 12 directions
            from build123d import Plane, Solid
            l1, l2 = LKEY[ks]; ac = ks * 1.155                          # hex across corners; 1.5 mm of the arm in the socket
            perp = [j for j in range(3) if j != i]; lkey = dict(perp="".join("xyz"[j] for j in perp))
            for mode, (la, lb) in (("short arm in the socket", (l2, l1)), ("long arm in the socket", (l1, l2))):
                out = la - 1.5; ok = []
                r0 = check_env([("axial arm", cyl_along(o_now, ax, 0, out, ac).wrapped)], obst, halfspace(o_now, ax, 0.02))
                if not r0[0]["hits"]:
                    for n in range(12):
                        th = math.radians(30 * n); c = list(o_now); d = AX[ax]
                        for j in range(3): c[j] += d[j] * (out - ac / 2)
                        vec = [0.0, 0.0, 0.0]; vec[perp[0]] = math.cos(th); vec[perp[1]] = math.sin(th)
                        arm = Solid.make_cylinder(ac / 2, lb, Plane(origin=tuple(c), z_dir=tuple(vec))).wrapped
                        if not check_env([("cross arm", arm)], obst)[0]["hits"]: ok.append(30 * n)
                lkey[mode] = dict(axial_clear=not r0[0]["hits"], axial_hits=sorted(set(h[0] for h in r0[0]["hits"])), ok_angles=ok)
            if any(v["ok_angles"] for k_, v in lkey.items() if k_ != "perp"): clear = "side only"
        # later access in the finished tool (information)
        res_f = check_env(env_segs(o), [(ot["name"], moved(ot, oo)) for ot, oo in finished(it)], hs)
        hits_f, sg_f = summarize(res_f, o, ax)
        rows.append(dict(check="screw", item=it["name"], loc=[round(v, 2) for v in o], axis=ax, tool=f"{KEY_STD[kind]} M{size}: {ks:g} mm key, shaft d{ks * 1.6:.1f}, handle d12",
                         step=k, u=round(u, 2), clear=clear, hits=hits, segs=sg, lkey=lkey, fin_hits=hits_f, fin_segs=sg_f))
        print(it["name"], "step", k, clear, sg, hits, "| finished:", [h["part"] for h in hits_f], flush=True)

    # ---------------- nuts: open-end wrench in the six directions along the flats
    for it in items:
        key = next((k for k in NUTS if it["part"].startswith(k)), None)
        if key is None: continue
        size = NUTS[key]; af = NUT_AF[size]; e = af / math.cos(math.radians(30))
        lo, hi = it["lo"], it["hi"]; c = [(lo[j] + hi[j]) / 2 for j in range(3)]
        flats_x = abs((hi[0] - lo[0]) - af) < 0.2                      # flats face +-x
        base = 90.0 if flats_x else 0.0
        s = it["s"]; k = s["st"]
        z0, z1 = lo[2] + 0.2, hi[2] - 0.2
        body = M.box(-e / 2, 100, -(af / 2 + 3), af / 2 + 3, z0, z1) - M.box(-e / 2 - 1, e / 2 + 0.5, -(af / 2 + 0.15), af / 2 + 0.15, z0 - 1, z1 + 1)
        # obstacles: everything in place at the end of the nut's step, except the nut and the screw through it
        obst = []
        for ot, oo in present(k, 1.0, it):
            if any(ot["part"].startswith(sk) for sk in SCREWS) and ot["lo"][0] <= c[0] <= ot["hi"][0] and ot["lo"][1] <= c[1] <= ot["hi"][1]: continue
            obst.append((ot["name"], moved(ot, oo)))
        dirs = []
        for n in range(6):
            ang = base + 60 * n
            w = (Pos(c[0], c[1], 0) * Rot(0, 0, ang) * body).wrapped
            r = check_env([("wrench", w)], obst)[0]
            dirs.append(dict(ang=ang % 360, clear=not r["hits"], hits=sorted(set(h[0] for h in r["hits"])), gap=None if r["clear"] is None else round(r["clear"], 2)))
        captive = "tower slot" in it["part"]
        rows.append(dict(check="nut", item=it["name"], loc=[round(v, 2) for v in c], axis="+z (screw from below)", tool=f"M{size} nut: held by its slot" if "tower slot" in it["part"] else f"M{size} nut: {af:g} mm open-end wrench",
                         step=k, clear="captive" if captive else ("yes" if any(d["clear"] for d in dirs) else "no"), dirs=dirs, captive=captive))
        print(it["name"], rows[-1]["clear"], [(d["ang"], d["clear"], d["hits"]) for d in dirs], flush=True)

    # ================================================================ CHECK 3: dowel pins pressed into printed holes
    for it in items:
        if not any(it["part"].startswith(pp) for pp in PINS): continue
        s = it["s"]; k = s["st"]; u = arrive(s["K"])
        start = interp(s["K"], 0.0)
        i = max(range(3), key=lambda j: abs(start[j])); ax = ("+" if start[i] > 0 else "-") + "xyz"[i]   # the pin comes from this side: the punch is there
        lo, hi = it["lo"], it["hi"]; pd = min(hi[j] - lo[j] for j in range(3))
        o = [(lo[j] + hi[j]) / 2 for j in range(3)]; o[i] = hi[i] if start[i] > 0 else lo[i]
        me_off = off(it, k, u); o_now = [o[j] + me_off[j] for j in range(3)]
        obst = [(ot["name"], moved(ot, oo)) for ot, oo in present(k, u, it)]
        segs = [(f"punch d{pd - 0.5:.1f} 0-30 mm", cyl_along(o_now, ax, 0, 30, pd - 0.5).wrapped), ("ram/hammer d12 30-120 mm", cyl_along(o_now, ax, 30, 120, 12).wrapped)]
        res = check_env(segs, obst, halfspace(o_now, ax, 0.02))
        hits, sg = summarize(res, o_now, ax)
        for g, (a0, a1, dd) in zip(sg, ((0, 30, pd - 0.5), (30, 120, 12.0))):
            if any(h["seg"] == g["seg"] for h in hits):
                g["max_d"] = max_clear_d(lambda d_: cyl_along(o_now, ax, a0, a1, d_).wrapped, obst, halfspace(o_now, ax, 0.02), dd)
        # how deep the pin end sits in its hole: material round the axis (d + 3) that starts at the pin end
        ring = cyl_along(o_now, ax, 0, 30, pd + 3).wrapped; rec = 0.0
        for nm, ob in obst:
            c = common(ob, ring)
            if c is None or volume(c) < 1e-4: continue
            a, b = axial(o_now, ax, *bbox(c))
            if a < 0.05: rec = max(rec, b)
        # support side (information): the same envelope from the leading end, the other way
        ax2 = ("-" if ax[0] == "+" else "+") + ax[1]
        o2 = list(o_now); o2[i] = (lo[i] if start[i] > 0 else hi[i]) + me_off[i]
        segs2 = [(f"support d{pd - 0.5:.1f} 0-30 mm", cyl_along(o2, ax2, 0, 30, pd - 0.5).wrapped), ("support d12 30-120 mm", cyl_along(o2, ax2, 30, 120, 12).wrapped)]
        res2 = check_env(segs2, obst, halfspace(o2, ax2, 0.02))
        hits2, sg2 = summarize(res2, o2, ax2)
        rows.append(dict(check="pin", item=it["name"], loc=[round((lo[j] + hi[j]) / 2, 2) for j in range(3)], axis=ax, tool=f"punch d{pd - 0.5:.1f}, then press ram / hammer d12",
                         step=k, u=round(u, 2), clear="yes" if not hits else "no", hits=hits, segs=sg, sup_hits=hits2, sup_segs=sg2, pin_d=round(pd, 2), recess=round(rec, 2)))
        print(it["name"], "step", k, rows[-1]["clear"], sg, hits, "| support:", sg2, [h["part"] for h in hits2], flush=True)

    json.dump(dict(version=V, rows=rows), open(os.path.join(HERE, f"results_{V}.json"), "w"), indent=1)


# ---------------------------------------------------------------------------------------------- report
FIX = {   # item-name prefix -> suggested fix for a failing item
    "M3 x 8 cap screws, rail": "nothing to change in the model. The straight shaft (d4.0, 0-40 mm) is clear with 1.0 mm in the rail's counterbore; only a d12 handle "
                               "beyond 47 mm from the head grazes the flat flange of the foot rail (z 0.3-1.9), which runs under the axis to x = 84.5. Use a 2.5 mm L-key "
                               "(either arm in the socket works, see the row), a ball driver tilted a few degrees, or a driver with a handle no thicker than the "
                               "largest clear diameter given in the row. Say so in step 3 of the build guide (\"2.5 mm L-key\").",
}


def fmt_loc(l):
    return "(" + ", ".join(f"{v:g}" for v in l) + ")"


def short(n):
    if n is None: return "-"
    for a, b in ((" (printed)", ""), (", Century Spring 70126SCS", ""), (", Century Spring 71078SCS", ""), (": 3/16 x 1 in stainless bar", ""),
                 (", 1.5 mm stainless sheet (bent)", ""), (", machined 304 stainless", ""), (" (1 x 30, 2 x 18)", ""), (", 50 mm", ""), (", ESD plastic", "")):
        n = n.replace(a, b)
    return n


def base(n):
    return short(n).split(" #")[0]


def fmt_segs(r):
    out = []
    for g in r["segs"]:
        nm = g["seg"].split(" d")[0]
        if g.get("max_d") is not None:
            continue
        out.append(f"{nm} {g['clear']:.2f} mm to {short(g['near'])}" if g["clear"] is not None else f"{nm}: nothing within {MARGIN:g} mm")
    return "; ".join(out)


def fmt_clear(r):
    if r["check"] == "nut":
        if r["captive"]:
            return "captive: sits in a slot in the tower (slot 7.3 mm across the 7.0 mm flats), held against turning by the slot; no wrench needed"
        ok = [f"{d['ang']:g}°" for d in r["dirs"] if d["clear"]]
        bad = [f"{d['ang']:g}° ({', '.join(sorted(set(base(h) for h in d['hits'])))})" for d in r["dirs"] if not d["clear"]]
        return ("wrench fits from " + ", ".join(ok) if ok else "no wrench direction clear") + "; blocked: " + "; ".join(bad)
    s = ""
    if r["hits"]:
        segs = {g["seg"]: g for g in r["segs"]}
        out = []
        for h in r["hits"]:
            md = segs[h["seg"]].get("max_d")
            out.append(f"{h['seg'].split(' d')[0]} hits {short(h['part'])} at {h['a']:g}-{h['b']:g} mm from the head ({h['vol']:g} mm³)"
                       + (f"; largest clear diameter there {md:g} mm" if md is not None else ""))
        s = "; ".join(out)
        rest = fmt_segs(r)
        if rest: s += "; " + rest
        if r.get("lkey"):
            lk = r["lkey"]
            for mode in ("short arm in the socket", "long arm in the socket"):
                v = lk[mode]
                if v["ok_angles"]:
                    s += f"; L-key, {mode}: fits, other arm free in {len(v['ok_angles'])} of 12 directions in the {lk['perp']} plane"
                elif not v["axial_clear"]:
                    s += f"; L-key, {mode}: blocked along the axis by " + ", ".join(short(x) for x in v["axial_hits"])
                else:
                    s += f"; L-key, {mode}: other arm blocked in every direction"
        return s
    t = fmt_segs(r)
    if r["check"] == "pin":
        t = (f"pin end {r['recess']:g} mm inside its hole (punch needed); " if r["recess"] > 0.05 else "pin end flush or proud; ") + t
    return t


def later(r):
    if r["check"] == "pin":
        return "support side: " + ("clear" if not r["sup_hits"] else "blocked by " + ", ".join(sorted(set(base(h["part"]) for h in r["sup_hits"]))))
    if r["check"] != "screw": return "-"
    if not r["fin_hits"]: return "reachable"
    sh = sorted(set(base(h["part"]) for h in r["fin_hits"] if h["seg"].startswith("shaft") and h["a"] <= 15))
    return "covered within 15 mm of the head by: " + ", ".join(sh) if sh else "shaft clear for 15 mm; farther out: " + ", ".join(sorted(set(base(h["part"]) for h in r["fin_hits"])))


def report():
    res = {}
    for V in ("A", "B"):
        f = os.path.join(HERE, f"results_{V}.json")
        if os.path.exists(f): res[V] = json.load(open(f))["rows"]
    L = ["# Tool access check: heat-set inserts, screws, nuts, pressed pins", "",
         "Made by `access/access_check.py` (re-run from the work folder: `python3 access/access_check.py`, about 1 min for both versions). "
         "Model: `sram_tool.py` with SRAM_THREADS=0 (plain shanks, heads and inserts true size). Assembly order and the pose of every part at each moment "
         "from `asm/asm_paths.py`, with the same rule as `asm/asm_check.py` for which parts are present (bench steps show only the bench parts). The model was not changed.", "",
         "Envelopes (straight, along the hole / screw / pin axis, from the hole mouth / head top / pin end outward):", "",
         "- **Insert** (pressed into the bare printed part before assembly): iron tip d6 for 0-15 mm, iron body d12 for 15-120 mm. Obstacle: the part's own material "
         "in front of the mouth plane (the frame includes its deep stop).",
         "- **Screw** (at its assembly step; obstacles are the parts already in place, in their pose at that moment, e.g. the rail carriage pushed up or down in step 3): "
         "hex shaft d = key x 1.6 for 0-40 mm, handle d12 for 40-120 mm. Keys: ISO 7380 M3 2 mm, ISO 10642 M4 2.5 mm, ISO 4762 M3 2.5 mm, ISO 4026 M4 set screw 2 mm. "
         "Where anything is hit, an ISO 2936 L-key is tried both ways (one arm in the socket along the axis, the other across in 12 directions); 'side only' = only an L-key fits. "
         "Last column: the same envelope in the finished tool (information only: can the screw be re-tightened later).",
         "- **Nut**: open-end wrench (7 mm jaws 3 mm wide, 2.8 mm thick, handle to 100 mm) in the six directions along the flats (angle in the x-y plane, 0° = +x, 90° = +y).",
         "- **Pressed pin**: punch d = pin - 0.5 for 0-30 mm, press ram / hammer d12 for 30-120 mm, from the pin's trailing end on the side it is pushed in from. "
         "Last column: the same envelope from the other end (support side), information only.", "",
         "Clearance = smallest gap between the envelope and anything in its way (obstacles more than 15 mm away are not measured). Axis = the side the tool is on "
         "(-z = tool below the part, pointing up). Hit ranges are measured along the axis from the mouth / head top / pin end.", ""]
    fails = []; n = {}
    for V, rows in res.items():
        L += [f"## Version {V}" + (" (default)" if V == "A" else " (SRAM_VARIANT=limiter)"), ""]
        L += ["| item | step | location (x, y, z) | axis | tool | clear | minimum clearance or what it hits | later / support side |", "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            n[(V, r["check"])] = n.get((V, r["check"]), 0) + 1
            step = r["step"] if r["check"] not in ("screw", "pin") else f"{r['step']} (u={r['u']:g})"
            item = short(r["item"]) + (f" (in {r['part']}, hole d{r['hole'][1:]})" if r["check"] == "insert" else "")
            L.append(f"| {item} | {step} | {fmt_loc(r['loc'])} | {r['axis']} | {r['tool']} | {r['clear']} | {fmt_clear(r)} | {later(r)} |")
            if r["clear"] in ("no", "side only"):
                fails.append((V, r))
        L.append("")
    L += ["Counts: " + "; ".join(f"{V}: " + ", ".join(f"{n.get((V, c), 0)} {c}s" for c in ("insert", "screw", "nut", "pin")) for V in res), ""]
    L += ["## Failures and suggested fixes", ""]
    if not fails:
        L.append("None: every insert, screw and pressed pin has a straight tool path.")
    for V, r in fails:
        fx = next((v for k_, v in FIX.items() if r["item"].startswith(k_)), None)
        L.append(f"- **Version {V}, {short(r['item'])}** ({r['clear']}): {fmt_clear(r)}. Suggested fix: {fx or 'see the row.'}")
    L += ["", "## Notes (not failures)", ""]
    for V, rows in res.items():
        tight = [f"{short(r['item'])}: {g['seg'].split(' d')[0]} {g['clear']:.2f} mm to {short(g['near'])}" for r in rows if r["check"] in ("insert", "screw") and r["clear"] == "yes"
                 for g in r["segs"] if g["clear"] is not None and g["clear"] < 0.5]
        if tight: L.append(f"- Version {V}, clear but under 0.5 mm: " + "; ".join(tight) + ".")
        cov = [f"{short(r['item'])} ({later(r).split(': ', 1)[1]})" for r in rows if r["check"] == "screw" and later(r).startswith("covered")]
        if cov: L.append(f"- Version {V}, screws that cannot be reached straight in the finished tool (they are reachable at their own step, as checked above): " + "; ".join(cov) + ".")
    L += ["- The pressed pins whose ends sit inside their holes need a pin punch smaller than the hole (the check uses pin d - 0.5); the pin rows give the depth.",
          "- Not modelled: the hand on the driver or wrench, the iron's cable and stand, how the part is held while an insert is pressed or a pin is pushed, and a tilted tool "
          "(every check is straight along the axis, which is the worst case for a ball driver).", ""]
    open(os.path.join(HERE, "access_report.md"), "w").write("\n".join(L))
    print(os.path.join(HERE, "access_report.md"))


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "both"
    if arg in ("A", "B") and os.environ.get("ACCESS_CHILD"):
        run_version(arg)
    elif arg in ("A", "B"):
        subprocess.run([sys.executable, os.path.abspath(__file__), arg], check=True, env=dict(os.environ, ACCESS_CHILD="1", SRAM_THREADS="0"))
        report()
    elif arg == "report":
        report()
    else:
        for V in ("A", "B"):
            subprocess.run([sys.executable, os.path.abspath(__file__), V], check=True, env=dict(os.environ, ACCESS_CHILD="1", SRAM_THREADS="0"))
        report()
