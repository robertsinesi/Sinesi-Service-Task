# SRAM card installation tool, version C (twist hub)

Two steel bars with one printed lever between them. The lever's hub carries a steep ten-start thread: squeezing the grips turns it by 22 degrees and pulls the bars together, with the card and the motherboard between the jaws. Two springs in the hinge limit the force on the card. The same tool takes cards off.

Status: proposal, nothing built yet.

This state: 5/16 in bars with one straight taper (7.9 mm at the hub, 3.4 mm at the tip), lever and body before the shape optimization.

| File or folder | Contents |
| --- | --- |
| `tool_C_presentation.html` | 18 slides with live 3D animations, dimensions and a view into the crate; drag to look around, S for the skeleton. One file, open in a browser (arrow keys, F for full screen) |
| `tool_C_explainer.mp4` | The whole tool in three minutes, narrated |
| `tool_C_3D_model.html` | Scroll through the tool: close-ups, a skeleton view, all parts laid out, a card going into the crate; drag to look around at any point. At the end: take it apart, cut it open, animate it. Bright and dark look. One file, open in a browser |
| `tool_C_how_it_works.html`, `tool_C_assembly.html` | The same model, step by step |
| `3D-Models/` | The same models as `.glb` files for Blender, PowerPoint and other programs (the tool carries the animations "Squeeze" and "Take apart"), and `tool_C_studio.blend`, a studio scene for Blender 5.3 or newer |
| `Presentation/` | Earlier slides (PDF, LaTeX source) |
| `force_analysis_C.pdf` | Loads, bars, thread, force limit, stresses, clearances |
| `build_guide_C.pdf` | Metal parts, printing, assembly, bench tests |
| `tool_C_parts_list_and_cost.csv` | Parts and prices for four tools |
| `CAD/`, `Drawings/` | STL of each printed part, plastic stand-ins for the metal parts, STEP, drawings at full size |
| `Assembly-Stills/`, `Pictures/`, `Figures/` | Assembly pictures, renders, charts and stress pictures |
| `First-Flat-Bar-Version/` | Print files, STEP, drawings and pictures of the first version with plain flat bars. Its model source is in the commit before this state ("first model, flat 3/16 in bars"). |
| `Source/` | The 3D model (`cad_and_analysis/tool_c.py`, build123d) and the scripts for the analysis, documents, pages and film |

## Design state

- Highest bending stress in the bars 45 MPa at a full squeeze; 1.1 mm to the next board with the grips open.
- Every part has a factor of safety of 3 or more except the roots of the hub's thread: 2.5 greased, 2.2 dry, under a hard 150 N squeeze.
- Fits all eight boards, 93 to 102, in the crate model.
- The taper needs a milling machine, and cold-finished bar bows when one face is milled off.
