# KLM SRAM Expansion — Service Task

Belle II KLM service work · Instrumentation Development Lab, University of Hawai'i at Mānoa

## Overview

The KLM scintillator readout currently shares a single SRAM between the Bus A and
Bus B firmware modules through the SCROD FPGA. During multi-strip hits, pedestal
fetching becomes the rate-limiting step in waveform processing. This project adds
a second SRAM on an auxiliary daughtercard so each bus has its own memory path,
along with the power-distribution hardware needed to supply it.

Three boards make up the system:

| Board | Function |
| --- | --- |
| **Aux SRAM daughtercard** | Mounts to the spare 80-pin mezzanine connector on the scintillator motherboard; carries the second SRAM and a local 3.3 V regulator |
| **RTM +5 V board** | Rear transition module; taps +5 V from the crate backplane, fuses it, and feeds the wiring harness |
| **2-pole fanout board** | Splits the 12 AWG trunk into 22 AWG drops, one per SRAM card |

**Board design credit:** all three boards were designed by Chris Ketter (UH Mānoa),
with contributions from Horacio Ledesma. My role is prototype testing and design
finalization.

## Scope of this qualification task

Testing and validation:

- Test the prototype SRAM expansion board on the UH KLM testbench
- Test the associated RTM and power-distribution boards
- Verify electrical connections and power delivery across the full chain
- Confirm correct operation with the dedicated SRAM firmware

Finalization:

- Feed prototype results back into the board designs
- Help finalize assembly procedures ahead of the production run

Current files are in `Finalized-Boards/`. The SRAM card comes in three versions that share one outline and connector layout:

| Folder | Version |
| --- | --- |
| `KLM_aux_SRAM` | Standard card |
| `KLM_aux_SRAM_resistor` | Adds a 1 ohm current-sense resistor (R3) and two wire pads, so the supply current can be read with a meter (1 mV = 1 mA) |
| `KLM_aux_SRAM_INA226` | Standard card plus a 1 ohm current-sense resistor (R3, no wire pads) and an INA226 current monitor, read over I2C on spare lines 0 and 2 |

Board numbers, as printed on the silkscreen and in the schematic title blocks:

| Board | Number |
| --- | --- |
| 2-pole fanout board | IDL_26_091 revC |
| RTM +5 V board | IDL_26_092 revC |
| `KLM_aux_SRAM` | IDL_26_093 RevD |
| `KLM_aux_SRAM_INA226` | IDL_26_094 RevE |
| `KLM_aux_SRAM_resistor` | IDL_26_095 RevF |

Editions of the boards are kept as git tags instead of folders. Each tag is the date of the edition followed by a short description:

| Tag | Edition |
| --- | --- |
| `2026-08-28-before-first-review` | Boards before the first design review |
| `2026-09-16-first-review-applied` | First review and its follow-up applied |
| `2026-09-17-polyswitch-1.1A` | Second review applied, with the lab-stock 1.1 A polyswitches |
| `2026-09-22-version-2` | Third review applied, polyswitches sized to the load; the boards built in October 2026 |
| `2026-10-20-old-board-folders` | Last commit that still had the `Old_Boards_Moved_<M-D-YY>/` folders, including the original boards as received |
| `2026-11-16-version-3` | Hand-soldering revision: longer pads, re-spaced wire pads and fuses, fanout mounting hole, three SRAM versions |
| `2026-12-09-version-3-review` | Review of version 3 applied: new board numbers and dates; fanout with one indicator LED per fused output, grounded mounting hole, mitered tab and 0.15 mm thermal relief gaps |
| `2026-12-15-installation-tool` | Boards as in the previous tag; SRAM installation tool added (`SRAM-Installation-Tool/`), the design that fits boards 93 to 99 (current) |

To see an edition, pick its tag in the branch menu on GitHub and browse or download the files.

## SRAM installation tool

`SRAM-Installation-Tool/` holds the hand clamp that pushes the SRAM card onto the motherboard in the crate and pulls it off again: the 3D model, drawings, parts lists, build guide, force analysis and a kit to print the whole tool as a fit prototype. Its README lists the files.

## Deliverable

- Finalized board designs
- Production of the boards
- Installation of the boards

## After the qualification task

Continued contribution to board production, testing, and installation as part of
ongoing KLM service work.
