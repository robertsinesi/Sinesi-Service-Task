# SRAM card installation tool, version C (twist hub)

Two steel bars with one printed lever between them. The lever's hub carries a steep ten-start thread: squeezing the grips turns it by 22 degrees and pulls the bars together, with the card and the motherboard between the jaws. Two springs in the hinge limit the force on the card. The same tool takes cards off.

Status: final design (24 December 2026), nothing built yet. The next step is the printed fit test in the crate.

![The tool, open, with a card](Pictures/1_tool_open_with_card.png)

| File or folder | Contents |
| --- | --- |
| `tool_C_presentation.html` | 19 slides with live 3D animations, dimensions and a view into the crate; drag to look around, S for the skeleton. One file, open in a browser (arrow keys, F for full screen) |
| `tool_C_explainer.mp4` | The whole tool in three and a half minutes, narrated |
| `tool_C_3D_model.html` | Scroll through the tool: close-ups, a skeleton view, all parts laid out, a card going into the crate; drag to look around at any point. At the end: take it apart, cut it open, animate it. Bright and dark look |
| `tool_C_how_it_works.html`, `tool_C_assembly.html` | The same model, step by step |
| `3D-Models/` | The same models as `.glb` files for Blender, PowerPoint and other programs (the tool carries the animations "Squeeze" and "Take apart"), and `tool_C_studio.blend`, a studio scene for Blender 5.3 or newer |
| `force_analysis_C.pdf` | Loads, bars, thread, force limit, rounded corners, stresses, clearances |
| `build_guide_C.pdf` | Metal parts, printing, assembly, bench tests |
| `tool_C_parts_list_and_cost.csv` | Parts and prices for four tools |
| `CAD/`, `Drawings/` | STL of each printed part, plastic stand-ins for the metal parts, STEP, drawings at full size, the foot rail's flat pattern (`foot_rail_flat.dxf`) |
| `Assembly-Stills/`, `Pictures/`, `Figures/` | Assembly pictures, renders, charts and stress pictures |
| `First-Flat-Bar-Version/` | Print files, STEP, drawings and pictures of the first version with plain flat bars |
| `Source/` | The 3D model (`cad_and_analysis/tool_c.py`, build123d) and the scripts for the analysis, documents, pages and film |

## Design state

- Highest bending stress in the bars 45 MPa at a full squeeze; 1.1 mm to the next board with the grips open.
- Every loaded inside corner has a radius. Highest stress at the corner, sharp (finest mesh) and rounded: fixed grip 16.3 and 6.2 MPa, far hook 11.6 and 5.8, lever's neck 14.9 and 7.4, foot rail 272 and 123, front bar 111 and 94.
- Every part has a factor of safety of 3 or more in normal use except the roots of the hub's thread: 2.6 greased, 2.2 dry, under a hard 150 N squeeze; 1.8 dry with something 4 mm high in the way.
- Fits all eight boards, 93 to 102, in the crate model.
- One straight taper on each bar. The best curve with the same clearance is 2 % stronger. The taper needs a mill or a belt grinder.
- The foot rail has its own flat pattern. Version B's `foot_rail_flat.dxf` has the bend line 1.7 mm too low and a wrong bend direction in its note: do not cut from it.
