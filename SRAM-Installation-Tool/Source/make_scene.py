"""Scene for the animated explainer: tool (rail clamp) + the crate around the slot-8 board, all in the tool frame."""
import json, os, numpy as np
os.environ["SRAM_THREADS"] = "0"      # the web pages use plain shanks (true head and shank size, no threads)
import crate_fit as cf

SLOT = 8
fr = cf.frame_of(SLOT)
near, hits, cables = cf.check(SLOT, verbose=False)
conf = {}
for (n, t), v in hits.items():
    conf.setdefault(n, []).append(t)
REG_LO, REG_HI = np.array([-215.0, -46.0, -30.0]), np.array([125.0, 44.0, 96.0])
boxes = []
for n, p in cf.CR.items():
    if p["g"] in ("Ribbon & HV cables", "Network & fiber cables", "Harness (new)", "Fanout (new)", "Rack", "Floor & pit") or "label" in n or "rivet" in n or "screw" in n:
        continue
    if n.startswith("SRAM_aux_MB1") or "TARGETX" in n:
        continue
    lo, hi = cf.to_tool(p["lo"], p["hi"], fr)
    lo, hi = np.maximum(lo, REG_LO), np.minimum(hi, REG_HI)
    if np.any(hi - lo <= 0.05):
        continue
    boxes.append(dict(n=n, g=p["g"], c=p["c"], b=[round(float(x), 2) for x in list(lo) + list(hi)], hit=sorted(set(conf.get(n, [])))))
import sram_tool as _st
_sfx = "_limiter" if _st.LIM else ""
tool = json.load(open(f"out{_sfx}/viewer_data.json"))
parts = [dict(dict(name=p["name"], color=p["color"], group=p["group"], kind=p["kind"], motion=p["motion"], note=p["note"], v=p["v"], t=p["t"]),
              **{k: p[k] for k in ("sp", "u", "fast") if k in p})
         for p in tool["parts"] if p["group"] in ("d2", "card", "screw")]
scene = dict(variant=_st.VARIANT, parts=parts, boxes=boxes, slot=SLOT, hits=[[n, sorted(set(t))] for n, t in conf.items()])
json.dump(scene, open(f"explain/scene{_sfx}.json", "w"), separators=(",", ":"))
print(len(parts), "tool parts;", len(boxes), "crate boxes;", "conflicts:", [(n, len(t)) for n, t in conf.items()])
for b in boxes:
    print(b["n"], b["g"], b["b"])
