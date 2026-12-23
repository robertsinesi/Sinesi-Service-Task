# SRAM card installation tool, version C (twist hub)

Two flat steel bars with one printed lever between them. The lever's hub carries a steep ten-start thread: squeezing the grips turns it by 22 degrees and pulls the bars together, with the card and the motherboard between the jaws. Two springs in the hinge limit the force on the card. The same tool takes cards off.

Status: proposal, nothing built yet.

| File or folder | Contents |
| --- | --- |
| `tool_C_presentation.html` | 20 slides with live 3D animations, one file, open in a browser (arrow keys, F for full screen) |
| `tool_C_explainer.mp4` | The whole tool in three and a half minutes, narrated |
| `tool_C_how_it_works.html`, `tool_C_assembly.html` | 3D pages, open in a browser |
| `force_analysis_C.pdf` | Loads, bars, thread, force limit, stresses, clearances |
| `build_guide_C.pdf` | Metal parts, printing, assembly, bench tests |
| `tool_C_parts_list_and_cost.csv` | Parts and prices for four tools (30 lines, about $161) |
| `CAD/`, `Drawings/` | STL of each printed part, plastic stand-ins for the metal parts, STEP, drawings at full size |
| `Assembly-Stills/`, `Pictures/`, `Figures/` | Assembly pictures, renders, charts and stress pictures |
| `Source/` | The 3D model (`cad_and_analysis/tool_c.py`, build123d) and the scripts for the analysis, the shape optimization, the documents, pages, slides and film. `README_build.txt` explains them. |

## Design state

- Bars: 3/16 x 1 in 1018 flat bar with a 1/8 x 1 in strip glued on where it bends. Saw, epoxy, drill press; nothing is milled. 83 MPa at a full squeeze, 0.7 mm flex, 0.3 mm to the next board with the grips open.
- Lever and body: outlines from a topology optimization that makes the peak stress as low as possible; walls run straight up from the print bed, no supports.
- Lowest factor of safety: lever 3.0 greased and 2.6 dry under a hard 150 N squeeze, 2.5 greased and 2.2 dry if something 4 mm high is in the way as well. The jaw block has 2.3 in that 4 mm case; all other parts 3 or more.
- Fits all eight boards, 93 to 102, in the crate model.

## Versions

| Version | Where |
| --- | --- |
| This one: flat bars with a glued strip, lever and body reshaped for strength | branch `sram-tool-version-c` |
| Tapered bars, lever and body before the shape optimization | branch `sram-tool-version-c-before-shape-optimization` |
| Flat bars, first model (source only) | the commit before that |
