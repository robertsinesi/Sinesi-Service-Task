"""14 Dec 2026: the RHIC module tops were 5 mm too high in the crate model (crate z 470.6, tool frame y = -8.95).
Robbie (photos IMG_9608/9789/9807/9808): the module top is level with its edge connector on the motherboard (crate z 465.6,
tool frame y = -13.95), so the space under the SRAM card stays the same going out from the board. This lowers every RHIC
module by 5 mm at its top: the board, plate and frame members end 5 mm lower; the top frame member and the HV connector
and tag on it move down 5 mm. Cables are not touched. Idempotent: does nothing once the tops are at 465.6."""
import json, base64, numpy as np, os
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crate_data.json")
D = json.load(open(F))
V = np.frombuffer(base64.b64decode(D["verts"]), dtype="<i2").reshape(-1, 3).copy()
OLD, NEW = 4706, 4656                       # 0.1 mm units
moved = 0
for n, g, c, o, v0, nv, i0, ni in D["parts"]:
    if g != "RHIC" or "ribbon" in n:
        continue
    a = V[v0:v0 + nv]
    if n.endswith(("frame_top", "HV_conn", "HV_tag")):
        if a[:, 2].min() >= 4616 - 1 and (n.endswith("frame_top") and a[:, 2].max() == OLD or not n.endswith("frame_top") and a[:, 2].min() >= OLD):
            a[:, 2] -= OLD - NEW; moved += 1
    elif a[:, 2].max() == OLD:
        a[a[:, 2] == OLD, 2] = NEW; moved += 1
D["verts"] = base64.b64encode(V.astype("<i2").tobytes()).decode()
D.setdefault("notes", []).append("2026-12-14: RHIC module tops lowered 5 mm to the edge-connector top (Robbie, photos IMG_9608/9789/9807/9808).") if moved else None
json.dump(D, open(F, "w"))
print("RHIC parts lowered:", moved)
