#!/usr/bin/env bash
# SRAM installation tool: rebuild everything from this folder and run all checks.
#   bash rebuild_all.sh            model (A and B), interference checks, assembly path check, all four 3D pages, drawings, deck
#   bash rebuild_all.sh stills     the same, plus the assembly stills (needs the playwright browser, slow)
# It stops at the first failed check. Nothing here touches Drive, the project docs or the published pages.
set -euo pipefail
cd "$(dirname "$0")"
say() { printf '\n== %s\n' "$*"; }

say "tools"
python3 -c "import build123d" 2>/dev/null || pip install build123d --break-system-packages -q
python3 -c "import bd_warehouse" 2>/dev/null || pip install bd_warehouse --break-system-packages -q   # ISO screws, nuts, heat-set inserts (since 12 Dec)
python3 -c "import trimesh, manifold3d, shapely" 2>/dev/null || pip install trimesh manifold3d shapely --break-system-packages -q   # walkthrough collision check, crate figures
python3 -c "import build123d, numpy, matplotlib, PIL; print('python packages ok, build123d', build123d.__version__)"
[ -f figs/three.min.js ] || { mkdir -p figs; npm pack three@0.128.0 >/dev/null; tar -xzf three-0.128.0.tgz package/build/three.min.js; cp package/build/three.min.js figs/; }

say "model: version A (no force limiter) -> out/, version B (force limiter) -> out_limiter/"
python3 sram_tool.py > log.txt                           # never pipe this into head: it kills the export
SRAM_VARIANT=limiter python3 sram_tool.py > log_limiter.txt
grep -H "^INTERFERENCES" log.txt log_limiter.txt
if grep -h "^INTERFERENCES" log.txt log_limiter.txt | grep -qv ": 0$"; then echo "FAILED: the model has interferences"; exit 1; fi
python3 bom.py && SRAM_VARIANT=limiter python3 bom.py       # parts lists -> bom/tool_A_parts_list.csv, tool_B_parts_list.csv

say "assembly paths: no part may pass through another (must be 0 for both versions)"
( cd asm
  for v in "" limiter; do
    N=${N:-60} python3 asm_check.py $v > check_${v:-plain}.log 2>&1 || { tail -5 check_${v:-plain}.log; exit 1; }
    grep -A40 "clashes on the assembly paths" check_${v:-plain}.log
    grep -q "clashes on the assembly paths: 0$" check_${v:-plain}.log || { echo "FAILED: assembly path clashes"; exit 1; }
    grep -q "overlapping parts: 0$" check_${v:-plain}.log || { echo "FAILED: laid-out parts overlap"; exit 1; }
  done )

say "3D pages: how it works (explain/index.html, index_limiter.html), assembly (asm/assembly_A.html, assembly_B.html)"
python3 make_scene.py > /dev/null; SRAM_VARIANT=limiter python3 make_scene.py > /dev/null
( (cd explain && for v in "" limiter; do r=$(python3 explain_check.py $v 16 | tail -1); echo "  version ${v:-A}: $r"; [ "$r" = "walkthrough clashes: 0" ] || exit 1; done) || { echo "walkthrough check failed"; exit 1; }
cd explain && python3 build.py > /dev/null && python3 build.py limiter > /dev/null && ls -la index.html index_limiter.html | awk '{print "  " $9, $5, "bytes"}' )
( cd asm && python3 asm_build.py > /dev/null && python3 asm_build.py limiter > /dev/null && ls -la assembly_A.html assembly_B.html | awk '{print "  " $9, $5, "bytes"}' )

say "pins through the stroke: slider pin in the lever, the bearing in the slider's slot, the return spring on its guide pins (prints clearances)"
python3 check_pins.py | tail -1; SRAM_VARIANT=limiter python3 check_pins.py | tail -1

say "fabrication drawings -> drawings/A/, drawings/B/ (PDF, flat pattern DXF, STEP of the metal parts)"
python3 drawings.py && SRAM_VARIANT=limiter python3 drawings.py

if [ "${1:-}" = "stills" ]; then
  say "assembly stills -> asm/visA/, asm/visB/"
  ( cd asm && python3 asm_stills.py A && python3 asm_stills.py B )
fi

say "crate fit (every board slot, both versions)"
SRAM_THREADS=0 python3 crate_fit.py 8 9 12 13 16 17 19 20 2>/dev/null | grep "^===" || true
SRAM_THREADS=0 SRAM_VARIANT=limiter python3 crate_fit.py 8 9 12 13 16 17 19 20 2>/dev/null | grep "^===" || true
SRAM_THREADS=0 python3 fig_boards101.py > /dev/null && echo "  deck/Graphs/crate_front_boards_93_102.png"

say "prototype print kit -> proto/"
SRAM_THREADS=0 python3 proto/make_proto.py > proto/make_proto.log 2>&1 && tail -2 proto/make_proto.log

say "force analysis -> docs/force_analysis.pdf (model numbers for A and B, calculation, figures, LaTeX)"
( cd docs && SRAM_THREADS=0 python3 fa_numbers.py > /dev/null && SRAM_THREADS=0 python3 fa_numbers.py limiter > /dev/null && SRAM_THREADS=0 python3 fa_extra.py > /dev/null && python3 fa_figs.py > /dev/null && python3 fa_tex.py )

say "deck: stills, slide drawings, tex, HTML (deck/build_deck.sh; the 3D pages were built above)"
if command -v pdflatex >/dev/null; then bash deck/build_deck.sh --no-pages; else echo "  pdflatex not found: deck not compiled"; fi
say "all done"
