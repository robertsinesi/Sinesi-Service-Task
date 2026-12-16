#!/usr/bin/env python3
"""Cost of the parts that must be BOUGHT to build N SRAM-card installation tools (headline: 4 x version B, comparison: 4 x version A),
plus the filament for one plastic fit prototype (A and B printed once in ordinary PETG, with plastic stand-ins of the metal parts).

    python3 sourcing/cost_4_tools.py            (from /home/claude/work; light: reads CSVs only, no CAD import)

Inputs (re-run after any change):
    bom/tool_A_parts_list.csv, bom/tool_B_parts_list.csv      quantities, bar lengths, printed masses (from bom.py)
    sourcing/prices_2026-12.csv                                 one row per thing you can buy (pack size, pack price, when checked)
    drawings/B/foot_rail_flat.dxf                               flat size of the foot rail (needs ezdxf; else the fallback below)
    sourcing/model_volumes_A.csv / _B.csv (optional)            part volumes for the prototype (python3 sourcing/model_volumes.py)
Outputs:
    sourcing/cost_4_tools.csv, sourcing/cost_4_tools.md, deck/Graphs/cost_4_tools.pdf and .png

Rules: packs are bought whole (screws by the pack of 50/100, pins by 25 ...). Bar, rod and sheet stock: the cheapest length (size) sold
that holds all the cut pieces, plus ONE spare of each cut part, with a saw/facing allowance per piece and an end allowance per bar.
Printed parts: model mass (solid, 1.27 g/cm3) x (1 + FIL_ALLOW), rounded up to whole spools. Consumables: one unit per order.
Not included: shipping to Hawaii, tax, shop labour (cutting, drilling, tapping, bending, machining and brazing the hook), shop
consumables (saw blades, silver braze and flux, cutting fluid)."""
import csv, math, os, re, sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
N = 4                       # tools per version
FIL_ALLOW = 0.20            # supports, brims, purge, one failed print
PIECE_ALLOW_MM = 5.0        # saw kerf + squaring/facing, per cut piece (bars, rod)
BAR_END_MM = 25.0           # trim at the bar end(s)
HOOK_HOLD_MM = 50.0         # stock left to hold the hook bar in the vise
SHEET_ALLOW_MM = 4.0        # per blank, each direction
SPARE = 0                   # spare pieces of each cut part (0: cheapest stock; the leftover length is reported)
FOOT_FLAT_FALLBACK = (150.5, 27.94)   # mm, flat pattern of the foot rail (drawings/*/foot_rail_flat.dxf, 14 Dec)
RHO = 1.27                  # g/cm3 PETG
PRICES = os.path.join(HERE, "prices_2026-12.csv")

CATEGORY = OrderedDict([    # item prefix -> chart category (chart order is by cost)
    ("mgn9", "Linear rails (MGN9H)"),
    ("flatbar", "Metal stock (bar, sheet, rod)"), ("sheet", "Metal stock (bar, sheet, rod)"), ("bar_304", "Metal stock (bar, sheet, rod)"), ("rod", "Metal stock (bar, sheet, rod)"),
    ("spring", "Springs, pins, bearing"), ("dowel", "Springs, pins, bearing"), ("bearing", "Springs, pins, bearing"),
    ("shcs", "Screws, nuts, inserts"), ("washer", "Screws, nuts, inserts"), ("bhcs", "Screws, nuts, inserts"), ("fhcs", "Screws, nuts, inserts"), ("set_", "Screws, nuts, inserts"),
    ("nut", "Screws, nuts, inserts"), ("insert", "Screws, nuts, inserts"),
    ("petg", "Filament (PETG + ESD)"), ("esd_petg", "Filament (PETG + ESD)"),
    ("epoxy", "Glue, thread locker"), ("threadlocker", "Glue, thread locker"),
])
def category(item):
    for k, v in CATEGORY.items():
        if item.startswith(k): return v
    return "Other"

# ---------------------------------------------------------------- data
def read_csv(p):
    with open(p, newline="") as f: return list(csv.DictReader(f))
prices = {r["item"]: r for r in read_csv(PRICES)}
for r in prices.values():
    r["pack_qty"] = float(r["pack_qty"]); r["pack_price_usd"] = float(r["pack_price_usd"])
bom = {v: read_csv(os.path.join(ROOT, "bom", f"tool_{v}_parts_list.csv")) for v in "AB"}

def foot_flat():
    try:
        import ezdxf
        from ezdxf import bbox
        b = bbox.extents(ezdxf.readfile(os.path.join(ROOT, "drawings", "B", "foot_rail_flat.dxf")).modelspace())
        return (round(b.size.x, 2), round(b.size.y, 2)), "drawings/B/foot_rail_flat.dxf"
    except Exception as e:
        return FOOT_FLAT_FALLBACK, f"fallback {FOOT_FLAT_FALLBACK} (DXF not read: {e.__class__.__name__})"
FOOT, FOOT_SRC = foot_flat()

# ---------------------------------------------------------------- BOM row -> what is bought
def classify(row):
    """-> (kind, key, data). kind: each | consumable | filament | stock | included | none"""
    p, k = row["part"], row["kind"]
    if k == "Printed":
        return "filament", ("esd_petg_500g" if "ESD" in row["material"] else "petg_1kg"), float(row["print_mass_g"])
    if p.startswith(("Back jaw", "Front jaw")):
        return "stock", "flatbar_304_01875x1", float(row["length_mm"])
    if p.startswith("Foot rail"):
        return "stock", "sheet_4130_063", FOOT
    if p.startswith("Far hook"):
        bb = [float(x) for x in row["bounding_box_mm"].split("x")]
        return "stock", "bar_304_025x1", min(bb[0], bb[1])          # length along the 1 in bar = the hook's short side in plan
    if p.startswith("Latch rod"):
        return "stock", "rod_2mm", float(row["length_mm"])
    if p.startswith("Rail carriage"):
        return "included", "mgn9_rail_carriage", None                 # sold with the rail
    if p.startswith("Linear rail MGN9"):
        return "each", "mgn9_rail_carriage", None
    m = re.search(r"(?:Century Spring|Acxess Spring) (\S+)", row["standard_or_catalogue"])
    if m: return "each", "spring_" + m.group(1), None
    if p.startswith("Ball bearing MR105ZZ"): return "each", "bearing_mr105zz", None
    if p.startswith("Washer M5"): return "each", "washer_m5_din433", None
    if p.startswith("Washer M4"): return "each", "washer_m4", None
    if p.startswith("Washer M3"): return "each", "washer_m3", None
    m = re.search(r"dowel (\d+) x (\d+)", p)
    if m: return "each", f"dowel_{m.group(1)}x{m.group(2)}", None
    if p.startswith("Heat-set insert M3"): return "each", "insert_m3", None
    if p.startswith("Heat-set insert M4"): return "each", "insert_m4", None
    m = re.match(r"(Cap screw|Button-head screw|Countersunk screw|Set screw) (M\d) x (\d+)", p)
    if m:
        pre = {"Cap screw": "shcs", "Button-head screw": "bhcs", "Countersunk screw": "fhcs", "Set screw": "set"}[m.group(1)]
        return "each", f"{pre}_{m.group(2).lower()}x{m.group(3)}", None
    if p.startswith("Hex nut M4"): return "each", "nut_m4", None
    if "epoxy" in p: return "consumable", "epoxy", None
    if "thread locker" in p: return "consumable", "threadlocker", None
    return "none", None, None

# ---------------------------------------------------------------- stock cutting
LEN_TOL_MM = 19.0                     # Speedy fixed lengths: +/- 3/4 in, so do not plan on the last 19 mm

def ffd(pieces, cap):
    """first-fit decreasing; returns number of bars (None if a piece does not fit)"""
    bins = []
    for x in sorted(pieces, reverse=True):
        if x > cap: return None
        for i, b in enumerate(bins):
            if b + x <= cap: bins[i] += x; break
        else: bins.append(x)
    return len(bins)

def options(key):
    out = []
    for it, r in prices.items():
        if it.startswith(key + "@"):
            s = it.split("@")[1]
            m2 = re.fullmatch(r"([\d.]+)x([\d.]+)in", s)
            m1 = re.fullmatch(r"([\d.]+)(in|mm)", s)
            if m2: size = (float(m2.group(1)) * 25.4, float(m2.group(2)) * 25.4)
            elif m1: size = float(m1.group(1)) * (25.4 if m1.group(2) == "in" else 1.0)
            else: raise SystemExit("cannot read stock size in " + it)
            out.append((it, size, r))
    if not out: raise SystemExit("no price rows for stock " + key)
    return out

def stock_buy(key, pieces, override=None):
    """pieces: list of lengths (mm) or (l, w) blanks for sheet. Cheapest option -> (item, packs, cost, how)"""
    best = None
    for it, size, r in options((override or {}).get(key, key)):
        if isinstance(size, tuple):
            l, w = FOOT
            a, b = size
            cap = max(math.floor(a / (l + SHEET_ALLOW_MM)) * math.floor(b / (w + SHEET_ALLOW_MM)),
                      math.floor(b / (l + SHEET_ALLOW_MM)) * math.floor(a / (w + SHEET_ALLOW_MM)))
            if cap == 0: continue
            n_units = math.ceil(len(pieces) / cap)
            how = f"{len(pieces)} blanks {l + SHEET_ALLOW_MM:.0f} x {w + SHEET_ALLOW_MM:.0f} mm, {cap} per sheet"
        else:
            hold = HOOK_HOLD_MM if key.startswith(("bar_304", "alt:bar_1018")) else BAR_END_MM
            n_units = ffd([x + PIECE_ALLOW_MM for x in pieces], size - hold - LEN_TOL_MM)   # fixed lengths come +/- 3/4 in
            if n_units is None: continue
            used = sum(x + PIECE_ALLOW_MM for x in pieces) + hold * n_units
            how = f"{len(pieces)} pieces, {used:.0f} mm incl. allowances, in {n_units} x {size:.0f} mm ({n_units * size - used:.0f} mm left)"
        packs = math.ceil(n_units / r["pack_qty"])
        cost = packs * r["pack_price_usd"]
        if best is None or cost < best[2] - 1e-9 or (abs(cost - best[2]) < 1e-9 and packs < best[1]):
            best = (it, packs, cost, how)
    if best is None: raise SystemExit("no stock size holds the pieces of " + key)
    return best

# ---------------------------------------------------------------- one build
def build(var, n, override=None):
    """-> OrderedDict item -> dict(qty_per_tool, packs, cost, how, parts)"""
    need_each, need_cons, need_fil, need_stock = defaultdict(float), set(), defaultdict(float), defaultdict(list)
    per_tool, parts, unpriced = defaultdict(float), defaultdict(list), []
    for row in bom[var]:
        kind, key, data = classify(row)
        q = float(row["qty_per_tool"])
        if kind == "none":
            if row["kind"] != "Printed": unpriced.append(row["part"])
            continue
        if kind == "included":
            parts[key].append(row["part"]); continue
        parts[key].append(row["part"])
        if kind == "each": need_each[key] += q * n; per_tool[key] += q
        elif kind == "consumable": need_cons.add(key); per_tool[key] = 1
        elif kind == "filament": need_fil[key] += data * q * n; per_tool[key] += data * q
        elif kind == "stock":
            per_tool[key] += q
            for _ in range(int(q * n) + SPARE * int(q)): need_stock[key].append(data)
    out = OrderedDict()
    for key, units in need_each.items():
        r = prices[key]; packs = math.ceil(units / r["pack_qty"])
        out[key] = dict(item=key, qty=per_tool[key], unit="pcs", packs=packs, cost=packs * r["pack_price_usd"],
                        how=f"{units:g} pcs", parts=parts[key])
    for key in need_cons:
        r = prices[key]
        out[key] = dict(item=key, qty=1, unit="per order", packs=1, cost=r["pack_price_usd"], how="one per order", parts=parts[key])
    for key, g in need_fil.items():
        r = prices[key]; gg = g * (1 + FIL_ALLOW); packs = math.ceil(gg / r["pack_qty"])
        out[key] = dict(item=key, qty=round(per_tool[key], 1), unit="g", packs=packs, cost=packs * r["pack_price_usd"],
                        how=f"{g:.0f} g + {FIL_ALLOW:.0%} = {gg:.0f} g", parts=parts[key])
    for key, pcs in need_stock.items():
        it, packs, cost, how = stock_buy(key, pcs, override)
        out[key] = dict(item=it, qty=per_tool[key], unit="cut parts", packs=packs, cost=cost,
                       how=how + (f" (incl. {SPARE} spare per part)" if SPARE else ""), parts=parts[key])
    return out, unpriced

res = {(v, n): build(v, n) for v in "AB" for n in (N, 1)}
tot = {k: sum(x["cost"] for x in r[0].values()) for k, r in res.items()}
# variant: jaws in 1018 steel instead of 304 (main total stays 304)
V1018 = {"flatbar_304_01875x1": "alt:flatbar_1018_01875x1", "bar_304_025x1": "alt:bar_1018_025x1"}   # jaws and far hook in plain steel
tot1018 = {v: sum(x["cost"] for x in build(v, N, V1018)[0].values()) for v in "AB"}
# what is left to buy if the lab already has PETG, screws/nuts/washers, inserts and glue
LAB_STOCK = ("petg_1kg", "shcs", "bhcs", "fhcs", "set_", "nut", "washer", "insert", "epoxy", "threadlocker")
def lab_total(var, n=N):
    return sum(x["cost"] for it, x in res[(var, n)][0].items() if not x["item"].startswith(LAB_STOCK))
LAB = {v: lab_total(v) for v in "AB"}

# ---------------------------------------------------------------- prototype filament
def prototype():
    """both versions printed once in ordinary PETG, with stand-ins of the metal and rail/pin/rod parts"""
    vols, src = {}, ""
    for v in "AB":
        p = os.path.join(HERE, f"model_volumes_{v}.csv")
        if not os.path.exists(p): break
        rows = read_csv(p)
        skip = ("screw", "nut", "insert", "spring")          # real ones (bought for the tools) are used
        pr = sum(float(r["volume_mm3"]) for r in rows if r["kind"] == "print")
        st = sum(float(r["volume_mm3"]) for r in rows if r["kind"] in ("metal", "buy") and not any(s in r["part"].lower() for s in skip))
        vols[v] = (pr / 1000.0, st / 1000.0)
    else:
        src = "model volumes (sourcing/model_volumes_A/B.csv)"
    if len(vols) < 2:                                          # fallback: BOM printed volumes + metal stand-ins estimated at 36 cm3
        for v in "AB":
            pr = sum(float(r["print_volume_cm3"]) for r in bom[v] if r["kind"] == "Printed")
            vols[v] = (pr, 36.0)
        src = "BOM printed volumes + estimated 36 cm3 of stand-ins per version"
    cm3 = sum(a + b for a, b in vols.values())
    g = cm3 * RHO; gg = g * (1 + FIL_ALLOW)
    r = prices["petg_1kg"]; spools = math.ceil(gg / r["pack_qty"])
    return dict(vols=vols, cm3=cm3, g=g, g_allow=gg, spools=spools, cost=spools * r["pack_price_usd"],
                prorata=gg / r["pack_qty"] * r["pack_price_usd"], src=src)
PROTO = prototype()

# ---------------------------------------------------------------- CSV
items = list(OrderedDict.fromkeys(list(res[("B", N)][0]) + list(res[("A", N)][0])))
def g(var, n, it, f, d=""):
    x = res[(var, n)][0].get(it); return x[f] if x else d
rows = []
def price_row(key):
    """stock keys (no '@'): the size chosen for 4 x B (else 4 x A)"""
    if key in prices: return prices[key]
    for var in "BA":
        x = res[(var, N)][0].get(key)
        if x: return prices[x["item"]]
for it in items:
    r = price_row(it)
    rows.append(OrderedDict([
        ("item", r["item"]), ("category", category(r["item"])), ("description", r["description"]), ("supplier", r["supplier"]),
        ("bom_parts", "; ".join(OrderedDict.fromkeys(g("B", N, it, "parts", []) + g("A", N, it, "parts", [])))),
        ("qty_per_tool_A", g("A", N, it, "qty", 0)), ("qty_per_tool_B", g("B", N, it, "qty", 0)), ("qty_unit", g("B", N, it, "unit") or g("A", N, it, "unit")),
        ("pack_qty", f"{r['pack_qty']:g}"), ("pack_price_usd", f"{r['pack_price_usd']:.2f}"),
        ("packs_4xB", g("B", N, it, "packs", 0)), ("packs_4xA", g("A", N, it, "packs", 0)),
        ("cost_4xB_usd", f"{g('B', N, it, 'cost', 0):.2f}"), ("cost_4xA_usd", f"{g('A', N, it, 'cost', 0):.2f}"),
        ("cost_1xB_usd", f"{g('B', 1, it, 'cost', 0):.2f}"), ("cost_1xA_usd", f"{g('A', 1, it, 'cost', 0):.2f}"),
        ("how_4xB", g("B", N, it, "how")), ("how_4xA", g("A", N, it, "how")),
        ("checked_date", r["checked_date"]), ("checked_ok", r["checked_ok"]), ("url", r["url"]), ("note", r["note"])]))
rows.sort(key=lambda x: -float(x["cost_4xB_usd"]))
rows.append(OrderedDict((k, "") for k in rows[0]))
rows[-1].update(item="TOTAL", cost_4xB_usd=f"{tot[('B', N)]:.2f}", cost_4xA_usd=f"{tot[('A', N)]:.2f}",
                cost_1xB_usd=f"{tot[('B', 1)]:.2f}", cost_1xA_usd=f"{tot[('A', 1)]:.2f}")
with open(os.path.join(HERE, "cost_4_tools.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# ---------------------------------------------------------------- categories
cat = defaultdict(float)
for it, x in res[("B", N)][0].items(): cat[category(x["item"])] += x["cost"]
cats = sorted(cat.items(), key=lambda kv: -kv[1])

# ---------------------------------------------------------------- markdown
def usd(x): return f"${x:,.0f}"
def usd2(x): return f"${x:,.2f}"
lines = [f"# Cost of the bought parts for {N} SRAM installation tools (prices checked 14 Dec 2026)", "",
         "Generated by `python3 sourcing/cost_4_tools.py` from `sourcing/prices_2026-12.csv` and `bom/tool_[AB]_parts_list.csv`. "
         "US dollars, parts only, packs bought whole, cheapest sensible option per line (one-off tool). "
         "**Shipping to Hawaii and tax are not included.**", "",
         "| Order | Total | per tool (total / 4) | one tool bought alone | if the lab already has PETG, screws, inserts and glue |", "|---|---:|---:|---:|---:|",
         f"| **{N} x version B (force limiter)** | **{usd2(tot[('B', N)])}** | {usd2(tot[('B', N)] / N)} | {usd2(tot[('B', 1)])} | {usd2(LAB['B'])} |",
         f"| {N} x version A (comparison) | {usd2(tot[('A', N)])} | {usd2(tot[('A', N)] / N)} | {usd2(tot[('A', 1)])} | {usd2(LAB['A'])} |",
         f"| Fit prototype, A + B printed once in PETG (filament only) | {usd2(PROTO['cost'])} ({PROTO['spools']} x 1 kg spool) | | pro rata {usd2(PROTO['prorata'])} | |", "",
         f"Jaws and far hooks in 1018 cold-finished steel instead of 304 (Speedy Metals): {N} x B {usd2(tot1018['B'])}, {N} x A {usd2(tot1018['A'])} "
         f"(saves {usd2(tot[('B', N)] - tot1018['B'])}; 1018 is stronger than annealed 304 (yield about 370 vs 205 MPa) but rusts, so it needs a finish).", "",
         "'Lab stock' leaves out PETG, screws, nuts, washers, set screws, heat-set inserts, epoxy and thread locker; it keeps the rails, metal stock, springs, dowel pins and the ESD filament.", "",
         f"## {N} x B by category", "", "| Category | Cost |", "|---|---:|"]
lines += [f"| {c} | {usd2(v)} |" for c, v in cats]
lines += ["", "## Top 5 lines (4 x B)", ""]
lines += [f"{i + 1}. {r['description']} - {r['supplier']}: ${float(r['cost_4xB_usd']):.2f} ({r['how_4xB']})" for i, r in enumerate(rows[:5])]
lines += ["", "## Stock and quantities", "",
          f"- Cut stock: {PIECE_ALLOW_MM:g} mm per piece for the saw cut and squaring, {BAR_END_MM:g} mm bar-end trim ({HOOK_HOLD_MM:g} mm to hold the hook bar); "
          + ("no spare pieces bought (cheapest stock); the leftover length is given per line in the CSV." if not SPARE else f"{SPARE} spare of each cut part."),
          "- Jaws: 3/16 x 1 in 304 bar, front 130.5 + back 156.5 mm per tool. Far hook: raw 1/4 x 1 in 304 bar only (machining excluded). "
          "Latch rod: 2 mm music wire (not stainless). Foot rail: 0.063 in (1/16 in) 4130 steel sheet, normalized (AMS 6345), 6 x 12 in (Aircraft Spruce 03-23400): one sheet gives the 4 blanks.",
          f"- Foot rail flat blank {FOOT[0]} x {FOOT[1]} mm (from {FOOT_SRC}).",
          "- MGN9: one 200 mm rail + MGN9H set per tool (each tool needs its own carriage); the rail is cut to 50 mm (hardened: abrasive cut-off), the rest is offcut.",
          f"- Filament: model mass (solid, {RHO} g/cm3) + {FIL_ALLOW:.0%} for supports, brims and a failed print; whole spools.",
          f"- Prototype: {PROTO['cm3']:.0f} cm3 = {PROTO['g']:.0f} g PETG, {PROTO['g_allow']:.0f} g with the allowance; source: {PROTO['src']}. "
          "Everything except the springs is printed: stand-ins for the jaws, foot rail, far hook, MGN9 rail and carriage, dowel pins, screws, nuts, washers and heat-set inserts; "
          f"the latch rod is a piece of filament. Nothing has to be bought for it but filament. The {N} x B order leaves {res[('B', N)][0]['petg_1kg']['packs'] * 1000 - sum(float(r['print_mass_g']) for r in bom['B'] if r['kind'] == 'Printed' and 'ESD' not in r['material']) * N * (1 + FIL_ALLOW):.0f} g of PETG spare, "
          "so the prototype may need no extra spool.", "",
          "## Not included", "",
          "- **Shipping to Hawaii** (several suppliers ship free only to the contiguous US or above a minimum order; the MGN9 seller ships FedEx Ground, which does not normally reach Hawaii), and tax.",
          "- Shop labour: cutting, drilling, tapping, bending the foot rails, cutting the MGN9 rails, machining (or wire-EDM) and silver-brazing the far hooks; "
          "shop consumables (braze alloy, flux, saw and abrasive blades, cutting fluid).", "",
          "## Not verified / to check", ""]
unv = [r for r in rows[:-1] if r["checked_ok"] != "yes"]
lines += [f"- {r['item']}: {r['checked_ok']} - {r['note']}".rstrip(" -") for r in unv]
lines += ["- Cheaper rail: AliExpress MGN9 + MGN9H (headline $1.88; about $6-9 per set estimated) - the price for 100 mm + H block was not seen, so it is not in the total.",
          "- Heat-set inserts: CNC Kitchen (Prusa) sizes kept to match the hole design; a generic M4 x 6 pack would save $2.19.",
          "- Foot rail (15 Dec): 4130 steel sheet, normalized (AMS 6345, yield 517 MPa min), 0.063 in; the redesigned rail peaks at about 114 MPa at the 40 N pull-off (factor 4.5). It rusts: cold-blue or oil it.", ""]
for v in "AB":
    if res[(v, N)][1]: lines.append(f"- Unpriced BOM rows ({v}): " + ", ".join(res[(v, N)][1]))
alts = [r for k, r in prices.items() if k.startswith("alt:")]
if alts:
    lines += ["", "## Alternatives looked at (not in the totals)", ""]
    lines += [f"- {r['description']}: ${r['pack_price_usd']:.2f} ({r['supplier']}, {r['checked_ok']}) - {r['note']} {r['url']}" for r in alts]
open(os.path.join(HERE, "cost_4_tools.md"), "w").write("\n".join(lines) + "\n")

# ---------------------------------------------------------------- chart
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
fam = "Liberation Sans" if any("Liberation Sans" == f.name for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({"font.family": fam, "pdf.fonttype": 42, "svg.fonttype": "none", "text.parse_math": False})
GREEN, GOLD, INK, MUTED, GRID = "#024731", "#C8B560", "#1F2328", "#5F6670", "#D9DCE0"

fig = plt.figure(figsize=(10, 6.2))
fig.patch.set_facecolor("white")
fig.text(0.04, 0.935, f"{N} × version B (force limiter): parts to buy", fontsize=19, color=INK, fontweight="bold", va="top")
hero = fig.text(0.04, 0.855, usd(tot[("B", N)]), fontsize=54, color=GREEN, fontweight="bold", va="top")
bb = hero.get_window_extent(renderer=fig.canvas.get_renderer()).transformed(fig.transFigure.inverted())
fig.text(bb.x1 + 0.025, (bb.y0 + bb.y1) / 2, f"≈ {usd(tot[('B', N)] / N)} per tool\nbefore shipping to Hawaii and tax",
         fontsize=15, color=MUTED, va="center", linespacing=1.35)
lab = fig.text(0.04, 0.60, usd(LAB["B"]), fontsize=26, color=GREEN, fontweight="bold", va="top")
lb = lab.get_window_extent(renderer=fig.canvas.get_renderer()).transformed(fig.transFigure.inverted())
fig.text(0.04, lb.y0 - 0.015, "if the lab already has\nPETG, screws,\ninserts and glue", fontsize=14, color=MUTED, va="top", linespacing=1.3)

ax = fig.add_axes([0.52, 0.17, 0.38, 0.50])
labels = [c for c, _ in cats][::-1]; vals = [v for _, v in cats][::-1]
y = range(len(vals))
ax.barh(list(y), vals, height=0.62, color=GREEN, edgecolor="white", linewidth=1.5)
vmax = max(vals)
for yi, v in zip(y, vals):
    ax.text(v + vmax * 0.02, yi, usd(v), va="center", ha="left", fontsize=16, color=INK)
ax.set_yticks(list(y)); ax.set_yticklabels(labels, fontsize=16, color=INK)
ax.set_xlim(0, vmax * 1.22); ax.set_xticks([])
for s in ("top", "right", "bottom"): ax.spines[s].set_visible(False)
ax.spines["left"].set_color(GRID); ax.tick_params(axis="y", length=0, pad=8)

fig.add_artist(plt.Line2D([0.04, 0.96], [0.105, 0.105], color=GOLD, linewidth=2.5, transform=fig.transFigure))
fig.text(0.04, 0.065, f"For comparison:   {N} × version A  {usd(tot[('A', N)])}      ·      "
         f"fit prototype, A + B in PETG ({PROTO['g_allow'] / 1000:.1f} kg): {usd(PROTO['cost'])} filament",
         fontsize=14.5, color=INK, va="center")
fig.text(0.04, 0.02, "Prices checked 14 Dec 2026, whole packs. Not included: shipping to Hawaii, tax, shop labour.",
         fontsize=11.5, color=MUTED, va="center")
os.makedirs(os.path.join(ROOT, "deck", "Graphs"), exist_ok=True)
for ext, kw in (("pdf", {}), ("png", {"dpi": 340})):
    fig.savefig(os.path.join(ROOT, "deck", "Graphs", f"cost_4_tools.{ext}"), facecolor="white", **kw)

print(f"4 x B {usd(tot[('B', N)])}   4 x A {usd(tot[('A', N)])}   prototype {usd(PROTO['cost'])} ({PROTO['g_allow']:.0f} g)")
for c, v in cats: print(f"  {c:32s} {v:8.2f}")
print("wrote sourcing/cost_4_tools.csv, sourcing/cost_4_tools.md, deck/Graphs/cost_4_tools.pdf/.png")
