"""14 Dec 2026: Robbie's calipers give 19.7 mm between the two boards of a pair (93/94, 95/97, 98/99, 101/102); the crate model had them on the
20.32 mm VME pitch, 18.7 mm PCB to PCB. This moves the second board of each pair (MB2, MB4, MB6, MB8: slots 9, 13, 17, 20) and everything on
it (its RHIC module, SCROD, SRAM card, TARGETX cards, guides, cables to it, labels) 1.0 mm further from the first, so the pairs are 19.7 mm apart.
Idempotent (records itself in D['notes'])."""
import json, base64, numpy as np, os, re
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crate_data.json")
D = json.load(open(F))
TAG = "2026-12-14: board pairs 19.7 mm apart"
if any(TAG in n for n in D.get("notes", [])):
    print("already done"); raise SystemExit
V = np.frombuffer(base64.b64decode(D["verts"]), dtype="<i2").reshape(-1, 3).copy()
PAIRS = {"MB2": ("94", "2"), "MB4": ("97", "4"), "MB6": ("99", "6"), "MB8": ("102", "8")}
def mine(n):
    for mb, (sc, rh) in PAIRS.items():
        if n.startswith(("motherboard_" + mb + "_", mb + "_", "RHIC_" + rh + "_", "SCROD_" + sc, "SCROD_label_" + sc, "SRAM_aux_" + mb, "TARGETX_" + mb + "_")):
            return True
        if re.search(r"(_|^)" + mb + r"(_|$)", n) and ("jumper" in n or "label" in n or "harness" in n.lower()):
            return True
        if n.startswith("cable_") and re.search(r"_" + sc + r"$", n):
            return True
    return False
moved = 0
done = set()
for n, g, c, o, v0, nv, i0, ni in D["parts"]:
    if mine(n) and (v0, nv) not in done:
        V[v0:v0 + nv, 0] -= 10            # crate x down 1.0 mm = 1.0 mm further out from the first board's component side
        done.add((v0, nv)); moved += 1
D["verts"] = base64.b64encode(V.astype("<i2").tobytes()).decode()
D.setdefault("notes", []).append(TAG + " (second board of each pair moved 1.0 mm; Robbie's calipers)")
json.dump(D, open(F, "w"))
print("parts moved:", moved)
