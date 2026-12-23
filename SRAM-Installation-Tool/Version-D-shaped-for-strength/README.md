# SRAM card installation tool, version D (twist hub, shaped for strength)

Two flat steel bars with one printed lever between them. The lever's hub carries a steep ten-start thread: squeezing the grips turns it by 22 degrees and pulls the bars together, with the card and the motherboard between the jaws. Two springs in the hinge limit the force on the card. The same tool takes cards off.

Status: proposal, nothing built yet. Version D is version C with bars that need no milling, a lever and a body reshaped by a stress-minimizing topology optimization, and rounder thread roots.

| File or folder | Contents |
| --- | --- |
| `tool_D_presentation.html` | 21 slides with live 3D animations, dimensions and a view into the crate; drag to look around, S for the skeleton. One file, open in a browser (arrow keys, F for full screen) |
| `tool_D_explainer.mp4` | The whole tool in just under four minutes, narrated |
| `tool_D_3D_model.html` | Scroll through the tool: close-ups, a skeleton view, all parts laid out, a card going into the crate; drag to look around at any point. At the end: take it apart, cut it open, animate it. Bright and dark look. One file, open in a browser |
| `tool_D_how_it_works.html`, `tool_D_assembly.html` | The same model, step by step |
| `3D-Models/` | The same models as `.glb` files for Blender, PowerPoint and other programs; the tool carries the animations "Squeeze" and "Take apart". `tool_D_studio.blend` is a studio scene for Blender 5.3 or newer |
| `force_analysis_D.pdf` | Loads, bars, thread, force limit, stresses, clearances |
| `build_guide_D.pdf` | Metal parts, printing, assembly, bench tests |
| `tool_D_parts_list_and_cost.csv` | Parts and prices for four tools (30 lines, about $161) |
| `CAD/`, `Drawings/` | STL of each printed part, plastic stand-ins for the metal parts, STEP, drawings at full size |
| `Assembly-Stills/`, `Pictures/`, `Figures/` | Assembly pictures, renders, charts and stress pictures |
| `Source/` | The 3D model (`cad_and_analysis/tool_d.py`, build123d) and the scripts for the analysis, the shape optimization, the documents, pages, slides and film. `README_build.txt` explains them. |

## Design state

- Bars: 3/16 x 1 in 1018 flat bar with a 1/8 x 1 in strip glued on where it bends. Saw, epoxy, drill press; nothing is milled. 83 MPa at a full squeeze, 0.7 mm flex, 0.3 mm to the next board with the grips open.
- Lever and body: outlines from a topology optimization that makes the peak stress as low as possible; walls run straight up from the print bed, no supports.
- Lowest factor of safety: lever 3.0 greased and 2.6 dry under a hard 150 N squeeze, 2.5 greased and 2.2 dry if something 4 mm high is in the way as well. In that 4 mm case the jaw block has 2.3 and the front bar 2.5 against yielding; all other parts have 3 or more.
- Fits all eight boards, 93 to 102, in the crate model.
