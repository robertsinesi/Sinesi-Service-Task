"""Parts list, cost, STEP and STL files of version C, straight from the model."""
import csv, os, math
import tool_c as T
from build123d import *
OUT = "/mnt/user-data/outputs/Version C - twist hub"
for d in ("CAD/STL print", "CAD/STL fit test (metal parts in plastic)", "CAD/STEP metal parts", "Drawings", "Pictures", "Model source"): os.makedirs(f"{OUT}/{d}", exist_ok=True)
P = T.PARTS; RHO = 1.27
def bb(s): b = s.bounding_box(); return f"{b.size.X:.1f} x {b.size.Y:.1f} x {b.size.Z:.1f}"
R = []
def row(part, qty, kind, mat, spec, price, pack, need4, note="", src=""):
    """price for a pack of `pack`; need4 = quantity for four tools (same unit as pack)"""
    n = math.ceil(need4 / pack - 1e-9) if price else 0; R.append(dict(item=len(R) + 1, part=part, qty_per_tool=qty, kind=kind, material=mat, specification=spec, buy_for_4_tools=f"{n} x {pack}" if price else "", price_each=price or "", cost_4_tools=round(n * price, 2) if price else "", price_source=src, note=note))
PR = ["Body with fixed grip", "Lever with twist hub", "Jaw block", "Latch slide with finger tab"]; ES = ["Push pads with far hook", "Anvil pad", "Front anvil with deep stop", "Foot rail cover", "Foot rail shoe"]
vol = lambda n: P[n]["s"].volume / 1000
mp, me = sum(map(vol, PR)) * RHO, sum(map(vol, ES)) * RHO
NOTE = {"Body with fixed grip": "flat on its back face, no supports; 4 or more walls, 60 % infill", "Lever with twist hub": "flat, hub up, no supports; solid (100 %) from the hub to the start of the grip", "Jaw block": "solid; upside down (bar side on the bed), small supports under the strip's ledge", "Latch slide with finger tab": "solid; bar side on the bed", "Push pads with far hook": "solid; bar side on the bed", }
for i, n in enumerate(PR): row(n, 1, "printed", "PETG", f"{vol(n):.1f} cm3, {vol(n) * RHO:.0f} g, {bb(P[n]['s'])} mm", 13.99 if i == 0 else 0, 1000, mp * 4 * 1.2 if i == 0 else 0, NOTE.get(n, "") + (f"; one spool covers all four PETG parts of four tools ({mp * 4 * 1.2:.0f} g with 20 % spare)" if i == 0 else ""), "project price list, 14 Dec" if i == 0 else "")
for i, n in enumerate(ES): row(n, 1, "printed", "ESD-PETG", f"{vol(n):.2f} cm3, {bb(P[n]['s'])} mm", 2.19 if i == 0 else 0, 25, me * 4 * 1.2 if i == 0 else 0, NOTE.get(n, "flat; glued on") + (f"; Prusament PETG ESD 25 g samples cover all five ESD parts ({me * 4 * 1.2:.0f} g)" if i == 0 else ""), "project price list, 14 Dec" if i == 0 else "")
row("Front bar", 1, "metal, cut, tapered, drilled", "1018 cold-finished steel", "5/16 x 1 in flat bar, 201.5 mm; one straight taper on the back, 7.94 to 3.4 mm; notch with 6.35 mm radii", 17.58, 1829, 4 * (201.5 + 199.5 + 10) + 25, "8 pieces from one 72 in length. 1018 cold-finished as priced; any mild steel or 304 also keeps a factor above 4 on the net section. Oil or black it", "Speedy Metals, read 22 Dec 2026")
row("Back bar", 1, "metal, cut, tapered, drilled", "1018 cold-finished steel", "5/16 x 1 in flat bar, 199.5 mm; the same taper", 0, 1, 0, "from the same length")
row("Foot rail", 1, "metal, cut and bent", "4130 sheet, normalized", "0.063 in; own flat pattern foot_rail_flat.dxf, one 90 degree bend, three holes", 6.65, 4, 4, "one 6 x 12 in sheet makes four. Do not use version B's flat pattern", "project price list, 15 Dec")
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
row("Button head screw M3 x 8", 6, "bought", "A2", "ISO 7380-1", 3.99, 50, 24, "4 in the jaw block, 2 in the foot rail", "estimate, project price list")
row("Button head screw M3 x 10", 1, "bought", "A2", "ISO 7380-1", 3.99, 50, 4, "the latch slide hangs on it", "estimate: price of the M3 x 12 pack")
row("Washer M3", 3, "bought", "A2", "DIN 125", 1.29, 50, 12, "two foot rail spacers, one under the latch screw", "estimate, project price list")
row("Grease", 1, "consumable", "", "PTFE or silicone grease, small tube", 5.00, 4, 4, "on the hub thread: part of the strength, not only comfort", "estimate, not looked up")
row("Epoxy", 1, "consumable", "", "J-B Weld PlasticWeld 25 ml", 5.69, 4, 4, "pads, anvils, shoe, cover", "project price list, 14 Dec")
row("Thread locker", 1, "consumable", "", "Loctite 243, 6 ml", 9.97, 4, 4, "all screws into metal", "project price list, 14 Dec")
tot = sum(r["cost_4_tools"] or 0 for r in R)
with open(f"{OUT}/tool_C_parts_list_and_cost.csv", "w", newline="") as f:
    w = csv.DictWriter(f, R[0].keys()); w.writeheader(); w.writerows(R); f.write(f"\n,Total for four tools (USD; without shipping to Hawaii and tax),,,,,,,{tot:.2f}\n,Per tool,,,,,,,{tot / 4:.2f}\n")
open("/home/claude/cf/cost.txt", "w").write(f"${tot:.0f} {len(R)}")
print(len(R), "lines; four tools $%.2f, one $%.2f; PETG %.0f g, ESD %.1f g a tool" % (tot, tot / 4, mp, me))
safe = lambda n: n.replace(",", "").replace("/", "-")
if __name__ == "__main__" and os.environ.get("CAD", "1") == "1":
    for n in PR + ES: export_stl(P[n]["s"], f"{OUT}/CAD/STL print/{safe(n)}.stl", 0.01, 0.1)
    for n in ("Front bar", "Back bar", "Foot rail"): export_step(P[n]["s"], f"{OUT}/CAD/STEP metal parts/{n}.step"); export_stl(P[n]["s"], f"{OUT}/CAD/STL fit test (metal parts in plastic)/{n} - plastic stand-in.stl", 0.02, 0.2)
    kids = []
    for n, p in P.items(): s = p["s"]; c = Compound(s.solids()) if len(s.solids()) > 1 else s.solids()[0]; c.label = n; c.color = Color(p["c"]); kids.append(c)
    a = Compound(children=kids, label="SRAM tool version C"); export_step(a, f"{OUT}/CAD/tool_C_whole_tool.step"); print(os.listdir(f"{OUT}/CAD"))
