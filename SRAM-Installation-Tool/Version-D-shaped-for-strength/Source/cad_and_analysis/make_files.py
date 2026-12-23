"""Parts list, cost, STEP and STL files of version D, straight from the model."""
import csv, os, math
import tool_d as T
from build123d import *
OUT = "/mnt/user-data/outputs/D_drive"
for d in ("cad/stl", "cad/stl fit test", "drawings", "pictures"): os.makedirs(f"{OUT}/{d}", exist_ok=True)
P = T.PARTS; RHO = 1.27
def bb(s): b = s.bounding_box(); return f"{b.size.X:.1f} x {b.size.Y:.1f} x {b.size.Z:.1f}"
R = []
def row(part, qty, kind, mat, spec, price, pack, need4, note="", src=""):
    """price for a pack of `pack`; need4 = quantity for four tools (same unit as pack)"""
    n = math.ceil(need4 / pack - 1e-9) if price else 0; R.append(dict(item=len(R) + 1, part=part, qty_per_tool=qty, kind=kind, material=mat, specification=spec, buy_for_4_tools=f"{n} x {pack}" if price else "", price_each=price or "", cost_4_tools=round(n * price, 2) if price else "", price_source=src, note=note))
PR = ["Body with fixed grip", "Lever with twist hub", "Jaw block", "Latch slide with finger tab"]; ES = ["Push pads with far hook", "Anvil pad", "Front anvil with deep stop", "Foot rail cover", "Foot rail shoe"]
def vol(n, _c={}):
    """cm3 from a closed triangle copy: the exact integrator is off by up to 8 % on the long splines of the lever and the body"""
    if n not in _c:
        import trimesh, numpy as np
        t = 0
        for q in P[n]["s"].solids(): v, f = q.tessellate(.01, .1); m = trimesh.Trimesh([(p.X, p.Y, p.Z) for p in v], np.array(f)); m.merge_vertices(digits_vertex=4); assert m.is_watertight, n; t += m.volume / 1000
        _c[n] = t
    return _c[n]
mp, me = sum(map(vol, PR)) * RHO, sum(map(vol, ES)) * RHO
NOTE = {"Body with fixed grip": "flat on its back face, no supports; 5 walls, 60 % infill", "Lever with twist hub": "flat, hub up, no supports; 5 walls, solid (100 %) for 30 mm round the hub, 60 % elsewhere", "Jaw block": "solid; upside down (bar side on the bed), small supports under the strip's ledge", "Latch slide with finger tab": "solid; bar side on the bed", "Push pads with far hook": "solid; bar side on the bed", }
for i, n in enumerate(PR): row(n, 1, "printed", "PETG", f"{vol(n):.1f} cm3, {vol(n) * RHO:.0f} g, {bb(P[n]['s'])} mm", 13.99 if i == 0 else 0, 1000, mp * 4 * 1.2 if i == 0 else 0, NOTE.get(n, "") + (f"; one spool covers all four PETG parts of four tools ({mp * 4 * 1.2:.0f} g with 20 % spare)" if i == 0 else ""), "project price list, 14 Dec" if i == 0 else "")
for i, n in enumerate(ES): row(n, 1, "printed", "ESD-PETG", f"{vol(n):.2f} cm3, {bb(P[n]['s'])} mm", 2.19 if i == 0 else 0, 25, me * 4 * 1.2 if i == 0 else 0, NOTE.get(n, "flat; glued on") + (f"; Prusament PETG ESD 25 g samples cover all five ESD parts ({me * 4 * 1.2:.0f} g)" if i == 0 else ""), "project price list, 14 Dec" if i == 0 else "")
SMB = "Speedy Metals, read 22 Dec 2026"
row("Front bar", 1, "metal: saw, drill, tap", "1018 cold-finished steel", "3/16 x 1 in flat bar, 201.5 mm; notch 48.5 x 8.7 mm", 11.94, 1829, 4 * (201.5 + 199.5 + 10) + 25, "8 pieces from one 72 in length. It must be cold-finished 1018 (yield 370 MPa), not annealed 304. Oil or black it", SMB)
row("Back bar", 1, "metal: saw, drill, tap", "1018 cold-finished steel", "3/16 x 1 in flat bar, 199.5 mm", 0, 1, 0, "from the same length")
row("Strip for each bar", 2, "metal: saw", "1018 cold-finished steel", "1/8 x 1 in flat bar, 96 mm", 7.57, 914, 8 * 101, "glued on the outside of each bar before drilling; 8 pieces from one 36 in length", SMB)
row("Foot rail", 1, "metal, cut and bent", "4130 sheet, normalized", "0.063 in; version B's part with three changes: flange 1.3 mm shorter, one 4.5 mm hole added, rear end 5 mm shorter with its screw hole moved 5.6 mm forward", 6.65, 4, 4, "one 6 x 12 in sheet makes four", "project price list, 15 Dec")
SS = "The Spring Store, read 21 Dec 2026"
row("Limiter spring", 2, "bought", "302 stainless", "Acxess PC051-360-7000-SST-0801 (9.98 N/mm, free 20.3 mm)", 2.44, 1, 10, "price each from 10 up; 8 needed, 2 spare to pick matched pairs", SS)
row("Return spring and lift spring", 2, "bought", "music wire", "Acxess PC028-375-7750-MW-0880 (0.64 N/mm, free 22.4 mm)", 2.09, 1, 10, "same spring twice: lever to body, and between the bars; free length 2.5 x its diameter, so it cannot buckle; price each from 10 up", "Acxess Spring, read 21 Dec 2026")
row("Latch spring", 1, "bought", "music wire", "Acxess PC015-125-18000-MW-1000", 2.17, 1, 4, "", "project price list, 14 Dec")
row("Pivot standoff 6-32 x 3/8", 1, "on hand", "aluminium", "McMaster 93330A443, 1/4 in OD", 0, 1, 0, "on hand according to the project notes; check that there are four")
row("Button head screw 6-32 x 3/16", 1, "on hand", "18-8", "McMaster 92949A143", 0, 1, 0, "on hand according to the project notes")
row("Flat head screw 6-32 x 1/2, 82 deg", 1, "bought", "18-8", "from behind, into the standoff", 4.00, 50, 4, "", "estimate, not looked up")
row("Washer AN960-6", 3, "bought", "steel", "3/8 in OD x 0.032 in", 3.00, 50, 12, "two under the standoff, one on the hub", "estimate, not looked up")
row("Flat head screw M4 x 25", 2, "bought", "A2", "ISO 10642 / DIN 7991", 4.39, 50, 8, "hinge screws", "estimate: price of the M4 x 30 pack")
row("Flat head screw M4 x 16", 2, "bought", "A2", "ISO 10642 / DIN 7991", 2.99, 50, 8, "body to back bar", "estimate: between the M4 x 12 and x 18 packs")
row("Heat-set insert M4 x 8.1", 2, "bought", "brass", "CNC Kitchen", 11.99, 50, 8, "in the body", "project price list, 14 Dec")
row("Button head screw M3 x 8", 2, "bought", "A2", "ISO 7380-1", 3.99, 50, 8, "foot rail", "estimate, project price list")
row("Button head screw M3 x 12", 5, "bought", "A2", "ISO 7380-1", 3.99, 50, 20, "4 in the jaw block; the latch slide hangs on the fifth", "project price list, 14 Dec")
row("Washer M3", 3, "bought", "A2", "DIN 125", 1.29, 50, 12, "two foot rail spacers, one under the latch screw", "estimate, project price list")
row("Grease", 1, "consumable", "", "PTFE or silicone grease, small tube", 5.00, 4, 4, "on the hub thread: part of the strength, not only comfort", "estimate, not looked up")
row("Epoxy", 1, "consumable", "", "J-B Weld PlasticWeld 25 ml", 5.69, 4, 4, "pads, anvils, shoe, cover", "project price list, 14 Dec")
row("Steel epoxy", 1, "consumable", "", "J-B Weld Original, 2 oz", 5.93, 4, 4, "strips onto the bars: 1040 psi (7.2 MPa) lap shear on steel", "Walmart, read 22 Dec 2026")
row("Thread locker", 1, "consumable", "", "Loctite 243, 6 ml", 9.97, 4, 4, "all screws into metal", "project price list, 14 Dec")
tot = sum(r["cost_4_tools"] or 0 for r in R)
with open(f"{OUT}/tool_D_parts_list_and_cost.csv", "w", newline="") as f:
    w = csv.DictWriter(f, R[0].keys()); w.writeheader(); w.writerows(R); f.write(f"\n,Total for four tools (USD; without shipping to Hawaii and tax),,,,,,,{tot:.2f}\n,Per tool,,,,,,,{tot / 4:.2f}\n")
open("/home/claude/d/cost.txt", "w").write(f"${tot:.0f} {len(R)}")
import json; json.dump(dict(lever=vol("Lever with twist hub"), body=vol("Body with fixed grip")), open("/home/claude/d/volumes.json", "w"))
print(len(R), "lines; four tools $%.2f, one $%.2f; PETG %.0f g, ESD %.1f g a tool" % (tot, tot / 4, mp, me))
safe = lambda n: n.replace(",", "").replace("/", "-").replace(" ", "_")
if __name__ == "__main__" and os.environ.get("CAD", "1") == "1":
    for n in PR + ES: export_stl(P[n]["s"], f"{OUT}/cad/stl/{safe(n)}.stl", 0.01, 0.1)
    for n in ("Front bar", "Back bar", "Foot rail"): export_step(P[n]["s"], f"{OUT}/drawings/{n.lower().replace(' ', '_')}.step"); export_stl(P[n]["s"], f"{OUT}/cad/stl fit test/{safe(n)}_plastic_stand_in.stl", 0.02, 0.2)
    kids = []
    for n, p in P.items(): q = p["s"]; c = Compound(q.solids()) if len(q.solids()) > 1 else q.solids()[0]; c.label = n; c.color = Color(p["c"]); kids.append(c)
    export_step(Compound(children=kids, label="SRAM tool version D"), "/tmp/tool_D_whole_tool.step")
    import zipfile, glob
    with zipfile.ZipFile(f"{OUT}/cad/tool_D_step.zip", "w", zipfile.ZIP_DEFLATED) as z: z.write("/tmp/tool_D_whole_tool.step", "tool_D_whole_tool.step")
    with zipfile.ZipFile(f"{OUT}/cad/tool_D_printed_parts_stl.zip", "w", zipfile.ZIP_DEFLATED) as z: [z.write(f, os.path.basename(f)) for f in sorted(glob.glob(f"{OUT}/cad/stl/*.stl"))]
    print("files written")
