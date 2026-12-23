# SRAM card installation tool

A hand clamp that pushes the aux SRAM card onto the motherboard's 80-pin mezzanine connector in the crate, and pulls it off again, without taking the motherboards out.

The back jaw rests on the back of the motherboard. The grips stand out of the crate one above the other; squeezing them turns a lever that pushes a slider along the tool, and a slanted slot in the slider drives the front jaw across on a short linear rail, pressing the card down through ESD-plastic pads. A hook at the card's far end and a spring latch at its near end hold the card, so the same tool also pulls the card off. During a pull-off, the foot rail presses on the motherboard beside the connector; only its ESD-plastic shoe touches the board.

Two versions of the tool are kept side by side, and two simpler ones are proposed. Versions C and D have their own documents and source in their folders; the rest of this page is about A and B.

| Folder | Version |
| --- | --- |
| `Version-A-hard-stop` | An M4 set screw in the fixed grip stops the moving grip when the card is fully on. It limits travel, not force. |
| `Version-B-force-limiter` | No hard stop. The moving grip pushes the lever only through a spring, so the card gets about 72 N when the spring starts to give and at most about 84 N, however hard the hand squeezes. |
| `Version-C-twist-hub` | Proposal, on this branch only: a simpler tool. Two steel bars and one printed lever whose hub carries a steep thread; two springs in the hinge limit the force. The bars taper, which needs a milling machine. |
| `Version-D-shaped-for-strength` | Proposal, on this branch only: version C with bars made from flat bar and a glued strip (no milling), a lever and a body shaped by a stress-minimizing topology optimization, and rounder thread roots. |

## Files

| File or folder | Contents |
| --- | --- |
| `build_guide.pdf` | Parts with item numbers, tools, metal parts, printing, heat-set inserts, assembly step by step, tests; fabrication drawings appended |
| `force_analysis.pdf` | Every load with free-body diagrams and equations; summary of the factors of safety on page 1 |
| `Prototype-Print-Kit/` | Guide and kit for printing the whole tool in PETG as a fit prototype (stand-ins for the metal and bought parts) |
| `Pricing/` | Bought parts for four tools |
| `Version-*/` | Parts list (CSV), 3D pages (how it works, assembly; open in a browser), assembly pictures, drawings with the foot rail flat pattern (DXF) and STEP of each metal part, STL of each printed part, STEP of the whole tool (zip) |
| `Source/` | The design source. `sram_tool.py` is the 3D model (build123d); the other scripts make the drawings, parts lists, documents, 3D pages and checks. `README_build.txt` says how to rebuild everything. |

## Design state

- Factor of safety of at least 3 on every printed and steel part, on annealed 304 stainless, normalized 4130 sheet and printed PETG (force analysis, page 1).
- Finite-element check of version B's printed parts (`Source/fea/printed_fea.py`, quadratic tetrahedra, PETG, the force analysis's design loads): lever 9.2 MPa peak (factor 3.9), moving grip 12.0 MPa (factor 3.0), after rounding their inside corners. The frame is still below 3: about 27 MPa where the latch rod passes under the tower (the rail's moment twists the tower there) and about 21 MPa at the root of the slider channel's wall. To fix.
- Below 3, both on catalogue static ratings, still to be decided: the MGN9H carriage at 1.35 and the drive pin's MR105ZZ bearing at 1.95. A catalogue static rating is a dent limit, not a failure load.
- The hand force depends on friction: grease the slider and the pins. Version B is calibrated on a kitchen scale after greasing.
- Checked on the model: no part passes through another in any position of either version, every assembly step is clear, and the parts lists match the model.
- Fits all eight boards, 93 to 102, in the crate model.
