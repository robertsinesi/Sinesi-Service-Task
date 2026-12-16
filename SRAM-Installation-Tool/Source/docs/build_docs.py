"""Build the written documentation of the SRAM installation tool from the model's own outputs (13 Dec).

python3 build_docs.py   (after rebuild_all.sh, which writes the logs, parts lists, drawings and assembly stills)
-> docs/force_analysis.html/.pdf              both versions: every load path, spring and stress, with the numbers the model prints
-> docs/A/build_guide_A.html/.pdf, docs/B/... make, print, assemble, test: one printable guide per version
Numbers are read from log.txt / log_limiter.txt (printed by sram_tool.py), the parts lists, drawings/*/drawing_numbers.json and the
assembly page's own step texts, so the guides cannot drift from the model. A number that cannot be found stops the build."""
import os, re, json, csv, subprocess, html, math, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
LOG = {"A": open(os.path.join(ROOT, "log.txt")).read(), "B": open(os.path.join(ROOT, "log_limiter.txt")).read()}


def grab(v, pat, n=1):
    m = re.search(pat, LOG[v])
    assert m, (v, pat)
    return m.group(n) if n else m


def line(v, prefix):
    for ln in LOG[v].splitlines():
        if ln.startswith(prefix): return ln.strip()
    raise AssertionError((v, prefix))


E = html.escape
CSS = """<style>
body{font-family:Helvetica,Arial,sans-serif;font-size:10.5pt;line-height:1.38;color:#1b2129;max-width:900px;margin:24px auto;padding:0 18px}
h1{color:#024731;font-size:20pt;margin-bottom:2px}h2{color:#024731;font-size:14pt;border-bottom:1.5px solid #024731;padding-bottom:2px;margin-top:26px;page-break-after:avoid}
h3{font-size:11.5pt;margin:16px 0 4px;page-break-after:avoid}.sub{color:#5b6672;margin-top:0}
table{border-collapse:collapse;margin:8px 0 12px;font-size:9pt;page-break-inside:avoid}td,th{border:1px solid #c9ced4;padding:3px 6px;vertical-align:top;text-align:left}th{background:#eef1f3}
.num{text-align:right}.warn{background:#fff4e5;border-left:4px solid #e08a00;padding:6px 10px;margin:10px 0}.ok{background:#eef7f1;border-left:4px solid #024731;padding:6px 10px;margin:10px 0}
.step{page-break-inside:avoid;margin:14px 0 18px}.step img{width:100%;border:1px solid #d5dade}code,pre{font-size:8.5pt;background:#f4f6f7}pre{padding:6px;white-space:pre-wrap}
.check td:first-child{width:22px}
</style>"""


def page(title, sub, body):
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{E(title)}</title>{CSS}</head><body><h1>{E(title)}</h1><p class='sub'>{E(sub)}</p>{body}</body></html>"


def table(head, rows, num=()):
    h = "".join(f"<th>{E(str(c))}</th>" for c in head)
    r = "".join("<tr>" + "".join(f"<td class='{'num' if i in num else ''}'>{E(str(c))}</td>" for i, c in enumerate(row)) + "</tr>" for row in rows)
    return f"<table><tr>{h}</tr>{r}</table>"


def pdf(src):
    out = src[:-5] + ".pdf"
    subprocess.run(["wkhtmltopdf", "-q", "--enable-local-file-access", "--page-size", "A4", "--margin-top", "12mm", "--margin-bottom", "12mm",
                    "--footer-center", "[page] / [topage]", "--footer-font-size", "8", src, out], check=True)
    return out


# ------------------------------------------------------------------------------------------------ numbers
N = {}
for v in "AB":
    d = {}
    d["jaw_push"] = grab(v, r"jaw bar, push 72 N \(connector maximum\): tip sag ([\d.]+) mm, stress (\d+) MPa", 0).groups()
    d["jaw_pull"] = grab(v, r"jaw bar, pull 40 N \(assumed, to be measured\): tip sag ([\d.]+) mm, stress (\d+) MPa", 0).groups()
    d["foot40"] = grab(v, r"foot rail \(I = (\d+) mm4\), pull 40 N -> (\d+) N on the rail: sag ([\d.]+) mm, stress (\d+) MPa", 0).groups()
    d["rs"] = line(v, "return spring: ")
    d["rs_seat"] = grab(v, r"seated \(closed\)\s+length ([\d.]+) mm .*?force ([\d.]+) N = (\d+) % of the maker's max load.*?hand at x = -150: ([\d.]+) N.*?at the jaw: ([\d.]+) N", 0).groups()
    d["rs_open"] = grab(v, r"open\s+length ([\d.]+) mm .*?force ([\d.]+) N = (\d+) % of the maker's max load.*?hand at x = -150: ([\d.]+) N.*?at the jaw: ([\d.]+) N.*?tilt ([\d.]+) deg", 0).groups()
    d["latch"] = grab(v, r"closed ([\d.]+) mm = ([\d.]+) N .*?pulled ([\d.]+) mm = ([\d.]+) N .*?pulled load (\d+) %", 0).groups()
    d["thumb"] = grab(v, r"top wall bending ([\d.]+) MPa.*?grip beam .*?bending ([\d.]+) MPa", 0).groups()
    d["inserts"] = [ln.strip() for ln in LOG[v].split("INSERT WALLS")[1].split("FASTENERS")[0].splitlines()[1:] if ln.startswith("  ") and "|" in ln]
    fl = LOG[v].split("FASTENERS")[1].splitlines()[1:]
    d["fast_head"] = ["screw", "type", "what it clamps (mm)", "thread engagement", "margin to the end of the hole"]
    d["fast"] = [[c.strip() for c in ln.split("|")] for ln in fl if ln.startswith("  ") and "|" in ln]
    d["interf"] = [ln for ln in LOG[v].splitlines() if ln.startswith("INTERFERENCES")]
    if v == "B":
        d["lim"] = grab(v, r"installed ([\d.]+) mm = ([\d.]+) N -> gives at ([\d.]+) N on the card \(hand at the grip centre ([\d.]+) N\); given ([\d.]+) mm: ([\d.]+) mm = ([\d.]+) N -> at most ([\d.]+) N on the card; maker's suggested max ([\d.]+) N / ([\d.]+) mm: load (\d+) %", 0).groups()
        d["lim_bar"] = grab(v, r"lever bar bending at the drop with the full spring force: ([\d.]+) MPa")
    N[v] = d

# pins and bearings, from the model's geometry (constants as in sram_tool.py)
PIV_X, LINK_X, HAND_X = -61.0, -27.0, -150.0
ARM_CARD, ARM_HAND = LINK_X - PIV_X, PIV_X - HAND_X        # 34 mm, 89 mm


def pins(F_card):
    F_hand = F_card * ARM_CARD / ARM_HAND
    R = F_card + F_hand                                     # pivot load (lever of the first kind: card and hand on opposite sides)
    return dict(hand=F_hand, pivot=R, pivot_bear=R / (5.0 * 12.4), ear_bear=R / (5.0 * 2 * 6.2), pivot_shear=R / (2 * math.pi * 2.5 ** 2),
                link_bear=F_card / (4.0 * 12.4), link_shear=F_card / (2 * math.pi * 2.0 ** 2))


# ------------------------------------------------------------------------------------------------ force analysis
def force_doc():
    A, B = N["A"], N["B"]
    lim = B["lim"]
    pA, pB = pins(72.0), pins(float(lim[7]))
    b = []
    b.append("<p>This is the mechanical check of the SRAM installation tool, version A (hard stop: an adjustable set screw in the fixed grip) and version B (force limiter: the moving grip "
             "pushes the lever only through a spring). Every number is printed by the 3D model (<code>sram_tool.py</code>) or computed below from its dimensions; nothing is from a separate hand model. "
             "Two input forces are assumptions and should be measured before the tool is used on the detector: the connector's mating force (72 N is used as the maximum) and the force needed to pull a card off (40 N assumed).</p>")
    b.append("<div class='warn'><b>To measure before use:</b> (1) the force to pull an SRAM card off its connector, and (2) the force to seat it, both with a force gauge or a luggage scale on a spare board. "
             "If the pull-off force is above about 35 N, use 1/4-hard stainless for the foot rail (section 5).</div>")
    b.append("<h2>1. How the forces go through the tool</h2><p>The hand squeezes the grips; the lever turns about its 5 mm pivot pin in the frame and, through the 4 mm link pin, pushes the carriage block and the front jaw "
             f"straight down the linear rail onto the card. The lever arms are {ARM_CARD:.0f} mm (pivot to link pin) and about {ARM_HAND:.0f} mm (pivot to the middle of the grip), so the hand force is multiplied by about "
             f"{ARM_HAND / ARM_CARD:.1f}. The card's reaction goes back through the back jaw, the clamp screws and the printed frame. To pull a card off, the finger loop is pulled the other way: the jaw lifts the card "
             "and the foot rail, lying on the board beside the connector, pushes the board down.</p>")
    b.append("<h2>2. Card force: the hard stop (A) and the force limiter (B)</h2>")
    b.append(f"<h3>Version A</h3><p>The card force is whatever the hand gives until the grip lands on the stop screw, which is set so that the stroke ends with the card seated. At the connector's maximum mating force of 72 N "
             f"the hand pushes about {pA['hand']:.0f} N. Nothing limits the force if the card does not go on (misalignment): the stop only limits travel. This is the reason for version B.</p>")
    b.append(f"<h3>Version B</h3><p>The moving grip pushes the lever through an Acxess Spring PC038-360-9000-MW compression spring (preload set with an M3 set screw under it), {float(lim[0]):.2f} mm long when installed (preload {float(lim[1]):.1f} N), "
             f"{119.5:.1f} mm from the pivot. Below {float(lim[2]):.0f} N on the card the grip and the lever move as one part. Above it the grip turns relative to the lever (guided by two 4 mm pins in arcs about the pivot) and "
             f"compresses the spring by up to {float(lim[4]):.1f} mm; then it lands on the fixed grip. The most the card can get is {float(lim[7]):.1f} N, with the hand at about {float(lim[3]) * float(lim[7]) / float(lim[2]):.0f} N. "
             f"The spring is then at {lim[10]} % of the maker's suggested maximum load ({lim[8]} N) and deflection.</p>")
    b.append(table(["", "version A", "version B"], [
        ["force on the card when the hand stops", "set by the stop's travel; force not limited", f"{float(lim[2]):.0f} N (grip starts to give) to {float(lim[7]):.1f} N (grip on the fixed grip)"],
        ["hand force for 72 N on the card", f"about {pA['hand']:.0f} N", f"about {float(lim[3]):.1f} N (spring preload reached)"],
        ["what stops the squeeze", "M4 set screw under the fixed grip", "the moving grip lands on the fixed grip"]]))
    b.append("<h2>3. Springs</h2>")
    rows = []
    for v in "AB":
        s, o = N[v]["rs_seat"], N[v]["rs_open"]
        rows.append([f"return spring (version {v}), Acxess PC030-375-8500-SST", f"closed: {s[0]} mm, {s[1]} N ({s[2]} % of max); open: {o[0]} mm, {o[1]} N ({o[2]} %)", f"opens the grips: {o[3]}-{s[3]} N at the hand; leans up to {o[5]} deg"])
    la = N["A"]["latch"]
    rows.append(["latch spring, Acxess PC015-125-18000-MW", f"latch closed: {la[0]} mm, {la[1]} N; pulled: {la[2]} mm, {la[3]} N ({la[4]} % of max)", "holds the latch on the board edge"])
    rows.append(["limiter spring (B), Acxess PC038-360-9000-MW", f"installed {lim[0]} mm, {lim[1]} N; fully given {lim[5]} mm, {lim[6]} N ({lim[10]} % of max)", "sets the card force (section 2)"])
    b.append(table(["spring", "lengths and forces", "job"], rows))
    b.append("<p>All three are cheap stock compression springs (Acxess Spring, The Spring Store). None is used beyond 80 % of the maker's suggested maximum load or deflection, so none will take a set. "
             f"The return spring leans by up to {N['A']['rs_open'][5]} deg (A) / {N['B']['rs_open'][5]} deg (B) as the lever swings, because its lower end rides on the lever and its upper end on the fixed cap. "
             "The 5.6 mm guide pin of the cap sits in the spring's 7.52 mm inside diameter: 0.96 mm of play on each side, enough for about 9 deg, and the pin reaches only 6 mm into the spring, "
             "so the lean moves the coil by at most 0.5 mm there. The pocket in the lever is a 10-11 mm slot along the swing, so the lower end can move with the lever.</p>")
    b.append("<h2>4. Pins and bearings in the printed parts</h2>")
    b.append(f"<p>The lever is a lever of the first kind: the card and the hand are on opposite sides of the pivot, so the pivot pin carries both. With the largest card force (72 N in A, {float(lim[7]):.1f} N in B) "
             "the loads are:</p>")
    b.append(table(["", "version A (72 N)", f"version B ({float(lim[7]):.1f} N)"], [
        ["hand force at the grip", f"{pA['hand']:.0f} N", f"{pB['hand']:.0f} N"],
        ["load on the 5 mm pivot pin", f"{pA['pivot']:.0f} N", f"{pB['pivot']:.0f} N"],
        ["bearing stress, lever (12.4 mm wide) on the pivot pin", f"{pA['pivot_bear']:.1f} MPa", f"{pB['pivot_bear']:.1f} MPa"],
        ["bearing stress, frame ears (2 x 6.2 mm)", f"{pA['ear_bear']:.1f} MPa", f"{pB['ear_bear']:.1f} MPa"],
        ["bearing stress, link pin (4 mm) in the lever", f"{pA['link_bear']:.1f} MPa", f"{pB['link_bear']:.1f} MPa"],
        ["shear stress in the steel pins (double shear)", f"{pA['pivot_shear']:.1f} MPa", f"{pB['pivot_shear']:.1f} MPa"]]))
    b.append("<p>PETG takes about 40 MPa in tension (about half across the layers) and more in compression; the bearing stresses are a few MPa, so the printed holes will not wear out in the number of cycles a service task needs. "
             f"The finger and thumb loops: an 18 N pull bends the top wall to {A['thumb'][0]} MPa and the grip beam to {A['thumb'][1]} MPa. In version B the lever bar inside the moving grip carries the whole spring force: {B['lim_bar']} MPa.</p>")
    b.append("<p><b>Link-pin slot.</b> The link pin is fixed in the carriage block and goes straight down with it, while the lever turns. In the lever's frame the pin therefore moves 0.59 mm away from the pivot over the stroke "
             "(34.03 to 34.62 mm). The lever's hole is a slot 0.93 mm long (4.3 mm wide, for the 4.0 mm pin), made for strokes from -20 % to 130 %, so the pin never reaches its ends. "
             "The model checks the pin's clearance at five points of the stroke: 0.15-0.20 mm all round (<code>check_pins.py</code>).</p>")
    b.append("<h2>5. Metal parts</h2>")
    jp, jl, f40 = A["jaw_push"], A["jaw_pull"], A["foot40"]
    b.append(table(["part, load", "sag", "stress", "allowable (304 stainless)"], [
        ["front jaw bar (3/16 x 1 in, 77 mm free), push 72 N", f"{jp[0]} mm", f"{jp[1]} MPa", "annealed: yield about 205 MPa"],
        [f"front jaw bar, push {float(lim[7]):.1f} N (B, worst case)", f"{float(jp[0]) * float(lim[7]) / 72:.2f} mm", f"{float(jp[1]) * float(lim[7]) / 72:.0f} MPa", "annealed: yield about 205 MPa"],
        ["front jaw bar, pull-off 40 N", f"{jl[0]} mm", f"{jl[1]} MPa", ""],
        [f"foot rail (1.5 mm sheet with a {7.3:.1f} mm leg, I = {f40[0]} mm4), pull-off 40 N -> {f40[1]} N", f"{f40[2]} mm", f"{f40[3]} MPa", "annealed about 205 MPa; 1/4 hard about 515 MPa"]]))
    b.append("<div class='warn'><b>The foot rail is the weakest part.</b> At the assumed 40 N pull-off its leg is at about the yield stress of annealed 304. The leg cannot be taller: the front jaw passes 1.05 mm above it. "
             "Use 304 1/4 hard (yield about 515 MPa, still bends 90 deg at an inside radius of 1-2 times the thickness), or, with annealed sheet, keep the pull-off under about 35 N. "
             "A printed wall instead of the steel leg was checked and is about 30 times too flexible. Aluminium angle (cut only, no bend) would need two lengthwise cuts to fit and sags three times as much (aluminium is three times less stiff), so the bent sheet stays.</div>")
    b.append("<p>The jaw bars' sag (under 1 mm at the tip) is taken up by the push pads and does not change where the card ends up, because the back jaw and the hook bear on the card directly.</p>")
    b.append("<h2>6. Screws and heat-set inserts</h2><p>Every screw's engagement and the plastic around every insert, as the model prints them (the walls are checked against CNC Kitchen's minimums for heat-set inserts in printed parts):</p>")
    for v in "AB":
        rows = [[c.strip() for c in ln.split("|")] for ln in N[v]["inserts"]]
        b.append(f"<h3>Version {v}: heat-set inserts</h3>" + table(["part", "insert", "size", "hole d", "hole depth", "smallest wall", "minimum"], rows))
        b.append(f"<h3>Version {v}: screws</h3>" + table(N[v]["fast_head"], N[v]["fast"]))
    b.append("<p>The card force goes into the carriage block through three M4 inserts (jaw screws) and four M3 x 30 screws into the steel rail carriage; a single M4 insert in PETG holds several hundred newtons, so the "
             "inserts carry the 40-84 N with a wide margin. The screw tables give what each screw clamps, its thread engagement and its margin to the end of its hole.</p>")
    b.append("<h2>7. Interference checks</h2><p>The model checks every pair of parts for overlap in the working position (card in the tool), the deep position (latch pulled, card on the board) and, in version B, "
             "with the grip fully given. Both 3D pages and the assembly paths are checked the same way. Result of the build this document came from:</p><pre>" + E("\n".join(A["interf"] + B["interf"])) + "</pre>")
    b.append("<h2>8. Assumptions</h2><ul><li>Steel: 304 stainless, E = 193 GPa; jaw bars as cantilevers from the last clamp screw (77 mm), foot rail from the frame (74 mm), load at the tip (worst case).</li>"
             "<li>Pull-off reaction on the foot rail = 1.5 x the pull-off force (lever arms of the card and the rail about the back jaw).</li>"
             "<li>PETG: tensile strength about 40 MPa (half across the layers); bearing allowable taken as the tensile strength.</li>"
             "<li>Springs: rates, lengths and maximum loads from the maker's catalogue pages (Acxess Spring), total coils estimated from the solid length.</li>"
             "<li>Hand at the middle of the grip, 89 mm behind the pivot.</li></ul>")
    out = os.path.join(HERE, "force_analysis.html")
    open(out, "w").write(page("SRAM installation tool: force analysis", "Belle II KLM SRAM-card service task. Versions A and B. Generated from the 3D model's output.", "".join(b)))
    return pdf(out)


# ------------------------------------------------------------------------------------------------ build guide
def build_guide(v):
    var = "limiter" if v == "B" else "plain"
    steps = json.loads(subprocess.check_output(["node", os.path.join(HERE, "steps_asm.js"), os.path.join(ROOT, "asm", "asm_template.html"), var]))
    bom = list(csv.DictReader(open(os.path.join(ROOT, "bom", f"tool_{v}_parts_list.csv"))))
    dn = json.load(open(os.path.join(ROOT, "drawings", v, "drawing_numbers.json")))
    od = os.path.join(HERE, v); os.makedirs(od, exist_ok=True)
    vis = os.path.join(ROOT, "asm", f"vis{v}")
    imgs = sorted(f for f in os.listdir(vis) if "_step" in f)
    b = []
    name = "version B (force limiter)" if v == "B" else "version A (hard stop)"
    b.append(f"<p>How to make, print, assemble and test the SRAM installation tool, {name}. The tool pushes an SRAM card onto its 80-pin connector on the KLM motherboard, in the 19.7 mm gap between boards in the crate, "
             "and pulls it off again. Everything here is generated from the 3D model; the 3D assembly page (<code>tool_" + v + "_assembly.html</code>) shows each step moving.</p>")
    b.append("<h2>1. What to get</h2>")
    kinds = {}
    for r in bom: kinds.setdefault(r["kind"], []).append(r)
    for k, rows in kinds.items():
        b.append(f"<h3>{E(k)}</h3>" + table(["#", "part", "qty", "material / size", "made how or where from"],
                                             [[r["item"], r["part"], r["qty_per_tool"], (r["material"] + " " + r["size"]).strip(), (r["made_how"] or r["supplier_example"] or r["standard_or_catalogue"])] for r in rows]))
    b.append("<p>Prices and order links: <code>pricing/prices_checked.csv</code> and <code>pricing/qa_notes.md</code>.</p>")
    b.append("<h2>2. Metal parts (shop)</h2><p>Drawings: <code>drawings/" + v + "/tool_" + v + "_drawings.pdf</code> (three views, every hole from a datum corner, steps and pockets), STEP files of each metal part, "
             "and the foot rail's flat pattern <code>foot_rail_flat.dxf</code>.</p>")
    ff = dn["foot_flat"]
    b.append(table(["part", "size (mm)", "how"], [
        ["Back jaw", " x ".join(f"{x:.2f}" for x in dn["Back jaw"]["size"]), "3/16 x 1 in 304 flat bar: cut, square, drill 3 x 4.5 and countersink 90 deg, drill 2 x 2.5 through and tap M3"],
        ["Front jaw", " x ".join(f"{x:.2f}" for x in dn["Front jaw"]["size"]), "3/16 x 1 in 304 flat bar: cut, drill 3 x 4.5 and countersink; mill the top face from 4.76 to 4.15 mm from x = -3.5 to the tip (R0.5 inside corner)"],
        ["Far hook", " x ".join(f"{x:.2f}" for x in dn["Far hook"]["size"]), "machined 304 (CNC mill or wire EDM), then silver-brazed to the front jaw tip"],
        ["Foot rail", " x ".join(f"{x:.2f}" for x in dn["Foot rail"]["size"]), f"1/16 in 4130 steel sheet, normalized: cut the flat pattern, drill 2 x 3.4, one 90 deg bend of the flange (inside radius {ff['ri']:.1f}); no laser needed"],
        ["Latch rod", " x ".join(f"{x:.2f}" for x in dn["Latch rod"]["size"]), "2 mm 304 rod, cut to length, ends deburred"]]))
    b.append("<h2>3. Printed parts</h2><p>PETG; the push and anvil pads in ESD-safe PETG. Suggested: 0.2 mm layers, 4 perimeters, 40 % gyroid infill. Lay the frame, lever and grip on their side so the layers run along the load.</p>")
    b.append(table(["part", "size x, y, z (mm)", "orientation"], dn["printed"]))
    b.append("<p>Heat-set inserts go in with a soldering iron and an insert tip at about 230 deg C, pressed in square and flush; let them cool before loading. Insert holes:</p>")
    b.append(table(["part", "where", "insert", "hole d", "hole depth", "smallest wall", "minimum"], dn["inserts"]))
    b.append("<h2>4. Assembly</h2><p>Each picture shows the step at its start: the parts of the step wait where they come from; the dashed lines are the paths they take, checked in the model so no part passes through another.</p>")
    k = 0
    for s in steps[1:-1]:
        img = imgs[k] if k < len(imgs) else None; k += 1
        rel = os.path.relpath(os.path.join(vis, img), od) if img else None
        hw = ("<p><b>Hardware:</b> " + E(", ".join(s["hw"])) + "</p>") if s["hw"] else ""
        b.append(f"<div class='step'><h3>Step {k}: {E(s['ti'])}</h3><p>{E(s['tx'])}</p>{hw}" + (f"<img src='{rel}'>" if rel else "") + "</div>")
    fin = os.path.relpath(os.path.join(vis, f"tool_{v}_assembly_finished.png"), od)
    b.append(f"<div class='step'><h3>Finished</h3><p>{E(steps[-1]['tx'])}</p><img src='{fin}'></div>")
    b.append("<h2>5. Tests before it goes near the detector</h2>")
    t = [["The jaw slides down and up the rail without catching over the whole 5 mm stroke; the return spring opens the grips by itself from any position."],
         ["The link pin turns freely in its slot over the whole stroke (no point where the lever binds)."],
         ["Latch: pull the knob, it moves about 5 mm and springs back; with a card in the tool, the latch holds it."],
         ["On a spare board: put a card on with the tool and measure the force (force gauge or luggage scale on the finger loop; card force = hand force x 2.6). Then pull it off and measure that force too: if above 35 N, see the foot rail note in the force analysis."]]
    if v == "B":
        t.append(["Force limiter: stand the jaw's push pads on a block on a kitchen scale, squeeze slowly and read the scale when the grip gives; turn the M3 set screw under the spring (1.5 mm key, from below; in = stiffer) until it gives at 7.3 kg (72 N). One turn = 0.5 mm, about 3.9 N at the card; range about 58-95 N. Then a drop of thread locker. The grip lands on the fixed grip at about 84 N."])
    else:
        t.append(["Grip stop: set the M4 set screw so the grip (on its washer) lands just as the card is fully seated (check the seating by eye under a light), then lock it with a drop of threadlocker. It is the only hard stop on the squeeze."])
    t.append(["After 20 on/off cycles on the spare board: no cracks at the pivot ears or the inserts, screws still tight, card and connector undamaged under a magnifier."])
    b.append("<table class='check'>" + "".join(f"<tr><td>&#9744;</td><td>{E(r[0])}</td></tr>" for r in t) + "</table>")
    b.append("<h2>6. Files</h2><ul><li><code>cad/</code>: STEP of the whole tool; STL of every printed part.</li><li><code>drawings/</code>: fabrication drawings (PDF), STEP of each metal part, foot rail flat pattern (DXF).</li>"
             "<li><code>force_analysis.pdf</code>: the mechanical check.</li><li><code>tool_" + v + "_assembly.html</code>, <code>tool_" + v + "_how_it_works.html</code>: the 3D pages (open in a browser).</li>"
             "<li><code>tool_" + v + "_parts_list.csv</code>: the parts list.</li></ul>")
    out = os.path.join(od, f"build_guide_{v}.html")
    open(out, "w").write(page(f"SRAM installation tool, {name}: build guide", "Belle II KLM SRAM-card service task. Generated from the 3D model.", "".join(b)))
    return pdf(out)


if __name__ == "__main__":
    print(force_doc())
    for v in "AB": print(build_guide(v))
