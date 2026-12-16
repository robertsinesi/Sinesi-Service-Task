#!/usr/bin/env python3
"""Parts list (bill of materials) of the SRAM installation tool, generated from the CAD model.
    python3 bom.py                        version A (no force limiter) -> bom/tool_A_parts_list.csv
    SRAM_VARIANT=limiter python3 bom.py   version B (force limiter)    -> bom/tool_B_parts_list.csv
Printed-part volumes and all bounding boxes come from the solids of sram_tool.PARTS (group "d2"); quantities are counted from the
solids and checked against the number in brackets in the part name. Standards and lengths are checked against the FASTENERS table
of the model log (log.txt / log_limiter.txt). Supplier part numbers are only those in sourcing/sourcing.md."""
import os, sys, csv, re, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["SRAM_THREADS"] = "0"
VAR = "B" if os.environ.get("SRAM_VARIANT", "") == "limiter" else "A"
with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):      # the model prints a lot (and writes its exports) on import
    import sram_tool as st

RHO = 1.27                      # g/cm3, PETG (ESD-PETG taken as the same)
N_TOOLS = 3
COLS = ["item", "part", "qty_per_tool", "qty_for_3_tools", "kind", "material", "standard_or_catalogue", "size", "length_mm",
        "supplier_example", "url", "made_how", "print_volume_cm3", "print_mass_g", "bounding_box_mm", "note"]
PRUSA = "Prusa Research (CNC Kitchen threaded inserts)"
MCM = "McMaster-Carr"
U_INS = {"M3": "https://www.prusa3d.com/en/product/threaded-inserts-m3-standard-100-pcs/",
         "M4 std": "https://www.prusa3d.com/en/product/threaded-inserts-m4-standard-50-pcs",
         "M4 short": "https://www.prusa3d.com/product/heat-set-inserts-m4-short-50-pcs/"}

parts = {p["name"]: p for p in st.PARTS if p["group"] == "d2"}
mism, undetermined, rows = [], [], []

def bbox(s):
    b = s.bounding_box(); return (b.size.X, b.size.Y, b.size.Z)
def bbs(s): return " x ".join(f"{v:.1f}" for v in bbox(s))
def get(prefix, required=True):
    m = [p for n, p in parts.items() if n.startswith(prefix)]
    if not m:
        if required: raise SystemExit("part not in model: " + prefix)
        return None
    return m[0]
def nsol(p): return len(p["solid"].solids())
def check_qty(p, expect=None):
    """quantity = number of solids; compared with the number in brackets of the name (or `expect`)."""
    n = nsol(p)
    m = re.search(r"\((\d+)\)\s*$", p["name"])
    e = expect if expect is not None else (int(m.group(1)) if m else None)
    if e is not None and e != n:
        mism.append(f"{VAR}: '{p['name']}' says {e}, model has {n} solids")
    return n

LOG = open(os.path.join(HERE, "log_limiter.txt" if VAR == "B" else "log.txt")).read()
def in_log(designation):
    if designation.replace(" ", "") not in LOG.replace(" ", ""):
        mism.append(f"{VAR}: '{designation}' not in the FASTENERS table of the model log")

def add(kind_order, item_part, qty, kind, material="", std="", size="", length="", supplier="", url="", how="", vol="", mass="", bb="", note=""):
    rows.append(dict(_o=kind_order, part=item_part, qty_per_tool=qty, qty_for_3_tools=qty * N_TOOLS, kind=kind, material=material,
                     standard_or_catalogue=std, size=size, length_mm=length, supplier_example=supplier, url=url, made_how=how,
                     print_volume_cm3=vol, print_mass_g=mass, bounding_box_mm=bb, note=note))

# ---- printed ---------------------------------------------------------------------------------------------
def printed(prefix, label, mat, note, how_extra="", solid_list=None):
    p = get(prefix, required=False)
    if p is None: return
    s = p["solid"]
    if prefix.startswith("Frame"):                       # the deep stop fingers are printed as part of the frame (one STL, one solid)
        s = (s + get("Deep stop")["solid"]).clean()
    v = s.volume / 1000.0
    add(1, label, 1, "Printed", mat, "", "", "", "", "",
        f"FDM print, {mat}, 0.2 mm layers" + how_extra, f"{v:.2f}", f"{v * RHO:.1f}", bbs(s), note)
    return p

printed("Frame + fixed grip", "Frame + fixed grip (with finger loop)", "PETG", "One piece: base, tower (rail seat, slider tunnel) and the slider's guide channel in front of it (two walls, a roof with an opening over the drive pin), the two lever ears, the fixed (lower) grip with the finger loop under it (46 x 22 mm opening, 7 mm walls) and the return spring's lower guide pin on its top, and the deep stop fingers at its front end. Prints flat (the component-side face down).")
printed("Lever + moving grip", "Lever + moving grip (with thumb loop)", "PETG", f"Turns on the 5 mm pivot pin in the frame's ears; its short arm drives the slider through the 4 mm slider pin; thumb loop on top of the moving (upper) grip; a short pin under the arm holds the return spring's upper end. Prints flat.")
printed("Lever (printed)", "Lever", "PETG", "Version B. Turns on the pivot pin; short arm to the slider; a bar runs back inside the moving grip with a 3.9 mm hole for the guide pin and the pocket for the limiter spring's lower end.")
printed("Moving grip", "Moving grip with thumb loop", "PETG", f"Version B. The part the hand squeezes: hangs on the pivot pin by two hinge plates, guide pin in arc slots; limiter spring in a bore behind the thumb loop, set screw and insert on top.")
printed("Slider", "Slider", "PETG", f"Runs {st.S_TRAV:g} mm in the tower's tunnel and the guide channel; a slot through it, slanted {st.math.degrees(st.WEDGE):.1f} deg, for the drive pin's bearing; 3.9 mm hole for the slider pin in its fork. Prints flat. Grease its sides (where it runs in the guide) before use.")
printed("Carriage block", "Carriage block", "PETG", "Riser bolted to the rail carriage, front part on the jaw (M4 inserts); the 5 mm drive pin is pressed into the riser's top (hole 4.9). Prints flat. Same part in A and B.")
printed("Foot rail shoe", "Foot rail shoe", "ESD-PETG", "ESD contact part, so ESD-PETG. Glued under the foot rail's flange: the only part of the foot rail that can touch the board.", " + epoxy to foot rail")
printed("Latch slide", "Latch slide", "PETG", f"Spring loaded (pushed by the latch spring at its face, x = {st.SLIDE_FACE:.1f}); 2.1 mm x 6 mm blind hole in its ear for the 2 mm rod (epoxy), 1.25 mm of plastic round the hole.", " + epoxy to latch rod")
printed("Latch guide", "Latch guide", "PETG", "Glued under the front jaw (epoxy row below) with the latch slide and spring inside; 1.6 mm x 12 mm printed pin on the spring seat centres the latch spring.", " + epoxy to front jaw")
printed("Push pads", "Push pads (3 pads + web, one piece)", "ESD-PETG", "ESD contact part, so ESD-PETG. One printed piece (pads A, B, C joined by a web). Glued under the front jaw.", " + epoxy to front jaw")
a = get("Anvil pad")
big, small = sorted(a["solid"].solids(), key=lambda s: -s.volume)
for s, lab in ((big, "Anvil pad, large (behind the connector)"), (small, "Anvil pad, small")):
    add(1, lab, 1, "Printed", "ESD-PETG", "", "", "", "", "", "FDM print, ESD-PETG, 0.2 mm layers + epoxy to back jaw",
        f"{s.volume / 1000:.2f}", f"{s.volume / 1000 * RHO:.1f}", bbs(s),
        "ESD contact part, so ESD-PETG. The model's single 'Anvil pad' is two separate pieces; this is one of them. Glued to the back jaw.")
printed("Latch pull knob", "Latch pull knob", "PETG", "Printed knob, 2.1 mm x 6 mm blind hole for the latch rod (epoxy), all edges rounded 1 mm. Glued to the rod on the bench, then rod and knob go in together.", " + epoxy to latch rod")

# ---- metal -----------------------------------------------------------------------------------------------
BAR = "304 stainless"
bj = get("Back jaw"); fj = get("Front jaw"); fr = get("Foot rail"); hk = get("Far hook")
add(2, "Back jaw", 1, "Stainless bar, cut", BAR, "3/16 x 1 in flat bar, 304", "4.76 x 25.4 mm", f"{bbox(bj['solid'])[0]:.1f}", "", "",
    f"Cut from 3/16 x 1 in 304 flat bar, {len(st.CLAMP)} countersunk holes (M4 ISO 10642 heads, 4.5 mm holes); {len(st.TAB_SCREWS)} holes in the SCROD-side edge, 2.5 mm drill 6.5 deep, tapped M3, for the foot rail's tab", "", "", bbs(bj["solid"]),
    "Stock is a bought bar; the length is the finished length. Supplier not in the sourcing notes.")
nh = 3
nh = st.NJ
add(2, "Front jaw", 1, "Stainless bar, cut", BAR, "3/16 x 1 in flat bar, 304", "4.76 x 25.4 mm", f"{bbox(fj['solid'])[0]:.1f}", "", "",
    (f"Cut from 3/16 x 1 in 304 flat bar, {nh} countersunk holes; top face milled to {st.P['fj_gap_t']:.2f} mm from x = {st.FJ_STEP_X:g} to the tip (the part between the boards), R0.5 inside corner" if st.FJ_MILLED else f"Cut from 3/16 x 1 in 304 flat bar, {nh} countersunk holes; plain bar, nothing milled"), "", "", bbs(fj["solid"]),
    "The far hook (machined 304) is silver-brazed to the tip of this jaw. Supplier not in the sourcing notes.")
add(2, "Foot rail", 1, "Steel sheet, cut and bent", "4130 steel, normalized (AMS 6345, yield 517 MPa min; see the force analysis)", "0.063 in sheet, 4130 normalized", f"{st.FOOT_T:.4g} mm", "", "Aircraft Spruce 03-23400 (6 x 12 in, makes 4)", "https://www.aircraftspruce.com/catalog/pnpages/03-23400.php",
    f"Cut from flat sheet (saw/shear and file, or laser): a wall strip with a tab below it at the rear and the flange beside it at the far end; inside corners R{st.TAB_R:g}, R2, R3; a 2 mm relief slot (round end) where the bend starts; {len(st.TAB_SCREWS)} x 3.4 mm holes in the tab; 1 bend 90 deg over the flange's length only (x {st.FLANGE_X0:g} to 84.5), inside radius about {st.FOOT_T:.1f} mm (brake or vise). Flat pattern: drawings/foot_rail_flat.dxf",
    "", "", bbs(fr["solid"]), "Bounding box is of the bent part. 4130 rusts: cold-blue (black oxide) or oil it after bending, no paint on the flange's underside. Shop-made or a sheet-metal service (quote needs the DXF uploaded).")
hb = bbox(hk["solid"])
add(2, "Far hook", 1, "Stainless, machined", "304 stainless", "machined from 304 plate or bar (CNC mill or wire EDM)", "thickness varies: tab 1.75, leg 1.5, ledge 0.95 mm", "", "", "",
    "CNC-machined (or wire-EDM) from 304 plate, one piece; inside corners R0.5 (1 mm end mill) except the ledge-to-leg corner beside the card (sharp, wire EDM); silver-brazed to the tip of the front jaw",
    "", "", bbs(hk["solid"]),
    "Cannot be bent from one sheet (thickness varies). The 0.45 mm cheek along the card's lower edge is very thin for milling: wire EDM is the safer process. Brazed to the front jaw tip. Stock size and supplier not chosen.")
undetermined.append("Far hook: stock size and supplier, milled or wire-EDM (304 stainless, silver-brazed to the front jaw)")

# ---- bought ----------------------------------------------------------------------------------------------
rail = get("Linear rail"); car = get("Rail carriage")
EB_RAIL = "https://www.ebay.com/itm/175223240772"
add(3, f"Linear rail MGN9, {st.RAIL_Z1 - st.RAIL_Z0:.0f} mm", check_qty(rail, 1), "Bought", "bearing steel, unbranded", "MGN9 rail (Hiwin MGNR09R type), sold with an MGN9H block",
    "MGN9, 9 mm wide", f"{bbox(rail['solid'])[2]:.1f}", "eBay 175223240772 (US seller): 200 mm rail + MGN9H block, $16.92 a set at 4+", EB_RAIL,
    f"Bought 200 mm long; cut to {st.RAIL_Z1 - st.RAIL_Z0:.0f} mm with an abrasive cut-off wheel (hardened), deburr; the carriage is slid across from the offcut (ends butted, in line) so its balls stay in", "", "", bbs(rail["solid"]),
    "Cheapest listing with a confirmed H (long) block seen on 14 Dec (from a saved copy of the page). Unbranded AliExpress sets may be cheaper but were not confirmed. Two holes 20 mm apart are used.")
add(3, "Rail carriage MGN9H", check_qty(car, 1), "Bought", "bearing steel, unbranded", "MGN9H long block (Hiwin MGN09H type)",
    "MGN9H, 20 x 39.9 mm block", "", "with the rail (same eBay set)", EB_RAIL, "Bought with the rail", "", "", bbs(car["solid"]),
    "Comes on the rail. M3 threads 3 mm deep. Cut the rail with the carriage parked on the long offcut; then butt the two pieces end to end in line and slide the carriage across onto the 46 mm piece (the balls fall out if it slides off a rail end).")
undetermined.append("MGN9 rail: check that the eBay set really has the H (long) block before ordering")
if VAR == "B":
    sp = get("Limiter spring")
    _f1 = st.GL_RATE * (st.GL_FREE - st.gl_len(1.0))
    _card = lambda F: st.card_of_torque(F * st.GL_ARM)
    add(3, "Limiter spring", check_qty(sp, 1), "Bought", "music wire", "Acxess Spring PC038-375-12800-MW-1560", f"OD {st.GL_OD} x wire {st.GL_WIRE} mm, free length {st.GL_FREE} mm, {st.GL_RATE} N/mm",
        f"{st.GL_FREE}", "Acxess Spring (The Spring Store), about $2.15", "https://www.compressionspring.com/pc038-375-12800-mw-1560-c-n-in.html", "Bought", "", "", bbs(sp["solid"]),
        f"Version B. Its preload is set with the M3 set screw above it and calibrated on a kitchen scale. Nominal (greased): {st.GL_INST:.1f} mm long = {st.GL_SET:.1f} N (gives at {st.F_SET:.0f} N on the card); "
        f"given {st.GL_TRAVEL} mm: {_f1:.1f} N ({_f1 / st.GL_FMAX * 100:.0f} % of the maker's max {st.GL_FMAX} N, {_card(_f1):.0f} N on the card). Bounding box is the installed pose.")
    ss_ = get("Limiter preload set screw")
    add(3, f"Set screw M3 x {st.SS_LEN} (limiter preload)", check_qty(ss_, 1), "Bought", "A2 stainless or steel", "ISO 4026 (flat point) or cup point", "M3", f"{st.SS_LEN}", "", "", "Bought", "", "", bbs(ss_["solid"]),
        "Version B. Over the limiter spring, in an M3 insert at the top of the grip's block behind the thumb loop; 1.5 mm hex key from above. Set on the bench so the grip gives at 7.3 kg on a kitchen scale, then thread locker.")
    printed("Spring seat, limiter", "Spring seat (limiter)", "PETG", "Version B. Solid printed disc 9.2 x 2.0 mm, loose in the spring bore under the set screw; the limiter spring's upper end sits against it.")
    gp = get("Grip guide pin")
    add(3, "Grip guide pin, dowel 4 x 24", check_qty(gp, 1), "Bought", "steel, hardened", "ISO 8734 / DIN 6325 m6", "4 mm", "24", "Zoro M39078.040.0024 (steel, pack of 25)",
        "https://www.zoro.com/zoro-select-standard-dowel-pin-4-mm-nominal-dia-24-mm-l-steel-25-pk-m390780400024/i/G3423397/", "Bought", "", "", bbs(gp["solid"]),
        f"Version B. Pressed into the lever bar (hole 3.9), running in the {2 * st.GSLOT_R:.1f} mm wide arc slot of the moving grip; it only stops the grip at rest and at the full give "
        "(the grip turns on the pivot pin). The McMaster number for 4 x 24 was not checked.")
ls = get("Latch spring")
add(3, "Latch spring", check_qty(ls, 1), "Bought", "music wire", "Acxess Spring PC015-125-18000-MW-1000", f"OD {st.LS_OD} x wire {st.LS_WIRE} mm, free length {st.LS_FREE} mm, {st.LS_RATE} N/mm",
    f"{st.LS_FREE}", "Acxess Spring (The Spring Store), about $2.17", "https://www.acxesspring.com/pc015-125-18000-mw-1000-c-n-in.html", "Bought", "", "", bbs(ls["solid"]),
    f"Any spring of about this size works. Installed {st.LS_INST:.1f} mm ({st.LS_RATE * (st.LS_FREE - st.LS_INST):.2f} N); latch pulled {st.LS_PULLED:.1f} mm ({st.LS_RATE * (st.LS_FREE - st.LS_PULLED):.2f} N, {st.LS_PULLED - st.LS_SOLID:.1f} mm above solid). "
    "Centred on a 1.6 mm printed pin. Bounding box is the installed length.")
rs = get("Return spring,")
add(3, "Return spring (opens the clamp)", check_qty(rs, 1), "Bought", "302 stainless", "Acxess Spring PC030-375-8500-SST-1440", f"OD {st.RS_OD} x wire {st.RS_WIRE} mm, free length {st.RS_FREE} mm, {st.RS_RATE} N/mm",
    f"{st.RS_FREE}", "Acxess Spring (The Spring Store), about $2.54", "https://www.acxesspring.com/pc030-375-8500-sst-1440-c-n-in.html", "Bought", "", "", bbs(rs["solid"]),
    f"Rate {st.RS_RATE} N/mm, solid {st.RS_SOLID} mm, maker's suggested max {st.RS_FMAX} N. Between the fixed grip's top and the lever's arm, {abs(st.RS_X - st.PIV[0]):.0f} mm behind the pivot, on a guide pin at each end; it turns the lever open, which opens the jaw: {st.rs_geometry(0)['L']:.1f} mm closed ({st.rs_force(0):.1f} N), "
    f"{st.rs_geometry(1)['L']:.1f} mm open ({st.rs_force(1):.1f} N). Same part in A and B. Bounding box is the closed pose.")
dp5 = get("Lever pivot pin")
if st.PIV_LEN == 24:
    add(3, "Lever pivot pin, dowel 5 x 24", check_qty(dp5, 1), "Bought", "52100 alloy steel, hardened (HRC 52 min)", "ISO 8734 / DIN 6325 m6", "5 mm", "24", MCM + " 91595A364",
        "https://www.mcmaster.com/product/91595A364/", "Bought", "", "", bbs(dp5["solid"]), "Pack of 25. Pressed into the two frame ears (hole 4.9), turning in the lever (hole 5.3).")
else:
    add(3, f"Lever pivot pin, dowel 5 x {st.PIV_LEN}", check_qty(dp5, 1), "Bought", "steel, hardened (HRC 58-62)", "ISO 8734 / DIN 6325 m6", "5 mm", f"{st.PIV_LEN}", "Zoro M39080.050.0032 (steel, pack of 100)",
        "https://www.zoro.com/i/G7596219/", "Bought", "", "", bbs(dp5["solid"]),
        "Version B. Pressed into the two frame ears (hole 4.9), turning in the lever (hole 5.3) and in the moving grip's two hinge plates (5.3). The McMaster number for 5 x 32 was not checked.")
dp4 = get("Slider pin")
add(3, f"Slider pin, dowel 4 x {st.SPIN_LEN:.0f}", check_qty(dp4, 1), "Bought", "steel, hardened", "ISO 8734 / DIN 6325 m6", "4 mm", f"{st.SPIN_LEN:.0f}", "Zoro M39078.040.0020 (steel, pack of 25)",
    "https://www.zoro.com/zoro-select-standard-dowel-pin-4-mm-nominal-dia-20-mm-l-steel-25-pk-m390780400020/i/G3423406/", "Bought", "", "", bbs(dp4["solid"]),
    "Pressed into the slider's fork (hole 3.9, through), centred; the lever's hole is a short slot (4.3 wide). Pressed in last, from the component side, through the frame's opening.")
dpd = get("Drive pin (")
add(3, f"Drive pin, dowel {st.TP_D:g} x {st.TP_LEN:g}", check_qty(dpd, 1), "Bought", "steel, hardened", "ISO 8734 / DIN 6325 m6", f"{st.TP_D:g} mm", f"{st.TP_LEN:g}", "Zoro M39080.050.0018 (steel, hardened, pack of 100)",
    "https://www.zoro.com/zoro-select-dowel-pin-steel-5x18mm-pk100-m390800500018/i/G2646397/", "Bought", "", "", bbs(dpd["solid"]),
    "Pressed from above, through the bearing and the washer, 9.2 mm into the riser's top (hole 4.9).")
brg = get("Drive pin bearing")
add(3, f"Ball bearing MR105ZZ ({st.RB_ID:g} x {st.RB_OD:g} x {st.RB_W:g})", check_qty(brg, 1), "Bought", "chrome steel (SAE 52100), shielded", "MR105ZZ (ISO 5 x 10 x 4 miniature, also sold as L-1050ZZ)", "5 x 10 x 4 mm", "", "OnlineMetals MR105ZZ, $5.69 each (cheaper in packs of 10-20)",
    "https://www.onlinemetals.com/en/buy/chrome-steel-sae-52100/mr105zz-mini-ball-bearing-5x10x4-shielded-r-950zz/pid/mp-00037647", "Bought", "", "", bbs(brg["solid"]),
    "Loose on the drive pin, rolls on the walls of the slider's slot (static rating about 165 N; it carries up to about 85 N). Chrome steel, not stainless (stainless ones are rated lower).")
wsh = get("Drive pin washer")
add(3, "Washer M5, DIN 433 (5.3 x 9 x 1)", check_qty(wsh, 1), "Bought", "steel, hardened, zinc plated", "DIN 433 / ISO 7092", "M5", "", "Zoro M38250.050.0001 (pack of 100)",
    "https://www.zoro.com/zoro-select-flat-washer-for-screw-size-m5-steel-zinc-plated-finish-100-pk-m382500500001/i/G1860306/", "Bought", "", "", bbs(wsh["solid"]),
    "Small-OD washer on the riser's top under the bearing: it lifts the bearing 1 mm so its whole width runs on the slot's walls, and keeps the bearing's outer ring off the riser.")
rod = get("Latch rod")
add(3, "Latch rod, 2 mm 304 stainless", check_qty(rod, 1), "Bought", "304 stainless or music wire", "2 mm round rod, 304; priced as K&S 505 music wire 0.078 in x 36 in (Ace Hardware 5032453), enough for many rods", "2 mm diameter", f"{bbox(rod['solid'])[0]:.0f}",
    "", "", "2 mm rod cut to length (music wire is fine: it only pulls the latch; it rusts, so oil it); 6 mm epoxied into the knob and 6 mm into the latch slide's ear (2.1 mm blind holes)", "", "", bbs(rod["solid"]),
    "Straight rod. Glued to the knob on the bench first, then slid in with it and glued into the slide's ear.")
undetermined.append("Latch rod: supplier and stock number of the 2 mm 304 rod")
# fasteners: (order key, label, standard, size, length, material, supplier, url, note)
A2 = "A2 stainless (ISO 3506 A2-70)"
def fast_row(order, label, qty, std, size, length, mat, sup="", url="", how="Bought", note="", bb=""):
    mat = mat or A2                      # screws and nuts: A2-70 stainless
    add(order, label, qty, "Bought", mat, std, size, length, sup, url, how, "", "", bb, note)

# M3 inserts: rail (2) [+ retainer (2) in B]
INS = "brass heat-set insert (CNC Kitchen)"
ins3 = sum(check_qty(p) for p in st.PARTS if p["group"] == "d2" and p["name"].startswith("M3 threaded inserts"))
fast_row(3.1, "Heat-set insert M3 x 5.7 (rail)", ins3, "CNC Kitchen M3 standard insert", "M3", "5.7", "brass",
         PRUSA + ", pack of 100", U_INS["M3"], "Heat-set into the printed part with a soldering iron", "Prusa sells these as 'M3 standard'. Rail: front face of the tower.")
if VAR == "B":
    fast_row(3.1, "Heat-set insert M3 x 5.7 (limiter set screw)", check_qty(get("M3 threaded insert, limiter")), "CNC Kitchen M3 standard insert", "M3", "5.7", "brass",
             PRUSA + ", pack of 100", U_INS["M3"], "Heat-set into the printed part with a soldering iron", "Version B. From the top of the grip's block behind the thumb loop, 2 mm down its 6.5 mm access hole (same pack as the rail inserts).")
sc = get("M3 x 8 cap")
in_log("M3x8 ISO 4762")
fast_row(3.2, "Cap screw M3 x 8", check_qty(sc), "ISO 4762", "M3", "8", "", note="Rail screws, in the rail's counterbores. Supplier not chosen.")
sc = get("M3 button-head screws, foot rail tab")
in_log("M3x8 ISO 7380-1")
fast_row(3.2, "Button-head screw M3 x 8", check_qty(sc), "ISO 7380-1", "M3", "8", "", note="Foot rail tab: through the tab and a washer into M3 threads tapped in the SCROD-side edge of the back jaw.")
w_ = get("M3 washers, foot rail tab")
add(3, "Washer M3 (foot rail tab spacer)", check_qty(w_), "Bought", "steel or stainless", "ISO 7089 / DIN 125, 3.2 x 7 x 0.5 mm", "M3", "", "", "", "Bought", "", "", bbs(w_["solid"]),
    "Between the foot rail's tab and the back jaw's edge (fills the 0.5 mm gap).")
sc = get(f"M3 x {st.CAR_LEN} cap")
in_log(f"M3x{st.CAR_LEN} ISO 4762")
fast_row(3.2, f"Cap screw M3 x {st.CAR_LEN}", check_qty(sc), "ISO 4762", "M3", f"{st.CAR_LEN}", "", note="Through the carriage block's riser into the carriage (3.0 mm thread depth, 2.7 mm used).")
# M4 inserts
if VAR == "A":
    p = get("M4 threaded insert, stop")
    fast_row(3.3, "Heat-set insert M4 x 8.1 (grip stop)", check_qty(p), "CNC Kitchen M4 standard insert", "M4", "8.1", "brass", PRUSA + ", pack of 50", U_INS["M4 std"],
             "Heat-set into the printed part with a soldering iron", "Version A only. Heat-set from the top of the stop boss on the fixed grip (the stop load pushes it further in).")
p = get("M4 threaded inserts, jaw")
fast_row(3.3, "Heat-set insert M4 x 8.1 (jaw)", check_qty(p), "CNC Kitchen M4 standard insert", "M4", "8.1", "brass", PRUSA + ", pack of 50", U_INS["M4 std"],
         "Heat-set into the printed part with a soldering iron", "Underside of the carriage block.")
# M4 countersunk screws
p = get("Jaw screws")
in_log("M4x12 ISO 10642")
fast_row(3.4, "Countersunk screw M4 x 12", check_qty(p), "ISO 10642", "M4", "12", "", note="Front jaw to the carriage block. Supplier not chosen.")
p = get("M4 flat-head screws, frame clamp")
n = check_qty(p, 3)
lens = sorted(round(s.bounding_box().size.Z) for s in p["solid"].solids())
if lens != [18, 18, 30]:
    mism.append(f"{VAR}: clamp screws lengths {lens}, expected [18, 18, 30]")
in_log("M4x18 ISO 10642"); in_log("M4x30 ISO 10642")
fast_row(3.4, "Countersunk screw M4 x 18", lens.count(18), "ISO 10642", "M4", "18", "", note="Frame clamp, from behind, heads 0.1 mm below the back jaw surface.")
fast_row(3.4, "Countersunk screw M4 x 30", lens.count(30), "ISO 10642", "M4", "30", "", note="Frame clamp, long screw at x = -62 (through the tower; its nut sits in a slot).")
if VAR == "A":
    p = get("Travel stop")
    fast_row(3.5, "Set screw M4 x 16 (grip stop)", check_qty(p, 1), "ISO 4026 (flat point)", "M4", "16", "", note="Version A only. Adjustable stop standing up out of the boss on the fixed grip; its tip is where the moving grip lands. Set with a 2 mm hex key from the top of the grip, then thread locker.")
    w_ = get("Stop washer")
    add(3, "Washer M3 (grip-stop landing)", check_qty(w_, 1), "Bought", "steel or stainless", "ISO 7089 / DIN 125, 3.2 x 7 x 0.5 mm", "M3", "", "", "", "Bought", "", "", bbs(w_["solid"]),
        "Version A only. Glued flush into the pocket in the underside of the moving grip where the grip-stop screw lands.")
n4 = check_qty(get("M4 nuts, frame clamp")) + check_qty(get("M4 nut in the tower slot"))
fast_row(3.6, "Hex nut M4", n4, "ISO 4032", "M4", "", "", note="Frame clamp: 2 on top of the frame base + 1 in the tower slot (two model parts, same nut).")
undetermined.append("Screws and nuts: supplier (material A2-70 stainless, standard designation given)")

# ---- consumables -----------------------------------------------------------------------------------------
glued = "push pads, anvil pad (2 pieces), foot rail shoe, latch guide, latch rod (in the knob and in the slide ear)"
add(4, "Consumable: epoxy adhesive", 1, "Bought", "two-part epoxy (not chosen)", "", "", "", "", "",
    "Bonds " + glued + " (0.1 mm glue gap)", "", "", "",
    "Quantity is one set (about 2-3 g of mixed epoxy per tool, estimate). Use an epoxy that bonds PETG to stainless; product not chosen. Also used for the latch rod in the knob and in the latch slide's ear.")
add(4, "Consumable: thread locker", 1, "Bought", "medium-strength anaerobic thread locker (not chosen)", "", "", "", "", "",
    "One drop on the " + ("grip stop set screw" if VAR == "A" else "limiter preload set screw") + " after setting", "", "", "",
    "Version A: grip stop set screw. Version B: limiter preload set screw.")
rows[-1]["material"] = "medium-strength anaerobic thread locker (not chosen)"
undetermined.append("Epoxy and thread locker: product not chosen")

# ---- write -------------------------------------------------------------------------------------------------
rows.sort(key=lambda r: r["_o"])     # stable: keeps the order given above inside each group
for i, r in enumerate(rows, 1): r["item"] = i
os.makedirs(os.path.join(HERE, "bom"), exist_ok=True)
out = os.path.join(HERE, "bom", f"tool_{VAR}_parts_list.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore", quoting=csv.QUOTE_MINIMAL)
    w.writeheader(); w.writerows(rows)

pr = [r for r in rows if r["kind"] == "Printed"]
vol = sum(float(r["print_volume_cm3"]) for r in pr); mass = sum(float(r["print_mass_g"]) for r in pr)
nfast = sum(r["qty_per_tool"] for r in rows if r["kind"] == "Bought" and r["part"].split()[0].split("-")[0] in ("Cap", "Countersunk", "Button"))
print(f"version {VAR}: {out}")
print(f"  rows {len(rows)}  printed rows {len(pr)}  printed volume {vol:.1f} cm3  printed mass {mass:.0f} g (PETG {RHO} g/cm3)  bought screws {nfast}")
print("  quantity mismatches:", mism if mism else "none")
print("  undetermined:", "; ".join(dict.fromkeys(undetermined)))
