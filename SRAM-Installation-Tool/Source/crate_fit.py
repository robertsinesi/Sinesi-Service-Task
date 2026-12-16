"""Place the rail-clamp tool in the BKLM crate model and list every overlap with crate parts.
Crate parts are taken as their bounding boxes (they are boxes in the crate model); cables are listed separately.
Tool frame: x = depth from the motherboard front edge, y = up from the mezzanine connector axis, z = out of the component side."""
import json, base64, os, sys
import numpy as np
from build123d import Box, Pos
import sram_tool as st

HERE = os.path.dirname(os.path.abspath(__file__))
CR = {}
_boxes = os.path.join(HERE, "crate", "crate_boxes.json")
if not os.path.exists(_boxes):
    _boxes = os.path.join(HERE, "crate_boxes.json")
if os.path.exists(_boxes):                       # compact copy kept with the sources: bounding boxes only
    for n, g, c, o, *b in json.load(open(_boxes))["parts"]:
        CR[n] = dict(g=g, lo=np.array(b[:3]), hi=np.array(b[3:]), c=c, o=o)
else:                                            # full model decoded from klm_crate_viewer.html (const DATA)
    D = json.load(open(os.path.join(HERE, "crate", "crate_data.json")))
    V = np.frombuffer(base64.b64decode(D["verts"]), dtype="<i2").reshape(-1, 3) / 10.0
    for n, g, c, o, v0, nv, i0, ni in D["parts"]:
        a = V[v0:v0 + nv]
        CR[n] = dict(g=g, lo=a.min(0), hi=a.max(0), c=c, o=o)
# 13 Dec: the bar across the top rear of the front section (front_bar_*) is in the crate model but not in the crate (Robbie, and the crate photos): left out.
for _n in [n for n in CR if n.startswith("front_bar")]:
    del CR[_n]
SLOT_MB = {8: "MB1", 9: "MB2", 12: "MB3", 13: "MB4", 16: "MB5", 17: "MB6", 19: "MB7", 20: "MB8"}


def frame_of(slot):
    k = SLOT_MB[slot]
    mb = CR[f"motherboard_{k}_s{slot}"]; mz = CR[f"{k}_mezz_conn"]
    return mb["lo"][0], mb["hi"][1], (mz["lo"][2] + mz["hi"][2]) / 2      # X of the component face, Y of the front edge, Z of the connector axis


def to_tool(lo, hi, fr):
    xs, yf, za = fr
    x0, x1 = yf - hi[1], yf - lo[1]
    y0, y1 = lo[2] - za, hi[2] - za
    z0, z1 = xs - hi[0], xs - lo[0]
    return np.array([x0, y0, z0]), np.array([x1, y1, z1])


def check(slot, verbose=True, skip_parts=()):
    fr = frame_of(slot); k = SLOT_MB[slot]
    tool = [p for p in st.PARTS if p["group"] == "d2"]
    skip_g = ("Ribbon & HV cables", "Network & fiber cables", "Harness (new)", "Fanout (new)")
    skip_n = (f"SRAM_aux_{k}_s{slot}", f"{k}_mezz_conn") + tuple(skip_parts)
    near = []
    for n, p in CR.items():
        if p["g"] in skip_g or n in skip_n or "label" in n:
            continue
        lo, hi = to_tool(p["lo"], p["hi"], fr)
        if hi[0] < -200 or lo[0] > 95 or hi[1] < -20 or lo[1] > 22 or hi[2] < -25 or lo[2] > 85:
            continue
        lo = np.maximum(lo, [-260, -60, -80]); hi = np.minimum(hi, [160, 60, 120])
        near.append((n, lo, hi))
    hits = {}
    for n, lo, hi in near:
        sz = hi - lo
        if min(sz) <= 0.01:
            continue
        b = Pos(*((lo + hi) / 2)) * Box(*sz)
        for s, dx in ((0.0, 0.0), (1.0, 0.0), (0.0, st.DEEP), (1.0, st.DEEP)):   # working position closed / open, and pushed to the deep stop (latch pulled: taking a card off)
            for p in tool:
                v = st.vol(st.deep_solid(p, s) if dx else st.moved(p, s, "d2"), b)
                if v > 0.05:
                    key = (n, p["name"])
                    hits[key] = max(hits.get(key, 0), v)
    cables = []
    for n, p in CR.items():
        if p["g"] in ("Network & fiber cables",):
            lo, hi = to_tool(p["lo"], p["hi"], fr)
            if not (hi[0] < -200 or lo[0] > 0 or hi[1] < -13 or lo[1] > 15 or hi[2] < -20 or lo[2] > 80):
                cables.append(n)
    if verbose:
        print(f"\n=== slot {slot} ({k}): {len(near)} crate parts near, {len(hits)} overlaps")
        byc = {}
        for (n, t), v in hits.items():
            byc.setdefault(n, []).append((t.split(":")[0].split("(")[0].strip(), round(v, 1)))
        for n, l in byc.items():
            lo, hi = to_tool(CR[n]["lo"], CR[n]["hi"], fr)
            print(f"  {n:28s} x[{lo[0]:7.1f},{hi[0]:7.1f}] y[{lo[1]:6.1f},{hi[1]:6.1f}] z[{lo[2]:6.1f},{hi[2]:6.1f}]  <- " + ", ".join(f"{a} {b}" for a, b in sorted(l, key=lambda q: -q[1])[:6]))
        print("  cables whose routed path crosses the tool volume:", cables)
    return near, hits, cables


if __name__ == "__main__":
    for s in [int(a) for a in sys.argv[1:]] or [8, 9, 19, 20]:
        check(s)
