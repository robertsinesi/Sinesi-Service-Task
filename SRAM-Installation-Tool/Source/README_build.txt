SRAM installation tool: everything needed to rebuild (13 Dec 2026: version B limiter in the grip)

Unzip anywhere and run:   bash rebuild_all.sh          (about 2 minutes; add "stills" for the assembly stills)
It builds both versions of the model, runs the interference checks and the assembly path check (all must be 0),
builds the four 3D pages, the drawings and the 16 Dec deck (PDF, single-file HTML, web folder).
Tested from an empty folder on 12 Dec 2026: same pages and drawings as the delivered ones.

sram_tool.py     the 3D model (Python, build123d 0.13 as installed with bd_warehouse; threaded ISO fasteners and CNC Kitchen
                 inserts from bd_warehouse, coil springs; SRAM_THREADS=0 = plain shanks and tube springs, fast). Version A = default; version B: SRAM_VARIANT=limiter
crate_fit.py     places the tool in the crate model (crate/crate_data.json, taken from klm_crate_viewer.html)
make_scene.py    scene for the "how it works" page (same SRAM_VARIANT switch)
explain/         template.html + build.py [limiter] -> index.html / index_limiter.html; shots.py makes stills
asm/             asm_paths.py    assembly order and the path of every part (key frames)
                 asm_check.py [limiter]   moves every part along its path and lists any part passing through another
                 asm_template.html + asm_build.py [limiter] -> assembly_A.html / assembly_B.html
                 asm_stills.py A|B        stills of every step; asm_shots.py is the screenshot helper
draw.py, fig_dims.py, fig_fab.py, fig_31.py   drawings for the slides -> deck/Graphs/
deck/            Weekly_KLM_Meeting_121626.tex, Graphs/ (pictures the scripts do not regenerate are included),
                 deck_html.py (deck as one browser file with the animations inside), deck_web.py (same as a web folder)
figs/three.min.js   three 0.128.0        photos/clearance_31mm.jpg   used by fig_31.py

Not in here: the logos of the slides (only on Robbie's PC, the deck compiles without them), the other crate photos
(Drive), the built pages, stills and CAD files (Drive, SRAM Installation Tool / Version A, Version B).
Context, decisions, open questions and Drive IDs: project doc claude/handoff_sram_install_tool_2026-12-12.md

Added 12 Dec (evening):
bom.py           parts lists -> bom/tool_A_parts_list.csv, bom/tool_B_parts_list.csv (run by rebuild_all.sh)
spec_2026-12-12.md   the design rules of the accuracy pass (fits, fasteners, limiter, card)
audit/clearance_audit.py   smallest gap between every pair of parts in every pose (B with coil springs takes ~25 min;
                 SRAM_THREADS=0 takes ~1 min); results audit/clearance_*.txt, crate fit audit/crate_*.txt
card_check/      the real SRAM card from the KiCad files (card_parts.json is read by sram_tool.py)
sourcing/sourcing.md   catalogue parts found (springs, dowels, MGN9H, inserts) with links

Added 13 Dec:
explain/explain_check.py, explain/steps_json.js   collision check of every frame of the walkthrough pages (run by rebuild_all.sh; must be 0)
Version B's force limiter is now in the grip (sram_tool.py, section "version B force limiter in the grip"): the lower grip is its own part, guided about the lever pivot
by two pins in arcs, with one Century Spring 71153SCS between it and the lever bar. The carriage block is the same in A and B.

Added 13 Dec (evening):
web/motion.js    one motion code for both 3D pages (moves parts, compresses real spring coils along their axis); web/pack.py packs the meshes (16-bit)
drawings.py      fabrication drawings of the metal parts, foot rail flat pattern (DXF), printed-parts sheet -> drawings/A, drawings/B
check_pins.py    link pin in its slot and return spring on its guide pin over the stroke
docs/build_docs.py   force analysis and build guides (PDF) from the model's logs, parts lists, drawings and assembly stills

Added 13 Dec (night): foot rail redesign (approved)
The pull-off load was carried by a 4.3 mm wide flat strip past the frame edge (it yielded at about 5 N). Now: the rail's upright leg runs back over
the clamped tail to x = -24.75 (FOOT_LEG_X0); two M3 x 10 ISO 7380 button-head screws (HOLD) hold the rail down beside its leg, through the frame
base into M3 threads tapped in the back jaw; the two inside corners of the outline are R1.5 (FOOT_CORNER_R); the latch slide's ear and the
latch guide's SCROD-side wall are trimmed (SL_Y1, EAR_IN_Y1, EAR_IN_Z0, EAR_OUT_X1); the sheet is 1/16 in (FOOT_T = 1.5875), 301 1/4 hard.
The interference check now also checks the solids inside one part against each other.
fea/foot_rail_fea.py   finite-element check of the foot rail (gmsh + scikit-fem + pypardiso, quadratic tets):
                       FEA_CASE=contact (realistic: clamped under nuts, heads and tower; one-sided PETG bed elsewhere), clamped, nuts
fea/fea_figure.py      stress pictures from its results
rebuild_all.sh now installs trimesh, manifold3d and shapely (the walkthrough check needs them).

Added 13 Dec (late night): handles up, version B hinge, rounded handles
- Handle system 6 mm up (+y, away from the RHIC modules), both versions: H_SHIFT = 6.0, YH = YC + H_SHIFT. Lever, pivot ears, fixed grip,
  thumb loop, return spring parts, carriage-block link ears, link pin and the B grip all use YH. The tower is widened above the rod notch.
- Lever deepened at its thin section (x -76..-70): LEV_TOP = 62, minimum section modulus 116 mm3 (was 51.7).
- Version B: the moving grip hangs on the lever's pivot pin through two hinge plates outside the frame ears (pivot pin 5 x 32, Zoro
  M39080.050.0032); one 4 mm guide pin left, in a 5.5 mm slot, only for the rest and full-give ends. The guide pins of the 12 Dec design
  carried the grip's radial load and their friction lifted the card force to 143-173 N; with the hinge the friction effect is under 1 %.
  Hinge plates 2.9 x 14 mm (z 54..68, HINGE_ZTOP) for a 150 N over-squeeze. New bench step 7 (lever and grip) in the B assembly page.
- Handles rounded (round_grip: R3, fallbacks to R0.6; the 3.3 mm B loop wall capped at R1.5).
- Crate overlaps (slot: A before -> A/B now): 8: 13 -> 7, 9: 11 -> 4, 12: 13 -> 7, 13: 11 -> 4, 16: 18 -> 8, 17: 17 -> 8; 19/20 unchanged
  problem slots. What is left is the frame base, back jaw and carriage block, which did not move.

Added 14 Dec: written documents (LaTeX), rebuilt from the model
  docs/fa_numbers.py [limiter]  numbers and hidden-line outlines from the model -> docs/fa/numbers_A|B.json, lines_A|B.pkl
  docs/fa_calc.py               every number of the force analysis (statics, sections, springs, pins, guide, jaws, foot rail)
  docs/fa_figs.py               free-body diagrams and stress plots -> docs/fa/fig_*.pdf
  fea/fea_figure.py             foot-rail stress pictures (fig_fea_contact.pdf, fig_fea_compare.pdf; *_old_clamped = before the redesign)
  docs/fa_tex.py                -> docs/force_analysis.pdf
  docs/bg_figs.py [limiter]     line-art step pictures and exploded views with item balloons -> docs/bg/
  docs/bg_tex.py                -> docs/build_guide.pdf (one guide; version-only steps marked A only / B only; drawings appended)
  Order: rebuild_all.sh stills; fa_numbers.py; fa_numbers.py limiter; fa_figs.py; fea_figure.py (see fa_tex comments);
         fa_tex.py; bg_figs.py; bg_figs.py limiter; bg_tex.py
  Model changes 14 Dec: version A frame end edge R1 (keeps the grip-stop insert wall at 3.0 mm); hinge plates 14 mm tall;
  explain/template.html: labels follow the 6 mm handle shift, per-step cut plane (cy), shot options lim= and only=
  (deck stills: shots.py with CHROME=/usr/bin/google-chrome); asm stills of B renamed to the new step order.

14 Dec (evening)
- Crate model corrected (crate/fix_rhic_tops.py, crate/fix_board_gap.py, both already applied to crate/crate_data.json):
  RHIC module tops level with their edge connector (y = -13.95, were 5 mm higher); the two boards of each pair 19.7 mm apart
  (measured with calipers; the model had the 20.32 VME pitch, 18.7). sram_tool.py P["gap"] = 19.7. Crate fit: 0 overlaps at
  boards 93-99; boards 101/102 still hit the front-section side wall and post as modelled (fig_boards101.py, to be checked).
- explain pages: "&clip=0" turns the cut-away off in shots.
- deck/build_deck.sh rebuilds the whole 16 Dec deck (tool demonstration, 15 slides): stills at 4K density, drawings, force
  charts (deck/fig_strength.py), parts figure, PDF, single-file HTML drawn with pdf.js (sharp at any screen size).
  rebuild_all.sh now ends with: crate fit, fig_boards101.py, proto/make_proto.py, deck/build_deck.sh --no-pages.
- proto/make_proto.py: plastic fit-prototype kit for A and B (oriented STLs, 220 x 220 plates as 3MF, stand-ins for the metal
  and bought parts, gap-gauge blades, prototype_print_guide.pdf).
- sourcing/cost_4_tools.py: cost of the bought parts for 4 tools (prices in sourcing/prices_2026-12.csv, chart for the deck).
- access/access_check.py: soldering-iron reach to every insert, key reach to every screw at its assembly step.

15 Dec
- Foot rail redesigned (sram_tool.py, block after FOOT_LEG_X0): a 17.5 mm wall in the free strip beside the jaws (y 14.8-16.4),
  a sloped tab in front of the board bolted to the back jaw's SCROD-side edge (2 x M3 x 8 button head, 0.5 mm washers), a flange
  bent off only from x = 44 beside the connector. 0.063 in 4130 steel, normalized. drawings.py foot_flat() gives the flat pattern.
- fea/foot_rail_fea.py: tab-screw supports; peaks reported away from held nodes (peak_away, regions_away). fea/fea_figure.py
  draws fig_fea_contact.pdf and fig_fea_compare.pdf (13 Dec rail kept as foot_rail_fea_dec13_contact.json for the comparison).
- Front jaw not milled (P["fj_gap_t"] = bar thickness, P["stub"] = 1.0); latch guide SCROD glue flange 1.5 mm; lever top 65,
  hinge plates to 70.5; frame channel under the fixed grip to x = -135.
- docs/fa_*: every check >= 3 except the MGN9H catalogue rating (2.2, accepted, sec. 7). deck/fig_strength.py is now a
  factor-of-safety chart.
- proto/make_proto.py: plate 4 = printed screws, nuts, washers and insert sleeves (fit stand-ins). proto/print_check.py:
  printability check of every STL (bed, overhangs, bridges, wall and plate thickness, slender parts) -> proto/print_check.md.
- asm stills: step 2 rail and carriage, 3 back jaw and clamp screws, 4 foot rail.
