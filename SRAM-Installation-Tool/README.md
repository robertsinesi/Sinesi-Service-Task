# SRAM card installation tool

A hand clamp that pushes the aux SRAM card onto the motherboard's 80-pin mezzanine connector in the crate, and pulls it off again, without taking the motherboards out.

The back jaw rests on the back of the motherboard. The front jaw rides on a short linear rail and presses the card down through ESD-plastic pads. A hook at the card's far end and a spring latch at its near end hold the card, so the same tool also pulls the card off. During a pull-off, the foot rail presses on the motherboard beside the connector.

Two versions of the tool are kept side by side:

| Folder | Version |
| --- | --- |
| `Version-A-hard-stop` | An M4 set screw in the fixed grip stops the moving grip when the card is fully on. It limits travel, not force. |
| `Version-B-force-limiter` | No hard stop. The moving grip pushes the lever only through a spring, so the card gets about 72 N when the spring starts to give and at most about 84 N, however hard the hand squeezes. |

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

- Factor of safety of at least 3 on every part, on annealed 304 stainless, normalized 4130 sheet and printed PETG. The one exception is the MGN9H carriage, at 2.2 on its catalogue static rating. That rating is a dent limit, not a failure load, so it is accepted (force analysis, section 7).
- Checked on the model: no part passes through another in any position of either version, every assembly step is clear, and the parts lists match the model.
- Fits boards 93 to 99 in the crate model. At boards 101 and 102 the grips reach the side wall and post of the crate's front section.
